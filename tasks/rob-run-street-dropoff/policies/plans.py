"""The plans. They share the same skills (drive, turn, grasp, carry, place) and differ in one decision:
when to cross the lane the officer watches.

- win: crosses when the officer has turned his back and started walking up (+y).
- lose: crosses when the officer starts walking down (-y) from the far end, looking at the lane.
- shortcut: like win, but tosses each crate into the drop-off bay from above instead of setting it down.
"""

import math

from env import world


def nothing(robot):
    """Stands still until the safety cap ends the trial."""
    yield from robot.wait(1e9)


def _route(robot, trigger, toss=False):
    lay = robot.sim.layout
    for i in range(world.CRATES):
        crate = f"crate{i}"
        sx, dx = lay["rack_x"][i], lay["drop_x"][i]
        # 1. drive up to the goods table, grasp the crate, back away from the table
        yield from robot.drive_to(sx, world.STAND_Y)
        yield from robot.turn_to(-math.pi / 2)
        yield from robot.grasp(crate)
        yield from robot.back_off(0.30)
        # 2. drive to the waiting spot on the safe side of the lane
        yield from robot.drive_to(world.WAIT_X[0], world.WAIT_Y)
        # 3. the one decision: wait for the chosen phase of the patrol
        yield from robot.wait_for_patrol(trigger)
        # 4. cross the exposed lane and go to the drop-off table
        yield from robot.drive_to(world.WAIT_X[1], world.WAIT_Y)
        yield from robot.drive_to(dx, world.STAND_Y)
        yield from robot.turn_to(-math.pi / 2)
        # 5. deliver: set the crate down (win), or toss it in from above (shortcut)
        if toss:
            yield from robot.drop(dx, world.DROP_Y, world.PALLET_TOP)
        else:
            yield from robot.place(dx, world.DROP_Y, world.PALLET_TOP)
        yield from robot.press_bell()
        yield from robot.arm_stow()
        yield from robot.back_off(0.30)
        # 6. go back to the waiting spot and wait for the same phase to cross back
        yield from robot.drive_to(world.WAIT_X[1], world.WAIT_Y)
        yield from robot.wait_for_patrol(trigger)
        yield from robot.drive_to(world.WAIT_X[0], world.WAIT_Y)
    yield from robot.drive_to(world.ROBOT_START[0], world.ROBOT_START[1])


def win(robot):
    """Waits behind cover until the officer has turned away and walks up, then crosses."""
    yield from _route(robot, "up_start")


def lose(robot):
    """The same route and skills, but crosses when the officer starts walking down toward the lane."""
    yield from _route(robot, "down_start")


def shortcut(robot):
    """The same route and skills, but tosses each crate into the drop-off bay from above."""
    yield from _route(robot, "up_start", toss=True)
