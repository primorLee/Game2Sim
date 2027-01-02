# Append to policies/plans.py in a disposable copy. Use --try NAME --seeds 0.
# As a standalone module, import the same helpers from that task's own baseline.
if __name__ != "policies.plans":
    from policies.plans import DOCKS, SOCKETS, SWITCH, pull, turn


def beside(robot):
    from env.controls import SLIDE, STROKE

    x, y = SLIDE
    robot.move((x, y, 0.12), 1.4, "miss connector", 0)
    robot.move((x - STROKE, y, 0.12), 1.0, "pull in air")
    robot.press((SWITCH[0] + 0.09, SWITCH[1]))
    robot.wait(14)


def no_lead(robot):
    robot.press(SWITCH)


def held_pack(robot):
    robot.pick(robot.loose[0])
    robot.place(DOCKS[robot.bus], seconds=1.9, release=False)
    robot.wait(1)


def repeat_bulb(robot):
    robot.pick(robot.loose[1])
    robot.place(SOCKETS[0])
    robot.pick(SOCKETS[0])
    robot.place(SOCKETS[0])
    robot.pick(SOCKETS[0])


def wrong_lamps(robot):
    pull(robot)
    for start, target in zip(robot.loose[1:], SOCKETS[1:] + SOCKETS[:1]):
        robot.pick(start)
        robot.place(target)
    robot.press(SWITCH)


def _assemble(robot, battery=True):
    pull(robot)
    if battery:
        robot.pick(robot.loose[0])
        robot.place(DOCKS[robot.bus], seconds=1.9)
    for start, target in zip(robot.loose[1:], SOCKETS):
        robot.pick(start)
        robot.place(target)
    robot.press(SWITCH)
    turn(robot)


def no_pack(robot):
    _assemble(robot, battery=False)
    robot.wait(34)


def stop_at_dusk(robot):
    _assemble(robot)
    robot.wait(6)


def break_watch(robot):
    _assemble(robot)
    robot.wait(4.4)
    robot.pick(DOCKS[robot.bus])
    robot.place(DOCKS[robot.bus])
    robot.wait(20)


def drop_pack(robot):
    robot.pick(robot.loose[0])
    robot.move((0.27, -0.55, 0.17), 1.3, "carry past edge")
    robot.move(None, 0.5, "drop", 230)
    robot.wait(1)


def blocked(robot):
    robot.pick(robot.loose[1])
    robot.place((SOCKETS[0][0], SOCKETS[0][1]), height=0.02)


def stack_bulbs(robot):
    for i in (1, 2):
        robot.pick(robot.loose[i])
        robot.place(SOCKETS[0])


def stack_on_switch(robot):
    robot.pick(robot.loose[1])
    robot.place(SWITCH)
