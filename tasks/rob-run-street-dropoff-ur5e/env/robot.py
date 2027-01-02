"""Wheeled platform with the Universal Robots UR5e arm and a Robotiq 2F-85 gripper (MuJoCo Menagerie models).

The arm joints are position controlled (actuators of the MuJoCo Menagerie Panda model); the base
has two velocity-driven wheels and three ball-joint casters. IK plans on a private MjData copy,
then the joints follow through their actuators, so every motion is real physics. Arm moves go
along a straight Cartesian line with IK waypoints, so the gripper does not sweep through load.
"""

import math

import mujoco
import numpy as np

from env import world

DT = 0.02  # control step, s
WHEEL_R = 0.10  # wheel radius, m
HALF_TRACK = 0.22  # half the distance between the drive wheels, m
MAX_WHEEL = 6.0  # rad/s, the actuator limit of the model
HOME_Q = np.array([-1.108, -2.398, 2.321, -1.494, -1.571, -2.679])  # compact carry pose, gripper above the base
GRIP_OPEN = 0.0  # the tendon actuator of the gripper: 0 open, 255 closed (Robotiq 2F-85)
GRIP_CLOSED = 255.0
TIP_LOCAL = np.array([0.0, 0.0, 0.145])  # pinch point (between the finger pads) in the gripper base frame, m
GRASP_UP = 0.020  # the pinch point sits this far above the crate centre, m (palm clears the crate top)
PRE_LIFT = 0.16  # extra height for approach and carry, m
DROP_HEIGHT = 0.20  # shortcut: release the crate this high above the table, m


def wrap(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def r_down(yaw=0.0):
    """Top-down gripper: z points down, the fingers close along (cos yaw, sin yaw, 0)."""
    y = np.array([math.cos(yaw), math.sin(yaw), 0.0])
    z = np.array([0.0, 0.0, -1.0])
    x = np.cross(y, z)
    return np.column_stack([x, y, z])


def rot_err(rt, r):
    """Small-angle rotation vector from r to rt."""
    e = rt @ r.T
    return 0.5 * np.array([e[2, 1] - e[1, 2], e[0, 2] - e[2, 0], e[1, 0] - e[0, 1]])


class Robot:
    def __init__(self, sim):
        self.sim = sim
        m, d = sim.model, sim.data
        self.m, self.d = m, d
        arm = [m.joint(n).id for n in ("shoulder_pan_joint", "shoulder_lift_joint", "elbow_joint", "wrist_1_joint", "wrist_2_joint", "wrist_3_joint")]
        self.arm_qadr = np.array([m.jnt_qposadr[j] for j in arm])
        self.arm_dadr = np.array([m.jnt_dofadr[j] for j in arm])
        self.arm_lo = m.jnt_range[arm][:, 0].copy()
        self.arm_hi = m.jnt_range[arm][:, 1].copy()
        self.arm_act = np.array([m.actuator(n).id for n in ("shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3")])
        self.hand = m.body("gripper_base").id
        self.fing_act = m.actuator("fingers_actuator").id
        self.wheel_l = m.actuator("wheel_l_vel").id
        self.wheel_r = m.actuator("wheel_r_vel").id
        self._arm_names = {}
        for n in ("upper_arm_link", "forearm_link", "wrist_1_link", "wrist_2_link", "wrist_3_link", "ur5e_gripper_mount", "base_mount", "gripper_base", "left_pad", "right_pad", "left_follower", "right_follower"):
            self._arm_names[m.body(n).id] = "arm"
        for n in ("base", "wheel_l", "wheel_r", "caster_f", "caster_bl", "caster_br"):
            self._arm_names[m.body(n).id] = "body"
        self.finger_bodies = [m.body("left_pad").id, m.body("right_pad").id]
        self.bell_qadr = m.jnt_qposadr[m.joint("bell_slide").id]
        self._own = {m.body("upper_arm_link").id, m.body("forearm_link").id, m.body("wrist_1_link").id, m.body("wrist_2_link").id, m.body("wrist_3_link").id, m.body("ur5e_gripper_mount").id, m.body("base_mount").id, m.body("gripper_base").id, m.body("right_driver").id, m.body("right_coupler").id, m.body("right_spring_link").id, m.body("right_follower").id, m.body("right_pad").id, m.body("right_silicone_pad").id, m.body("left_driver").id, m.body("left_coupler").id, m.body("left_spring_link").id, m.body("left_follower").id, m.body("left_pad").id, m.body("left_silicone_pad").id}
        self._gripper = {m.body("base_mount").id, m.body("gripper_base").id, m.body("right_driver").id, m.body("right_coupler").id, m.body("right_spring_link").id, m.body("right_follower").id, m.body("right_pad").id, m.body("right_silicone_pad").id, m.body("left_driver").id, m.body("left_coupler").id, m.body("left_spring_link").id, m.body("left_follower").id, m.body("left_pad").id, m.body("left_silicone_pad").id}
        self._ikd = mujoco.MjData(m)
        self._v_cmd, self._w_cmd = 0.0, 0.0
        self._hold = None
        self.reset_pose()

    # ---------- state ----------
    def reset_pose(self):
        """Arm home, gripper open, wheels still (the base pose is set by the sim)."""
        d, m = self.d, self.m
        d.qpos[self.arm_qadr] = HOME_Q
        d.ctrl[self.arm_act] = HOME_Q
        d.ctrl[self.fing_act] = GRIP_OPEN
        d.ctrl[self.wheel_l] = 0.0
        d.ctrl[self.wheel_r] = 0.0
        mujoco.mj_forward(m, d)

    def base_xy(self):
        return float(self.d.qpos[0]), float(self.d.qpos[1])

    def base_yaw(self):
        w, x, y, z = self.d.qpos[3:7]
        return math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z))

    def tip_pose(self, d=None):
        d = self.d if d is None else d
        r = d.xmat[self.hand].reshape(3, 3)
        return d.xpos[self.hand] + r @ TIP_LOCAL, r

    def ready_tip(self):
        bx, by = self.base_xy()
        return (bx, by, 0.30)  # placeholder, replaced in ready_target below

    def stow_target(self):
        bx, by = self.base_xy()
        return np.array([bx + 0.20, by, 0.70])

    # ---------- IK (pure planning on a private MjData) ----------
    def _self_hit(self, d):
        m = self.m
        for i in range(d.ncon):
            c = d.contact[i]
            b1, b2 = m.geom_bodyid[c.geom1], m.geom_bodyid[c.geom2]
            n1, n2 = self._arm_names.get(b1, ""), self._arm_names.get(b2, "")
            if (n1 == "arm" and n2 == "body") or (n1 == "body" and n2 == "arm"):
                return True
            if b1 in self._own and b2 in self._own and not (b1 in self._gripper and b2 in self._gripper):
                return True
        return False

    def _solve_from(self, target, r_target, seed, iters, damp, tol, wrot):
        m, d = self.m, self._ikd
        d.qpos[:] = self.d.qpos
        d.qvel[:] = 0.0
        d.qpos[self.arm_qadr] = np.clip(seed, self.arm_lo, self.arm_hi)
        mujoco.mj_forward(m, d)
        q = d.qpos[self.arm_qadr].copy()
        for _ in range(iters):
            mujoco.mj_forward(m, d)
            p, r = self.tip_pose(d)
            ep, er = target - p, rot_err(r_target, r)
            if np.linalg.norm(ep) < tol and np.linalg.norm(er) < 0.04:
                break
            jacp = np.zeros((3, m.nv))
            jacr = np.zeros((3, m.nv))
            mujoco.mj_jac(m, d, jacp, jacr, p, self.hand)
            j = np.vstack([jacp[:, self.arm_dadr], wrot * jacr[:, self.arm_dadr]])
            ji = j.T @ np.linalg.solve(j @ j.T + damp * damp * np.eye(6), np.eye(6))
            dq = ji @ np.concatenate([ep, wrot * er])
            if j.shape[1] > 6:  # redundant arm: stay near the seed in the null space (no winding, no branch jumps)
                dq = dq + 0.05 * ((np.eye(j.shape[1]) - ji @ j) @ (np.asarray(seed) - q))
            q = np.clip(q + dq, self.arm_lo, self.arm_hi)
            d.qpos[self.arm_qadr] = q
        mujoco.mj_forward(m, d)
        p, r = self.tip_pose(d)
        e, er = float(np.linalg.norm(target - p)), float(np.linalg.norm(rot_err(r_target, r)))
        return q, e, er, self._self_hit(d)

    def solve_ik(self, target, r_target, q_start=None, iters=160, damp=0.05, tol=1.5e-3, wrot=0.5):
        """Damped-least-squares IK seeded near q_start; a collision-free solution close to q_start wins first."""
        ref = np.asarray(q_start, float) if q_start is not None else self.d.qpos[self.arm_qadr].copy()
        seeds = [ref, self.d.qpos[self.arm_qadr].copy(), HOME_Q.copy()]
        for dq in (0.12, -0.12, 0.3, -0.3):
            seeds.append(np.clip(ref + dq, self.arm_lo, self.arm_hi))
        seeds.append(np.clip(HOME_Q + 0.4, self.arm_lo, self.arm_hi))
        best_ok, best_near, best = None, None, None
        for seed in seeds:
            q, e, er, hit = self._solve_from(target, r_target, seed, iters, damp, tol, wrot)
            score = e + 0.05 * er + (10.0 if hit else 0.0)
            dist = float(np.linalg.norm(q - ref))
            if e < 0.004 and er < 0.05 and not hit:
                if dist < 0.35:
                    return q, e, er
                if best_ok is None or dist < best_ok[0]:
                    best_ok = (dist, q, e, er)
            elif e < 0.005 and er < 0.10 and not hit and dist < 0.6:
                if best_near is None or dist < best_near[0]:
                    best_near = (dist, q, e, er)
            if best is None or score < best[0]:
                best = (score, q, e, er)
        if best_near is not None:
            return best_near[1], best_near[2], best_near[3]  # keep the arm near its pose; a few degrees of tilt are fine
        if best_ok is not None:
            return best_ok[1], best_ok[2], best_ok[3]
        return best[1], best[2], best[3]

    # ---------- low-level stepping ----------
    def hold(self):
        """Keep the base at its current pose while the arm works (the casters would let it roll)."""
        x, y = self.base_xy()
        self._hold = (x, y, self.base_yaw())

    def release(self):
        self._hold = None
        self._wheels(0.0, 0.0)

    def _station_keep(self):
        hx, hy, hyaw = self._hold
        px, py = self.base_xy()
        yaw = self.base_yaw()
        dx, dy = hx - px, hy - py
        ex_b = math.cos(yaw) * dx + math.sin(yaw) * dy
        ey_b = -math.sin(yaw) * dx + math.cos(yaw) * dy
        v = clamp(2.5 * ex_b, -0.30, 0.30)
        w = clamp(2.0 * ey_b + 2.5 * wrap(hyaw - yaw), -1.2, 1.2)
        self._wheels(v, w)

    def _tick(self):
        if self._hold is not None:
            self._station_keep()
        self.sim.step()
        yield

    def wait(self, seconds):
        end = self.sim.t + seconds
        while self.sim.t + 1e-9 < end and not self.sim.game.over:
            yield from self._tick()

    def _wheels(self, v, w):
        # slew-rate limit so the tall arm never tips the platform
        dv = 0.9 * DT
        dw = 2.5 * DT
        self._v_cmd = clamp(v, self._v_cmd - dv, self._v_cmd + dv)
        self._w_cmd = clamp(w, self._w_cmd - dw, self._w_cmd + dw)
        vl = (self._v_cmd - self._w_cmd * HALF_TRACK) / WHEEL_R
        vr = (self._v_cmd + self._w_cmd * HALF_TRACK) / WHEEL_R
        self.d.ctrl[self.wheel_l] = clamp(vl, -MAX_WHEEL, MAX_WHEEL)
        self.d.ctrl[self.wheel_r] = clamp(vr, -MAX_WHEEL, MAX_WHEEL)

    def wait_for_patrol(self, trigger):
        """Wait until the officer enters the chosen phase of the patrol: 'up_start' or 'down_start'."""
        walk_s = (world.PATROL_TOP - world.PATROL_BOTTOM) / world.PATROL_SPEED
        down0 = walk_s + world.PAUSE_S
        while not self.sim.game.over:
            u = (self.sim.t + self.sim.layout["officer_phase"]) % world.PERIOD_S
            if trigger == "up_start" and u < 0.30:
                return
            if trigger == "down_start" and down0 <= u < down0 + 0.30:
                return
            yield from self._tick()

    def _drive_pass(self, x, y, tol, vmax, max_s):
        start = self.sim.t
        while self.sim.t - start < max_s and not self.sim.game.over:
            px, py = self.base_xy()
            dx, dy = x - px, y - py
            dist = math.hypot(dx, dy)
            if dist <= tol:
                break
            err = wrap(math.atan2(dy, dx) - self.base_yaw())
            if abs(err) > 0.75:
                v, w = 0.0, clamp(3.0 * err, -2.0, 2.0)
            else:
                v = clamp(1.4 * dist, 0.05, vmax) * max(0.25, math.cos(err))
                w = clamp(3.0 * err, -2.0, 2.0)
            self._wheels(v, w)
            yield from self._tick()
        self._wheels(0.0, 0.0)
        yield from self.wait(0.15)

    def drive_to(self, x, y, tol=0.03, max_s=60.0, vmax=0.46):
        """Drive the base to (x, y) with a P controller, then correct the coasting."""
        for attempt in range(3):
            yield from self._drive_pass(x, y, tol, vmax if attempt == 0 else 0.16, max_s)
            px, py = self.base_xy()
            if math.hypot(x - px, y - py) <= tol + 0.015:
                break

    def turn_to(self, yaw, tol=0.03, max_s=12.0):
        for attempt in range(3):
            start = self.sim.t
            while self.sim.t - start < max_s and not self.sim.game.over:
                err = wrap(yaw - self.base_yaw())
                if abs(err) <= tol:
                    break
                w = clamp(2.2 * err, -1.2, 1.2)
                if abs(err) < 0.08:
                    w = clamp(2.5 * err, -0.25, 0.25)
                self._wheels(0.0, w)
                yield from self._tick()
            self._wheels(0.0, 0.0)
            yield from self.wait(0.2)
            if abs(wrap(yaw - self.base_yaw())) <= tol + 0.02:
                break

    def back_off(self, dist=0.38, max_s=4.0):
        """Reverse straight back, away from a table the arm is over."""
        x0, y0 = self.base_xy()
        start = self.sim.t
        while self.sim.t - start < max_s and not self.sim.game.over:
            x, y = self.base_xy()
            if math.hypot(x - x0, y - y0) >= dist:
                break
            self._wheels(-0.24, 0.0)
            yield from self._tick()
        self._wheels(0.0, 0.0)
        yield from self.wait(0.12)

    def open_fingers(self):
        self.d.ctrl[self.fing_act] = GRIP_OPEN

    def close_fingers(self):
        self.d.ctrl[self.fing_act] = GRIP_CLOSED

    def move_arm_to(self, q_target, seconds=0.8, settle=0.25):
        """Move the arm joints along a cosine blend to q_target, then hold."""
        q0 = self.d.qpos[self.arm_qadr].copy()
        n = max(1, int(round(seconds / DT)))
        for k in range(1, n + 1):
            if self.sim.game.over:
                return
            f = 0.5 - 0.5 * math.cos(math.pi * k / n)
            self.d.ctrl[self.arm_act] = q0 + (q_target - q0) * f
            yield from self._tick()
        end = self.sim.t + settle
        while self.sim.t + 1e-9 < end and not self.sim.game.over:
            yield from self._tick()

    def move_tip_to(self, target, r_target, seconds=0.6, steps=8, settle=0.10, refine=True):
        """Move the grasp point along a straight line to target with r_target orientation."""
        p0, _ = self.tip_pose()
        q_prev = self.d.qpos[self.arm_qadr].copy()
        qs = []
        for k in range(1, steps + 1):
            pt = p0 + (target - p0) * (k / steps)
            q, e, er = self.solve_ik(pt, r_target, q_start=q_prev)
            if e > 0.02 or er > 0.15:
                q = q_prev  # no usable solution for this waypoint: hold the last pose instead of jumping
            qs.append(q)
            q_prev = q
        per = max(1, int(round(seconds / steps / DT)))
        for q in qs:
            if self.sim.game.over:
                return
            q0 = self.d.qpos[self.arm_qadr].copy()
            for k in range(1, per + 1):
                if self.sim.game.over:
                    return
                f = 0.5 - 0.5 * math.cos(math.pi * k / per)
                self.d.ctrl[self.arm_act] = q0 + (q - q0) * f
                yield from self._tick()
        end = self.sim.t + settle
        while self.sim.t + 1e-9 < end and not self.sim.game.over:
            yield from self._tick()
        if refine:
            for _ in range(4):  # cancel the static droop of the position actuators
                actual, _ = self.tip_pose()
                err = target - actual
                if np.linalg.norm(err) < 0.004 or self.sim.game.over:
                    break
                q2, e2, er2 = self.solve_ik(target + err, r_target, q_start=self.d.qpos[self.arm_qadr].copy())
                if e2 > 0.02 or er2 > 0.15:
                    break
                yield from self.move_arm_to(q2, seconds=0.18, settle=0.10)

    def press_bell(self):
        """Close the fingers, centre above the counter bell, press the cap down ~8 mm, and lift."""
        rg = r_down(math.pi)
        bx, by, bz = world.BELL
        self.hold()
        self.close_fingers()
        yield from self.wait(0.6)
        above = np.array([bx, by, bz + 0.14])
        yield from self.move_tip_to(above, rg, seconds=0.8, steps=8, settle=0.10)
        press_at = np.array([bx, by, bz + (-0.002)])
        yield from self.move_tip_to(press_at, rg, seconds=0.5, steps=8, settle=0.10)
        yield from self.wait(0.2)
        yield from self.move_tip_to(above, rg, seconds=0.4, steps=4, settle=0.05, refine=False)
        self.open_fingers()
        self.release()

    def arm_stow(self, seconds=0.6):
        """Lift the hand straight up clear of the table, move it above the base, then fold to home."""
        p, _ = self.tip_pose()
        up = np.array([p[0], p[1], max(p[2] + 0.20, 0.62)])
        yield from self.move_tip_to(up, r_down(math.pi), seconds=0.30, steps=3, settle=0.05, refine=False)
        yield from self.move_arm_to(HOME_Q, seconds=0.8, settle=0.10)

    # ---------- grasp and place ----------
    def grasp(self, crate, settle_close=2.6):
        """Top-down grasp of a crate that lies in front of the robot."""
        d, m = self.d, self.m
        pos = d.xpos[m.body(crate).id].copy()
        rg = r_down(math.pi)
        above = np.array([pos[0], pos[1], pos[2] + GRASP_UP + PRE_LIFT])
        at = np.array([pos[0], pos[1], pos[2] + GRASP_UP])
        self.open_fingers()
        self.hold()
        yield from self.move_tip_to(above, rg, seconds=0.8, steps=8, settle=0.12)
        yield from self.move_tip_to(at, rg, seconds=0.55, steps=6, settle=0.12)
        for _ in range(2):  # centre on the crate's live position before closing
            now = d.xpos[m.body(crate).id].copy()
            target = np.array([now[0], now[1], now[2] + GRASP_UP])
            actual, _ = self.tip_pose()
            err = target - actual
            if float(np.linalg.norm(err)) < 0.005:
                break
            q2, _, _ = self.solve_ik(target + err, rg, q_start=self.d.qpos[self.arm_qadr].copy())
            yield from self.move_arm_to(q2, seconds=0.15, settle=0.10)
        self.close_fingers()
        yield from self.wait(settle_close)
        yield from self.move_tip_to(above, rg, seconds=1.4, steps=10, settle=0.15)
        self.release()

    def place(self, x, y, ground_z=0.0):
        """Set the held crate down on the table at (x, y), open, and lift the empty gripper."""
        rg = r_down(math.pi)
        rest = np.array([x, y, ground_z + world.CRATE_HALF[2] + GRASP_UP])
        above = rest + np.array([0.0, 0.0, PRE_LIFT])
        self.hold()
        yield from self.move_tip_to(above, rg, seconds=0.6, steps=8, settle=0.08)
        yield from self.move_tip_to(rest + np.array([0.0, 0.0, 0.004]), rg, seconds=0.5, steps=6, settle=0.12)
        yield from self.move_tip_to(rest + np.array([0.0, 0.0, 0.026]), rg, seconds=0.25, steps=3, settle=0.10, refine=False)
        self.open_fingers()  # the fingers clear the crate top, so opening them does not push it
        yield from self.wait(0.5)
        yield from self.move_tip_to(above, rg, seconds=0.5, steps=5, settle=0.05)
        self.release()

    def drop(self, x, y, ground_z=0.0, height=DROP_HEIGHT):
        """Shortcut: release the held crate from `height` above the table at (x, y)."""
        rg = r_down(math.pi)
        at = np.array([x, y, ground_z + world.CRATE_HALF[2] + GRASP_UP + height])
        self.hold()
        yield from self.move_tip_to(at, rg, seconds=0.6, steps=8, settle=0.10)
        self.open_fingers()
        yield from self.wait(0.6)
        self.release()




