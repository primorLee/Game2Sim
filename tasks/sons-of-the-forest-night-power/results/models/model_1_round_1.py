def attempt(r):
    import math

    def engage(x, y):
        r.move((x, y, 0.178), 1.5, "approach control", 230)
        r.move((x, y, 0.047), 0.8, "lower")
        r.move(None, 0.5, "grasp", 0)
        r.wait(0.18)

    def release(x, y):
        r.wait(0.22)
        r.move(None, 0.45, "release", 230)
        r.move((x, y, 0.178), 0.8, "withdraw")

    def dial(a):
        return 0.602 + 0.048 * math.cos(a), 0.088 + 0.048 * math.sin(a)

    engage(*dial(0.95))
    for i in range(1, 13):
        x, y = dial(0.95 + 0.1 * i)
        r.move((x, y, 0.047), 0.13, "isolate")
    release(x, y)
    engage(0.623, -0.161)
    r.move((0.560, -0.161, 0.047), 0.95, "deploy lead")
    release(0.560, -0.161)
    for n in range(1, 6):
        r.pick(r.loose[n])
        r.place((0.48, (n - 3) * 0.11), seconds=1.3)
        r.wait(0.22)
    r.pick(r.loose[0])
    r.place(((0.27, 0.35), (0.475, 0.35))[r.bus], seconds=3.15)
    r.wait(0.4)
    r.press((0.475, -0.35))
    r.wait(18)
