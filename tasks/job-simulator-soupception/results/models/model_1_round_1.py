def attempt(r):
    import math

    def engage(x, y, z):
        r.move((x, y, 0.178), 1.55, "approach control", 230)
        r.move((x, y, z), 0.85, "lower")
        r.move(None, 0.5, "grasp", 0)
        r.wait(0.16)

    def release(x, y):
        r.wait(0.20)
        r.move(None, 0.45, "release", 230)
        r.move((x, y, 0.178), 0.85, "withdraw")

    def water():
        r.press((0.47, -0.327))
        r.wait(0.4)
        engage(0.650, -0.207, 0.049)
        r.move((0.516, -0.207, 0.049), 1.5, "pour")
        r.wait(0.45)
        r.move((0.650, -0.207, 0.049), 1.5, "return pitcher")
        release(0.650, -0.207)

    def dial(a):
        return 0.559 + 0.048 * math.cos(a), 0.19 + 0.048 * math.sin(a)

    engage(0.447, -0.221, 0.047)
    r.move((0.384, -0.221, 0.047), 0.95, "select pot")
    release(0.384, -0.221)
    water()
    for n, y in [(0, -0.044), (1, 0.044)]:
        r.pick(r.loose[n])
        r.place((0.464, y), height=0.077, seconds=1.55)
        r.wait(0.25)
    engage(*dial(0.95), 0.047)
    for i in range(1, 13):
        x, y = dial(0.95 + 0.1 * i)
        r.move((x, y, 0.047), 0.13, "ignite")
    release(x, y)
    r.wait(2)
    r.pick((0.464, 0), height=0.075)
    r.place(r.plate, height=0.051, seconds=1.55)
    r.wait(0.55)
    water()
    r.pick(r.loose[2])
    r.place((0.464, -0.044), height=0.077, seconds=1.45)
    r.pick(r.plate, height=0.049)
    r.place((0.464, 0.044), height=0.077, seconds=1.55)
    r.wait(2.5)
