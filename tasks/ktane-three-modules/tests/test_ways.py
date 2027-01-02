"""Whether the robot can go everywhere this task sends it, without a joint that has to turn too fast or runs into its end, and without touching anything on the way.

Nothing falls or pushes here: only the targets of the joints are worked out, step by step, as in a trial. The turntable and the cutters follow the hand as if they were stuck to it.

`ways` goes through every kind of movement once: the turns of the bomb, both lookouts, the cutters, a cut at each of the six places for a wire, the button, each of the four keys, and all
four at once. `chain` does 15 things in a random order, and often without a look in between. The joints keep what the thing before has left them. An arm that winds up a little more with
every press fails here, and does not in `ways`.

The tests take one level of each. Many levels take some minutes for each robot:    python tests/test_ways.py 100 180 [--chains]
"""

import math
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from env import layout as lay
from env.manual import KEYS
from env.rules import Game

try:
    import mujoco
    import numpy as np

    from env import arms
    from env.robot import CONTROL_S, FINGER, HOLD, OPEN, RobotFailed
    from env.world import World

    READY = arms.downloaded(arms.this_robot())
except ImportError:
    READY = False

FAST, MIDWAY = 0.951, 5.0  # of a speed limit, and mm on the way. At the end of each way, follow() itself asks for 1
ROOM, TURNING_ROOM = 0.12, 0.096  # rad from the end of a joint. The second one is for the turns of the bomb: there the hand passes close in front of the arm. It is 0.01 less than the least that any place of the table gives, which is 0.106 for the TidyBot
EDGE = 0.03  # the smallest singular value on the straight ways. From here on, the solver would damp more, and the hand would come late
SAME = 0.02  # rad, how far the joints at the lookout may be from the first time
APART = 0.005  # m, so much air has to stay around the arm, the hand, and the cutters on the ways through the air, and around the bomb while it is turned
FINE = 0.008  # m. Where a part moves farther than this in one control step, the check looks between as well
WOUND = math.pi  # rad, so far may a joint without an end be from where it was at the first look


class Bare:
    """A level without physics. What the hand holds or pushes comes along."""

    def __init__(self, seed):
        self.plan = lay.layout_of(seed)
        self.level = World(self.plan, Game(self.plan["bomb"]))
        self.robot, self.drive, self.data, self.model = self.level.robot, self.level.drive, self.level.data, self.level.model
        if self.robot.away:
            self.robot.away = False  # it stands where it parks
            self.drive.set_base(self.data, *self.drive.stand[:2], 0.0)
        self.held, self.through_air, self.swing = None, False, self.robot.swing
        at = self.level.q["cutters"]
        self.seat = self.data.qpos[at : at + 7].copy()
        self.robot.swing = self.marked_swing
        touching = (self.level.owner == 1) | (self.level.owner == 2)
        self.model.geom_margin[touching] = np.maximum(self.model.geom_margin[touching], APART)
        self.mine = touching
        hand = self.level.wrist
        self.in_hand = np.array([self.belongs(int(body), hand) for body in self.model.geom_bodyid])
        self.gripping = self.in_hand & (np.asarray(self.model.geom_bodyid) != hand)  # the fingers and, in the 2F-85, the links that move them. Not the palm, and not the camera
        self.handle = np.array([self.model.geom(g).name.startswith("handle") for g in range(self.model.ngeom)])
        self.follow_the_hand()

    def belongs(self, body, hand):
        while body and body != hand:
            body = int(self.model.body_parentid[body])
        return body == hand

    def marked_swing(self, goal):
        self.through_air = True
        yield from self.swing(goal)
        self.through_air = False

    def follow_the_hand(self):
        robot, drive, data, model, level = self.robot, self.drive, self.data, self.model, self.level
        data.qpos[drive.q] = drive.joints
        holds = robot.doing == "carrying" or self.held is not None and robot.fingers != OPEN  # from the grip until the fingers open again
        half = HOLD if holds else min(max(drive.half, 0.0), drive.hand.widest)
        if drive.hand.own:
            data.qpos[drive.hand_q] = half
        else:
            for at, share in drive.links.items():
                data.qpos[at] = share * float(np.interp(half, arms.HALF[::-1], arms.DRIVER[::-1]))
        (x, y, _), (a, b, c), quarter = self.plan["table"], robot.place, math.pi / 2
        if robot.doing == "turning the bomb" and c < 0.05 and abs(math.hypot(a - x, b - y) - lay.POST_R) < 0.02:
            touch = (lay.POST_THICK + FINGER) / lay.POST_R
            ahead = (math.atan2(b - y, a - x) - level.yaw() - quarter / 2) % quarter  # from the post on the left of the fingers to their middle
            if ahead < touch:
                data.qpos[level.q["turntable"]] -= touch - ahead
        mujoco.mj_kinematics(model, data)
        hand, place = data.xmat[level.wrist].reshape(3, 3), data.xpos[level.wrist]
        if holds:
            tool, at = data.body("cutters"), level.q["cutters"]
            if self.held is None:
                self.held = hand.T @ (tool.xpos - place), hand.T @ tool.xmat.reshape(3, 3)
            data.qpos[at : at + 3] = place + hand @ self.held[0]
            mujoco.mju_mat2Quat(data.qpos[at + 3 : at + 7], (hand @ self.held[1]).ravel())
            mujoco.mj_kinematics(model, data)
        elif self.held is not None:
            self.held = None
            data.qpos[level.q["cutters"] :][:7] = self.seat  # the hand lets go a few millimeters above the seat, and they drop into it
            mujoco.mj_kinematics(model, data)

    def play(self, skill):
        """Goes through a skill, and yields after every control step."""
        for step, _ in enumerate(skill()):
            if step > 6000:
                raise RobotFailed("it goes on for more than two minutes")
            self.drive.step(self.data, self.robot.place, self.robot.turn, self.robot.fingers)
            self.follow_the_hand()
            yield

    def near(self):
        """What the arm, the hand, or the cutters in it touch, or come close to, as names of shapes. On a way through the air, and while the bomb is turned, this is everything but the fingers on
        the posts of the turntable, and the hand on the handles of the cutters while it holds them. On the last straight way to a thing, it is what would count as a bump in a trial."""
        mujoco.mj_collision(self.model, self.data)
        contact = self.data.contact
        solid = contact.geom.min(axis=1) >= 0
        pairs, far = contact.geom[solid], contact.dist[solid]
        level, owner = self.level, self.level.owner[pairs]
        moving = owner == 1 if self.held is None else self.mine[pairs]  # cutters that stand in their stand do not move
        tool = (owner == 2).any(axis=1) & (owner == 1).any(axis=1)
        reason = (owner == 2).all(axis=1) | self.in_hand[pairs].all(axis=1) | (owner == 1).all(axis=1) & (far > 0.0)  # the parts of the hand lie close together, and so do neighbors in the arm
        reason |= (level.pushed[pairs] & level.fingers[pairs[:, ::-1]]).any(axis=1)
        fingers_on_tool = tool & self.gripping[pairs].any(axis=1)
        grip = fingers_on_tool | tool & self.in_hand[pairs].any(axis=1) & self.handle[pairs].any(axis=1) & (far > 0.0)  # with the fingers on the handles, the palm stays 2 to 4 mm above them
        name = lambda g: self.model.geom(g).name or self.model.body(self.model.geom_bodyid[g]).name
        if self.through_air or self.robot.doing == "turning the bomb":
            found = moving.any(axis=1) & ~reason & ~(grip & (self.held is not None))
            return [f"{name(a)} and {name(b)}" for a, b in pairs[found]]
        touch = far < 0.0005
        return level.without_reason(pairs[touch]) + [f"{name(a)} and {name(b)}" for a, b in pairs[touch & tool & ~fingers_on_tool]]

    def near_since(self, before):
        """The same for the whole step since the angles `before`. Where something moved farther than FINE in it, the places between are looked at too."""
        now, there = self.data.qpos.copy(), self.data.geom_xpos[self.mine].copy()
        found = self.near()
        self.data.qpos[:] = before
        mujoco.mj_kinematics(self.model, self.data)
        parts = math.ceil(float(np.linalg.norm(self.data.geom_xpos[self.mine] - there, axis=1).max()) / FINE)
        for k in range(1, parts):
            self.data.qpos[:] = before + k / parts * (now - before)
            mujoco.mj_kinematics(self.model, self.data)
            found += self.near()
        self.data.qpos[:] = now
        mujoco.mj_kinematics(self.model, self.data)
        return found


def ways(seed):
    """Yields (what, seconds, the largest share of a speed limit, how far the solver was off in mm, what went wrong) for each skill."""
    bare = Bare(seed)
    robot, drive, plan = bare.robot, bare.drive, bare.plan
    u, v = lay.CELLS[plan["cells"]["wires"]]
    everything = [("look", robot.look)]
    for quarters in (*lay.SIDES.values(), 4):
        everything += [(f"turn to {quarters}", lambda quarters=quarters: robot.turn_bomb(quarters)), ("look at the side", robot.look_side)]
    everything += [("look", robot.look), ("take the cutters", robot.take_cutters)]
    everything += [(f"cut at place {slot}", lambda slot=slot: robot.cut_at(u + lay.wire_u(slot), v)) for slot in range(6)]
    everything += [("put the cutters back", robot.put_cutters), ("look", robot.look), ("button", robot.press_button), ("look", robot.look)]
    for key in range(1, KEYS + 1):
        everything += [(f"key {key}", lambda key=key: robot.press_key(key)), ("look", robot.look)]
    everything += [("all four keys", robot.press_all_keys), ("look", robot.look)]
    for what, skill in everything:
        drive.fastest[:], drive.missed, steps, wrong = 0.0, 0.0, 0, ""
        try:
            for _ in bare.play(skill):
                steps += 1
        except RobotFailed as fault:
            wrong = str(fault)
        yield what, steps * CONTROL_S, float(drive.fastest.max()), 1000 * drive.missed, wrong


def things_to_do(seed, robot, plan, many):
    """A random order of everything that a player can do. Seven times out of ten the arm goes back to the lookout before the next thing, and otherwise straight on."""
    dice, turns = random.Random(f"chain-{seed}"), 0
    u, v = lay.CELLS[plan["cells"]["wires"]]
    cut = lambda: lambda slot=dice.randrange(6): robot.cut_at(u + lay.wire_u(slot), v)
    yield "look", robot.look
    everything = ["sides", "cutters", *dice.choices(("button", "hold", "key", "key", "all keys", "cutters", "sides"), k=many - 2)]  # a turn of the bomb and a cut are in every chain
    dice.shuffle(everything)
    for what in everything:
        if what == "button":
            yield "button", robot.press_button
        elif what == "hold":
            waited = iter(range(150))
            yield "hold the button for 3 s", lambda: robot.hold_button(lambda: next(waited, None) is None)
        elif what == "key":
            yield "key", lambda key=dice.randint(1, KEYS): robot.press_key(key)
        elif what == "all keys":
            yield "all four keys", robot.press_all_keys
        elif what == "cutters":
            yield "take the cutters", robot.take_cutters
            for _ in range(dice.randint(1, 2)):
                if dice.random() < 0.5:
                    yield "look with the cutters", robot.look
                yield "cut", cut()
            if dice.random() < 0.5:
                yield "look with the cutters", robot.look
            yield "put the cutters back", robot.put_cutters
        else:
            for quarters in dice.choice((tuple(lay.SIDES.values()), (lay.SIDES["right"],), (lay.SIDES["top"],))):
                yield "turn the bomb", lambda to=4 * turns + quarters: robot.turn_bomb(to)
                yield "look at the side", robot.look_side
            turns += 1
            yield "turn the bomb", lambda to=4 * turns: robot.turn_bomb(to)
        if dice.random() < 0.7:
            yield "look", robot.look


def chain(seed, many=15):
    """A random order of things to do, with the joints going on from each to the next. Returns what was measured, and everything that went wrong."""
    bare = Bare(seed)
    robot, drive, wrong, first = bare.robot, bare.drive, [], None
    out = {"seed": seed, "seconds": 0.0, "fast": 0.0, "off_mm": 0.0, "room": np.inf, "turning_room": np.inf, "singular": np.inf, "home": 0.0, "turned": 0.0, "near": {}, "did": 0}
    for what, skill in things_to_do(seed, robot, bare.plan, many):
        drive.fastest[:], drive.missed = 0.0, 0.0
        turning = what in ("turn the bomb", "look at the side")
        kind = "turning_room" if turning else "room"
        try:
            before = bare.data.qpos.copy()
            for _ in bare.play(skill):
                out["seconds"] += CONTROL_S
                out[kind] = min(out[kind], float(np.minimum(drive.joints - drive.low, drive.high - drive.joints).min()))
                for name in bare.near_since(before):
                    out["near"].setdefault(f"{what}: {name}" + " in the air" * bare.through_air, [0, robot.place.round(3).tolist()])[0] += 1
                before = bare.data.qpos.copy()
                if not bare.through_air:
                    out["singular"] = min(out["singular"], float(np.linalg.svd(drive.jac[:, drive.own_v], compute_uv=False)[-1]))
        except RobotFailed as fault:
            wrong.append(f"{what}: {fault}")
        out["fast"], out["off_mm"], out["did"] = max(out["fast"], float(drive.fastest.max())), max(out["off_mm"], 1000 * drive.missed), out["did"] + 1
        if what == "look":
            first = drive.joints.copy() if first is None else first
            apart = drive.joints - first
            out["turned"] = max(out["turned"], float(np.abs(apart).max()))  # a joint without an end may be a whole turn further
            out["home"] = max(out["home"], float(np.abs(np.where(np.isinf(drive.high), np.remainder(apart + math.pi, 2 * math.pi) - math.pi, apart)).max()))
        if wrong:
            break
    for name, bad in {"too fast": out["fast"] > FAST, "off the way": out["off_mm"] > MIDWAY, "a joint near its end": out["room"] < ROOM, "a joint near its end in a turn of the bomb": out["turning_room"] < TURNING_ROOM,
                      "two joints in one line": out["singular"] < EDGE, "another pose at the lookout": out["home"] > SAME, "a joint wound up": out["turned"] > WOUND, "touched something": bool(out["near"])}.items():
        wrong += [name] * bool(bad)
    return out, wrong


@unittest.skipUnless(READY, "needs MuJoCo and the model of the robot")
class Ways(unittest.TestCase):
    def test_one_level(self):
        for what, seconds, fastest, missed, wrong in ways(100):
            with self.subTest(what=what):
                self.assertEqual(wrong, "")
                self.assertLessEqual(fastest, FAST)
                self.assertLess(missed, MIDWAY)
                self.assertLess(seconds, 40)

    def test_any_order(self):
        out, wrong = chain(100)
        self.assertEqual(wrong, [], out)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        unittest.main()
    bad = 0
    for seed in range(int(sys.argv[1]), int(sys.argv[2])):
        if "--chains" in sys.argv:
            out, wrong = chain(seed)
            print({k: round(v, 3) if isinstance(v, float) else v for k, v in out.items()}, *wrong, flush=True)
        else:
            rows = list(ways(seed))
            wrong = [row for row in rows if row[4] or row[2] > FAST or row[3] > MIDWAY]
            print(seed, f"fastest {max(row[2] for row in rows):.3f}, off {max(row[3] for row in rows):.2f} mm", *wrong, flush=True)
        bad += bool(wrong)
    sys.exit(bool(bad))
