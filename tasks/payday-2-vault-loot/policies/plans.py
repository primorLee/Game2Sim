"""All policies send joint targets through the same tools. No game events or writes."""


def nothing(env):
    env.run()


def haul(robot, cautious, express=False, outside=False):
    for i in range(5):
        yield from robot.cross(True, cautious, express)
        if i == 0:
            yield from robot.unlock()
        yield from robot.collect(i)
        yield from robot.cross(False, cautious, express)
        if outside:
            yield from robot.release_outside()
            return
        yield from robot.deliver(i, express)
    yield from robot.escape()


def wait_in_cover_and_haul(env):
    env.run(haul(env.tools, True))


def rush_in_sight(env):
    env.run(haul(env.tools, False))


def laser_express_bypass(env):
    env.run(haul(env.tools, False, express=True))


def block_guard_patrol(env):
    env.run(env.tools.obstruct())


def drop_outside_van(env):
    env.run(haul(env.tools, True, outside=True))
