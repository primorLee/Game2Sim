"""The plans of the crew. Red and blue each run the plan on their own, and they never exchange a message.

All plans share the skills of env/robot.py. The winning and the losing plan differ in one decision:
whether the two stay side by side, or share out the rooms to save time.
"""

from env.robot import through
from env.scene import ROOMS, SIDE, TASKS

INSIDE = {"left": (2.2, 0.0), "right": (10.6, 0.0), "upper": (6.5, 1.3), "lower": (6.5, -1.3)}  # a place well inside each room and hall
PATIENCE_S = 10.0  # how long a robot waits at a scanner for the second user before it thinks again


def nothing(me):
    """Stands still until the level ends. It shows how to connect a policy of your own."""
    return iter(())


def until_alarm(me, moves):
    """Goes on with something until the alarm starts. With the arm out, it finishes the work first."""
    for _ in moves:
        if me.game.left() is not None and not me.working:
            return
        yield


def reactor(me, choose, pair):
    """Goes to a scanner and holds it. If nobody comes to the other one, it chooses again."""
    here, times = None, 0
    if pair:
        yield from walk_together(me, "left")
    while me.game.left() is not None:
        there = choose(me, times)
        if there != here:
            if me.working:
                yield from me.draw_in()
            yield from me.hold_scanner(there)
        here, times = there, times + 1
        while me.game.left() is not None and (me.game.waiting() < PATIENCE_S or choose(me, times) == here):
            yield from me.wait(0.1)
    if me.working:
        yield from me.draw_in()


def by_role(me, times):
    return "upper" if me.name == "red" else "lower"


def by_partner(me, times):
    """Each robot predicts the other one, and both predict the same: first both go to the upper scanner, then both to the lower one."""
    return ("upper", "lower")[times % 2]


def stops(me, goal):
    """Where the pair stops on the way to a room or a hall: in front of each door, behind it, and well inside at the end."""
    here, doors = me.area(), []
    if here != goal and (here in SIDE) == (goal in SIDE):  # from room to room, over the hall that is closer to the four tasks
        places = me.plan["stations"].values()
        between = min(("left", "right"), key=lambda name: sum(abs(x - ROOMS[name == "right"]) for x in places)) if here in SIDE else "upper"
        doors = through(here, between) + through(between, goal)
    elif here != goal:
        doors = through(here, goal)
    return [*doors, INSIDE[goal]]


def walk_together(me, goal):
    """Red goes ahead and waits at every stop, and blue follows one step behind. Each of them only looks where the other one is."""
    both_in = lambda: me.area() == me.partner.area() == goal
    if me.name == "red":
        for stop in stops(me, goal):
            yield from me.drive_to(stop, taken=both_in)
            while me.far(me.partner.pose()[:2]) > 1.7 and me.partner.area() != goal:  # somebody who is there already does not come back
                yield from me.wait(0.1)
        while not both_in():
            yield from me.wait(0.1) if me.area() == goal else me.drive_to(INSIDE[goal], taken=both_in)  # it may stand in the door
    else:
        for _ in me.follow(me.partner, 1.1):
            if both_in():
                return
            yield


def stay_close(me, task):
    """Its own task is done, so it stands by it, out of the way, until the other one is done too."""
    spot = me.spot(me.plan["stations"][task], TASKS[task])
    if me.far(spot) > 0.3:
        yield from me.drive_to(spot)


def mine(me, tasks):
    """The robot that stands further left takes the task further left. Both see where they stand, so both choose the same without a message."""
    left, right = sorted(tasks, key=lambda task: me.plan["stations"][task])
    return left if me.pose()[0] < me.partner.pose()[0] else right


def shift(me, rounds, choose=by_role, pair=True):
    """Works through the rounds, waits until everybody has finished a round, and answers the alarm in between."""
    for tasks in rounds:
        room, task = TASKS[tasks[0]], None if pair else tasks[0]
        while not set(tasks) <= me.game.done:
            if me.game.left() is not None:
                yield from reactor(me, choose, pair)
            elif pair and not me.area() == me.partner.area() == room:
                yield from until_alarm(me, walk_together(me, room))
                task = mine(me, tasks)
            elif task not in me.game.done:
                yield from until_alarm(me, me.do(task))
            elif pair:
                yield from until_alarm(me, stay_close(me, task))
            yield from until_alarm(me, me.wait(0.1))
            yield
    while True:
        if me.game.left() is not None:
            yield from reactor(me, choose, pair)
        yield from until_alarm(me, me.wait(0.1))
        yield


def side_by_side(me):
    rooms = [("card", "buttons"), ("breaker", "garbage")]
    return rooms if TASKS["card"] == me.plan["first_room"] else rooms[::-1]


def together(me):
    """Wins: one room after the other, side by side, and one scanner each when the alarm starts."""
    return shift(me, side_by_side(me))


def apart(me):
    """Loses: one room each, which is faster, but nobody sees what happens to the other."""
    return shift(me, {"red": [("card",), ("buttons",)], "blue": [("breaker",), ("garbage",)]}[me.name], pair=False)


def always_together(me):
    """An extra test: side by side all the time, also at the reactor."""
    return shift(me, side_by_side(me), by_partner)


def alone(me):
    """The shortcut: one robot does everything, and the other one stays at the start."""
    return shift(me, [(task,) for task in TASKS], pair=False) if me.name == "red" else iter(())


def by_tools(me):
    """An example for a model: it plays through env/tools.py and knows only what a model is told."""
    from env.tools import play

    def decide(seen):
        rooms = {"control room": ("card", "buttons"), "power room": ("breaker", "garbage")}
        if seen.screen["seconds until the meltdown"] is not None:
            mine = "upper" if seen.name == "red" else "lower"
            return ("wait", {"seconds": 1}) if seen.self["arm is out"] else ("hold_scanner", {"scanner": mine})
        if seen.self["arm is out"]:
            return "let_go", {}
        for room, tasks in rooms.items():
            if not set(tasks) <= set(seen.screen["tasks done"]):
                mine = sorted(tasks, key=lambda task: seen.map["tasks"][task])[seen.name == "blue"]
                if seen.self["place"] != room:
                    return ("go_to", {"place": room}) if seen.name == "red" else ("follow_partner", {"seconds": 2})
                return ("go_to", {"place": room}) if mine in seen.screen["tasks done"] else ("do_task", {"task": mine})  # a robot that waits stays out of the door
        return "wait", {"seconds": 1}

    return play(me, decide)
