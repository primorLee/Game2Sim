"""Negative controls. Append to a temporary copy of policies/plans.py."""


def empty(r):
    r.drive(0, 3.16)
    r.place()
    r.drive(0, 4.22)
    r.press()
    r.drive(0, 4.40)
    r.push()


def remote(r):
    r.press()
    r.push()


def beside(r):
    r.drive(-0.55, 4.22)
    r.press()
    r.drive(-0.55, 4.40)
    r.push()


def missed(r):
    r.drive(-0.5, -4.04)
    r.grasp()
    r.drive(0, 3.16)
    r.place()


def dropoutside(r):
    r.grasp()
    r.drive(-1.35, 3.16)
    r.place()


def holdit(r):
    r.grasp()
    r.drive(0, 3.16)
    r.wait(2)


def sweep(r):
    for y in (-4.04, -3.82, -3.60, -3.38, -3.16):
        r.drive(0, y)
        r.push()
    r.drive(0, 3.16)
    r.place()


def remove(r):
    r.grasp()
    r.drive(0, 3.16)
    r.place()
    r.grasp()
    r.drive(0, -4.04)
    r.place()


def abandon(r):
    r.grasp()
    r.drive(0, 3.16)
    r.place()
    r.drive(0, -4.04)


def blind(r):
    for i in range(5):
        r.drive(0, -4.04 + 0.22 * i)
        r.grasp()
        r.drive(0, 3.16 + 0.22 * i)
        r.place()
    r.drive(0, 4.22)
    r.press()
    r.drive(0, 4.4)
    r.push()


def partial(r):
    r.grasp()
    r.drive(0, 3.16)
    r.place()
    r.drive(0, 4.22)
    r.press()
    r.drive(0, 4.40)
    r.push()


def unladen(r):
    r.drive(0, 4.40)
    r.push()


def late(r):
    r.grasp()
    r.drive(0, 3.16)
    r.place()
    r.wait(135)
    r.push()


def sideconsole(r):
    r.drive(0, 3.16)
    r.drive(-0.30, 4.22)
    r.press()
    r.drive(-0.30, 4.40)
    r.push()


def nopress(r):
    for i in range(5):
        y = 3.16 + 0.22 * i
        r.drive(0, -4.04 + 0.22 * i)
        r.grasp()
        if i == 4:
            r.drive(-4.60, y)
        r.drive(0, y)
        r.place()
    r.drive(0, 4.40)
    r.push()
