"""Physics, detectors and time-consuming tools shared by all controllers."""

import mujoco as mj
import numpy as np

from env import motion, scene
from env.allegro import CLOSE, OPEN, Fingers
from env.compliance import LOBES
from env.detect import Detector, inside
from env.layout import START, Z
from env.rules import Game


class Finished(Exception):
    pass


class Sim:
    def __init__(self, beds, off=(), visual=False):
        self.beds = beds
        self.game = Game([b[2] for b in beds], off)
        m = self.m = scene.build(beds, visual)
        d = self.d = mj.MjData(m)
        self.poses = motion.poses(m)
        d.qpos[:24] = np.r_[START, self.poses["beside"], OPEN]
        d.ctrl[:] = np.r_[self.poses["beside"], START, OPEN]
        mj.mj_forward(m, d)
        self.snapshot = mj.MjData(m)
        self.frames = []
        self.sensors = [Detector() for _ in beds]
        self.fingers = Fingers(m)
        self.fruit = {
            m.geom(f"{part}{i}").id: i for i in range(5) for part in ("fruit", *LOBES)
        }
        self.centres = [m.body(f"crop{i}").jntadr[0] for i in range(5)]
        self.trays = [m.geom(f"tray{i}").id for i in range(5)]
        self.stems = [m.equality(f"stem{i}").id for i in range(5)]
        self.renderer = None
        self.visual = visual
        self.started = False
        self.save("start")

    def save(self, action):
        d = self.d
        # mj_step integrates after computing contacts. Recompute on a scratch
        # state so each recording pairs its contacts with the exact saved pose.
        self.snapshot.qpos[:] = d.qpos
        self.snapshot.eq_active[:] = d.eq_active
        mj.mj_fwdPosition(self.m, self.snapshot)
        self.frames.append(
            (
                self.game.tick,
                d.qpos.copy(),
                d.qvel.copy(),
                d.ctrl.copy(),
                action,
                self.game.score,
                self.snapshot.contact.geom.copy(),
                self.game.units.copy(),
                [s.lift for s in self.sensors],
            )
        )

    def release_stems(self):
        """Snap each fruit's own stem on an upward pull, irrespective of policy."""
        d = self.d
        constraints = d.efc_type == mj.mjtConstraint.mjCNSTR_EQUALITY
        for i, stem in enumerate(self.stems):
            if d.eq_active[stem]:
                # The connect constraint acts on the fruit. A negative vertical
                # reaction resists an upward pull. Hanging weight acts oppositely.
                force = d.efc_force[constraints & (d.efc_id == stem)]
                if len(force) == 3 and force[2] < -1.0:
                    d.eq_active[stem] = False
                    self.game.log("detached", plot=i)

    def detect(self):
        d, g = self.d, self.game
        if (
            not self.started
            and d.joint("shield").qpos[0] >= 0.112
            and d.joint("dispatch").qpos[0] > 0.006
        ):
            self.started = True
            g.log("dispatch", travel_mm=round(1000 * d.joint("dispatch").qpos[0], 2))
        self.release_stems()
        contacts = [set() for _ in range(5)]
        bodies = self.m.geom_bodyid
        for a, b in d.contact.geom:
            if a in self.fruit:
                contacts[self.fruit[a]].add(b)
            if b in self.fruit:
                contacts[self.fruit[b]].add(a)
        for i, (y, _, _) in enumerate(self.beds):
            joint = self.centres[i]
            p, v = self.m.jnt_qposadr[joint], self.m.jnt_dofadr[joint]
            x, cy, z = d.qpos[p : p + 3]
            touching = {bodies[k] for k in contacts[i]}
            grip = self.fingers.grips(touching)
            valid = inside(x, cy, z, y)
            free = not (touching & self.fingers.all)
            slow = valid and np.linalg.norm(d.qvel[v : v + 6]) < 0.04
            lift, rest = self.sensors[i].sample(
                grip and not d.eq_active[self.stems[i]],
                z > Z + 0.151,
                valid,
                self.trays[i] in contacts[i],
                free or "release" in g.off,
                slow,
            )
            g.check(i, lift, valid, rest, free)

    def move(self, action, seconds, pose=None, jaw=None, rail=None):
        d, g = self.d, self.game
        goal = d.ctrl.copy()
        if pose is not None:
            goal[:7] = self.poses[pose]
        if rail is not None:
            goal[7] = rail
        if jaw is not None:
            goal[8:] = OPEN if jaw else CLOSE
        for ctrl in motion.segment(d.ctrl.copy(), goal, seconds):
            d.ctrl[:] = ctrl
            mj.mj_step(self.m, d, nstep=5)
            g.advance()
            self.detect()
            g.end_tick()
            if g.tick % 5 == 0 or g.done:
                self.save(action)
            if g.done:
                raise Finished

    def image(self):
        from env.optics import render

        if self.renderer is None:
            self.camera_model = self.m if self.visual else scene.build(self.beds, True)
            self.camera_data = mj.MjData(self.camera_model)
            self.renderer = mj.Renderer(self.camera_model, 360, 640, max_geom=5000)
        self.camera_data.qpos[:] = self.d.qpos
        mj.mj_forward(self.camera_model, self.camera_data)
        from env.plots import indicate

        indicate(
            self.camera_model, self.game.units, self.game.picked, self.game.delivered
        )
        self.renderer.update_scene(self.camera_data, camera="robot")
        return render(self.renderer)


class Tools:
    def __init__(self, sim):
        self._sim = sim
        self.prices = tuple(sim.game.prices)

    def observe(self):
        g = self._sim.game
        return {
            "rgb": self._sim.image(),
            "seconds": g.tick / 100,
            "prices": self.prices,
            "score": g.score,
            "units": tuple(g.units),
        }

    def wait(self, seconds):
        self._sim.move("wait", seconds)

    def dock(self, i):
        s = self._sim
        if not s.started:
            s.move("push", 0.72, pose="open")
            s.move("center", 0.22, pose="ready")
            if s.d.joint("shield").qpos[0] < 0.112:
                raise RuntimeError("dispatch guard did not open")
            s.move("press", 0.34, pose="key")
            s.move("confirm", 0.12)
            s.move("retract", 0.36, pose="clear_key")
            if not s.started:
                raise RuntimeError("dispatch key did not travel 6 mm")
        y = s.beds[i][0]
        distance = abs(y - s.d.ctrl[7])
        s.move(
            "drive",
            max(1.05, 1.6 * distance, (6 * distance / 2.45) ** 0.5),
            rail=y,
            pose="ready",
        )
        s.move("park", 0.36)
        if abs(s.d.qpos[0] - y) < 0.004:
            s.game.log("dock", plot=i)

    def pick(self):
        go = self._sim.move
        go("reach", 0.78, pose="pick", jaw=255)
        go("align", 0.26)
        go("grasp", 0.27, jaw=0)
        go("close", 0.12)
        go("lift", 0.8, pose="ready")
        go("clear", 0.04)

    def deposit(self, release=True):
        go = self._sim.move
        go("transfer", 0.82, pose="over")
        go("lower", 0.72, pose="drop")
        go("settle", 0.48)
        if release:
            go("release", 0.24, jaw=255)
            go("withdraw", 0.67, pose="over")
            go("return", 0.78, pose="ready")
        else:
            # Hold through the same interval used to open the hand.
            go("hold", 0.24)
