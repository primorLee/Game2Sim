"""Reference scripts use position feedback and simulator contact clocks."""


def serve(r, wait):
    r.move("reset", 1.5)
    for group in ((0, 1), (2, 3, 4)):
        for i in group:
            r.transfer(i, "rack")
        for i in group:
            j = 1 if wait and i == 0 else i
            r.transfer(i, "tray", (j, 25 if j in (0, 2) else 60))


def win(r):
    serve(r, False)


def lose(r):
    serve(r, True)


def shortcut(r):
    r.move("reset", 1.5)
    for i in (0, 1, 2, 3, 4, 0):
        r.transfer(i, "tray")


def nothing(r):
    r.move("idle", 300)
