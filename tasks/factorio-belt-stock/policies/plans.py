"""Use exactly the same feed, grip and pressing skills for every batch."""


def batch(scene, all_stock=False, hover=False):
    from env.arm import press, transfer

    for source in scene["ore"]:
        yield from transfer(source, scene["feed"], 0.035, 0.017)
    for _ in range(13):
        yield ("wait",)
    yield from press(scene["gear"])
    if all_stock:
        yield from press(scene["gear"])
    yield from press(scene["belt"], hover)


def reserve(scene):
    return batch(scene)


def all_gears(scene):
    return batch(scene, all_stock=True)


def miss_assembly(scene):
    return batch(scene, hover=True)


def nothing(scene):
    while True:
        yield ("wait",)
