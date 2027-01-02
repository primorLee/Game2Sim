"""Pure-physics MuJoCo 4.2.0 simulation runtime & shared robot skills for Baba Is You.

Imported lazily inside `env/trial.py:run()` and `env/agent.py`. Every heavy Word
Block (`STOP`, `OPEN`, `WIN`), the Baba Token, all three spring-loaded floor
Rule-Slot Pedestals (`slot_wall`, `slot_door`, `slot_flag`), the retracting Brick
Barrier Wall, the Locked Vault Door, the patrolling `SKULL IS DEFEAT` monolith,
and the rising Golden Victory Flag operate purely through real MuJoCo contacts
and joints (zero welds, zero gluing, zero teleportation).
"""

from __future__ import annotations

import gzip
import json
import math
import os
import pathlib
import sys

if sys.platform == "linux" and not os.environ.get("DISPLAY"):
    os.environ.setdefault("MUJOCO_GL", "egl")

import mujoco
import numpy as np

from env.detect import (
    FlagPadMonitor,
    FloorShoveMonitor,
    Held,
    RuleSlotSpringMonitor,
    SkullHazardMonitor,
    SlidingDoorMonitor,
    ThrowMonitor,
)
from env.layout import (
    CHAMBER_HALF_X,
    CHAMBER_HALF_Y,
    DOOR_STROKE_Y,
    FLAG_POLE_STROKE_Z,
    ROBOT_CLEARANCE_FREE,
    ROBOT_CLEARANCE_LOADED,
    SKULL_HALF_Y,
    SKULL_RETRACT_Y,
    shortest_path_2d,
    skull_open_time_remaining,
    skull_target_y,
    static_obstacles,
)
from env.scene import build_model

DT_PHYS = 0.002
SUBSTEPS = 5
DT_CTRL = DT_PHYS * SUBSTEPS  # 0.01 s (100 Hz control)

ARM_JNAMES = [f"tb_joint_{i}" for i in range(1, 8)]
ARM_ANAMES = [f"tb_joint_{i}" for i in range(1, 8)]
# Clean sagittal-plane top-down Kinova Gen3 poses (grip_site +Z straight down -Z):
# Q_HOME  -> grip_site at (0.44, 0.0, 0.58) m in base frame
# Q_CARRY -> grip_site at (0.45, 0.0, 0.60) m in base frame (5+ cm clear of bumper & above top deck)
Q_HOME = np.array([0.0, 0.3652, math.pi, -1.6030, 0.0, -1.1745, 0.0], dtype=float)
Q_CARRY = np.array([0.0, 0.3699, math.pi, -1.5287, 0.0, -1.2429, 0.0], dtype=float)

GRIP_OPEN = 0.0
GRIP_CLOSE = 255.0

BASE_MAX_SPEED_FREE = 1.65
BASE_MAX_SPEED_LOADED = 1.35
BASE_MAX_YAW_FREE = 2.05
BASE_MAX_YAW_LOADED = 1.35
BASE_MAX_ACCEL = 3.3
BASE_MAX_ANG_ACCEL = 3.8


def _wrap_angle(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _rot_z(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _gripper_down_mat(yaw: float) -> np.ndarray:
    """Top-down Robotiq 2F-85 pose: grip_site +Z straight down (-Z), jaws opening along yaw."""
    return _rot_z(yaw) @ np.array([[1.0, 0.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, -1.0]])


class BabaRuleChamberEnv:
    """MuJoCo 4.2.0 runtime environment for Baba Is You: Physical Word-Block Rule Chamber."""

    def __init__(self, layout: dict, game, record_path: str | None = None):
        self.layout = layout
        self.game = game
        self.model = build_model(layout)
        self.data = mujoco.MjData(self.model)
        self._ik_data = mujoco.MjData(self.model)

        self._bind_ids()

        # Precompute obstacle maps for every (barrier_open, vault_open) combination
        self._obs_maps = {
            (False, False): static_obstacles(layout, include_closed_barrier=True, include_closed_vault=True),
            (True, False): static_obstacles(layout, include_closed_barrier=False, include_closed_vault=True),
            (False, True): static_obstacles(layout, include_closed_barrier=True, include_closed_vault=False),
            (True, True): static_obstacles(layout, include_closed_barrier=False, include_closed_vault=False),
        }

        num = game.number
        self._grasp_held = {o["name"]: Held(start_s=0.05, end_s=0.08) for o in layout["objects"]}
        self._slot_monitors = {
            "slot_wall": RuleSlotSpringMonitor(
                depression_threshold_m=float(num["slot_depression_threshold_m"]),
                press_hold_s=float(num["slot_hold_s"]),
                release_hold_s=float(num["slot_release_hold_s"]),
                initial_block="block_stop",
            ),
            "slot_door": RuleSlotSpringMonitor(
                depression_threshold_m=float(num["slot_depression_threshold_m"]),
                press_hold_s=float(num["slot_hold_s"]),
                release_hold_s=float(num["slot_release_hold_s"]),
                initial_block=None,
            ),
            "slot_flag": RuleSlotSpringMonitor(
                depression_threshold_m=float(num["slot_depression_threshold_m"]),
                press_hold_s=float(num["slot_hold_s"]),
                release_hold_s=float(num["slot_release_hold_s"]),
                initial_block=None,
            ),
        }
        self._barrier_monitor = SlidingDoorMonitor(open_threshold_m=float(num["barrier_open_threshold_m"]))
        self._vault_monitor = SlidingDoorMonitor(open_threshold_m=float(num["vault_open_threshold_m"]))
        self._flag_monitor = FlagPadMonitor(hold_s=float(num["flag_settle_hold_s"]))
        self._skull_monitor = SkullHazardMonitor(hold_s=float(num["skull_contact_hold_s"]))
        self._shove_monitors = {
            o["name"]: FloorShoveMonitor(max_slide_m=float(num["floor_shove_dist_m"]))
            for o in layout["objects"]
        }
        self._throw_monitors = {
            o["name"]: ThrowMonitor(min_horiz_speed_mps=float(num["throw_speed_mps"]))
            for o in layout["objects"]
        }

        self.held_object: str | None = None
        self._skull_circuit_active = False
        self._skull_start_t = 0.0
        self._current_action = "idle"
        self._speed_hint = 1
        self._base_vel_cmd = np.zeros(3, dtype=float)
        self._arm_q_cmd = Q_HOME.copy()
        self._grip_cmd = GRIP_OPEN
        self._step_count = 0
        self._renderer_cache: dict[tuple[int, int], mujoco.Renderer] = {}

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
        self.arm_limited = np.array([bool(m.jnt_limited[j]) for j in self.arm_jids], dtype=bool)
        self.arm_lo = np.array(
            [m.jnt_range[j, 0] + 0.02 if m.jnt_limited[j] else -1e6 for j in self.arm_jids],
            dtype=float,
        )
        self.arm_hi = np.array(
            [m.jnt_range[j, 1] - 0.02 if m.jnt_limited[j] else 1e6 for j in self.arm_jids],
            dtype=float,
        )

        self.grip_aid = self._act("tb_fingers_actuator")
        self.grip_sid = self._site("grip_site")
        self.robot_bid = self._body("robot_base")

        # Robot & Robotiq 2F-85 silicone pad collision geoms
        self.robot_gids: set[int] = set()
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

        lf_bid = self._body("tb_left_pad")
        rf_bid = self._body("tb_right_pad")
        self.left_pad_bid = lf_bid
        self.right_pad_bid = rf_bid
        self.left_finger_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == lf_bid and m.geom_contype[g] > 0}
        self.right_finger_gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == rf_bid and m.geom_contype[g] > 0}

        # Three spring-loaded Floor Rule-Slot Pedestals
        self.slot_qadr = {s: int(m.jnt_qposadr[self._jnt(f"{s}_slide")]) for s in ("slot_wall", "slot_door", "slot_flag")}
        self.slot_pad_gids = {s: {self._geom(f"{s}_pad_c")} for s in ("slot_wall", "slot_door", "slot_flag")}
        self.slot_top_sids = {s: self._site(f"{s}_pad_top") for s in ("slot_wall", "slot_door", "slot_flag")}
        self.slot_led_gids = {
            s: [self._geom(f"{s}_status_ring"), self._geom(f"{s}_pad_inlay")]
            for s in ("slot_wall", "slot_door", "slot_flag")
        }

        # Brick Barrier Wall (West) & Locked Vault Door (East)
        self.barrier_n_qadr = int(m.jnt_qposadr[self._jnt("barrier_n_slide")])
        self.barrier_s_qadr = int(m.jnt_qposadr[self._jnt("barrier_s_slide")])
        self.barrier_n_aid = self._act("act_barrier_n")
        self.barrier_s_aid = self._act("act_barrier_s")
        self.barrier_led_gids = [self._geom("barrier_status_bar"), self._geom("barrier_n_led"), self._geom("barrier_s_led")]

        self.vault_n_qadr = int(m.jnt_qposadr[self._jnt("vault_n_slide")])
        self.vault_s_qadr = int(m.jnt_qposadr[self._jnt("vault_s_slide")])
        self.vault_n_aid = self._act("act_vault_n")
        self.vault_s_aid = self._act("act_vault_s")
        self.vault_led_gids = [self._geom("vault_status_bar"), self._geom("vault_n_led"), self._geom("vault_s_led")]

        # Patrolling SKULL IS DEFEAT Monolith
        self.skull_qadr = int(m.jnt_qposadr[self._jnt("skull_y_slide")])
        self.skull_aid = self._act("act_skull_y")
        self.skull_gids = {self._geom("skull_c")}
        self.skull_beacon_gids = [self._geom("skull_beacon_n"), self._geom("skull_beacon_s")]

        # Golden Victory Flag Pad & motorized rising flagpole
        self.flag_pad_gids = {self._geom("flag_pad_c")}
        self.flag_top_sid = self._site("flag_pad_top")
        self.flag_pole_qadr = int(m.jnt_qposadr[self._jnt("flag_pole_slide")])
        self.flag_pole_aid = self._act("act_flag_pole")
        self.flag_led_gids = [
            self._geom("flag_pad_inlay"),
            self._geom("flag_status_ring"),
            self._geom("flag_finial_v"),
            self._geom("flag_pennant_v"),
        ]

        # Indicator material IDs
        self._mat_dim_slate = self._mat("led_dim_slate")
        self._mat_crimson_stop = self._mat("led_crimson_stop")
        self._mat_amber_locked = self._mat("led_amber_locked")
        self._mat_cyan_open = self._mat("led_cyan_open")
        self._mat_gold_win = self._mat("led_gold_win")
        self._mat_dim_gold = self._mat("led_dim_gold")
        self._mat_red_alert = self._mat("led_red_alert")
        self._mat_green_safe = self._mat("led_green_safe")

        # Movable Word Blocks & Baba Token
        self.obj_info: dict[str, dict] = {}
        for o in self.layout["objects"]:
            name = o["name"]
            bid = self._body(name)
            jid = self._jnt(f"{name}_free")
            gids = {g for g in range(m.ngeom) if m.geom_bodyid[g] == bid and m.geom_contype[g] > 0}
            self.obj_info[name] = {
                "bid": bid,
                "qadr": int(m.jnt_qposadr[jid]),
                "dadr": int(m.jnt_dofadr[jid]),
                "gids": gids,
                "handle_sid": self._site(f"{name}_handle"),
                "handle_z": float(o["handle_z"]),
                "word": o["word"],
                "kind": o["kind"],
                "mass": float(o["mass"]),
                "spec": o,
            }

    def reset(self) -> dict:
        """Reset MuJoCo state deterministically from `self.layout` and return rounded `start` dict."""
        m, d = self.model, self.data
        mujoco.mj_resetData(m, d)

        rx, ry = self.layout["robot_start"]["pos"]
        ryaw = self.layout["robot_start"]["yaw"]
        d.qpos[self.base_qadr[0]] = rx
        d.qpos[self.base_qadr[1]] = ry
        d.qpos[self.base_qadr[2]] = ryaw

        for adr, val in zip(self.arm_qadr, Q_HOME):
            d.qpos[adr] = val

        for aid, val in zip(self.arm_aids, Q_HOME):
            d.ctrl[aid] = val
        d.ctrl[self.grip_aid] = GRIP_OPEN

        # Slot 1 (WALL IS [STOP]) starts pre-compressed cleanly at ~25 mm under the 2.00 kg STOP block
        d.qpos[self.slot_qadr["slot_wall"]] = 0.025
        d.qpos[self.slot_qadr["slot_door"]] = 0.0
        d.qpos[self.slot_qadr["slot_flag"]] = 0.0

        # Patrolling SKULL monolith: parked clear if skull_defeat_enforcement OFF, else centered in archway
        sk = self.layout["skull"]
        y_skull_init = (
            float(sk["y_center"]) + float(sk["clear_dir"]) * SKULL_RETRACT_Y
            if "skull_defeat_enforcement" in self.game.off
            else float(sk["y_center"])
        )
        d.qpos[self.skull_qadr] = y_skull_init
        d.ctrl[self.skull_aid] = y_skull_init

        d.ctrl[self.barrier_n_aid] = 0.0
        d.ctrl[self.barrier_s_aid] = 0.0
        d.ctrl[self.vault_n_aid] = 0.0
        d.ctrl[self.vault_s_aid] = 0.0
        d.ctrl[self.flag_pole_aid] = 0.0
        mujoco.mj_forward(m, d)

        # Equilibrium settle (0.08 s) so STOP rests at static spring balance (~25 mm) and all blocks are still
        for _ in range(40):
            mujoco.mj_step(m, d)
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)
        self._update_visual_indicators()

        self.start_state = {
            "y_sign": int(self.layout["y_sign"]),
            "robot": [round(float(d.qpos[a]), 3) for a in self.base_qadr],
            "barrier_wall": [round(float(self.layout["barrier_wall"]["x"]), 3), round(float(self.layout["barrier_wall"]["y"]), 3)],
            "vault_door": [round(float(self.layout["vault_door"]["x"]), 3), round(float(self.layout["vault_door"]["y"]), 3)],
            "skull": [
                round(float(sk["x"]), 3),
                round(float(sk["period_s"]), 3),
                round(float(sk["init_block_s"]), 3),
            ],
            "slots": {k: [round(v, 3) for v in s["pos"]] for k, s in sorted(self.layout["slots"].items())},
            "flag_pad": [round(v, 3) for v in self.layout["flag_pad"]["pos"]],
            "objects": {
                name: [round(float(v), 3) for v in d.xpos[info["bid"]]]
                for name, info in sorted(self.obj_info.items())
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

    def finger_aperture_m(self) -> float:
        """Measured inner distance (m) between Robotiq 2F-85 left and right silicone pads."""
        lp = self.data.xpos[self.left_pad_bid]
        rp = self.data.xpos[self.right_pad_bid]
        return max(0.0, float(np.linalg.norm(lp - rp)) - 0.0132)

    def obj_pos(self, name: str) -> np.ndarray:
        return self.data.xpos[self.obj_info[name]["bid"]].copy()

    def obj_yaw(self, name: str) -> float:
        R = self.data.xmat[self.obj_info[name]["bid"]].reshape(3, 3)
        return math.atan2(float(R[1, 0]), float(R[0, 0]))

    def slot_depression_m(self, slot_name: str) -> float:
        return float(self.data.qpos[self.slot_qadr[slot_name]])

    def barrier_slides_m(self) -> tuple[float, float]:
        return (float(self.data.qpos[self.barrier_n_qadr]), float(self.data.qpos[self.barrier_s_qadr]))

    def vault_slides_m(self) -> tuple[float, float]:
        return (float(self.data.qpos[self.vault_n_qadr]), float(self.data.qpos[self.vault_s_qadr]))

    def skull_y_m(self) -> float:
        return float(self.data.qpos[self.skull_qadr])

    def skull_active_time_s(self) -> float:
        if not self._skull_circuit_active:
            return 0.0
        return max(0.0, self.game.seconds - self._skull_start_t)

    def skull_is_safe_window(self, min_remaining_s: float = 1.65) -> bool:
        """Player-visible safe aisle transit status (mirrors green/red aisle beacons)."""
        if "skull_defeat_enforcement" in self.game.off:
            return True
        if not self._skull_circuit_active:
            return False
        rem = skull_open_time_remaining(self.layout, self.skull_active_time_s(), circuit_active=True)
        yc = float(self.layout["skull"]["y_center"])
        clearance_m = abs(self.skull_y_m() - yc) - SKULL_HALF_Y
        return rem >= min_remaining_s and clearance_m >= 0.78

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

    # ------------------------------------------------------------------
    # Core physics step, real rule-driven mechanisms, detectors & 20 Hz recording
    # ------------------------------------------------------------------
    def step_control(self, base_vel_des, arm_q_des, grip_des: float) -> None:
        if self.game.over:
            return

        loaded = self.held_object is not None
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
        self._grip_cmd = float(max(GRIP_OPEN, min(GRIP_CLOSE, grip_des)))

        for aid, val in zip(self.base_aids, self._base_vel_cmd):
            self.data.ctrl[aid] = val
        for aid, val in zip(self.arm_aids, self._arm_q_cmd):
            self.data.ctrl[aid] = val
        self.data.ctrl[self.grip_aid] = self._grip_cmd

        # 1. Brick Barrier Wall: stays closed while WALL IS STOP holds; opens when STOP is removed!
        barrier_target = 0.0 if self.game.wall_is_stop else DOOR_STROKE_Y
        self.data.ctrl[self.barrier_n_aid] = barrier_target
        self.data.ctrl[self.barrier_s_aid] = barrier_target

        # 2. Locked Vault Door: opens ONLY while DOOR IS OPEN is physically compressed by OPEN!
        vault_target = DOOR_STROKE_Y if self.game.door_is_open else 0.0
        self.data.ctrl[self.vault_n_aid] = vault_target
        self.data.ctrl[self.vault_s_aid] = vault_target

        # 3. Patrolling SKULL IS DEFEAT Monolith
        sk = self.layout["skull"]
        if "skull_defeat_enforcement" in self.game.off:
            skull_tgt = float(sk["y_center"]) + float(sk["clear_dir"]) * SKULL_RETRACT_Y
        else:
            skull_tgt = skull_target_y(self.layout, self.skull_active_time_s(), circuit_active=self._skull_circuit_active)
        self.data.ctrl[self.skull_aid] = skull_tgt

        # 4. Golden Victory Flag Mast: rises +0.42 m when FLAG IS WIN is physically active!
        flag_tgt = FLAG_POLE_STROKE_Z if self.game.flag_is_win else 0.0
        self.data.ctrl[self.flag_pole_aid] = flag_tgt

        for _ in range(SUBSTEPS):
            mujoco.mj_step(self.model, self.data)

        self._run_detectors()
        self._update_visual_indicators()
        self.game.tick(DT_CTRL)
        self._step_count += 1
        if self._step_count % 5 == 0:
            self._write_record_frame()

    def _run_detectors(self) -> None:
        d = self.data
        left_touch: set[str] = set()
        right_touch: set[str] = set()
        robot_touch_obj: set[str] = set()
        obj_touch_slot: dict[str, set[str]] = {"slot_wall": set(), "slot_door": set(), "slot_flag": set()}
        robot_touch_slot: dict[str, bool] = {"slot_wall": False, "slot_door": False, "slot_flag": False}
        baba_touch_flag = False
        skull_contact = False

        for idx in range(d.ncon):
            con = d.contact[idx]
            g1, g2 = int(con.geom1), int(con.geom2)

            if g1 in self.skull_gids or g2 in self.skull_gids:
                other = g2 if g1 in self.skull_gids else g1
                if other in self.robot_gids:
                    skull_contact = True
                elif self.held_object is not None and other in self.obj_info[self.held_object]["gids"]:
                    skull_contact = True

            for sname, pgids in self.slot_pad_gids.items():
                if (g1 in pgids and g2 in self.robot_gids) or (g2 in pgids and g1 in self.robot_gids):
                    robot_touch_slot[sname] = True

            for oname, info in self.obj_info.items():
                ogids = info["gids"]
                if g1 in ogids or g2 in ogids:
                    other = g2 if g1 in ogids else g1
                    if other in self.left_finger_gids:
                        left_touch.add(oname)
                    if other in self.right_finger_gids:
                        right_touch.add(oname)
                    if other in self.robot_gids:
                        robot_touch_obj.add(oname)
                    for sname, pgids in self.slot_pad_gids.items():
                        if other in pgids:
                            obj_touch_slot[sname].add(oname)
                    if oname == "baba_token" and other in self.flag_pad_gids:
                        baba_touch_flag = True

        # 1. Pure fingertip grasp, floor-shove, and ballistic-throw detectors
        held_now = None
        for oname, info in self.obj_info.items():
            ppos = d.xpos[info["bid"]]
            pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
            spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
            grasped = (
                (oname in left_touch and oname in right_touch)
                and self._grip_cmd > 60.0
                and float(ppos[2]) > 0.015
            )
            ev = self._grasp_held[oname].step(DT_CTRL, grasped)
            if ev == "began":
                self.game.happen("object_picked_up", object=oname, word=info["word"])
            elif ev == "ended":
                self.game.happen("object_released", object=oname, word=info["word"])
            if self._grasp_held[oname].on:
                held_now = oname

            shove_d = self._shove_monitors[oname].step(
                DT_CTRL,
                (float(ppos[0]), float(ppos[1])),
                float(ppos[2]),
                spd,
                is_held=self._grasp_held[oname].on,
                robot_touching=(oname in robot_touch_obj),
            )
            if shove_d > 0.0:
                self.game.happen("block_shoved_on_floor", block=oname, distance_m=shove_d)

            throw_v = self._throw_monitors[oname].step(
                DT_CTRL,
                is_held=self._grasp_held[oname].on,
                velocity_xyz=(float(pvel[0]), float(pvel[1]), float(pvel[2])),
            )
            if throw_v > 0.0:
                self.game.happen("block_thrown", block=oname, speed_mps=throw_v)

        self.held_object = held_now

        # 2. Three spring-loaded Floor Rule-Slot Pedestals (slot_wall, slot_door, slot_flag)
        for sname in ("slot_wall", "slot_door", "slot_flag"):
            sx, sy = self.layout["slots"][sname]["pos"]
            cands = []
            for oname, info in self.obj_info.items():
                ppos = d.xpos[info["bid"]]
                pvel = d.qvel[info["dadr"] : info["dadr"] + 3]
                spd = float(math.sqrt(pvel[0] ** 2 + pvel[1] ** 2 + pvel[2] ** 2))
                cands.append(
                    {
                        "name": oname,
                        "rel_xy": (float(ppos[0]) - sx, float(ppos[1]) - sy),
                        "z": float(ppos[2]),
                        "speed": spd,
                        "held": bool(self._grasp_held[oname].on),
                        "touching_pad": oname in obj_touch_slot[sname],
                    }
                )
            dep = self.slot_depression_m(sname)
            sev, sblk = self._slot_monitors[sname].step(
                DT_CTRL,
                depression_m=dep,
                block_candidates=cands,
                robot_touching_slot=robot_touch_slot[sname],
            )
            if sev == "pressed":
                if sname == "slot_door" and sblk == "block_open" and not self._skull_circuit_active:
                    self._skull_circuit_active = True
                    self._skull_start_t = self.game.seconds
                self.game.happen(
                    f"{sname}_pressed",
                    block=sblk,
                    depression_mm=round(dep * 1000.0, 2),
                )
            elif sev == "released":
                self.game.happen(
                    f"{sname}_released",
                    block=sblk,
                    depression_mm=round(dep * 1000.0, 2),
                )
            elif sev == "arm_nudge":
                self.game.happen(
                    "arm_slot_nudge_attempt",
                    slot=sname,
                    depression_mm=round(dep * 1000.0, 2),
                )

        # 3. Split Sliding Brick Barrier Wall detector
        bn, bs = self.barrier_slides_m()
        bev = self._barrier_monitor.step(DT_CTRL, bn, bs)
        if bev == "opened":
            self.game.happen("barrier_wall_opened", slide_m=round(min(bn, bs), 3))
        elif bev == "closed":
            self.game.happen("barrier_wall_closed", slide_m=round(min(bn, bs), 3))

        # 4. Split Sliding Locked Vault Door detector
        vn, vs = self.vault_slides_m()
        vev = self._vault_monitor.step(DT_CTRL, vn, vs)
        if vev == "opened":
            self.game.happen("vault_door_opened", slide_m=round(min(vn, vs), 3))
        elif vev == "closed":
            self.game.happen("vault_door_closed", slide_m=round(min(vn, vs), 3))

        # 5. Patrolling SKULL IS DEFEAT hazard collision detector
        sk_enforced = "skull_defeat_enforcement" not in self.game.off
        if self._skull_monitor.step(DT_CTRL, skull_contact, enforced=sk_enforced):
            rx, ry = self.robot_xy()
            self.game.happen(
                "skull_defeat_contact",
                robot_xy=[round(rx, 3), round(ry, 3)],
                skull_y_m=round(self.skull_y_m(), 3),
            )

        # 6. Golden Victory Flag Pad detector (Baba Token seated cleanly)
        b_info = self.obj_info["baba_token"]
        b_pos = d.xpos[b_info["bid"]]
        b_vel = d.qvel[b_info["dadr"] : b_info["dadr"] + 3]
        b_spd = float(math.sqrt(b_vel[0] ** 2 + b_vel[1] ** 2 + b_vel[2] ** 2))
        fx, fy = self.layout["flag_pad"]["pos"]
        fev = self._flag_monitor.step(
            DT_CTRL,
            rel_xy=(float(b_pos[0]) - fx, float(b_pos[1]) - fy),
            z_m=float(b_pos[2]),
            speed_mps=b_spd,
            is_held=self._grasp_held["baba_token"].on,
            touching_pad=baba_touch_flag,
        )
        if fev == "placed":
            self.game.happen("baba_placed_on_flag", baba_z_m=round(float(b_pos[2]), 3))

    def _update_visual_indicators(self) -> None:
        m = self.model
        for gid in self.slot_led_gids["slot_wall"]:
            m.geom_matid[gid] = self._mat_crimson_stop if self.game.wall_is_stop else self._mat_dim_slate
        for gid in self.barrier_led_gids:
            m.geom_matid[gid] = self._mat_crimson_stop if self.game.wall_is_stop else self._mat_green_safe

        for gid in self.slot_led_gids["slot_door"]:
            m.geom_matid[gid] = self._mat_cyan_open if self.game.door_is_open else self._mat_dim_slate
        for gid in self.vault_led_gids:
            m.geom_matid[gid] = self._mat_cyan_open if self.game.vault_door_open else self._mat_amber_locked

        for gid in self.slot_led_gids["slot_flag"]:
            m.geom_matid[gid] = self._mat_gold_win if self.game.flag_is_win else self._mat_dim_slate
        for gid in self.flag_led_gids:
            m.geom_matid[gid] = self._mat_gold_win if self.game.flag_is_win else self._mat_dim_gold

        sk_safe = self.skull_is_safe_window(min_remaining_s=1.0)
        for gid in self.skull_beacon_gids:
            m.geom_matid[gid] = self._mat_green_safe if sk_safe else self._mat_red_alert

    def _write_record_frame(self) -> None:
        if self._record_fp is None:
            return
        d = self.data
        rec = {
            "t": round(self.game.seconds, 3),
            "clock_label": self.game.clock_str,
            "time_remaining_s": round(self.game.time_remaining_s, 2),
            "qpos": [round(float(v), 4) for v in d.qpos],
            "qvel": [round(float(v), 3) for v in d.qvel],
            "held_object": self.held_object,
            "slot_wall_mm": round(self.slot_depression_m("slot_wall") * 1000.0, 2),
            "slot_door_mm": round(self.slot_depression_m("slot_door") * 1000.0, 2),
            "slot_flag_mm": round(self.slot_depression_m("slot_flag") * 1000.0, 2),
            "wall_is_stop": bool(self.game.wall_is_stop),
            "barrier_open": bool(self.game.barrier_wall_open),
            "door_is_open": bool(self.game.door_is_open),
            "vault_open": bool(self.game.vault_door_open),
            "flag_is_win": bool(self.game.flag_is_win),
            "skull_safe": bool(self.skull_is_safe_window(min_remaining_s=1.0)),
            "source_score": round(float(self.game.source_score), 2),
            "benchmark_score": round(float(self.game.benchmark_score), 2),
            "completed": bool(self.game.completed),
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
        steps: int = 60,
    ) -> np.ndarray:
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
            mujoco.mj_fwdPosition(m, dtmp)
            ep = target_pos - dtmp.site_xpos[self.grip_sid]
            Re = target_mat @ dtmp.site_xmat[self.grip_sid].reshape(3, 3).T
            er = 0.5 * np.array([Re[2, 1] - Re[1, 2], Re[0, 2] - Re[2, 0], Re[1, 0] - Re[0, 1]])
            if np.linalg.norm(ep) < 5e-4 and np.linalg.norm(er) < 2e-3:
                break
            mujoco.mj_jacSite(m, dtmp, jacp, jacr, self.grip_sid)
            J = np.vstack([jacp[:, self.arm_dadr], jacr[:, self.arm_dadr]])
            Jpinv = J.T @ np.linalg.inv(J @ J.T + 0.0016 * np.eye(6))
            q_diff = np.array(
                [
                    (q_ref[i] - q[i]) if self.arm_limited[i] else _wrap_angle(float(q_ref[i] - q[i]))
                    for i in range(7)
                ],
                dtype=float,
            )
            dq = Jpinv @ np.concatenate([ep, 0.9 * er]) + 0.14 * (np.eye(7) - Jpinv @ J) @ q_diff
            q = np.clip(q + np.clip(dq, -0.32, 0.32), self.arm_lo, self.arm_hi)
        return q

    def move_arm_smooth(self, q_target: np.ndarray, grip_target: float, duration_s: float) -> None:
        q0 = self._arm_q_cmd.copy()
        n = max(1, int(round(duration_s / DT_CTRL)))
        for k in range(1, n + 1):
            if self.game.over:
                break
            a = k / n
            s = a * a * (3.0 - 2.0 * a)
            self.step_control((0.0, 0.0, 0.0), q0 + s * (q_target - q0), grip_target)

    # ------------------------------------------------------------------
    # Shared low-level robot skills (called identically by all plans)
    # ------------------------------------------------------------------
    def wait_seconds(self, duration_s: float, label: str = "idle") -> bool:
        self.set_action_label(label, speed_hint=1)
        n = max(1, int(round(duration_s / DT_CTRL)))
        for _ in range(n):
            if self.game.over:
                return False
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._grip_cmd)
        return True

    def drive_to(
        self,
        target_xy: tuple[float, float],
        target_yaw: float | None = None,
        dest_name: str = "",
        timeout_s: float = 35.0,
        tol_m: float = 0.035,
        direct: bool = False,
        speed_hint: int = 2,
        ignore_object: str | None = None,
    ) -> bool:
        self.set_action_label(f"drive:{dest_name or 'waypoint'}", speed_hint=speed_hint)
        start_xy = self.robot_xy()
        if direct:
            path = [start_xy, (float(target_xy[0]), float(target_xy[1]))]
        else:
            obs = list(self._obs_maps[(bool(self.game.barrier_wall_open), bool(self.game.vault_door_open))])
            # Avoid clipping any loose unheld floor blocks/tokens en route
            for oname in self.obj_info:
                if oname in (self.held_object, ignore_object):
                    continue
                opos = self.obj_pos(oname)
                if float(opos[2]) < 0.25:
                    ox, oy = float(opos[0]), float(opos[1])
                    obs.append(((ox - 0.14, oy - 0.14), (ox + 0.14, oy + 0.14)))
            clr = max(ROBOT_CLEARANCE_LOADED, 0.39) if self.held_object is not None else max(ROBOT_CLEARANCE_FREE, 0.37)
            path = shortest_path_2d(start_xy, target_xy, obs, clearance=clr, step=0.22)
            if path is None:
                path = shortest_path_2d(start_xy, target_xy, self._obs_maps[(True, True)], clearance=0.34, step=0.22)
            if path is None:
                path = [start_xy, (float(target_xy[0]), float(target_xy[1]))]

        t_start = self.game.seconds
        waypoints = list(path[1:])
        for wp_idx, wp in enumerate(waypoints):
            is_last = wp_idx == len(waypoints) - 1
            wp_tol = tol_m if is_last else 0.10
            while not self.game.over and (self.game.seconds - t_start) < timeout_s:
                rx, ry = self.robot_xy()
                ryaw = self.robot_yaw()
                dx, dy = wp[0] - rx, wp[1] - ry
                dist = math.hypot(dx, dy)
                des_yaw = target_yaw if (is_last and target_yaw is not None and dist < 0.45) else math.atan2(dy, dx)
                yaw_err = _wrap_angle(des_yaw - ryaw) if des_yaw is not None else 0.0
                if (
                    dist <= wp_tol
                    and (not is_last or self.robot_speed() <= 0.12)
                    and (not is_last or target_yaw is None or abs(yaw_err) <= 0.045)
                ):
                    break

                loaded = self.held_object is not None
                cruise = BASE_MAX_SPEED_LOADED if loaded else BASE_MAX_SPEED_FREE
                if is_last:
                    v_brake = math.sqrt(max(0.0, 2.6 * dist))
                    spd = min(cruise, max(0.09, min(2.2 * dist, v_brake)))
                else:
                    spd = min(cruise, max(0.28, 2.2 * dist))
                if loaded and abs(yaw_err) > 0.70 and dist > 0.18:
                    spd = min(spd, 0.35)
                vx = spd * dx / max(dist, 1e-6)
                vy = spd * dy / max(dist, 1e-6)
                w_lim = BASE_MAX_YAW_LOADED if loaded else BASE_MAX_YAW_FREE
                vw = float(np.clip(2.4 * yaw_err, -w_lim, w_lim))
                self.step_control((vx, vy, vw), self._arm_q_cmd, self._grip_cmd)

        for _ in range(22):
            if self.game.over:
                break
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._grip_cmd)
            if self.robot_speed() <= 0.025 and abs(float(self.data.qvel[self.base_dadr[2]])) <= 0.04:
                break

        rx, ry = self.robot_xy()
        arrived = math.hypot(target_xy[0] - rx, target_xy[1] - ry) <= max(tol_m + 0.06, 0.12)
        if arrived and dest_name:
            self.game.happen("drive_arrived", destination=dest_name)
        return arrived

    def _stand_pose_for_object(self, obj_name: str) -> tuple[tuple[float, float], float]:
        pos = self.obj_pos(obj_name)
        cx, cy = float(pos[0]), float(pos[1])
        # If seated on any rule slot, reuse that slot's clear stand pose
        for sspec in self.layout["slots"].values():
            sx, sy = sspec["pos"]
            if math.hypot(cx - sx, cy - sy) < 0.30:
                return (tuple(sspec["stand"]), float(sspec["stand_yaw"]))
        # If on STOP park pad or Flag Pad, reuse its clear stand pose
        for pkey in ("stop_park", "flag_pad"):
            px, py = self.layout[pkey]["pos"]
            if math.hypot(cx - px, cy - py) < 0.30:
                return (tuple(self.layout[pkey]["stand"]), float(self.layout[pkey]["stand_yaw"]))
        # Default: shift spawn stand pose by any live displacement
        spec = self.obj_info[obj_name]["spec"]
        dx0 = float(spec["stand"][0]) - float(spec["pos"][0])
        dy0 = float(spec["stand"][1]) - float(spec["pos"][1])
        sx = max(-CHAMBER_HALF_X + 0.42, min(CHAMBER_HALF_X - 0.42, cx + dx0))
        sy = max(-CHAMBER_HALF_Y + 0.42, min(CHAMBER_HALF_Y - 0.42, cy + dy0))
        yaw = math.atan2(cy - sy, cx - sx)
        return ((sx, sy), yaw)

    def grasp_object(self, obj_name: str) -> bool:
        """Drive to `obj_name`, pinch its top 34 mm grip rail by pure bilateral pad friction, and lift."""
        if self.game.over or obj_name not in self.obj_info:
            return False
        self.move_arm_smooth(Q_HOME, GRIP_OPEN, 0.16)
        stand_xy, stand_yaw = self._stand_pose_for_object(obj_name)
        ok = self.drive_to(
            stand_xy,
            target_yaw=stand_yaw,
            dest_name=f"pickup_{obj_name}",
            tol_m=0.03,
            ignore_object=obj_name,
        )
        if not ok or self.game.over:
            return False

        self.set_action_label(f"grasp:{obj_name}", speed_hint=1)
        handle_p = self.data.site_xpos[self.obj_info[obj_name]["handle_sid"]].copy()
        jaw_yaw = _wrap_angle(self.obj_yaw(obj_name) + math.pi / 2.0)
        if math.cos(_wrap_angle(jaw_yaw - self.robot_yaw())) < 0.0:
            jaw_yaw = _wrap_angle(jaw_yaw + math.pi)
        R_grasp = _gripper_down_mat(jaw_yaw)

        q_pre = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.13]), R_grasp, Q_HOME, Q_HOME, steps=65)
        self.move_arm_smooth(q_pre, GRIP_OPEN, 0.35)
        tgt_grasp = handle_p.copy()
        q_grasp = self.solve_ik(tgt_grasp, R_grasp, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_grasp, GRIP_OPEN, 0.38)
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.35:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - tgt_grasp)) < 0.010:
                break
            self.step_control((0.0, 0.0, 0.0), q_grasp, GRIP_OPEN)

        self.move_arm_smooth(q_grasp, GRIP_CLOSE, 0.32)
        q_lift = self.solve_ik(handle_p + np.array([0.0, 0.0, 0.16]), R_grasp, q_grasp, Q_CARRY, steps=65)
        self.move_arm_smooth(q_lift, GRIP_CLOSE, 0.42)
        q_carry = Q_CARRY.copy()
        q_carry[6] = q_lift[6]
        self.move_arm_smooth(q_carry, GRIP_CLOSE, 0.48)
        return self.held_object == obj_name

    def _lower_and_release(self, surface_pos: np.ndarray, label: str) -> bool:
        if self.game.over or self.held_object is None:
            return False
        self.set_action_label(label, speed_hint=1)
        obj_name = self.held_object
        handle_z = float(self.obj_info[obj_name]["handle_z"])
        yaw = self.robot_yaw()
        jy = _wrap_angle(self.obj_yaw(obj_name) + math.pi / 2.0)
        if math.cos(_wrap_angle(jy - yaw)) < 0.0:
            jy = _wrap_angle(jy + math.pi)
        R_place = _gripper_down_mat(jy)

        pre_pos = surface_pos + np.array([0.0, 0.0, handle_z + 0.14])
        set_pos = surface_pos + np.array([0.0, 0.0, handle_z + 0.012])

        q_pre = self.solve_ik(pre_pos, R_place, self._arm_q_cmd, Q_CARRY, steps=65)
        self.move_arm_smooth(q_pre, GRIP_CLOSE, 0.38)
        q_set = self.solve_ik(set_pos, R_place, q_pre, Q_HOME, steps=80)
        self.move_arm_smooth(q_set, GRIP_CLOSE, 0.42)
        t_settle = self.game.seconds
        while not self.game.over and (self.game.seconds - t_settle) < 0.25:
            if float(np.linalg.norm(self.data.site_xpos[self.grip_sid] - set_pos)) < 0.012:
                break
            self.step_control((0.0, 0.0, 0.0), q_set, GRIP_CLOSE)
        self.move_arm_smooth(q_set, GRIP_CLOSE, 0.08)
        self.move_arm_smooth(q_set, GRIP_OPEN, 0.24)
        q_ret = self.solve_ik(pre_pos, R_place, q_set, Q_HOME, steps=55)
        self.move_arm_smooth(q_ret, GRIP_OPEN, 0.26)
        self.move_arm_smooth(Q_HOME, GRIP_OPEN, 0.24)
        return True

    def place_in_rule_slot(self, slot_name: str) -> bool:
        """Carry held Word Block to `slot_name` (`slot_wall`, `slot_door`, or `slot_flag`) and seat cleanly."""
        if self.game.over or slot_name not in self.slot_top_sids or self.held_object is None:
            return False
        sspec = self.layout["slots"][slot_name]
        ok = self.drive_to(tuple(sspec["stand"]), target_yaw=float(sspec["stand_yaw"]), dest_name=f"place_{slot_name}", tol_m=0.03)
        if not ok or self.game.over:
            return False
        pad_top = self.data.site_xpos[self.slot_top_sids[slot_name]].copy()
        return self._lower_and_release(pad_top, label=f"place:{slot_name}")

    def place_on_stop_park(self) -> bool:
        """Carry held STOP block onto the marked clear parking pad beside Slot 1."""
        if self.game.over or self.held_object is None:
            return False
        sp = self.layout["stop_park"]
        ok = self.drive_to(tuple(sp["stand"]), target_yaw=float(sp["stand_yaw"]), dest_name="stop_park", tol_m=0.03)
        if not ok or self.game.over:
            return False
        blk = self.held_object
        floor_pt = np.array([float(sp["pos"][0]), float(sp["pos"][1]), 0.0], dtype=float)
        done = self._lower_and_release(floor_pt, label="park:block_stop")
        if done and not self.game.over:
            self.game.happen("block_parked", block=blk)
        return done

    def place_on_flag_pad(self) -> bool:
        """Carry held Baba Token onto the Golden Victory Flag Pad and lower cleanly."""
        if self.game.over or self.held_object is None:
            return False
        fp = self.layout["flag_pad"]
        ok = self.drive_to(tuple(fp["stand"]), target_yaw=float(fp["stand_yaw"]), dest_name="flag_pad", tol_m=0.03)
        if not ok or self.game.over:
            return False
        pad_top = self.data.site_xpos[self.flag_top_sid].copy()
        return self._lower_and_release(pad_top, label="deliver:flag_pad")

    def wait_for_barrier_open(self, timeout_s: float = 3.0) -> bool:
        self.set_action_label("await:barrier_wall", speed_hint=1)
        t0 = self.game.seconds
        while not self.game.over and (self.game.seconds - t0) < timeout_s:
            if self.game.barrier_wall_open:
                return True
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._grip_cmd)
        return bool(self.game.barrier_wall_open)

    def wait_for_vault_open(self, timeout_s: float = 3.0) -> bool:
        self.set_action_label("await:vault_door", speed_hint=1)
        t0 = self.game.seconds
        while not self.game.over and (self.game.seconds - t0) < timeout_s:
            if self.game.vault_door_open:
                return True
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._grip_cmd)
        return bool(self.game.vault_door_open)

    def wait_for_flag_win(self, timeout_s: float = 2.0) -> bool:
        self.set_action_label("await:flag_is_win", speed_hint=1)
        t0 = self.game.seconds
        while not self.game.over and (self.game.seconds - t0) < timeout_s:
            if self.game.flag_is_win:
                return True
            self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._grip_cmd)
        return bool(self.game.flag_is_win)

    def cross_skull_aisle(self, direction: str = "east", wait_for_skull: bool = True) -> bool:
        """Cross the patrolling SKULL IS DEFEAT aisle Eastbound or Westbound.

        - `wait_for_skull=True` (`win`): stages safely, waits for the green safe-transit window
          while the Skull sweeps clear of the archway, then dashes cleanly across.
        - `wait_for_skull=False` (`lose`): drives straight across without timing the Skull patrol.
        """
        sk = self.layout["skull"]
        if direction == "east":
            stage_near = tuple(sk["west_stage"])
            stage_far = tuple(sk["east_stage"])
            face_yaw = 0.0
        else:
            stage_near = tuple(sk["east_stage"])
            stage_far = tuple(sk["west_stage"])
            face_yaw = math.pi

        if not self.drive_to(stage_near, target_yaw=face_yaw, dest_name=f"stage_skull_{direction}", tol_m=0.04):
            return False
        if self.game.over:
            return False

        if wait_for_skull:
            self.set_action_label("wait:skull_window", speed_hint=1)
            needed_rem = 2.00 if self.held_object is not None else 1.75
            waited = False
            t0 = self.game.seconds
            while not self.game.over and not self.skull_is_safe_window(min_remaining_s=needed_rem):
                if not waited:
                    waited = True
                    self.game.happen("skull_wait_started", direction=direction)
                if (self.game.seconds - t0) > 14.0:
                    break
                self.step_control((0.0, 0.0, 0.0), self._arm_q_cmd, self._grip_cmd)

        if self.game.over:
            return False

        ok = self.drive_to(
            stage_far,
            target_yaw=face_yaw,
            dest_name=f"cross_skull_{direction}",
            direct=True,
            tol_m=0.05,
            speed_hint=1,
        )
        if ok and not self.game.over:
            self.game.happen("skull_aisle_cleared", direction=direction)
        return ok
