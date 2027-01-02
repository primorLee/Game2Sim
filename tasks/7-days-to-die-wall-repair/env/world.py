"""The yard made of plain shapes, the detectors, and the jobs that all plans share.

Only this file and env/robot.py touch the simulator. Everything moves by force and contact, and no rule moves anything.
The wood of a repair is a panel that the robot sets onto the ledge under a hole and drives flat against the wall with the hammer. It stays there.
"""

import math

import mujoco
import numpy as np

from env import arm, robot
from env.detect import Held, Strikes
from env.layout import (AHEAD, BACK, CELL, CELLS, CLEAT, CLEAT_OFF, CLIPS, HOLD, HOME_Y, LEDGE, LEDGE_DEEP, OFF_WALL, PANEL, PANEL_HIGH, ROWS, SET_Y, SHELF, SNAP, SHELF_FAR, SHELF_HALF, WALL_Y, YARD,
                        block_stand, layout, shelf_place, stakes, store_stand)
from env.robot import DECK, SLOTS, STAND_HIGH, STEP
from env.rules import Game
from env.solids import SOLIDS

SOUTH, EAST = -math.pi / 2, 0.0
MAST = (-0.32, 0.0, 1.62)  # m, where the mast of the camera stands behind the base, out of reach of the arm, and the height of the camera


class Over(Exception):
    pass


def shapes(lay, look=""):
    """What can be touched in the yard. `look` is what is drawn of a panel."""
    west, east, _, north = YARD
    out, low, high, wood = [], LEDGE, LEDGE + 2 * PANEL[2], 'rgba=".45 .3 .18 1"'
    box = lambda name, x0, x1, z0, z1: out.append(f'<geom name="{name}" type="box" size="{(x1 - x0) / 2:.5f} .011 {(z1 - z0) / 2:.5f}" pos="{(x0 + x1) / 2:.5f} {north + .011} {(z0 + z1) / 2:.5f}" {wood}/>')
    edge, half = west - .4, CELLS * CELL / 2
    for n, k in enumerate(lay["damaged"]):  # the boards of the wall, with a hole in every damaged block
        x = lay["modules"][k]
        box(f"wall{n}", edge, x - half, 0, 1.75)
        box(f"under{n}", x - half, x + half, 0, low)
        box(f"over{n}", x - half, x + half, high, 1.75)
        for c, span in enumerate(lay["holes"][n]):
            a = x - half + c * CELL
            for part, (z0, z1) in enumerate(((low, span[0]), (span[1], high)) if span else ((low, high),)):
                if z1 - z0 > .002:
                    box(f"rim{n}_{c}_{part}", a, a + CELL, z0, z1)
        edge = x + half
        out.append(ledge(n, x))
    box("wall", edge, east + .4, 0, 1.75)
    for a, b, thick in stakes(lay):
        out.append(f'<geom type="capsule" size="{thick}" fromto="{" ".join(map(str, (*a, *b)))}" rgba=".4 .3 .2 1"/>')
    sx, sy = lay["store"]
    out.append(f'<geom name="store" type="box" size="{SHELF_HALF[0]} {SHELF_HALF[1]} {SHELF / 2}" pos="{sx} {sy} {SHELF / 2}" rgba=".4 .3 .2 1"/>')
    for k, s in enumerate(SOLIDS):  # the house, the sides of the yard, and the things in it
        size = " ".join(map(str, s["size"]))
        where = f'fromto="{" ".join(map(str, s["ends"]))}"' if "ends" in s else f'pos="{" ".join(map(str, s["pos"]))}" xyaxes="{" ".join(map(str, s["axes"]))}"'
        out.append(f'<geom name="yard{k}" type="{s["kind"]}" size="{size}" {where} rgba=".35 .3 .25 1"/>')
    for row in range(len(ROWS)):
        out.append(robot.panel(f"wood{row}", *shelf_place(lay, row), SHELF, SOUTH, look))
    return "".join(out)


CLIP = (0.006, 0.010, 0.003, 2000.0, 0.008)  # m, m, m, N/m, m: radius and half the length of a clip, how far a panel lifts it, its spring, and how far the spring is drawn at rest
SLIDE = 'friction=".4 .005 .0001" priority="2"'  # wood on steel
PLAY = 0.018  # m, how far a panel may stand from the middle of its ledge, along the wall
HOME = 0.0015  # m, a panel this close to the wall is under its clips, which then hold it there


def ledge(n, x):
    """Under the hole of a damaged block: a beam with a steel plate on it, a wall at each end, and two sprung clips over the place of a panel that closes the hole."""
    a, b, c = PANEL
    steel, deep = 'rgba=".4 .4 .43 1"', LEDGE_DEEP / 2
    radius, half, lift, spring, drawn = CLIP
    out = [f'<geom name="ledge{n}" type="box" size="{a + PLAY + .006} {deep} .03" pos="{x} {WALL_Y - deep} {LEDGE - .035}" rgba=".5 .35 .2 1"/>',
           f'<geom name="plate{n}" type="box" size="{a + PLAY + .006} {deep} .0025" pos="{x} {WALL_Y - deep} {LEDGE - .0025}" {steel} {SLIDE}/>']
    for end in (-1, 1):
        out.append(f'<geom type="box" size=".003 {deep} .012" pos="{x + end * (a + PLAY + .003)} {WALL_Y - deep} {LEDGE + .012}" {steel} {SLIDE}/>')
    clips = "".join(f'<geom type="capsule" size="{radius} {half}" pos="{end * CLIPS} 0 0" euler="0 1.5708 0" mass=".03" {steel} {SLIDE}/>' for end in (-1, 1))
    out.append(f'<body name="clip{n}" pos="{x} {HOME_Y - b - SNAP} {LEDGE + 2 * c + radius - lift}"><joint name="clip{n}" type="slide" axis="0 0 1" limited="true" range="0 .012" solreflimit=".004 1" '
               f'stiffness="{spring}" springref="{-drawn}" damping="8"/>{clips}</body>')
    return "".join(out)


def overview(eye=(-1.0, -3.7, 4.7), at=(0.0, 2.3, 0.5)):
    """A camera over the roof of the house that sees the whole yard. A model gets its picture."""
    eye, at = np.array(eye), np.array(at)
    ahead = (at - eye) / np.linalg.norm(at - eye)
    right = np.cross(ahead, [0, 0, 1])
    right /= np.linalg.norm(right)
    up = np.cross(right, ahead)
    return f'<camera name="yard" pos="{eye[0]} {eye[1]} {eye[2]}" xyaxes="{right[0]:.5f} {right[1]:.5f} {right[2]:.5f} {up[0]:.5f} {up[1]:.5f} {up[2]:.5f}" fovy="50"/>'


def mast():
    x, y, z = MAST
    return (f'<geom name="mast" type="capsule" size=".015" fromto="{x} {y} .40 {x} {y} {z - .05}" mass="1.0" rgba=".1 .1 .1 1"/>'
            f'<geom name="masthead" type="box" size=".028 .06 .022" pos="{x + .02} {y} {z}" euler="0 .55 0" mass=".4" rgba=".1 .1 .1 1"/>'
            f'<camera name="head" pos="{x + .05} {y} {z - .01}" xyaxes="0 -1 0 .52 0 .85" fovy="75"/>')


class World(robot.Robot):
    def __init__(self, seed, off=(), moon_seconds=None, limit=900.0, on_frame=None, look=False):
        self.lay = layout(seed)
        hx, hy, hz = robot.HOLDER
        sx, sy = self.lay["start"]
        if look:
            from env import real  # here and not at the top, so that a trial without pictures needs none of it
            seen, drawn, files = real.look_parts()
        else:
            seen, drawn, files = "", {"hammer": "", "panel": ""}, {}
        text = robot.xml(overview() + shapes(self.lay, drawn["panel"]) + robot.hammer(sx + hx, sy + hy, hz + .002, look=drawn["hammer"]), self.lay["start"], look,
                         '<camera name="hand" pos=".075 0 .02" xyaxes="0 1 0 .982 0 -.186" fovy="70"/>', mast(), seen, MAST)
        model = mujoco.MjModel.from_xml_string(text, arm.meshes(text) | files)
        if look:
            real.fill(model)
        super().__init__(mujoco, model, mujoco.MjData(model), self.lay["start"], self.after)
        self.game = Game(self.lay["missing"], off, moon_seconds)
        self.limit, self.on_frame = limit, on_frame
        m = self.m
        self.base, self.hammer, self.head = m.body("base").id, m.body("hammer").id, m.geom("head").id
        self.ledge = {m.geom(f"{part}{n}").id: n for part in ("ledge", "plate") for n in range(len(self.lay["damaged"]))}
        self.spots = [self.lay["modules"][k] for k in self.lay["damaged"]]
        self.wood = [m.body(f"wood{k}").id for k in range(len(ROWS))]
        self.wood_geom = {m.geom(f"{part}wood{k}").id: k for part in ("", "cleat") for k in range(len(ROWS))}
        self.palm, self.pushed = {g for g in range(m.ngeom) if m.body(m.geom_bodyid[g]).name in ("hand", "link7", "link6")}, 0  # steps in which the hand itself, and not the hammer, touches a panel on a ledge
        self.pads = {m.geom("left").id, m.geom("right").id}
        self.body_of = m.geom_bodyid.tolist()
        self.mine = {b for b in range(m.nbody) if m.body_rootid[b] == self.base}
        self.yard = {0, *(m.body(f"clip{n}").id for n in range(len(self.lay["damaged"])))}  # what stands in the yard and is not to be touched by the robot itself
        self.strikes = {n: Strikes(robot.LEAST) for n in range(len(self.lay["damaged"]))}
        self.lying, self.laid, self.driven = ([Held(0.3, 0.1) for _ in self.wood] for _ in range(3))
        self.slot_of, self.ledge_of, self.taken = {}, {}, 0  # panel to its place on the robot, panel to the ledge it stands on, and how many left the store
        self.before = None
        self.bumps = self.own = 0
        self.start = {"wood": [self.d.xpos[b].round(3).tolist() for b in self.wood], "hammer": self.d.xpos[self.hammer].round(3).tolist()}
        self.wait(0.5)

    # --- after every step of physics ------------------------------------------
    def after(self):
        d, body = self.d, self.body_of
        now = d.geom_xpos[self.head].copy()
        toward = 0.0 if self.before is None else (now[1] - self.before[1]) / STEP  # the wall is to the north
        self.before = now
        struck, pinched = set(), set()
        where = [self.on_ledge(d.xpos[b], d.xmat[b]) for b in self.wood]  # for every panel: the ledge it stands on, and how far it is from home
        for a, b in d.contact.geom.tolist():
            for g, h in ((a, b), (b, a)):
                if g == self.head and h in self.ledge:
                    struck.add(self.ledge[h])
                if g == self.head and h in self.wood_geom and where[self.wood_geom[h]]:
                    struck.add(where[self.wood_geom[h]][0])
                if g in self.wood_geom and h in self.pads:
                    pinched.add(self.wood_geom[g])
            one, two = body[a], body[b]
            if one in self.mine and two in self.mine and not {a, b} & self.pads:
                self.own += 1
            elif (one in self.mine) != (two in self.mine) and not {a, b} & self.pads and (one in self.yard or two in self.yard) and self.m.geom(a).name != "floor" and self.m.geom(b).name != "floor":
                self.bumps += 1  # the robot touches the yard
        self.pushed += any(a in self.palm and c in self.wood_geom or c in self.palm and a in self.wood_geom for a, c in d.contact.geom.tolist() if {a, c} & self.palm and any(where[self.wood_geom[g]] for g in (a, c) if g in self.wood_geom))
        turn = d.xmat[self.base].reshape(3, 3)
        for k, b in enumerate(self.wood):
            p = turn.T @ (d.xpos[b] - d.xpos[self.base])
            place = next((s for s, (x, y) in enumerate(SLOTS) if abs(p[0] - x) < .03 and abs(p[1] - y - CLEAT_OFF) < .015 and abs(p[2] - DECK - PANEL[2]) < .012), None)
            change = self.lying[k].step(STEP, place is not None and k not in pinched)
            if change == "began":
                self.slot_of[k] = place
                self.game.happen("loaded", panel=k)
            elif change == "ended":
                self.slot_of.pop(k, None)
                self.game.happen("left_the_robot", panel=k)
            change = self.laid[k].step(STEP, where[k] is not None and k not in pinched)
            if change == "began":
                self.ledge_of[k] = where[k][0]
                self.game.happen("laid", panel=k, block=where[k][0])
            elif change == "ended":
                self.game.happen("fell_out", panel=k, block=self.ledge_of.pop(k))
            change = self.driven[k].step(STEP, k in self.ledge_of and where[k] is not None and where[k][1] < HOME)
            if change == "began":
                self.game.happen("driven_home", panel=k, block=self.ledge_of[k])
            elif change == "ended" and k in self.ledge_of:
                self.game.happen("came_loose", panel=k, block=self.ledge_of[k])
        for n, strikes in self.strikes.items():
            if strikes.step(STEP, n in struck, toward):
                self.game.happen("blow", block=n)
        self.game.tick(STEP)
        if self.game.over:
            raise Over

    def on_ledge(self, p, turn):
        """The ledge on which a panel at this place stands, upright or leaning on the clips, and how far it is from home. None if it stands on no ledge."""
        if abs(p[2] - PANEL_HIGH) > .012 or not SET_Y - .025 < p[1] < HOME_Y + .006 or turn[8] < .93:
            return None
        return next(((n, HOME_Y - p[1]) for n, x in enumerate(self.spots) if abs(p[0] - x) < PLAY + .004), None)

    def step(self):
        super().step()
        if self.seconds > self.limit:
            raise Over
        if self.on_frame:
            self.on_frame(self)

    # --- the jobs, for plans that know where everything is ---------------------
    def dock(self, stand, before, heading):
        """Drives to the point before a place, turns there, and slides in without turning."""
        self.undock()
        self.drive(*before, heading)
        self.glide({"x": stand[0] - self.origin[0], "y": stand[1] - self.origin[1]}, robot.SPEED, robot.ACCEL)
        self.docked = before

    def undock(self):
        before = getattr(self, "docked", None)
        if before:
            self.glide({"x": before[0] - self.origin[0], "y": before[1] - self.origin[1]}, robot.SPEED, robot.ACCEL)
            self.docked = None

    def free_slot(self):
        return next(s for s in range(len(SLOTS)) if s not in self.slot_of.values())

    def fetch(self, count):
        """Goes to the store and lifts this many panels onto the robot. The hammer waits in its holder."""
        if count < 1:
            return
        self.job = "fetch"
        self.dock(*store_stand(self.lay), SOUTH)
        for _ in range(count):
            if self.taken >= len(ROWS):
                break
            slot = SLOTS[self.free_slot()]
            self.pick(SHELF_FAR, ROWS[self.taken], SHELF + PANEL[2] + HOLD, robot.along(slot[1]))
            self.taken += 1
            self.place(*slot, STAND_HIGH)
        self.home()
        self.undock()

    def repair(self, k):
        """Sets a panel from the robot onto the ledge of damaged block number k, and strikes it with the hammer until the block is whole.

        Without a panel on the robot, it strikes the bare ledge.
        """
        self.job = "repair"
        stand, before = block_stand(self.lay, k)
        self.undock()
        self.drive(*before, EAST)
        panel = max(self.slot_of, key=self.slot_of.get, default=None)  # the outer ones first
        if panel is not None:
            slot = SLOTS[self.slot_of[panel]]
            self.pick(*slot, STAND_HIGH, robot.along(slot[1]))
            self.home()
        self.glide({"x": stand[0] + AHEAD - self.origin[0], "y": stand[1] - self.origin[1]}, robot.SPEED, robot.ACCEL)
        self.docked = before
        if panel is not None:
            self.place(BACK - AHEAD, OFF_WALL - (WALL_Y - SET_Y) - CLEAT_OFF, PANEL_HIGH + HOLD)
            self.home()
        self.glide({"x": stand[0] - self.origin[0]}, robot.SPEED, robot.ACCEL)
        self.take_hammer()
        thick = CLEAT_OFF + CLEAT[1]
        face, last, high = (SET_Y - thick, HOME_Y - thick, PANEL_HIGH) if panel is not None else (WALL_Y - LEDGE_DEEP, WALL_Y - LEDGE_DEEP, LEDGE - .035)
        first, home = (robot.meet(OFF_WALL - (WALL_Y - y)) for y in (face, last))  # where the head meets the cleat before and after it is driven home
        self.ready(first, high)
        self.wait(0.2)
        for blow in range(4):
            if self.game.missing[k] == 0 and (panel is None or k in self.game.home):
                break
            self.blow(first if blow == 0 else home, home, panel is None)  # the first blow drives the panel home
            self.wait(0.3)
        self.stow_hammer()
