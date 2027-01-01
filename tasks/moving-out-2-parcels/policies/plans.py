"""Paired routes use identical controls, item order and unload behavior."""
from env.world import DETOUR_Y, DROP_X, LANES


def approach(world, x, y):
    yield from world.drive(-1.72, world.goal[1])
    yield from world.drive(-1.72, y)
    yield from world.drive(x, y)


def carry_all(world, game, detour=False, hold_last=False):
    for index, (name, (x, y, _)) in enumerate(world.start.items()):
        game.event("drive", parcel=name)
        yield from approach(world, x, y)
        game.event("grasp", parcel=name)
        yield from world.grip()
        game.event("drive_loaded", parcel=name)
        if detour:
            yield from world.drive(-1.65, y)
            yield from world.drive(-1.65, DETOUR_Y)
            yield from world.drive(1.50, DETOUR_Y)
        yield from world.drive(DROP_X, LANES[index])
        if hold_last and index + 1 == len(world.start):
            game.event("hold_in_bay", parcel=name)
            return
        game.event("place", parcel=name)
        yield from world.release()


def short_route(world, game):
    return carry_all(world, game)


def detour_route(world, game):
    return carry_all(world, game, detour=True)


def carry_without_releasing_last_box(world, game):
    return carry_all(world, game, hold_last=True)


def nothing(world, game):
    return iter(())
