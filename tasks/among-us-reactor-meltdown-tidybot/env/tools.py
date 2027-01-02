"""How a model plays a crew robot. It gets pictures and the numbers of the ship's screen, and it acts through tools.

    def my_model(me):
        return play(me, decide)

`decide` gets an observation and returns the name of a tool and its arguments, such as ("do_task", {"task": "card"}).
It is asked again when the tool is done, or when the alarm starts. The clock of the ship stands still while it thinks.
"""

from env.scene import TASKS

PLACES = {"reactor bay": (2.2, 0.0), "mess hall": (10.6, 0.0), "control room": (6.5, 1.3), "power room": (6.5, -1.3)}
NAMES = {"left": "reactor bay", "right": "mess hall", "upper": "control room", "lower": "power room"}
TOOLS = {
    "go_to": "Drives to the middle of a place. place: " + ", ".join(PLACES),
    "do_task": "Drives to a task and does it. task: " + ", ".join(TASKS),
    "hold_scanner": "Drives to a hand scanner, presses it, and keeps it pressed. scanner: upper, lower",
    "let_go": "Folds the arm",
    "follow_partner": "Stays one meter behind the other crew robot. seconds: how long",
    "wait": "Stands still. seconds: how long",
}


class Observation:
    """What a model knows. Its own plans in policies/plans.py also read the poses of all robots, and a model does not get them."""

    def __init__(self, me, last):
        x, y, heading = me.pose()
        left = me.game.left()
        self.name = me.name
        self.screen = {"tasks done": sorted(me.game.done), "seconds until the meltdown": None if left is None else round(left, 1),
                       "seconds that a scanner waits for a second user": round(me.game.waiting(), 1), "reactor saved": me.game.stable}
        self.map = {"places": PLACES, "tasks": {name: (me.plan["stations"][name], me.spot(0, wall)[1]) for name, wall in TASKS.items()},
                    "scanners": {wall: me.spot(x0, wall) for wall, x0 in me.plan["scanners"].items()}}
        self.self = {"x": round(x, 2), "y": round(y, 2), "heading": round(heading, 2), "place": NAMES[me.area()], "arm is out": me.working}
        self.last = last
        self._see = me.see

    def picture(self, camera="wrist"):
        """What a camera of this robot sees now, as an array of height, width, and RGB. camera: wrist, or base, which looks ahead"""
        return self._see(camera)


def _tool(me, name, arguments):
    if name == "go_to":
        return me.drive_to(PLACES[arguments["place"]])
    if name == "do_task":
        return me.do(arguments["task"])
    if name == "hold_scanner":
        return me.hold_scanner(arguments["scanner"])
    if name == "let_go":
        return me.draw_in()
    if name == "follow_partner":
        return _for(me, me.follow(me.partner, 1.1), arguments["seconds"])
    if name == "wait":
        return me.wait(arguments["seconds"])
    raise KeyError(name)


def _for(me, moves, seconds):
    end = me.game.seconds + seconds
    for _ in moves:
        if me.game.seconds >= end:
            return
        yield


def play(me, decide):
    last = "start"
    while True:
        name, arguments = decide(Observation(me, last))
        if me.working and name not in ("let_go", "wait"):
            yield from me.draw_in()
        calm = me.game.left() is None
        try:
            moves, last = _tool(me, name, arguments), f"{name}: done"
        except (KeyError, TypeError) as error:
            moves, last = me.wait(1), f"{name}: there is no such tool or argument, {error}"
        for _ in moves:
            if calm and me.game.left() is not None and not me.working:
                last = f"{name}: stopped by the alarm"
                break
            yield
        yield
