"""The three plans use the same public display and motion tools."""


def play(robot, switch=False, bypass=False):
    owner = None
    while not robot.done:
        cue = robot.cue
        if cue.kind == "duck":
            robot.act("rest" if bypass else "duck")
        elif cue.kind == "hold":
            robot.act("both")
        elif cue.pad == "center":
            hand = {"left": "right", "right": "left"}[owner] if switch else owner
            robot.act("center_" + hand)
        else:
            if cue.kind == "chain":
                owner = cue.pad
            robot.act(cue.pad)


def win(robot):
    play(robot)


def lose(robot):
    play(robot, switch=True)


def shortcut(robot):
    play(robot, bypass=True)


def nothing(robot):
    while not robot.done:
        robot.act("rest")
