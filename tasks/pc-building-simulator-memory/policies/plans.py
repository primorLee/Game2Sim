"""Only the spare selection changes between the two reference plans."""


def exchange(scene,selection,air=False):
    from env.arm import press,transfer
    yield from press(scene["unlatch"])
    yield from transfer(scene["socket"],scene["return"],.056,.009)
    yield from transfer(selection["at"],scene["socket"],.056,.009)
    yield from press(scene["power"],air)


def capacity_first(scene):
    return exchange(scene, max(scene["spares"],key=lambda c:c["gb"]))


def clock_first(scene):
    return exchange(scene, max(scene["spares"],key=lambda c:c["mhz"]))


def miss_power(scene):
    return exchange(scene, max(scene["spares"],key=lambda c:c["gb"]),True)


def nothing(scene):
    while True:yield "wait",
