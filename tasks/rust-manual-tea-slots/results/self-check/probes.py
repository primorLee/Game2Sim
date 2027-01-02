"""Temporary --try probes for development seed 0, plus seed 1 for blind."""


def probe_load(t, order=(2, 0, 3, 4), dial="ore"):
    points = [
        (0.20405, -0.08116),
        (0.20303, 0.04177),
        (0.20583, 0.17208),
        (0.29305, -0.08618),
        (0.29556, 0.04318),
        (0.29051, 0.1721),
    ]
    t.open_lid()
    if dial:
        t.select(dial)
    for k, i in enumerate(order, 1):
        t.pick_place(*points[i], k)


def closed(t):
    t.select("ore")
    t.press()


def empty(t):
    probe_load(t, ())
    t.press()


def wrong_dial(t):
    probe_load(t, dial="wood")
    t.press()


def missing(t):
    probe_load(t, (2, 0, 3))
    t.press()


def repeated(t):
    probe_load(t, (2, 0, 2, 0))
    t.press()


def blind(t):
    probe_load(t)
    t.press()


def vacuum(t):
    probe_load(t, ())
    t.pick_place(0.248, -0.026, 1)
    t.press()


def off_target(t):
    probe_load(t)
    t.move(0.372, -0.21, 0.136, 0.018)
    t.move(0.372, -0.21, 0.036, 0.018)
    t.wait(180)


def hover(t):
    probe_load(t)
    t.move(0.290, -0.205, 0.136, 0.018)
    t.move(0.290, -0.205, 0.069, 0.018)
    t.wait(180)


def shove(t):
    probe_load(t, ())
    t.move(0.253, -0.086, 0.136, 0.010)
    t.move(0.253, -0.086, 0.037, 0.010)
    t.move(0.343, -0.086, 0.037, 0.010)
    t.move(0.343, -0.086, 0.136, 0.010)
    t.press()


def drop(t):
    probe_load(t, ())
    x, y = 0.29305, -0.08618
    t.move(x, y, 0.136, 0.069)
    t.move(x, y, 0.0245, 0.069)
    t.move(x, y, 0.0245, 0.0346)
    t.move(x, y, 0.130, 0.0346)
    t.move(0.365, -0.159, 0.130, 0.0346)
    t.move(0.365, -0.159, 0.130, 0.069)
    t.press()


def evict(t):
    probe_load(t, (2,))
    t.move(0.391, -0.16, 0.136, 0.069)
    t.move(0.391, -0.16, 0.0365, 0.069)
    t.move(0.391, -0.16, 0.0365, 0.0346)
    t.move(0.391, -0.16, 0.135, 0.0346)
    t.move(0.311, -0.16, 0.135, 0.0346)
    t.move(0.311, -0.16, 0.135, 0.069)
    t.press()
