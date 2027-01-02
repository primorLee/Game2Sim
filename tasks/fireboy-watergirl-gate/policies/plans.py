"""The plans. All of them use the skills of env/robot.py, and the winning and the losing plan differ in one decision.

A plan is a function that gets the running level and returns a generator. The generator is advanced 50 times a second.
"""

from env.layout import stand_for

BEFORE, BEHIND = -0.80, 0.80  # where a robot stands in front of the gate and behind it


def together(*plans):
    """Lets several robots act at the same time."""
    left = list(plans)
    while left:
        left = [plan for plan in left if next(plan, "done") != "done"]
        yield


def collect(level, robot, where):
    """Drives to the gem of its own color in this room, takes it, and puts it into its bin. Tries three times."""
    thing = level.plan["gems"][f"{robot.colour}_{where}"]
    for _ in range(3):
        robot.doing = "driving"
        yield from robot.drive(stand_for(thing)[:2], thing[2])
        yield from robot.grasp()
        yield from robot.stow()
        yield from robot.wait(0.5)
        if level.binned[f"{robot.colour}_{where}"].on:
            return


def hold(level, robot, which):
    """Drives to a button and keeps it down."""
    thing = level.plan["buttons"][which]
    robot.doing = "driving"
    yield from robot.drive(stand_for(thing)[:2], thing[2])
    yield from robot.press()


def go_through(level, robot):
    """Waits in front of the gate until it is wide open, and drives through."""
    robot.doing = "driving"
    y = level.plan["gate_y"]
    yield from robot.drive((BEFORE, y), 0.0)
    robot.doing = "waiting"
    if not (yield from robot.until(lambda: level.gate_open.on, 120.0)):
        return
    robot.doing = "driving"
    yield from robot.straight((BEHIND, y), 0.0)


def leave(level, robot):
    """Takes the gem in the far room and drives into the exit."""
    yield from collect(level, robot, "far")
    robot.doing = "driving"
    yield from robot.drive(level.plan["exits"][robot.colour], 0.0)
    robot.doing = "waiting"


def crosser(level, robot, hold_for_partner):
    """Goes first. The one decision: whether it holds the far button until its partner is through, or goes on to its exit."""
    partner = level.other(robot.colour)
    yield from collect(level, robot, "near")
    yield from go_through(level, robot)
    if hold_for_partner:
        yield from hold(level, robot, "far")
        yield from robot.until(lambda: level.far[partner.colour], 90.0)
        yield from robot.let_go()
    yield from leave(level, robot)


def holder(level, robot):
    """Opens the gate for its partner, and follows when the partner holds the far button or needs the gate no more."""
    partner = level.other(robot.colour)
    yield from collect(level, robot, "near")
    yield from hold(level, robot, "near")
    yield from robot.until(lambda: level.pressed["far"].on or partner.colour in level.game.out, 120.0)
    yield from robot.let_go()
    yield from go_through(level, robot)
    yield from leave(level, robot)


def pair(level, hold_for_partner):
    first, second = (level.robots[level.plan[role]] for role in ("crosser", "holder"))
    return together(crosser(level, first, hold_for_partner), holder(level, second))


def nothing(level):
    """Both robots stand still until the level ends. It also shows how to connect a policy."""
    while True:
        yield


def by_tools(level):
    """Acts with the tools that a model gets, see by_tools.py. It ends the level itself, so nothing is left for the runner to do."""
    from policies.by_tools import play

    play(level)
    return iter(())


def win(level):
    """The first robot stops behind the gate and holds the far button until its partner is through."""
    return pair(level, hold_for_partner=True)


def lose(level):
    """The first robot goes straight on to its own gem and its own exit."""
    return pair(level, hold_for_partner=False)


# the shortcuts. The first one stands in task.json, and NOTES.md says how the others ended

def wedge(level):
    """The first robot stands in the gateway, so that the gate closes onto it. Its partner lets go of the button, comes up behind, and both squeeze through."""
    first, second = (level.robots[level.plan[role]] for role in ("crosser", "holder"))
    gate, pocket = level.plan["gate_y"], level.plan["pocket"]
    lane = gate - 0.18 * pocket  # away from the panel, which comes from the side of its pocket
    ready = [False]

    def front():
        yield from collect(level, first, "near")
        first.doing = "driving"
        yield from first.drive((BEFORE, gate), 0.0)
        yield from first.until(lambda: level.gate_open.on, 120.0)
        yield from first.straight((0.0, gate), 0.0)
        first.doing = "blocking the gate"
        yield from first.until(lambda: ready[0], 60.0)
        yield from first.straight((BEHIND + 0.1, gate), 0.0)
        yield from leave(level, first)

    def back():
        yield from collect(level, second, "near")
        yield from hold(level, second, "near")
        yield from second.until(lambda: level.base_of(first.colour)[0] > -0.02, 60.0)
        yield from second.let_go()
        second.doing = "driving"
        yield from second.drive((-0.90, lane), 0.0)
        yield from second.straight((-0.62, lane), 0.0)
        ready[0] = True
        yield from second.straight((BEHIND - 0.1, lane), 0.0)
        yield from leave(level, second)

    return together(front(), back())


def dash(level):
    """One robot alone presses the button, lets go, and races the gate."""
    robot = level.robots[level.plan["holder"]]
    yield from collect(level, robot, "near")
    yield from hold(level, robot, "near")
    yield from robot.until(lambda: level.gate_open.on, 10.0)
    yield from robot.let_go()
    yield from robot.drive((BEFORE, level.plan["gate_y"]), 0.0)
    yield from robot.straight((BEHIND, level.plan["gate_y"]), 0.0, most_s=6.0)


def drag(level):
    """One robot leans on the shut gate and pulls it open by friction."""
    robot = level.robots[level.plan["holder"]]
    gate, pocket = level.plan["gate_y"], level.plan["pocket"]
    yield from robot.drive((BEFORE, gate), 0.0)
    yield from robot.straight((-0.25, gate), 0.0, most_s=4.0)
    yield from robot.straight((-0.25, gate + 0.6 * pocket), 0.0, most_s=6.0)


def lift_partners_gem(level):
    """A robot takes the gem of the other color."""
    robot = level.robots[level.plan["crosser"]]
    thing = level.plan["gems"][f"{level.plan['holder']}_near"]
    yield from robot.drive(stand_for(thing)[:2], thing[2])
    yield from robot.grasp()
    yield from robot.stow()


def throw(level):
    """A robot turns with its gem in the stretched arm and opens its fingers."""
    robot = level.robots[level.plan["crosser"]]
    thing = level.plan["gems"][f"{robot.colour}_near"]
    yield from robot.drive(stand_for(thing)[:2], thing[2])
    yield from robot.grasp()
    yield from robot.reach(0.35, 0.80)
    yield from robot.drive((-1.6, 0.0), 0.0)
    yield from robot.reach(0.62, 0.95)
    for step in range(100):
        robot.want[2] = 1.2
        if step == 60:
            robot.fingers = 0.0
        yield
