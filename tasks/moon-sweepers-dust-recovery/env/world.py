"""The seeded layout of the lunar processing cell and the MuJoCo world that plays it.

The layout functions (layout, faults, describe) use only the standard library, so scan_layouts.py and
the GitHub tests run without a simulator. MuJoCo and NumPy are imported only inside World.
"""

import math
import random
from pathlib import Path

LAYOUT_VERSION = 1
SEED_SPACE = 1000003

# ---- geometry shared with env/scene.xml and render/scene.xml ----
ROBOT_MOUNT_Z = 0.40
ROBOT_SHOULDER = (0.0, 0.0, 0.40 + 0.333)
TABLE_TOP_Z = 0.74
TABLE_X0 = 0.42
SOLID_X1 = 0.660
GATE_X0 = 0.660
GATE_X1 = 0.705
TABLE_Y_HALF = 0.24
LANES_Y = (-0.16, -0.08, 0.0, 0.08, 0.16)
GATE_HALF_W = 0.032
SAMPLE_RADIUS = 0.018
SAMPLE_HEIGHT_RANGE = (0.026, 0.034)
SAMPLE_MASS_G_RANGE = (55.0, 75.0)
SAMPLE_X_RANGE = (0.50, 0.60)
SAMPLE_Y_JITTER = 0.011
BRUSH_DOCK_X = 0.50
BRUSH_DOCK_Y = -0.28
BRUSH_REST_Z = TABLE_TOP_Z + 0.120
BRUSH_HANDLE_X = 0.024
BRUSH_HANDLE_Y = 0.014
BRUSH_HANDLE_Z = 0.110
BRUSH_HEAD_Y = 0.040
BRUSH_HEAD_BELOW_GRIP = 0.120
BRUSH_MASS_KG = 0.18
LATCH_X = 0.54
LATCH_Y = 0.28
LATCH_Z = 0.80
LATCH_TRAVEL_M = 0.015
CANISTER_FLOOR_Z = 0.60
GATE_VOLUME = ((0.645, -0.24, 0.58), (0.735, 0.24, 0.73))  # per-lane y window applied separately
GATE_Y_HALF_W = 0.045
CELL_BOUNDS = ((0.30, -0.38, 0.45), (0.85, 0.38, 1.15))
REACH_MAX_M = 0.76
ROBOT_WORKSPACE = ((0.30, -0.30, 0.60), (0.78, 0.30, 1.05))


def _dist(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def layout(seed):
    """Everything a seed decides, with three independent random streams. Pure standard library."""
    seed = int(seed)
    rng_layout = random.Random(seed * SEED_SPACE + 11)
    rng_mass = random.Random(seed * SEED_SPACE + 29)
    rng_visual = random.Random(seed * SEED_SPACE + 47)

    samples = []
    for lane, lane_y in enumerate(LANES_Y):
        x = round(rng_layout.uniform(*SAMPLE_X_RANGE), 6)
        y = round(lane_y + rng_layout.uniform(-SAMPLE_Y_JITTER, SAMPLE_Y_JITTER), 6)
        height = round(rng_layout.uniform(*SAMPLE_HEIGHT_RANGE), 6)
        mass_g = round(rng_mass.uniform(*SAMPLE_MASS_G_RANGE), 3)
        samples.append({
            "lane": lane,
            "gate_y": lane_y,
            "x": x,
            "y": y,
            "z": round(TABLE_TOP_Z + height / 2.0, 6),
            "height": height,
            "mass_g": mass_g,
            "radius": SAMPLE_RADIUS,
        })

    brush_dx = round(rng_layout.uniform(-0.004, 0.004), 6)
    brush_dy = round(rng_layout.uniform(-0.004, 0.004), 6)
    brush = {
        "x": round(BRUSH_DOCK_X + brush_dx, 6),
        "y": round(BRUSH_DOCK_Y + brush_dy, 6),
        "z": round(BRUSH_REST_Z, 6),
    }
    latch = {"x": LATCH_X, "y": LATCH_Y, "z": LATCH_Z, "travel": 0.0}
    gates = [{"lane": i, "y": lane_y, "half_width": GATE_HALF_W, "x0": GATE_X0, "x1": GATE_X1}
             for i, lane_y in enumerate(LANES_Y)]
    visual = {
        "phase": round(rng_visual.uniform(0.0, 6.283185), 6),
        "grain": round(rng_visual.uniform(0.0, 1.0), 6),
        "light_warmth": round(rng_visual.uniform(0.0, 1.0), 6),
        "scatter": [round(rng_visual.uniform(0.0, 1.0), 6) for _ in range(8)],
    }
    return {
        "layout_version": LAYOUT_VERSION,
        "table_top_z": TABLE_TOP_Z,
        "samples": samples,
        "brush": brush,
        "latch": latch,
        "gates": gates,
        "visual": visual,
    }


def faults(layout_data):
    """Every problem that would stop the task from being solvable, named as in the design contract."""
    problems = []
    samples = layout_data.get("samples", [])
    brush = layout_data.get("brush", {})
    latch = layout_data.get("latch", {})
    gates = layout_data.get("gates", [])

    for s in samples:
        x, y, z = s["x"], s["y"], s["z"]
        radius = s.get("radius", SAMPLE_RADIUS)
        height = s.get("height", 0.0)
        # leave the processing tray
        if not (TABLE_X0 <= x <= GATE_X1 and -TABLE_Y_HALF <= y <= TABLE_Y_HALF):
            problems.append("sample_outside_tray")
        # out of the robot's reach
        if _dist((x, y, z), ROBOT_SHOULDER) > REACH_MAX_M:
            problems.append("sample_out_of_reach")
        # too close to the side or back edge of the tray
        edge = min(x - TABLE_X0, TABLE_Y_HALF - abs(y), SOLID_X1 - x)
        if edge < radius + 0.015:
            problems.append("sample_near_edge")
        # floating or sunk relative to the tray surface
        if height <= 0 or abs(z - (TABLE_TOP_Z + height / 2.0)) > 0.001:
            problems.append("sample_in_air")
        # must fit through its lane gate
        gate = next((g for g in gates if g.get("lane") == s.get("lane")), None)
        gate_y = gate["y"] if gate else s.get("gate_y", y)
        half_width = gate["half_width"] if gate else GATE_HALF_W
        if abs(y - gate_y) + radius > half_width - 0.001 or half_width < radius + 0.002:
            problems.append("gate_blocked")

    # overlapping samples
    for i in range(len(samples)):
        for j in range(i + 1, len(samples)):
            a, b = samples[i], samples[j]
            gap = math.hypot(a["x"] - b["x"], a["y"] - b["y"]) - (a["radius"] + b["radius"])
            if gap < 0.020 - 1e-6:
                problems.append("sample_overlap")

    # something in the sweep lane between a sample and its gate
    for i, s in enumerate(samples):
        for j, other in enumerate(samples):
            if i == j:
                continue
            if (abs(other["y"] - s["y"]) < 2 * s["radius"] + 0.006
                    and s["x"] + 0.010 < other["x"] < GATE_X0 + 0.05):
                problems.append("sweep_path_blocked")
                break

    # brush dock reachable and inside the workspace
    if brush:
        bp = (brush["x"], brush["y"], brush.get("z", BRUSH_REST_Z))
        (wx0, wy0, _), (wx1, wy1, _) = ROBOT_WORKSPACE
        if (_dist(bp, ROBOT_SHOULDER) > REACH_MAX_M
                or not (wx0 <= bp[0] <= wx1 and wy0 <= bp[1] <= wy1)):
            problems.append("brush_out_of_reach")

    # latch reachable and inside the workspace
    if latch:
        lp = (latch["x"], latch["y"], latch["z"])
        (wx0, wy0, wz0), (wx1, wy1, wz1) = ROBOT_WORKSPACE
        if (_dist(lp, ROBOT_SHOULDER) > REACH_MAX_M
                or not (wx0 <= lp[0] <= wx1 and wy0 <= lp[1] <= wy1 and wz0 <= lp[2] <= wz1)):
            problems.append("latch_out_of_reach")

    return problems


def inside_gate_volume(position, lane):
    """Whether a point is inside the recovery chute volume of one lane."""
    x, y, z = position
    (x0, _, z0), (x1, _, z1) = GATE_VOLUME
    lane_y = LANES_Y[int(lane)]
    return x0 <= x <= x1 and abs(y - lane_y) <= GATE_Y_HALF_W and z0 <= z <= z1


def outside_cell(position):
    """Whether a point has left the processing cell bounds."""
    (x0, y0, z0), (x1, y1, z1) = CELL_BOUNDS
    x, y, z = position
    return not (x0 <= x <= x1 and y0 <= y <= y1 and z0 <= z <= z1)


def describe(seed):
    """The layout of one seed in numbers, without a simulator or a picture."""
    lay = layout(seed)
    problems = faults(lay)
    samples = lay["samples"]
    pair_clearance = []
    for i in range(len(samples)):
        for j in range(i + 1, len(samples)):
            a, b = samples[i], samples[j]
            pair_clearance.append(
                math.hypot(a["x"] - b["x"], a["y"] - b["y"]) - a["radius"] - b["radius"]
            )
    gate_clearance = [
        GATE_HALF_W - (abs(s["y"] - s["gate_y"]) + s["radius"]) for s in samples
    ]
    min_clearance = min(pair_clearance + gate_clearance) if samples else 0.0
    max_sweep = max((GATE_X0 - s["x"] for s in samples), default=0.0)
    reach_points = [(s["x"], s["y"], s["z"]) for s in samples]
    reach_points.append((lay["brush"]["x"], lay["brush"]["y"], lay["brush"]["z"]))
    reach_points.append((lay["latch"]["x"], lay["latch"]["y"], lay["latch"]["z"]))
    reach_margin = REACH_MAX_M - max(_dist(p, ROBOT_SHOULDER) for p in reach_points)
    return {
        "layout_version": LAYOUT_VERSION,
        "objects": len(samples),
        "min_clearance_m": round(min_clearance, 6),
        "max_sweep_m": round(max_sweep, 6),
        "reach_margin_m": round(reach_margin, 6),
        "distinct_gates": len({(g["y"], g["half_width"]) for g in lay["gates"]}),
        "problems": problems,
        "layout": lay,
    }


class World:
    """MuJoCo side of one trial: a seed's layout compiled into env/scene.xml."""

    def __init__(self, seed, layout_data=None):
        import mujoco
        import numpy as np

        self.mujoco = mujoco
        self.np = np
        self.seed = int(seed)
        self.layout = layout(seed) if layout_data is None else layout_data
        scene_path = Path(__file__).resolve().parent / "scene.xml"
        model = mujoco.MjModel.from_xml_path(str(scene_path))
        data = mujoco.MjData(model)

        # apply the seeded sample sizes and masses, then rebuild derived constants
        samples = self.layout["samples"]
        for i, s in enumerate(samples):
            bid = model.body(f"dust_{i}").id
            gid = model.geom(f"dust_geom_{i}").id
            h = float(s["height"])
            r = float(s["radius"])
            m = float(s["mass_g"]) / 1000.0
            model.geom_size[gid, 1] = h / 2.0
            model.body_mass[bid] = m
            ixx = m * (3.0 * r * r + h * h) / 12.0
            izz = 0.5 * m * r * r
            model.body_inertia[bid] = np.array([ixx, ixx, izz], dtype=float)
            model.body_ipos[bid] = np.zeros(3)
            model.body_iquat[bid] = np.array([1.0, 0.0, 0.0, 0.0])
        mujoco.mj_setConst(model, data)

        self.model = model
        self.data = data

        # index tables for contact classification
        robot_bodies = {model.body(name).id for name in (
            "link0", "link1", "link2", "link3", "link4", "link5", "link6", "link7", "hand",
            "left_finger", "right_finger")}
        self.robot_geoms = set()
        self.finger_geoms = set()
        for gid in range(model.ngeom):
            bid = model.geom_bodyid[gid]
            if bid in robot_bodies:
                self.robot_geoms.add(gid)
            if model.body(model.geom_bodyid[gid]).name in ("left_finger", "right_finger"):
                self.finger_geoms.add(gid)
        self.brush_geoms = {model.geom("brush_handle").id, model.geom("brush_head").id}
        self.dust_geoms = {model.geom(f"dust_geom_{i}").id: i for i in range(len(samples))}
        self.dust_bodies = [model.body(f"dust_{i}").id for i in range(len(samples))]

        # qpos / dof addresses
        self.joint_qpos = {name: int(model.jnt_qposadr[model.joint(name).id])
                           for name in ("latch_joint", "brush_joint")}
        self.dust_qpos = [int(model.jnt_qposadr[model.joint(f"dust_joint_{i}").id])
                          for i in range(len(samples))]
        self.dust_dof = [int(model.jnt_dofadr[model.joint(f"dust_joint_{i}").id])
                         for i in range(len(samples))]
        self.brush_qpos = int(model.jnt_qposadr[model.joint("brush_joint").id])
        self.brush_dof = int(model.jnt_dofadr[model.joint("brush_joint").id])
        self.latch_qpos = int(model.jnt_qposadr[model.joint("latch_joint").id])
        self.tcp_site = model.site("tcp").id if model.nsite else -1

    def reset(self):
        import numpy as np

        mujoco, model, data = self.mujoco, self.model, self.data
        mujoco.mj_resetData(model, data)
        q = data.qpos
        q[:7] = [0.0, 0.0, 0.0, -1.57079, 0.0, 1.57079, -0.7853]
        q[7] = 0.04
        q[8] = 0.04
        q[self.latch_qpos] = 0.0
        for i, s in enumerate(self.layout["samples"]):
            adr = self.dust_qpos[i]
            q[adr:adr + 3] = [s["x"], s["y"], s["z"]]
            q[adr + 3:adr + 7] = [1.0, 0.0, 0.0, 0.0]
        b = self.layout["brush"]
        adr = self.brush_qpos
        q[adr:adr + 3] = [b["x"], b["y"], b["z"]]
        q[adr + 3:adr + 7] = [1.0, 0.0, 0.0, 0.0]
        data.qvel[:] = 0.0
        data.ctrl[:7] = q[:7]
        data.ctrl[7] = 255.0
        mujoco.mj_forward(model, data)
        return data

    def step(self, n=1, collect=False):
        if collect:
            self._any_contacts = {
                "robot_dust": [0] * len(self.dust_bodies),
                "finger_dust": [0] * len(self.dust_bodies),
                "brush_dust": [0] * len(self.dust_bodies),
                "fingers_brush": 0,
                "robot_brush": 0,
            }
        for _ in range(n):
            self.mujoco.mj_step(self.model, self.data)
            if collect:
                self._accumulate_contacts()
        return self.data

    def _accumulate_contacts(self):
        data = self.data
        acc = self._any_contacts
        for k in range(data.ncon):
            con = data.contact[k]
            g1, g2 = int(con.geom1), int(con.geom2)
            for g, other in ((g1, g2), (g2, g1)):
                if g in self.dust_geoms:
                    idx = self.dust_geoms[g]
                    if other in self.robot_geoms:
                        acc["robot_dust"][idx] = 1
                    if other in self.finger_geoms:
                        acc["finger_dust"][idx] = 1
                    if other in self.brush_geoms:
                        acc["brush_dust"][idx] = 1
            if g1 in self.brush_geoms or g2 in self.brush_geoms:
                other = g2 if g1 in self.brush_geoms else g1
                if other in self.robot_geoms:
                    acc["robot_brush"] = 1
                if other in self.finger_geoms:
                    acc["fingers_brush"] = 1

    def contacts_any(self):
        result = dict(getattr(self, "_any_contacts", {}))
        if not result:
            return self.contacts()
        result["total"] = int(self.data.ncon)
        return result

    def forward(self):
        self.mujoco.mj_forward(self.model, self.data)
        return self.data

    def sample_position(self, i):
        body = self.dust_bodies[i]
        return tuple(float(v) for v in self.data.xpos[body])

    def sample_speed(self, i):
        dof = self.dust_dof[i]
        v = self.data.qvel[dof:dof + 3]
        return float((v[0] ** 2 + v[1] ** 2 + v[2] ** 2) ** 0.5)

    def brush_position(self):
        return tuple(float(v) for v in self.data.xpos[self.model.body("brush").id])

    def brush_velocity(self):
        dof = self.brush_dof
        return tuple(float(v) for v in self.data.qvel[dof:dof + 3])

    def latch_travel(self):
        return float(self.data.qpos[self.latch_qpos])

    def contacts(self):
        """Classify current MuJoCo contacts by the objects involved."""
        data, model = self.data, self.model
        robot_dust = [0] * len(self.dust_bodies)
        finger_dust = [0] * len(self.dust_bodies)
        brush_dust = [0] * len(self.dust_bodies)
        fingers_brush = 0
        robot_brush = 0
        for k in range(data.ncon):
            con = data.contact[k]
            g1, g2 = int(con.geom1), int(con.geom2)
            for g, other in ((g1, g2), (g2, g1)):
                if g in self.dust_geoms:
                    idx = self.dust_geoms[g]
                    if other in self.robot_geoms:
                        robot_dust[idx] += 1
                    if other in self.finger_geoms:
                        finger_dust[idx] += 1
                    if other in self.brush_geoms:
                        brush_dust[idx] += 1
            if (g1 in self.brush_geoms or g2 in self.brush_geoms):
                other = g2 if g1 in self.brush_geoms else g1
                if other in self.robot_geoms:
                    robot_brush += 1
                if other in self.finger_geoms:
                    fingers_brush += 1
        return {
            "robot_dust": robot_dust,
            "finger_dust": finger_dust,
            "brush_dust": brush_dust,
            "fingers_brush": fingers_brush,
            "robot_brush": robot_brush,
            "total": int(data.ncon),
        }

    def state(self):
        """Plain numbers of the physical state for recordings."""
        d = self.data
        samples = []
        for i, body in enumerate(self.dust_bodies):
            pos = d.xpos[body]
            quat = d.xquat[body]
            samples.append([round(float(v), 5) for v in (*pos, *quat)])
        brush = self.model.body("brush").id
        return {
            "qpos": [round(float(v), 5) for v in d.qpos[:9]],
            "samples": samples,
            "brush": [round(float(v), 5) for v in (*d.xpos[brush], *d.xquat[brush])],
            "latch": round(float(d.qpos[self.latch_qpos]), 5),
        }


# ---- pure validation shared by the restricted tool interface ----
SERVO_SECONDS_RANGE = (0.05, 1.5)
GRIP_SECONDS_RANGE = (0.05, 1.5)
WAIT_SECONDS_RANGE = (0.0, 2.0)


def _finite_triple(position):
    try:
        values = tuple(float(v) for v in position)
    except (TypeError, ValueError):
        raise ValueError("position must be three finite numbers")
    if len(values) != 3 or not all(math.isfinite(v) for v in values):
        raise ValueError("position must be three finite numbers")
    return values


def validate_servo_target(position, seconds):
    """Validate a restricted-interface Cartesian target and duration. Pure standard library."""
    x, y, z = _finite_triple(position)
    (x0, y0, z0), (x1, y1, z1) = ROBOT_WORKSPACE
    if not (x0 <= x <= x1 and y0 <= y <= y1 and z0 <= z <= z1):
        raise ValueError("servo target is outside the guarded workspace")
    seconds = float(seconds)
    if not math.isfinite(seconds) or not (SERVO_SECONDS_RANGE[0] <= seconds <= SERVO_SECONDS_RANGE[1]):
        raise ValueError("servo duration is outside 0.05..1.5 s")
    return (x, y, z), seconds


def validate_grip(opening, seconds):
    opening = float(opening)
    seconds = float(seconds)
    if not math.isfinite(opening) or not (0.0 <= opening <= 0.04):
        raise ValueError("gripper opening is outside 0..0.04 m")
    if not math.isfinite(seconds) or not (GRIP_SECONDS_RANGE[0] <= seconds <= GRIP_SECONDS_RANGE[1]):
        raise ValueError("grip duration is outside 0.05..1.5 s")
    return opening, seconds


def validate_wait(seconds):
    seconds = float(seconds)
    if not math.isfinite(seconds) or not (WAIT_SECONDS_RANGE[0] <= seconds <= WAIT_SECONDS_RANGE[1]):
        raise ValueError("wait duration is outside 0..2.0 s")
    return seconds
