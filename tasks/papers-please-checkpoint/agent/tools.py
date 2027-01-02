"""The way in for a model: a camera picture, the numbers the booth shows, and a few tools.

A robot-use agent plays the shift through these tools, as a player plays with the mouse in the game. Each tool
takes time in the simulation, and the shift clock runs while it acts. A tool says what a person would notice,
and never whether a grip holds or where exactly a thing lies.

    look(camera)        the picture of a camera (robot_head, player, or desk_top; 720 x 1280 RGB) and the numbers of
                        the booth: the calendar date, the bulletin (the banned nationality of the day), the shift
                        clock, credits, citations, and how many entrants were processed
    read_passport()     the data page of the passport that lies on the pad (name, nationality, expiry date, number),
                        as a player reads it on the desk. Only when the robot stands at the pad and a passport lies there
    go(place)           slides along the desk to a place: inbound, pad, approve_stamp, stamp_bar, deny_stamp, return
    pull_bar()          at the stamp bar, grips its tab and pulls the bar towards the robot until it stops. Both stamps stand on
                        it, and it starts under a hood, where the hand cannot reach them
    pick()              reaches for the middle of the place in front of the robot, grips, and lifts. Says the finger gap
    place()             lays what the hand holds on the place in front of the robot and opens
    press_stamp()       at the pad, presses the stamp in the hand down on the middle of the pad, and lifts it again
    release()           opens the hand
    wait(seconds)       stands still, at most 30 s

agent/play.py connects any function that gets an observation and returns a tool call.
"""

import math

import numpy as np

from env import detect as D
from env import layout as L

PLACES = ["inbound", "pad", "approve_stamp", "stamp_bar", "deny_stamp", "return"]
CAMERAS = ["robot_head", "player", "desk_top"]
P_DOWN, S_DOWN = -0.0015, 0.016

TOOLS = [
    {"name": "look", "description": "Picture of a camera and the numbers of the booth: date, bulletin, shift clock, credits, citations, processed.",
     "input_schema": {"type": "object", "properties": {"camera": {"type": "string", "enum": CAMERAS}}}},
    {"name": "read_passport", "description": "Read the data page of the passport on the pad. The robot has to stand at the pad.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "go", "description": "Slide along the desk to a place.",
     "input_schema": {"type": "object", "properties": {"place": {"type": "string", "enum": PLACES}}, "required": ["place"]}},
    {"name": "pull_bar", "description": "Standing at stamp_bar: grip the tab of the stamp bar and pull it out from under its hood, towards the robot. Says how far it is out in mm.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "pick", "description": "Grip and lift what lies in the middle of the place in front of the robot. Says the gap of the fingers in mm.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "place", "description": "Lay what the hand holds on the place in front of the robot and open the hand.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "press_stamp", "description": "At the pad: press the stamp in the hand on the passport and lift it again.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "release", "description": "Open the hand.", "input_schema": {"type": "object", "properties": {}}},
    {"name": "wait", "description": "Stand still for some seconds, at most 30.",
     "input_schema": {"type": "object", "properties": {"seconds": {"type": "number"}}, "required": ["seconds"]}},
]

INSTRUCTION = (
    "You are the inspector of a border booth, a wheeled robot with one arm behind a desk. Today is {date}. "
    "The bulletin bans entrants of {banned}, and expired passports must be denied. Each of {n} entrants slides a passport "
    "into the inbound tray. The two stamps stand on a bar under a hood, which you pull out once by its tab. Lay each passport on the pad, read it, press the approve or the deny stamp on it, put the stamp back, "
    "and lay the passport in the return tray. A wrong stamp is a citation; the third one fails the shift. The booth closes after {shift:.0f} s."
)


def place_xy(lay, place):
    if place == "inbound":
        return L.IN_TRAY[0], L.IN_TRAY[1], L.COUNTER_Z + L.TRAY_T
    if place == "return":
        return L.OUT_TRAY[0], L.OUT_TRAY[1], L.COUNTER_Z + L.TRAY_T
    if place == "stamp_bar":
        return L.TARGET_X, L.BAR_Y, L.BAR_TOP
    if place == "pad":
        return L.PAD[0], L.PAD[1], L.COUNTER_Z
    x, y = L.STAMP_SPOT[place.split("_")[0]]          # the marked stands, not where a stamp lies now
    return x, y, L.BAR_TOP


class Tools:
    def __init__(self, task, camera=(720, 1280)):
        self.task, self.size = task, camera
        self.at = "pad"
        self.holding = None          # what the robot meant to pick, "passport" or "stamp", as a person would know
        self._renderer = None

    def instruction(self):
        g = self.task.game
        return INSTRUCTION.format(date=g.date, banned=g.banned, n=len(g.entrants), shift=g.number["shift_s"])

    def look(self, camera="robot_head"):
        import mujoco

        if camera not in CAMERAS:
            return {"error": f"no camera {camera}"}
        sim = self.task.sim
        if self._renderer is None:
            self._renderer = mujoco.Renderer(sim.model, *self.size)
        self._renderer.update_scene(sim.data, camera=camera)
        hud = self.task.hud()
        return {"image": self._renderer.render().copy(), **{k: hud[k] for k in ("date", "bulletin", "clock_s", "shift_s", "credits", "citations", "processed", "entrants")}}

    def call(self, name, arguments):
        try:
            return getattr(self, "_" + name)(**(arguments or {}))
        except TypeError as e:
            return {"error": str(e)}

    def _look(self, camera="robot_head"):
        return self.look(camera)

    def _read_passport(self):
        doc = self.task.document()
        if self.at != "pad" or doc is None or not D.on_pad(self.task.sim.pos(f"passport{doc['entrant']}")):
            return {"passport": None, "note": "no passport lies on the pad in front of the robot"}
        return {"passport": {k: doc[k] for k in ("name", "nationality", "expires", "number")}}

    def _go(self, place):
        if place not in PLACES:
            return {"error": f"no place {place}"}
        y = place_xy(self.task.layout, place)[1]
        self.task.skills.go(L.stand_at(y))
        self.at = place
        return {"at": place}

    def _pull_bar(self):
        if self.at != "stamp_bar":
            return {"error": "stand at stamp_bar"}
        left = L.BAR_TRAVEL - self.task.sim.bar_out()
        if left > 0.005:
            self.task.skills.pull_bar(L.TARGET_X + left + L.BAR_TAB_DX, L.BAR_Y, L.BAR_TOP + 2 * L.BAR_TAB[2], left + 0.002)
        return {"bar_out_mm": round(1000 * self.task.sim.bar_out())}

    def _pick(self):
        """Aims with the true pose of the passport or stamp at this place (privileged, see README), else at the middle."""
        x, y, z = place_xy(self.task.layout, self.at)
        stamp = self.at.endswith("_stamp")
        sim, yaw = self.task.sim, math.pi / 2
        thing = f"stamp_{self.at.split('_')[0]}" if stamp else None
        if not stamp and self.task.game.current is not None:
            thing = f"passport{self.task.game.current}"
        if thing is not None:
            p = sim.pos(thing)
            if math.hypot(p[0] - x, p[1] - y) < 0.08:
                x, y = float(p[0]), float(p[1])
                z = float(p[2]) - (0.0 if stamp else L.PASSPORT[2])
                if not stamp:
                    yaw = sim.yaw(thing) + math.pi / 2
        top = z + (L.STAMP_TOP if stamp else 2 * L.PASSPORT[2])
        self.task.skills.pick(thing, x, y, top, yaw, S_DOWN if stamp else P_DOWN)
        self.holding = "stamp" if stamp else "passport"
        return {"finger_gap_mm": round(1000 * self.task.sim.gripper_width(), 1)}

    def _place(self):
        x, y, z = place_xy(self.task.layout, self.at)
        if self.holding == "stamp":
            self.task.skills.place(x, y, L.STAMP_TOP, S_DOWN, math.pi / 2, z)
        else:
            self.task.skills.place(x, y, 2 * L.PASSPORT[2], P_DOWN, math.pi / 2, z)
        self.holding = None
        return {"placed_at": self.at}

    def _press_stamp(self):
        if self.at != "pad" or self.holding != "stamp":
            return {"error": "stand at the pad with a stamp in the hand"}
        self.task.skills.press_held(L.PAD[0], L.PAD[1], L.STAMP_TOP, S_DOWN, math.pi / 2, L.COUNTER_Z + 2 * L.PASSPORT[2])
        return {"pressed": True}

    def _release(self):
        self.task.skills.open()
        self.holding = None
        return {"open": True}

    def _wait(self, seconds):
        self.task.skills.wait(float(np.clip(seconds, 0, 30)))
        return {"clock_s": round(self.task.game.seconds, 1)}
