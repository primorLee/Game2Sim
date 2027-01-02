"""Pure-physics MuJoCo 4.2.0 runtime and shared robot skills for Minecraft first-night shelter.

Imported lazily inside `env/trial.py:run()` and `env/agent.py`. Every grasp,
carry, placement, craft-lever pull, and hinged door swing runs purely on real
MuJoCo contact and friction (zero weld constraints, zero gluing, zero teleport
during carry/insert). Rule-driven item appearance/vanishing occurs strictly on
three documented game rules (`door_crafted`, `door_hung`, and `reserve_timber_replenished`
when `finite_timber_budget` is switched off).
"""

from __future__ import annotations

import gzip
import json
import math
import pathlib

import mujoco
import numpy as np

from env.detect import (
    FloorShoveMonitor,
    Held,
    SlotSeatMonitor,
    ThrowMonitor,
    world_to_local,
)
from env.layout import (
    BENCH_LEVER_LEN,
    BENCH_LEVER_LOCAL,
    DOOR_HANDLE_R,
    DOOR_HANDLE_Z,
    DOOR_HINGE_LOCAL,
    ROBOT_CLEARANCE_FREE,
    ROBOT_CLEARANCE_LOADED,
    bay_local_to_world,
    shortest_path_2d,
    static_obstacles,
)
from env.scene import build_model

DT_PHYS = 0.002
SUBSTEPS = 5
DT_CTRL = DT_PHYS * SUBSTEPS  # 0.01 s (100 Hz control)

ARM_JNAMES = [
    "shoulder_pan_joint",
    "shoulder_lift_joint",
    "elbow_joint",
    "wrist_1_joint",
    "wrist_2_joint",
    "wrist_3_joint",
]
ARM_ANAMES = [
    "shoulder_pan",
    "shoulder_lift",
    "elbow",
    "wrist_1",
    "wrist_2",
    "wrist_3",
]
AL_ANAMES = [
    "ffa0", "ffa1", "ffa2", "ffa3",
    "mfa0", "mfa1", "mfa2", "mfa3",
    "rfa0", "rfa1", "rfa2", "rfa3",
    "tha0", "tha1", "tha2", "tha3",
]
AL_JNAMES = [n.replace("a", "j") for n in AL_ANAMES]

# UR5e base has quat="0 0 0 -1", tucked palm-down same-branch home & carry poses (0 self-collisions)
Q_HOME = np.array([2.028, -2.362, 2.463, 3.039, -0.457, 1.572], dtype=float)
Q_CARRY = np.array([2.179, -2.150, 2.617, 2.674, -0.608, 1.571], dtype=float)

Q_AL_OPEN = np.array(
    [0.0, 0.05, 0.05, 0.05, 0.0, 0.05, 0.05, 0.05, 0.0, 0.05, 0.05, 0.05, 1.25, 0.05, 0.05, 0.05],
    dtype=float,
)
Q_AL_CLOSE = np.array(
    [0.0, 1.55, 1.45, 1.35, 0.0, 1.55, 1.45, 1.35, 0.0, 1.55, 1.45, 1.35, 1.39, 0.05, 1.65, 1.60],
    dtype=float,
)

BASE_MAX_SPEED_FREE = 1.25
BASE_MAX_SPEED_LOADED = 0.96
BASE_MAX_YAW_FREE = 1.80
BASE_MAX_YAW_LOADED = 1.05
BASE_MAX_ACCEL = 3.0
BASE_MAX_ANG_ACCEL = 3.4


def _wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _hand_down_mat(yaw: float) -> np.ndarray:
    """Proper SO(3) (det=+1): palm +X straight down (-Z), 3 fingers (+Z) vs opposing thumb (-Z) pinching along (cos(yaw), sin(yaw), 0)."""
    return _rot_z(yaw) @ np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]])


class ShelterEnv:
    """MuJoCo 4.2.0 runtime environment for Minecraft first-night shelter."""

    def __init__(self, layout: dict, game, record_path: str | None = None):
        self.layout = layout
        self.game = game
        self.model = build_model(layout)
        self.data = mujoco.MjData(self.model)
        self._ik_data = mujoco.MjData(self.model)

        self._bind_ids()
        self._obs_static = static_obstacles(layout, include_woodpile=True)

        # Physical event detectors (fed every control step)
        all_items = list(self.item_info.keys())
        self._grasp_held = {name: Held(start_s=0.05, end_s=0.08) for name in all_items}
        self._shove_monitors = {
            name: FloorShoveMonitor(max_slide_m=float(game.number["floor_shove_dist_m"])) for name in all_items
        }
        self._throw_monitors = {
            name: ThrowMonitor(min_horiz_speed_mps=float(game.number["throw_speed_mps"])) for name in all_items
        }

        hold_s = float(game.number["seat_hold_s"])
        self._wall_monitors = {b["name"]: SlotSeatMonitor(hold_s=hold_s) for b in layout["wall_bays"]}
        self._bolster_monitors = {b["name"]: SlotSeatMonitor(hold_s=hold_s) for b in layout["bolsters"]}
        self._jig_monitors = {j["name"]: SlotSeatMonitor(hold_s=hold_s) for j in layout["crafting_bench"]["jigs"]}
        self._door_hang_monitor = SlotSeatMonitor(hold_s=hold_s, slot_half_x=0.22, slot_half_y=0.22)
        self._doorway_plug_monitor = SlotSeatMonitor(hold_s=hold_s, slot_half_x=0.24, slot_half_y=0.20)
        self._lever_held = Held(start_s=float(game.number["lever_hold_s"]), end_s=0.10)
        self._door_close_held = Held(start_s=float(game.number["door_close_hold_s"]), end_s=0.10)

        # Runtime state
        self.held_item: str | None = None
        self._door_spawned_phys = False
        self._door_mounted_phys = False
        self._reserve_spawned_phys = False
        self._current_action = "idle"
        self._speed_hint = 1
        self._base_vel_cmd = np.zeros(3, dtype=float)
        self._arm_q_cmd = Q_HOME.copy()
        self._hand_q_cmd = Q_AL_OPEN.copy()
        self._step_count = 0
        self._renderer_cache: dict[tuple[int, int], mujoco.Renderer] = {}

        # Optional 20 Hz full-state recording
        self._record_fp = None
        self._record_path = pathlib.Path(record_path) if record_path else None
        if self._record_path is not None:
            self._record_path.parent.mkdir(parents=True, exist_ok=True)
            self._record_fp = gzip.open(self._record_path, "wt", encoding="utf-8")

        self.start_state: dict = {}
        self.reset()

    def _bind_ids(self) -> None:
        m = self.model
        obj = mujoco.mjtObj
        self._jnt = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_JOINT, name)
        self._body = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_BODY, name)
        self._site = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_SITE, name)
        self._geom = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_GEOM, name)
        self._act = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_ACTUATOR, name)
        self._mat = lambda name: mujoco.mj_name2id(m, obj.mjOBJ_MATERIAL, name)

        self.base_jids = [self._jnt("base_x"), self._jnt("base_y"), self._jnt("base_yaw")]
        self.base_qadr = [int(m.jnt_qposadr[j]) for j in self.base_jids]
        self.base_dadr = [int(m.jnt_dofadr[j]) for j in self.base_jids]
        self.base_aids = [self._act("act_base_x"), self._act("act_base_y"), self._act("act_base_yaw")]

        self.arm_jids = [self._jnt(name) for name in ARM_JNAMES]
        self.arm_qadr = [int(m.jnt_qposadr[j]) for j in self.arm_jids]
        self.arm_dadr = [int(m.jnt_dofadr[j]) for j in self.arm_jids]
        self.arm_aids = [self._act(name) for name in ARM_ANAMES]
        self.arm_lo = np.array([m.jnt_range[j, 0] + 0.02 for j in self.arm_jids])
        self.arm_hi = np.array([m.jnt_range[j, 1] - 0.02 for j in self.arm_jids])

        self.hand_jids = [self._jnt(name) for name in AL_JNAMES]
        self.hand_qadr = [int(m.jnt_qposadr[j]) for j in self.hand_jids]
        self.hand_aids = [self._act(name) for name in AL_ANAMES]
        self.hand_lo = np.array([m.jnt_range[j, 0] for j in self.hand_jids])
        self.hand_hi = np.array([m.jnt_range[j, 1] for j in self.hand_jids])

        self.grip_sid = self._site("grip_site")
        self.robot_bid = self._body("robot_base")
        self.mf_tip_bid = self._body("mf_tip")
        self.th_tip_bid = self._body("th_tip")

        # Robot body & bilateral 4-finger contact geom sets (thumb vs index/middle/ring)
        self.robot_gids = set()
        for b in range(m.nbody):
            cur = b
            is_rob = False
            while cur > 0:
                if cur == self.robot_bid:
                    is_rob = True
                    break
                cur = int(m.body_parentid[cur])
            if is_rob:
                for g in range(m.ngeom):
                    if m.geom_bodyid[g] == b and m.geom_contype[g] > 0:
                        self.robot_gids.add(g)

        self.thumb_gids = {
            g
            for g in range(m.ngeom)
            if (mujoco.mj_id2name(m, obj.mjOBJ_BODY, int(m.geom_bodyid[g])) or "").startswith("th_")
            and m.geom_contype[g] > 0
        }
        self.finger_gids = {
            g
            for g in range(m.ngeom)
            if (mujoco.mj_id2name(m, obj.mjOBJ_BODY, int(m.geom_bodyid[g])) or "").startswith(("ff_", "mf_", "rf_"))
            and m.geom_contype[g] > 0
        }

        # All graspable free-body items (6 clearing logs + 2 reserve logs + crafted wooden_door)
        self.item_info: dict[str, dict] = {}
        for lg in [*self.layout["logs"], *self.layout["reserve_logs"]]:
            name = lg["name"]
            bid = self._body(name)
            jid = self._jnt(f"{name}_free")
            gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == bid and m.geom_contype[g] > 0}
            self.item_info[name] = {
                "bid": bid,
                "qadr": int(m.jnt_qposadr[jid]),
                "dadr": int(m.jnt_dofadr[jid]),
                "gids": gids,
                "handle_sid": self._site(f"{name}_handle"),
                "kind": "log",
                "spec": lg,
            }
        wd_bid = self._body("wooden_door")
        wd_jid = self._jnt("wooden_door_free")
        self.item_info["wooden_door"] = {
            "bid": wd_bid,
            "qadr": int(m.jnt_qposadr[wd_jid]),
            "dadr": int(m.jnt_dofadr[wd_jid]),
            "gids": {g for g in range(m.ngeom) if m.geom_bodyid[g] == wd_bid and m.geom_contype[g] > 0},
            "handle_sid": self._site("wooden_door_handle"),
            "kind": "door",
            "spec": self.layout["crafting_bench"]["door_cradle"],
        }

        # Shelter slots, bench hinges, and mountable doorway leaf IDs
        self.slot_info: dict[str, dict] = {}
        for s in [*self.layout["wall_bays"], *self.layout["bolsters"]]:
            sn = s["name"]
            self.slot_info[sn] = {
                "spec": s,
                "beacon_gid": self._geom(f"{sn}_beacon_lamp"),
                "sill_gid": self._geom(f"{sn}_sill_pad"),
            }
        self.jig_info: dict[str, dict] = {}
        for j in self.layout["crafting_bench"]["jigs"]:
            jn = j["name"]
            self.jig_info[jn] = {
                "spec": j,
                "pad_gid": self._geom(f"{jn}_pad"),
                "led_gid": self._geom(f"{jn}_led"),
            }

        self.craft_lever_qadr = int(m.jnt_qposadr[self._jnt("craft_lever_hinge")])
        self.craft_lever_tip_sid = self._site("craft_lever_tip")
        self.bench_craft_led_gid = self._geom("bench_craft_led")

        self.door_leaf_bid = self._body("shelter_door_leaf")
        self.door_hinge_qadr = int(m.jnt_qposadr[self._jnt("shelter_door_hinge")])
        self.door_hinge_dadr = int(m.jnt_dofadr[self._jnt("shelter_door_hinge")])
        self.door_handle_sid = self._site("shelter_door_handle")
        self.doorway_beacon_gid = self._geom("doorway_beacon_lamp")
        self.doorway_sill_gid = self._geom("doorway_sill_pad")

        self._door_leaf_vis_mats = [
            (self._geom("shelter_door_v_slab"), self._mat("oak_planks")),
            (self._geom("shelter_door_v_stile_h"), self._mat("oak_heartwood")),
            (self._geom("shelter_door_v_stile_f"), self._mat("oak_heartwood")),
            (self._geom("shelter_door_v_rail_b"), self._mat("oak_heartwood")),
            (self._geom("shelter_door_v_rail_t"), self._mat("oak_heartwood")),
            (self._geom("shelter_door_v_win"), self._mat("door_window_dark")),
            (self._geom("shelter_door_v_strap_1"), self._mat("rusty_iron")),
            (self._geom("shelter_door_v_strap_2"), self._mat("rusty_iron")),
            (self._geom("shelter_door_v_lug"), self._mat("brass_handle")),
            (self._geom("shelter_door_v_knob"), self._mat("brass_handle")),
        ]

        self._mat_invis = self._mat("invisible_mat")
        self._mat_led_breach = self._mat("led_breach")
        self._mat_led_bolster = self._mat("led_bolster")
        self._mat_led_amber = self._mat("led_amber")
        self._mat_led_done = self._mat("led_done")
        self._mat_sill_breach = self._mat("sill_breach")
        self._mat_sill_bolster = self._mat("sill_bolster")
        self._mat_sill_done = self._mat("sill_done")
        self._mat_jig_empty = self._mat("jig_pad_empty")
        self._mat_jig_done = self._mat("jig_pad_done")

    def _set_hinged_door_active(self, active: bool) -> None:
        m = self.model
        m.body_pos[self.door_leaf_bid, 2] = 0.0 if active else -5.0
        for gid, real_mat in self._door_leaf_vis_mats:
            m.geom_matid[gid] = real_mat if active else self._mat_invis

    def _set_free_body_pose(self, item_name: str, pos: tuple[float, float, float], yaw: float) -> None:
        info = self.item_info[item_name]
        qadr, dadr = info["qadr"], info["dadr"]
        cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)
        self.data.qpos[qadr : qadr + 3] = pos
        self.data.qpos[qadr + 3 : qadr + 7] = [cq, 0.0, 0.0, sq]
        self.data.qvel[dadr : dadr + 6] = 0.0

    def reset(self) -> dict:
        """Reset MuJoCo state deterministically from `self.layout` and return rounded `start` dict."""
        m, d = self.model, self.data
        mujoco.mj_resetData(m, d)
        self._set_hinged_door_active(False)
        self._door_spawned_phys = False
        self._door_mounted_phys = False
        self._reserve_spawned_phys = False

        rx, ry = self.layout["robot_start"]["pos"]
        ryaw = self.layout["robot_start"]["yaw"]
        d.qpos[self.base_qadr[0]] = rx
        d.qpos[self.base_qadr[1]] = ry
        d.qpos[self.base_qadr[2]] = ryaw

        for adr, val in zip(self.arm_qadr, Q_HOME):
            d.qpos[adr] = val
        for adr, val in zip(self.hand_qadr, Q_AL_OPEN):
            d.qpos[adr] = val

        for aid, val in zip(self.arm_aids, Q_HOME):
            d.ctrl[aid] = val
        for aid, val in zip(self.hand_aids, Q_AL_OPEN):
            d.ctrl[aid] = val
        self._arm_q_cmd = Q_HOME.copy()
        self._hand_q_cmd = Q_AL_OPEN.copy()
        mujoco.mj_forward(m, d)

        for _ in range(20):
            mujoco.mj_step(m, d)
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)

        # Identical deterministic start across all conditions (win, lose, lose_rule_off, shortcut)
        self.start_state = {
            "robot": [round(float(d.qpos[a]), 3) for a in self.base_qadr],
            "doorway": [round(v, 3) for v in self.layout["doorway"]["pos"]],
            "bench": [round(v, 3) for v in self.layout["crafting_bench"]["pos"]],
            "woodpile": [round(v, 3) for v in self.layout["woodpile"]["pos"]],
            "wall_bays": {b["name"]: [round(v, 3) for v in b["pos"]] for b in self.layout["wall_bays"]},
            "bolsters": {b["name"]: [round(v, 3) for v in b["pos"]] for b in self.layout["bolsters"]},
            "logs": {
                lg["name"]: [round(float(v), 3) for v in d.xpos[self.item_info[lg["name"]]["bid"]]]
                for lg in self.layout["logs"]
            },
        }
        self._write_record_frame()
        return self.start_state

    def close(self) -> None:
        if self._record_fp is not None:
            self._record_fp.close()
            self._record_fp = None
        for r in self._renderer_cache.values():
            r.close()
        self._renderer_cache.clear()

    # ------------------------------------------------------------------
    # State readers
    # ------------------------------------------------------------------
    def robot_xy(self) -> tuple[float, float]:
        return (float(self.data.qpos[self.base_qadr[0]]), float(self.data.qpos[self.base_qadr[1]]))

    def robot_yaw(self) -> float:
        return float(self.data.qpos[self.base_qadr[2]])

    def robot_speed(self) -> float:
        return math.hypot(float(self.data.qvel[self.base_dadr[0]]), float(self.data.qvel[self.base_dadr[1]]))

    def item_pos(self, name: str) -> np.ndarray:
        return self.data.xpos[self.item_info[name]["bid"]].copy()

    def item_yaw(self, name: str) -> float:
        R = self.data.xmat[self.item_info[name]["bid"]].reshape(3, 3)
        return math.atan2(float(R[1, 0]), float(R[0, 0]))

    def item_tilt_deg(self, name: str) -> float:
        z_world = float(self.data.xmat[self.item_info[name]["bid"]].reshape(3, 3)[2, 2])
        return math.degrees(math.acos(max(-1.0, min(1.0, z_world))))

    def craft_lever_angle(self) -> float:
        return float(self.data.qpos[self.craft_lever_qadr])

    def door_hinge_angle(self) -> float:
        return float(self.data.qpos[self.door_hinge_qadr])

    def available_logs(self) -> list[dict]:
        """Return list of currently active, unspent oak log specs resting on the woodpile."""
        used = set(self.game.placed_non_door_items) | set(self.game.jig_slots.values())
        avail = []
        for lg in self.layout["logs"]:
            if lg["name"] not in used and float(self.item_pos(lg["name"])[2]) > -1.0:
                avail.append(lg)
        if self._reserve_spawned_phys:
            for rlg in self.layout["reserve_logs"]:
                if rlg["name"] not in used and float(self.item_pos(rlg["name"])[2]) > -1.0:
                    avail.append(rlg)
        return avail

    def set_action_label(self, label: str, speed_hint: int = 1) -> None:
        self._current_action = str(label)
        self._speed_hint = int(speed_hint)

    def render_camera(self, camera_name: str = "main_cam", width: int = 1280, height: int = 720) -> np.ndarray:
        key = (width, height)
        if key not in self._renderer_cache:
            self._renderer_cache[key] = mujoco.Renderer(self.model, height=height, width=width)
        renderer = self._renderer_cache[key]
        renderer.update_scene(self.data, camera=camera_name)
        return renderer.render()

    def hand_aperture_m(self) -> float:
        """Euclidean distance between middle fingertip and opposing thumb tip (meters)."""
        return float(np.linalg.norm(self.data.xpos[self.mf_tip_bid] - self.data.xpos[self.th_tip_bid]))

    def public_observation(self) -> dict:
        """Return strictly player-visible HUD & proprioception state (zero hidden ground-truth)."""
        from env.agent import format_public_observation

        arm_q = [float(self.data.qpos[a]) for a in self.arm_qadr]
        hand_q = [float(self.data.qpos[a]) for a in self.hand_qadr]
        gap = self.hand_aperture_m()
        return format_public_observation(
            self.game,
            self.robot_xy(),
            self.robot_yaw(),
            self.robot_speed(),
            arm_q,
            gap,
            hand_q=hand_q,
        )

    # ------------------------------------------------------------------
    # Rule-driven object appearance / vanishing hooks (documented in RULES.md)
    # ------------------------------------------------------------------
    def _apply_rule_transformations(self) -> None:
        # 1. door_crafted: consume the 2 jig logs & spawn crafted Wooden Door onto Crafting Bench output cradle
        if self.game.door_crafted and not self._door_spawned_phys and "door_craft_enforcement" not in self.game.off:
            self._door_spawned_phys = True
            for idx, lg_name in enumerate(sorted(self.game.jig_slots.values())):
                self._set_free_body_pose(lg_name, (-1.0 + idx * 1.2, -5.5, -5.0), 0.0)
            cradle = self.layout["crafting_bench"]["door_cradle"]
            self._set_free_body_pose("wooden_door", tuple(cradle["pos"]), float(cradle["yaw"]))
            mujoco.mj_forward(self.model, self.data)

        # 2. door_hung: swap free-body wooden_door into the real physical hinged shelter_door_leaf at 0 deg (open)
        if self.game.door_hung and not self._door_mounted_phys and "door_craft_enforcement" not in self.game.off:
            self._door_mounted_phys = True
            self._set_free_body_pose("wooden_door", (2.0, -5.5, -5.0), 0.0)
            self.data.qpos[self.door_hinge_qadr] = 0.0
            self.data.qvel[self.door_hinge_dadr] = 0.0
            self._set_hinged_door_active(True)
            mujoco.mj_forward(self.model, self.data)

        # 3. finite_timber_budget OFF: once all 6 initial logs are placed without crafting the door,
        #    replenish 2 reserve oak logs onto the now-empty woodpile slots 0 & 1.
        if (
            "finite_timber_budget" in self.game.off
            and not self._reserve_spawned_phys
            and not self.game.door_crafted
            and len(self.game.placed_non_door_items) >= self.game.woodpile_logs_total
        ):
            self._reserve_spawned_phys = True
            for rlg in self.layout["reserve_logs"]:
                self._set_free_body_pose(rlg["name"], tuple(rlg["spawn_pos"]), float(rlg["spawn_yaw"]))
            mujoco.mj_forward(self.model, self.data)
            self.game.happen("reserve_timber_replenished", count=len(self.layout["reserve_logs"]))

    # ------------------------------------------------------------------
    # Core physics step, real-contact detectors, and 20 Hz recording
    # ------------------------------------------------------------------
    def step_control(self, base_vel_des, arm_q_des, hand_q_des) -> None:
        """Advance simulation by one control step (0.01 s = 5 physics steps of 0.002 s)."""
        if self.game.over:
            return

        loaded = self.held_item is not None
        max_v = BASE_MAX_SPEED_LOADED if loaded else BASE_MAX_SPEED_FREE
        max_w = BASE_MAX_YAW_LOADED if loaded else BASE_MAX_YAW_FREE
        vx, vy, vw = float(base_vel_des[0]), float(base_vel_des[1]), float(base_vel_des[2])
        spd = math.hypot(vx, vy)
        if spd > max_v:
            scale = max_v / spd
            vx *= scale
            vy *= scale
        vw = max(-max_w, min(max_w, vw))

        dv_max = BASE_MAX_ACCEL * DT_CTRL
        dw_max = BASE_MAX_ANG_ACCEL * DT_CTRL
        dvx, dvy = vx - self._base_vel_cmd[0], vy - self._base_vel_cmd[1]
        dv = math.hypot(dvx, dvy)
        if dv > dv_max:
            self._base_vel_cmd[0] += dvx * (dv_max / dv)
            self._base_vel_cmd[1] += dvy * (dv_max / dv)
        else:
            self._base_vel_cmd[0] = vx
            self._base_vel_cmd[1] = vy
        self._base_vel_cmd[2] += max(-dw_max, min(dw_max, vw - self._base_vel_cmd[2]))

        self._arm_q_cmd = np.clip(np.asarray(arm_q_des, dtype=float), self.arm_lo, self.arm_hi)
        if np.ndim(hand_q_des) == 0:
            alpha = float(max(0.0, min(1.0, float(hand_q_des))))
            hq = Q_AL_CLOSE + alpha * (Q_AL_OPEN - Q_AL_CLOSE)
        else:
            hq = np.asarray(hand_q_des, dtype=float)
        self._hand_q_cmd = np.clip(hq, self.hand_lo, self.hand_hi)

        for aid, val in zip(self.base_aids, self._base_vel_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, self._arm_q_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.hand_aids, self._hand_q_cmd):
            self.data.ctrl[aid] = val

        for _ in range(SUBSTEPS):
            mujoco.mj_step(self.model, self.data)

        self._run_detectors()
        self._apply_rule_transformations()
        self._update_visual_indicators()
        self.game.tick(DT_CTRL)
        self._step_count += 1
        if self._step_count % 5 == 0:
            self._write_record_frame()

    def _run_detectors(self) -> None:
        d = self.data
        thumb_con: dict[str, int] = {}
        finger_con: dict[str, int] = {}
        robot_touch: set[str] = set()

        for idx in range(d.ncon):
            con = d.contact[idx]
            g1, g2 = int(con.geom1), int(con.geom2)
            for name, info in self.item_info.items():
                gids = info["gids"]
                if g1 in gids or g2 in gids:
                    other = g2 if g1 in gids else g1
                    if other in self.thumb_gids:
                        thumb_con[name] = thumb_con.get(name, 0) + 1
                    if other in self.finger_gids:
                        finger_con[name] = finger_con.get(name, 0) + 1
                    if other in self.robot_gids:
                        robot_touch.add(name)

        # 1. Real bilateral 4-finger contact grasp detector (thumb_con >= 1 and finger_con >= 1) + shove/throw monitors
        hand_closing = float(np.mean(self._hand_q_cmd[[1, 5, 9]])) > 0.50
        held_now = None
        for name, info in self.item_info.items():
            ppos = d.xpos[info["bid"]]
            if float(ppos[2]) < -1.0:
                continue  # Parked off-stage
            pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
            grasped = (
                thumb_con.get(name, 0) >= 1
                and finger_con.get(name, 0) >= 1
                and float(ppos[2]) > 0.025
                and hand_closing
            )
            ev = self._grasp_held[name].step(DT_CTRL, grasped)
            if ev == "began":
                self.game.happen("timber_picked_up", item=name, kind=info["kind"])
            elif ev == "ended":
                self.game.happen("timber_dropped", item=name, kind=info["kind"])
            if self._grasp_held[name].on:
                held_now = name

            shove_d = self._shove_monitors[name].step(
                DT_CTRL,
                (float(ppos[0]), float(ppos[1])),
                float(ppos[2]),
                spd,
                is_held=self._grasp_held[name].on,
                robot_touching=(name in robot_touch),
            )
            if shove_d > 0.0:
                self.game.happen("timber_shoved_on_floor", item=name, distance_m=shove_d)

            throw_v = self._throw_monitors[name].step(
                DT_CTRL,
                is_held=self._grasp_held[name].on,
                velocity_xyz=(float(pvel[0]), float(pvel[1]), float(pvel[2])),
            )
            if throw_v > 0.0:
                self.game.happen("timber_thrown", item=name, speed_mps=throw_v)
        self.held_item = held_now

        def _closest_item(origin_xy: tuple[float, float], yaw: float, kind_filter: str, hx: float, hy: float):
            for iname, iinfo in self.item_info.items():
                if iinfo["kind"] != kind_filter:
                    continue
                ppos = d.xpos[iinfo["bid"]]
                if float(ppos[2]) < -1.0:
                    continue
                lx, ly = world_to_local((float(ppos[0]), float(ppos[1])), origin_xy, yaw)
                if abs(lx) <= hx and abs(ly) <= hy:
                    pvel = d.qvel[iinfo["dadr"] : iinfo["dadr"] + 3]
                    spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
                    return iname, (lx, ly), float(ppos[2]), self.item_tilt_deg(iname), spd, (self.held_item == iname)
            return None, None, 9.9, 90.0, 9.9, False

        # 2. Crafting Bench 2-slot timber jig & craft lever detectors
        for jname, jinfo in self.jig_info.items():
            jspec = jinfo["spec"]
            cand = _closest_item(tuple(jspec["pos"]), float(jspec["yaw"]), "log", 0.22, 0.18)
            seated = self._jig_monitors[jname].step(DT_CTRL, *cand)
            if seated is not None:
                self.game.happen("jig_log_seated", slot=jname, item=seated)

        lever_ang = self.craft_lever_angle()
        if self._lever_held.step(DT_CTRL, lever_ang >= float(self.game.number["craft_lever_angle_rad"])) == "began":
            self.game.happen("craft_lever_pulled", angle_rad=round(lever_ang, 3))

        # 3. Shelter doorway: crafted Wooden Door hanging, hinged Door closing, and raw-log shortcut plug
        dw = self.layout["doorway"]
        if self.game.door_crafted and not self.game.door_hung and self._door_spawned_phys:
            cand = _closest_item(tuple(dw["hang_pos"]), float(dw["yaw"]), "door", 0.22, 0.22)
            hung = self._door_hang_monitor.step(DT_CTRL, *cand)
            if hung is not None:
                self.game.happen("door_hung", item=hung)

        if self.game.door_hung and self._door_mounted_phys:
            dang = self.door_hinge_angle()
            if self._door_close_held.step(DT_CTRL, dang >= float(self.game.number["door_close_angle_rad"])) == "began":
                self.game.happen("door_closed", angle_rad=round(dang, 3))

        # Detect prohibited shortcut: raw oak log jammed directly into the doorway gap
        if not self.game.door_hung:
            cand = _closest_item(tuple(dw["pos"]), float(dw["yaw"]), "log", 0.24, 0.20)
            plugged = self._doorway_plug_monitor.step(DT_CTRL, *cand)
            if plugged is not None:
                self.game.happen("uncrafted_doorway_plug", item=plugged)

        # 4. Shelter wall breach bays & optional front parapet bolster slots
        for b in self.layout["wall_bays"]:
            bname = b["name"]
            cand = _closest_item(tuple(b["pos"]), float(b["yaw"]), "log", 0.22, 0.18)
            seated = self._wall_monitors[bname].step(DT_CTRL, *cand)
            if seated is not None:
                self.game.happen("wall_bay_sealed", bay=bname, item=seated)

        for b in self.layout["bolsters"]:
            bname = b["name"]
            cand = _closest_item(tuple(b["pos"]), float(b["yaw"]), "log", 0.22, 0.18)
            seated = self._bolster_monitors[bname].step(DT_CTRL, *cand)
            if seated is not None:
                self.game.happen("bolster_placed", slot=bname, item=seated)

    def _update_visual_indicators(self) -> None:
        m = self.model
        for jname, jinfo in self.jig_info.items():
            done = jname in self.game.jig_slots or self.game.door_crafted
            m.geom_matid[jinfo["pad_gid"]] = self._mat_jig_done if done else self._mat_jig_empty
            m.geom_matid[jinfo["led_gid"]] = self._mat_led_done if done else self._mat_led_breach

        m.geom_matid[self.bench_craft_led_gid] = (
            self._mat_led_done
            if self.game.door_crafted
            else (self._mat_led_amber if len(self.game.jig_slots) >= 2 else self._mat_led_breach)
        )

        if self.game.door_closed:
            m.geom_matid[self.doorway_beacon_gid] = self._mat_led_done
            m.geom_matid[self.doorway_sill_gid] = self._mat_sill_done
        elif self.game.door_hung:
            m.geom_matid[self.doorway_beacon_gid] = self._mat_led_amber
            m.geom_matid[self.doorway_sill_gid] = self._mat_sill_breach
        else:
            m.geom_matid[self.doorway_beacon_gid] = self._mat_led_breach
            m.geom_matid[self.doorway_sill_gid] = self._mat_sill_breach

        for b in self.layout["wall_bays"]:
            bn = b["name"]
            done = bn in self.game.sealed_walls
            m.geom_matid[self.slot_info[bn]["beacon_gid"]] = self._mat_led_done if done else self._mat_led_breach
            m.geom_matid[self.slot_info[bn]["sill_gid"]] = self._mat_sill_done if done else self._mat_sill_breach

        for b in self.layout["bolsters"]:
            bn = b["name"]
            done = bn in self.game.filled_bolsters
            m.geom_matid[self.slot_info[bn]["beacon_gid"]] = self._mat_led_done if done else self._mat_led_bolster
            m.geom_matid[self.slot_info[bn]["sill_gid"]] = self._mat_sill_done if done else self._mat_sill_bolster

    def _write_record_frame(self) -> None:
        if self._record_fp is None:
            return
        d = self.data
        rec = {
            "t": round(self.game.seconds, 3),
            "clock_label": self.game.in_game_clock_str,
            "time_remaining_s": round(self.game.time_remaining_s, 2),
            "qpos": [round(float(v), 4) for v in d.qpos],
            "qvel": [round(float(v), 3) for v in d.qvel],
            "held_item": self.held_item,
            "logs_remaining": self.game.logs_remaining_budget,
            "jig_count": len(self.game.jig_slots),
            "door_crafted": bool(self.game.door_crafted),
            "door_hung": bool(self.game.door_hung),
            "door_closed": bool(self.game.door_closed),
            "door_mounted_phys": bool(self._door_mounted_phys),
            "walls_sealed": len(self.game.sealed_walls),
            "bolsters_filled": len(self.game.filled_bolsters),
            "score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
            "action": self._current_action,
            "speed_hint": self._speed_hint,
        }
        self._record_fp.write(json.dumps(rec) + "\n")

    # ------------------------------------------------------------------
    # Inverse kinematics & smooth arm motion
    # ------------------------------------------------------------------
    def solve_ik(
        self,
        target_pos: np.ndarray,
        target_mat: np.ndarray,
        q_init: np.ndarray | None = None,
        q_ref: np.ndarray | None = None,
        steps: int = 55,
    ) -> np.ndarray:
        """Damped least-squares UR5e 6-DOF arm IK in current mobile-base world pose."""
        m, d = self.model, self.data
        dtmp = self._ik_data
        dtmp.qpos[:] = d.qpos[:]
        q = np.array([d.qpos[a] for a in self.arm_qadr]) if q_init is None else np.array(q_init, dtype=float)
        q_ref = Q_HOME if q_ref is None else np.asarray(q_ref, dtype=float)
        jacp = np.zeros((3, m.nv))
        jacr = np.zeros((3, m.nv))
        for _ in range(steps):
            for adr, val in zip(self.arm_qadr, q):
                dtmp.qpos[adr] = val
            mujoco.mj_forward(m, dtmp)
            ep = target_pos - dtmp.site_xpos[self.grip_sid]
            Re = target_mat @ dtmp.site_xmat[self.grip_sid].reshape(3, 3).T
            er = 0.5 * np.array([Re[2, 1] - Re[1, 2], Re[0, 2] - Re[2, 0], Re[1, 0] - Re[0, 1]])
            if np.linalg.norm(ep) < 5e-4 and np.linalg.norm(er) < 2e-3:
                break
            mujoco.mj_jacSite(m, dtmp, jacp, jacr, self.grip_sid)
            J = np.vstack([jacp[:, self.arm_dadr], jacr[:, self.arm_dadr]])
            Jpinv = J.T @ np.linalg.inv(J @ J.T + 0.0020 * np.eye(6))
            dq = Jpinv @ np.concatenate([ep, 0.9 * er]) + 0.10 * (np.eye(6) - Jpinv @ J) @ (q_ref - q)
            q = np.clip(q + np.clip(dq, -0.32, 0.32), self.arm_lo, self.arm_hi)
        return q

    def move_arm_smooth(self, q_target: np.ndarray, hand_target: np.ndarray, duration_s: float) -> None:
        q0 = self._arm_q_cmd.copy()
        h0 = self._hand_q_cmd.copy()
        h_tgt = np.asarray(hand_target, dtype=float)
        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            self.step_control((0.0, 0.0, 0.0), q0 + s * (q_target - q0), h0 + s * (h_tgt - h0))

    def _settle_arm(self, q_target: np.ndarray, hand_target: np.ndarray, max_s: float = 0.35, tol: float = 0.03) -> None:
        """Hold target pose until UR5e arm joints physically converge within `tol` rad."""
        n = max(1, int(round(max_s / DT_CTRL)))
        for _ in range(n):
            if self.game.over:
                break
            self.step_control((0.0, 0.0, 0.0), q_target, hand_target)
            q_now = np.array([self.data.qpos[a] for a in self.arm_qadr])
            if float(np.max(np.abs(q_now - q_target))) < tol:
                break

    # ------------------------------------------------------------------
    # Shared low-level robot skills (called identically by every plan)
    # ------------------------------------------------------------------
    def wait_seconds(self, duration_s: float, label: str = "idle") -> bool:
        self.set_action_label(label, speed_hint=1)
        n = max(1, int(round(duration_s / DT_CTRL)))
        for _ in range(n):
            if self.game.over:
                return False
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._hand_q_cmd)
        return True

    def drive_to(
        self,
        target_xy: tuple[float, float],
        target_yaw: float | None = None,
        dest_name: str = "",
        timeout_s: float = 40.0,
        tol_m: float = 0.04,
        require_hold_item: str | None = None,
        speed_hint: int = 2,
        direct: bool = False,
    ) -> bool:
        """Drive wheeled mobile base along collision-free A* path to (target_xy, target_yaw)."""
        self.set_action_label(f"drive:{dest_name or 'waypoint'}", speed_hint=speed_hint)
        start_xy = self.robot_xy()
        if direct:
            path = [start_xy, tuple(target_xy)]
        else:
            clr = ROBOT_CLEARANCE_LOADED if self.held_item is not None else ROBOT_CLEARANCE_FREE
            path = shortest_path_2d(start_xy, target_xy, self._obs_static, clearance=clr, step=0.25)
            if path is None:
                path = shortest_path_2d(start_xy, target_xy, self._obs_static, clearance=0.40, step=0.25)
            if path is None:
                path = [start_xy, tuple(target_xy)]

        t_start = self.game.seconds
        waypoints = list(path[1:])
        for wp_idx, wp in enumerate(waypoints):
            is_last = wp_idx == len(waypoints) - 1
            wp_tol = tol_m if is_last else 0.10
            while not self.game.over and (self.game.seconds - t_start) < timeout_s:
                if require_hold_item is not None and self.held_item != require_hold_item:
                    return False
                rx, ry = self.robot_xy()
                ryaw = self.robot_yaw()
                dx, dy = wp[0] - rx, wp[1] - ry
                dist = math.hypot(dx, dy)
                des_yaw = target_yaw if (is_last and target_yaw is not None and dist < 0.40) else math.atan2(dy, dx)
                yaw_err = _wrap_angle(des_yaw - ryaw) if des_yaw is not None else 0.0
                if dist <= wp_tol and (not is_last or target_yaw is None or abs(yaw_err) <= 0.05):
                    break

                loaded = self.held_item is not None
                cruise = BASE_MAX_SPEED_LOADED if loaded else BASE_MAX_SPEED_FREE
                if is_last:
                    brake_cap = math.sqrt(max(0.0, 2.0 * 1.6 * dist))
                    spd = min(cruise, brake_cap, max(0.10, 2.2 * dist))
                else:
                    spd = min(cruise, max(0.26, 2.2 * dist))
                if loaded and abs(yaw_err) > 0.70 and dist > 0.18:
                    spd = min(spd, 0.35)
                vx = spd * dx / max(dist, 1e-6)
                vy = spd * dy / max(dist, 1e-6)
                w_lim = BASE_MAX_YAW_LOADED if loaded else BASE_MAX_YAW_FREE
                vw = float(np.clip(2.4 * yaw_err, -w_lim, w_lim))
                self.step_control((vx, vy, vw), self._arm_q_cmd, self._hand_q_cmd)

        for k in range(45):
            if self.game.over:
                break
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._hand_q_cmd)
            if k >= 5 and self.robot_speed() < 0.012 and abs(float(self.data.qvel[self.base_dadr[2]])) < 0.03:
                break

        rx, ry = self.robot_xy()
        arrived = math.hypot(target_xy[0] - rx, target_xy[1] - ry) <= max(tol_m + 0.06, 0.12)
        if arrived and dest_name:
            self.game.happen("drive_arrived", destination=dest_name)
        return arrived

    def grasp_timber(self, item_name: str) -> bool:
        """Drive to an oak timber log or crafted Wooden Door, pinch its top handle with 4 fingers, and lift upright."""
        if self.game.over or item_name not in self.item_info:
            return False
        if float(self.item_pos(item_name)[2]) < -1.0:
            return False
        spec = self.item_info[item_name]["spec"]
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.22)
        ok = self.drive_to(
            tuple(spec["stand"]),
            target_yaw=float(spec["stand_yaw"]),
            dest_name=f"{item_name}_pick",
            tol_m=0.03,
            speed_hint=2,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label(f"grasp:{item_name}", speed_hint=1)
        handle_p = self.data.site_xpos[self.item_info[item_name]["handle_sid"]].copy()
        iyaw = self.item_yaw(item_name)
        if math.cos(_wrap_angle(iyaw - self.robot_yaw())) < 0.0:
            iyaw = _wrap_angle(iyaw + math.pi)
        R_grasp = _hand_down_mat(iyaw)
        # Center the 3-finger span (ff/mf/rf) symmetrically between the two handle posts (palm Y=+0.0205 at grip_site)
        center_off = 0.020 * R_grasp[:, 1]

        q_pre = self.solve_ik(handle_p + center_off + np.array([0.0, 0.0, 0.16]), R_grasp, Q_HOME, Q_HOME, steps=70)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.32)
        q_grasp = self.solve_ik(handle_p + center_off + np.array([0.0, 0.0, 0.020]), R_grasp, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_grasp, Q_AL_OPEN, 0.34)
        self._settle_arm(q_grasp, Q_AL_OPEN, max_s=0.25, tol=0.025)
        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.28)
        self.move_arm_smooth(q_grasp, Q_AL_CLOSE, 0.08)
        q_lift = self.solve_ik(handle_p + center_off + np.array([0.0, 0.0, 0.22]), R_grasp, q_grasp, Q_CARRY, steps=65)
        self.move_arm_smooth(q_lift, Q_AL_CLOSE, 0.36)
        self.move_arm_smooth(Q_CARRY, Q_AL_CLOSE, 0.34)

        if self.held_item == item_name and not self.game.over:
            rx, ry = self.robot_xy()
            ryaw = self.robot_yaw()
            self.drive_to(
                (rx - 0.32 * math.cos(ryaw), ry - 0.32 * math.sin(ryaw)),
                target_yaw=ryaw,
                dest_name="",
                tol_m=0.06,
                require_hold_item=item_name,
                speed_hint=1,
                direct=True,
            )
        return self.held_item == item_name

    def _lookup_target(self, target_name: str) -> dict | None:
        for b in [*self.layout["wall_bays"], *self.layout["bolsters"]]:
            if b["name"] == target_name:
                return b
        for j in self.layout["crafting_bench"]["jigs"]:
            if j["name"] == target_name:
                return j
        if target_name == "doorway":
            return self.layout["doorway"]
        return None

    def insert_timber(self, target_name: str) -> bool:
        """Carry held oak log to a wall bay, bolster slot, bench jig slot, or doorway gap and release upright."""
        item_name = self.held_item
        tspec = self._lookup_target(target_name)
        if self.game.over or item_name is None or tspec is None:
            return False

        ok_pre = self.drive_to(
            tuple(tspec["pre_stand"]),
            target_yaw=float(tspec["stand_yaw"]),
            dest_name="",
            tol_m=0.06,
            require_hold_item=item_name,
            speed_hint=2,
        )
        if not ok_pre or self.game.over or self.held_item != item_name:
            return False

        ok = self.drive_to(
            tuple(tspec["stand"]),
            target_yaw=float(tspec["stand_yaw"]),
            dest_name=f"{target_name}_slot",
            tol_m=0.03,
            require_hold_item=item_name,
            speed_hint=1,
            direct=True,
        )
        if not ok or self.game.over or self.held_item != item_name:
            return False

        self.set_action_label(f"insert:{target_name}", speed_hint=1)
        slot_xy = bay_local_to_world(tspec, 0.0, -0.02)
        R_ins = _hand_down_mat(float(tspec["stand_yaw"]))
        center_off = 0.020 * R_ins[:, 1]
        p_cur = self.data.site_xpos[self.grip_sid].copy()
        p_above = np.array([slot_xy[0], slot_xy[1], max(0.64, float(p_cur[2]) - 0.02)], dtype=float) + center_off
        p_seat = np.array([slot_xy[0], slot_xy[1], 0.422], dtype=float) + center_off

        q_cur = self._arm_q_cmd.copy()
        for frac in (0.33, 0.67, 1.0):
            if self.game.over:
                break
            q_cur = self.solve_ik(p_cur + frac * (p_above - p_cur), R_ins, q_cur, Q_CARRY, steps=45)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.11)
        for frac in (0.25, 0.50, 0.75, 1.0):
            if self.game.over:
                break
            q_cur = self.solve_ik(p_above + frac * (p_seat - p_above), R_ins, q_cur, Q_HOME, steps=45)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.13)

        self._settle_arm(q_cur, Q_AL_CLOSE, max_s=0.18, tol=0.035)
        self.move_arm_smooth(q_cur, Q_AL_OPEN, 0.20)
        q_ret = self.solve_ik(p_above, R_ins, q_cur, Q_HOME, steps=55)
        self.move_arm_smooth(q_ret, Q_AL_OPEN, 0.26)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.22)

        # Wait briefly for SlotSeatMonitor to confirm stationary upright rest
        t0 = self.game.seconds
        while not self.game.over and (self.game.seconds - t0) < 0.55:
            if (
                target_name in self.game.sealed_walls
                or target_name in self.game.filled_bolsters
                or target_name in self.game.jig_slots
                or (target_name == "doorway" and (item_name in self.game.doorway_plug_items or self.game.door_closed))
            ):
                break
            self.step_control((0.0, 0.0, 0.0), Q_HOME, Q_AL_OPEN)

        # Step cleanly back from slot before next navigation leg
        if not self.game.over:
            rx, ry = self.robot_xy()
            ryaw = self.robot_yaw()
            self.drive_to(
                (rx - 0.30 * math.cos(ryaw), ry - 0.30 * math.sin(ryaw)),
                target_yaw=ryaw,
                dest_name="",
                tol_m=0.06,
                speed_hint=1,
                direct=True,
            )
        return True

    def pull_craft_lever(self) -> bool:
        """Grasp the Crafting Bench hinged lever and swing it past 50 deg to craft the Wooden Door."""
        if self.game.over:
            return False
        bench = self.layout["crafting_bench"]
        l_spec = bench["lever"]
        ok = self.drive_to(
            tuple(l_spec["stand"]),
            target_yaw=float(l_spec["stand_yaw"]),
            dest_name="craft_lever",
            tol_m=0.03,
            speed_hint=1,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label("pull:craft_lever", speed_hint=1)
        tip_p = self.data.site_xpos[self.craft_lever_tip_sid].copy()
        R_lev = _hand_down_mat(float(l_spec["stand_yaw"]))
        q_pre = self.solve_ik(tip_p + np.array([0.0, 0.0, 0.14]), R_lev, Q_HOME, Q_HOME, steps=70)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.36)
        self._settle_arm(q_pre, Q_AL_OPEN, max_s=0.20, tol=0.04)
        q_gr = self.solve_ik(tip_p + np.array([0.0, 0.0, 0.014]), R_lev, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_gr, Q_AL_OPEN, 0.38)
        self._settle_arm(q_gr, Q_AL_OPEN, max_s=0.30, tol=0.025)
        self.move_arm_smooth(q_gr, Q_AL_CLOSE, 0.30)

        bx, by = bench["pos"]
        lx0, ly0, lz0 = BENCH_LEVER_LOCAL
        q_cur = q_gr.copy()
        for ang in np.linspace(0.18, 1.24, 9):
            if self.game.over:
                break
            wx = bx + lx0 - BENCH_LEVER_LEN * math.sin(ang)
            wy = by + ly0
            wz = lz0 + BENCH_LEVER_LEN * math.cos(ang)
            q_cur = self.solve_ik(np.array([wx, wy, wz], dtype=float), R_lev, q_cur, Q_HOME, steps=35)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.08)

        self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.20)
        self.move_arm_smooth(q_cur, Q_AL_OPEN, 0.16)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.22)
        return bool(self.game.door_crafted)

    def hang_door(self) -> bool:
        """Carry crafted Wooden Door to the shelter doorway hinge receiver and seat it upright on the hinges."""
        if self.game.over or self.held_item != "wooden_door":
            return False
        dw = self.layout["doorway"]

        ok_pre = self.drive_to(
            tuple(dw["hang_pre_stand"]),
            target_yaw=float(dw["stand_yaw"]),
            dest_name="",
            tol_m=0.06,
            require_hold_item="wooden_door",
            speed_hint=2,
        )
        if not ok_pre or self.game.over or self.held_item != "wooden_door":
            return False

        ok = self.drive_to(
            tuple(dw["hang_stand"]),
            target_yaw=float(dw["stand_yaw"]),
            dest_name="doorway_hinge",
            tol_m=0.03,
            require_hold_item="wooden_door",
            speed_hint=1,
            direct=True,
        )
        if not ok or self.game.over or self.held_item != "wooden_door":
            return False

        self.set_action_label("hang:wooden_door", speed_hint=1)
        hang_xy = tuple(dw["hang_pos"])
        # Align Wooden Door leaf along doorway local -Y (open 0 deg pose) before lowering onto hinge receiver
        R_hang = _hand_down_mat(0.0)
        center_off = 0.020 * R_hang[:, 1]
        p_cur = self.data.site_xpos[self.grip_sid].copy()
        p_above = np.array([hang_xy[0], hang_xy[1], max(0.64, float(p_cur[2]) - 0.02)], dtype=float) + center_off
        p_seat = np.array([hang_xy[0], hang_xy[1], 0.422], dtype=float) + center_off

        q_cur = self._arm_q_cmd.copy()
        for frac in (0.33, 0.67, 1.0):
            if self.game.over:
                break
            q_cur = self.solve_ik(p_cur + frac * (p_above - p_cur), R_hang, q_cur, Q_CARRY, steps=50)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.14)
        for frac in (0.25, 0.50, 0.75, 1.0):
            if self.game.over:
                break
            q_cur = self.solve_ik(p_above + frac * (p_seat - p_above), R_hang, q_cur, Q_HOME, steps=50)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.16)

        self._settle_arm(q_cur, Q_AL_CLOSE, max_s=0.30, tol=0.03)
        self.move_arm_smooth(q_cur, Q_AL_OPEN, 0.26)
        q_ret = self.solve_ik(p_above, R_hang, q_cur, Q_HOME, steps=55)
        self.move_arm_smooth(q_ret, Q_AL_OPEN, 0.34)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.28)

        t0 = self.game.seconds
        while not self.game.over and not self.game.door_hung and (self.game.seconds - t0) < 0.70:
            self.step_control((0.0, 0.0, 0.0), Q_HOME, Q_AL_OPEN)
        return bool(self.game.door_hung)

    def close_door(self) -> bool:
        """Grasp the hinged Wooden Door's brass handle lug with 4 fingers and swing it shut past 75 deg."""
        if self.game.over or not self.game.door_hung or not self._door_mounted_phys:
            return False
        dw = self.layout["doorway"]
        ok = self.drive_to(
            tuple(dw["close_stand"]),
            target_yaw=float(dw["stand_yaw"]),
            dest_name="doorway_close",
            tol_m=0.03,
            speed_hint=1,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label("close:wooden_door", speed_hint=1)
        lug_p = self.data.site_xpos[self.door_handle_sid].copy()
        ang0 = self.door_hinge_angle()
        # Keep palm fixed at yaw=pi so 3 fingers push the lug along +X while wrist_1 stays clear of doorway_post_r
        R_close = _hand_down_mat(math.pi)
        coff = 0.020 * R_close[:, 1]

        q_pre = self.solve_ik(lug_p + coff + np.array([0.0, 0.0, 0.16]), R_close, Q_HOME, Q_HOME, steps=80)
        self.move_arm_smooth(q_pre, Q_AL_OPEN, 0.36)
        q_gr = self.solve_ik(lug_p + coff + np.array([0.0, 0.0, 0.015]), R_close, q_pre, Q_HOME, steps=90)
        self.move_arm_smooth(q_gr, Q_AL_OPEN, 0.36)
        self._settle_arm(q_gr, Q_AL_OPEN, max_s=0.25, tol=0.025)
        self.move_arm_smooth(q_gr, Q_AL_CLOSE, 0.28)

        # Physically swing hinged door leaf counter-clockwise from 0 deg past 75 deg (1.309 rad)
        px_h, py_h = dw["hinge_pivot"]
        q_cur = q_gr.copy()
        for ang in np.linspace(max(ang0, 0.10), 1.56, 17):
            if self.game.over:
                break
            wx = px_h + DOOR_HANDLE_R * math.sin(ang)
            wy = py_h - DOOR_HANDLE_R * math.cos(ang)
            wz = DOOR_HANDLE_Z + 0.015
            q_cur = self.solve_ik(np.array([wx, wy, wz], dtype=float) + coff, R_close, q_cur, q_cur, steps=55)
            self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.09)

        # Hold past 75 deg until Held(0.15 s) confirms door latched shut, then release and home arm
        self.move_arm_smooth(q_cur, Q_AL_CLOSE, 0.24)
        self.move_arm_smooth(q_cur, Q_AL_OPEN, 0.18)
        self.move_arm_smooth(Q_HOME, Q_AL_OPEN, 0.24)
        return bool(self.game.door_closed)
