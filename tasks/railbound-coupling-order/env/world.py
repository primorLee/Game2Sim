"""The running table: physics, motors, and detectors. The cars run on the track that lies there, and nothing else guides them."""

import math

import mujoco
import numpy as np

from env import layout as lay
from env import scene
from env.detect import Held, off_track, quarter
from env.robot import CONTROL_S, Robot
from env.track import COLUMNS, ROWS, ways

LOOK_S = 0.010  # the detectors look this often
SEATED = 0.0025  # m, how far a piece may lie from the middle of its cell. The strips between the cells leave it 1 mm
SQUARE = math.radians(4)
TOUCH = 0.0005  # m, closer than this counts as contact
STILL, STRANDED_S, REST_S = 0.01, 1.5, 0.3  # m/s, s, and s
PUSHED = 0.004  # m. A car that is farther from its start before the lever is pulled was pushed
TOUCHED_S = 0.03  # s. So long may the hand touch a car in the whole round, and so long the track while the cars run, all touches added up
AFTER_S, SHIFTED = 0.3, 0.006  # s and m. Until AFTER_S after a touch, a running car may fall behind its speed, or run ahead of it, by so much in all. By itself, it falls behind by 3.5 mm in 0.3 s at most


class World:
    def __init__(self, plan, game):
        self.plan, self.game = plan, game
        self.model = scene.build(plan).compile()
        self.data = mujoco.MjData(self.model)
        m = self.model
        self.arm_q = [m.joint(f"robot/joint{i}").qposadr[0] for i in range(1, 8)]
        self.finger_q = [m.joint(f"robot/finger_joint{i}").qposadr[0] for i in (1, 2)]
        self.motors = [m.actuator(f"robot/actuator{i}").id for i in range(1, 9)]
        self.cars = list(range(1, lay.CARS + 1))
        self.pieces = list(range(len(plan["tray"])))
        names = [f"car {k}" for k in self.cars] + [f"piece {k}" for k in self.pieces]
        self.q = {name: m.joint(name).qposadr[0] for name in names}
        self.v = {name: m.joint(name).dofadr[0] for name in names}
        self.lever_q = m.joint("lever").qposadr[0]
        self.car_motors = [m.actuator(f"motor {k}").id for k in self.cars]
        # for every contact shape: -2 the robot, -1 the rest, 0 the engine, 1 to 3 a car, 100 and more a piece
        self.owner = np.full(m.ngeom, -1)
        for g in range(m.ngeom):
            body = m.body(m.geom_bodyid[g]).name
            if body.startswith("robot/"):
                self.owner[g] = -2
            elif body.startswith(("car ", "ball ")):
                self.owner[g] = int(body.split()[1])
            elif body.startswith("piece "):
                self.owner[g] = 100 + int(body[6:])
            elif m.geom(g).name == "engine":
                self.owner[g] = 0
        self.robot = Robot(self)
        for at, value in zip(self.arm_q, self.robot.joints):
            self.data.qpos[at] = value
        self.data.qpos[self.finger_q] = 0.04
        self.command(self.robot.joints, self.robot.fingers)
        self.seated = {k: Held(0.10, 0.10) for k in self.pieces}
        self.cell_of = {}
        self.lever = Held(0.02, 0.0)
        self.meets = {}  # a pair that touches: Held
        self.still = {k: Held(STRANDED_S, 0.0) for k in self.cars}
        self.off = {k: Held(0.05, 0.05) for k in self.cars}
        self.pushed = {k: Held(0.03, 0.10) for k in self.cars}
        self.on_car, self.on_track = dict.fromkeys(self.cars, 0.0), 0.0  # s, how long the robot has touched each car in this round, and the track while the cars ran
        self.watched, self.shift = 0.0, dict.fromkeys(self.cars, 0.0)  # s that are left after the last touch, and m that each car gained or lost in such times
        self.last_piece = -1
        self.was = {}  # where each car was at the last look
        self.told = set()  # what the robot did that ends a round. Each one is told once
        self.train_rests = Held(REST_S, 0.0)
        self.arrival = {}
        self.touch = -1  # what the robot touches: -1 nothing, 1 to 3 a car, 100 and more a piece of track. For the recording
        self.rows, self.looks = [], 0
        mujoco.mj_forward(self.model, self.data)

    # what the skills and the plans read

    def command(self, joints, fingers):
        self.data.ctrl[self.motors] = [*joints, fingers]

    def pose_of(self, name):
        """The true place of a piece or a car: x, y, z of its origin, and its heading."""
        at = self.q[name]
        x, y, z, w, a, b, c = self.data.qpos[at:at + 7]
        return float(x), float(y), float(z), math.atan2(2 * (w * c + a * b), 1 - 2 * (b * b + c * c))

    def tilt_of(self, name):
        a, b = self.data.qpos[self.q[name] + 4:self.q[name] + 6]
        return math.acos(max(-1.0, min(1.0, 1 - 2 * (a * a + b * b))))

    def speed_of(self, name):
        return float(np.linalg.norm(self.data.qvel[self.v[name]:self.v[name] + 3]))

    def lever_at(self):
        return float(self.data.qpos[self.lever_q])

    def start(self):
        """The start as plain numbers, rounded to 1 mm."""
        out = {key: self.plan[key] for key in ("exit_row", "starts", "rocks", "stock")}
        out["tray"] = [[kind, round(x, 3), round(y, 3), round(angle, 2)] for kind, x, y, angle in self.plan["tray"]]
        return out

    # one control step

    def step(self):
        self.robot.advance()
        for _ in range(round(CONTROL_S / LOOK_S)):
            if not self.game.over:
                self.look()
            self.looks += 1
            if self.looks % 5 == 1 or self.game.over:
                self.rows.append(self.row())
            if self.game.over:
                break
        if self.data.warning.number.sum():
            raise RuntimeError("MuJoCo warns that the physics became unstable")

    def look(self):
        """Lets LOOK_S pass, and looks what happened. While the cars run, it feels for the hand in every step of the physics, so that no tap falls between two looks."""
        steps = round(LOOK_S / scene.STEP_S)
        if self.game.running:
            for _ in range(steps):
                mujoco.mj_step(self.model, self.data)
                self.feel(scene.STEP_S, self.touching())
        else:
            mujoco.mj_step(self.model, self.data, nstep=steps)
            self.feel(LOOK_S, self.touching())
        self.game.tick(LOOK_S)
        self.detect(LOOK_S)

    def feel(self, dt, pairs):
        """Adds up how long the robot touches things. Nothing is forgotten when it lets go, so many short taps count like a long touch."""
        mine = {b for a, b in pairs if a == -2}
        for k in mine & self.on_car.keys():
            self.on_car[k] += dt
        if self.game.running:
            if (track := [b - 100 for b in mine if b >= 100]):
                self.on_track += dt
                self.last_piece = self.last_piece if self.on_track > TOUCHED_S else min(track)
            if mine:
                self.watched = AFTER_S

    def hands(self, dt):
        """What the robot did to the cars and to the track, for the rule `hands_off`."""
        game = self.game
        found = [("car_touched", "car", k) for k, s in self.on_car.items() if s > TOUCHED_S - 1e-9]
        if self.on_track > TOUCHED_S - 1e-9:
            found.append(("track_touched_while_running", "piece", self.last_piece))
        for k, start in enumerate(self.plan["starts"], 1):
            x, y, _, angle = self.pose_of(f"car {k}")
            if not game.running:
                if self.pushed[k].step(dt, math.dist((x, y), lay.start_at(start)[:2]) > PUSHED) == "began":
                    found.append(("car_pushed", "car", k))
            elif self.watched > 0 and k in self.was and k not in game.train:
                self.shift[k] += (x - self.was[k][0]) * math.cos(angle) + (y - self.was[k][1]) * math.sin(angle) - lay.SPEED * dt
                if abs(self.shift[k]) > SHIFTED:
                    found.append(("car_pushed", "car", k))
            self.was[k] = x, y
        self.watched = max(0.0, self.watched - dt)
        for event, word, number in found:
            if (event, number) not in self.told:
                self.told.add((event, number))
                game.happen(event, **{word: number})

    def touching(self):
        """Who touches whom, as pairs of the numbers in `owner`."""
        if not self.data.ncon:
            return set()
        contact = self.data.contact
        pairs = np.sort(self.owner[contact.geom[contact.dist < TOUCH]], axis=1)
        return {(int(a), int(b)) for a, b in pairs if a != b and b >= 0}

    def detect(self, dt):
        game, pairs = self.game, self.touching()
        if self.lever.step(dt, self.lever_at() > scene.LEVER_ON) == "began":
            game.happen("dispatched")
            self.data.ctrl[self.car_motors] = lay.SPEED
        if game.running and (loose := self.loose()):  # also later: nothing may be thrown in front of a car
            game.happen("loose_piece", piece=loose[0])
        held = {b - 100 for a, b in pairs if a == -2 and b >= 100}
        self.touch = max((b for a, b in pairs if a == -2), default=-1)
        if self.looks % 2 == 0:
            self.look_at_pieces(2 * dt, held)
        if game.over:
            return
        self.hands(dt)
        pairs = {pair for pair in pairs if 0 <= pair[0] and pair[1] < 100}  # cars, and the engine
        for pair in set(self.meets) | pairs:
            if self.meets.setdefault(pair, Held(0.03, 0.10)).step(dt, pair in pairs) == "began":
                self.met(*pair)
        if game.running:
            for k in self.cars:
                name = f"car {k}"
                if game.over:
                    break
                if self.off[k].step(dt, off_track(self.pose_of(name)[2], self.tilt_of(name), lay.TOP + lay.CAR_UP + lay.CAR[2])) == "began":
                    game.happen("car_derailed", car=k)
                elif k not in game.train and self.still[k].step(dt, self.speed_of(name) < STILL) == "began":
                    game.happen("car_stranded", car=k)
            if self.train_rests.step(dt, len(game.train) == lay.CARS and all(self.speed_of(f"car {k}") < STILL for k in self.cars)) == "began":
                game.happen("train_at_rest")

    def loose(self):
        """The pieces that lie on or above the board, but not in a cell. They could hold up a car."""
        low_x, high_x, low_y, high_y = scene.BOARD
        out = []
        for k in self.pieces:
            x, y, *_ = self.pose_of(f"piece {k}")
            if k not in self.cell_of and low_x - 0.03 < x < high_x + 0.03 and low_y - 0.03 < y < high_y + 0.03:
                out.append(k)
        return out

    def met(self, a, b):
        """A car touches another one or the engine, for the first time or again after a while."""
        game, train = self.game, [0, *self.game.train]
        if not game.running or a in train and b in train:  # parts of the train that bounce and meet again change nothing
            return
        if train[-1] in (a, b):
            car = b if a == train[-1] else a
            self.arrival[car] = game.seconds
            game.happen("coupled", car=car)
        else:
            game.happen("cars_collided", cars=[a, b])

    def look_at_pieces(self, dt, held):
        """A piece counts as laid once it lies in a cell, flat and square, and the robot has let go of it."""
        before = dict(self.cell_of)
        for k in self.pieces:
            x, y, z, angle = self.pose_of(f"piece {k}")
            row, column = (x - lay.CORNER[0]) / lay.PITCH - 0.5, (lay.CORNER[1] - y) / lay.PITCH - 0.5
            cell = (round(column), round(row))
            turn = quarter(angle - lay.heading_of(0), SQUARE)
            lies = (k not in held and 0 <= cell[0] < COLUMNS and 0 <= cell[1] < ROWS and turn is not None and abs(z - lay.BED) < 0.0012
                    and max(abs(row - cell[1]), abs(column - cell[0])) * lay.PITCH < SEATED)
            change = self.seated[k].step(dt, lies)
            if change == "began":
                self.cell_of[k] = (cell, turn)
                self.game.happen("piece_laid", piece=self.plan["tray"][k][0], cell=list(cell), turn=turn)
            elif change == "ended":
                cell, _ = self.cell_of.pop(k)
                self.game.happen("piece_lifted", piece=self.plan["tray"][k][0], cell=list(cell))
        if self.cell_of != before:
            layout = {cell: (self.plan["tray"][k][0], turn) for k, (cell, turn) in self.cell_of.items()}
            for car, length in enumerate(ways(layout, self.plan["starts"], self.plan["exit_row"]), 1):
                if length is not None:
                    self.game.happen("car_linked", car=car)

    def row(self):
        """What the recording keeps, 20 times a second."""
        d = self.data
        return self.game.seconds, d.qpos.copy(), d.ctrl.copy(), self.robot.doing, len(self.game.train), self.game.running, self.touch
