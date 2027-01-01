"""A dock with a straight lane and a longer route north of a low divider."""

import pybullet as p
from pybullet_utils.bullet_client import BulletClient

from env.detect import Delivery, delivery_state
from env.layout import SIZE, START_X
from env.rules import HZ
from env.stretch import Stretch, base_step


class World:
    def __init__(self, scene):
        self.b = BulletClient(connection_mode=p.DIRECT)
        self.scene = scene
        self.camera = None
        try:
            self.setup()
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.camera is not None:
            self.camera.close()
        self.b.disconnect()

    def block(self, point, size, mass=0):
        col = self.b.createCollisionShape(p.GEOM_BOX, halfExtents=[side * 0.5 for side in size])
        return self.b.createMultiBody(mass, col, -1, point)

    def setup(self):
        b = self.b
        b.setTimeStep(1 / HZ)
        b.setGravity(0, 0, -9.81)
        b.setPhysicsEngineParameter(numSolverIterations=60, deterministicOverlappingPairs=1)
        self.floor = self.block((0, 0, -0.05), (9, 8, 0.1))
        self.divider = self.block((0, 0.94, 0.057), (1.24, 0.24, 0.114))
        self.wall = self.block((0, 2.24, 1.15), (8, 0.12, 2.3))
        self.door = self.block((2.26, 0, 0.96), (0.09, 1.94, 1.92))
        for side in (-1, 1):
            self.block((2.039, side * 1.05, 0.24), (0.13, 0.246, 0.48))
        self.block((-2.36, 1.876, 0.246), (1.04, 0.512, 0.492))
        self.arm = Stretch(b, START_X)
        self.robot = self.arm.uid
        self.parts = {}
        self.detectors = {}
        for name, point in self.scene.items():
            body = self.block(point, SIZE, 0.066)
            b.changeDynamics(body, -1, lateralFriction=1.0, spinningFriction=0.003, restitution=0)
            self.parts[name] = body
            self.detectors[name] = Delivery()
        for _ in range(HZ // 2):
            b.stepSimulation()

    def action(self, name, *args):
        if name == "drive":
            return base_step(self.arm, *args, turn=0.0)
        if name == "turn" and len(args) == 1:
            return base_step(self.arm, 0.0, args[0])
        if name == "lift":
            return self.arm.lift(*args)
        if name == "reach":
            return self.arm.reach(*args)
        if name == "fingers":
            return self.arm.fingers(*args)
        if name == "wait" and not args:
            return self.arm.wait(0.4)
        raise ValueError(name)

    def evaluate(self, game):
        for name, body in self.parts.items():
            if name not in game.lifted:
                if self.b.getBasePositionAndOrientation(body)[0][2] > 0.114 and self.arm.grip(body):
                    game.lift(name)
                else:
                    continue
            entered, resting = delivery_state(self, body)
            change = self.detectors[name].update(entered, resting, "delivery" in game.off)
            if change:
                game.delivery(name, change, resting)
        game.finish_step()
