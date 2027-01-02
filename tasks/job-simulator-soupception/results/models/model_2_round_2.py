def attempt(r):
    from math import cos, sin

    def drag(x, y, z, stroke):
        r.move((x, y, 0.19), 1.1, "approach", 230)
        r.move((x, y, z), 0.8, "lower")
        r.move(None, 0.5, "grasp", 0)
        r.wait(0.2)
        for step in range(1, 9):
            r.move((x - stroke * step / 8, y, z), 0.18, "slide")
        r.wait(0.22)
        r.move(None, 0.45, "release", 230)
        r.move((x - stroke, y, 0.19), 0.8, "lift")

    def turn(x, y):
        for step in range(13):
            angle = 0.95 + 0.1 * step
            px = x + 0.048 * cos(angle)
            py = y + 0.048 * sin(angle)
            if step == 0:
                r.move((px, py, 0.19), 1.1, "approach", 230)
                r.move((px, py, 0.047), 0.8, "lower")
                r.move(None, 0.55, "grasp", 0)
                r.wait(0.2)
            else:
                r.move((px, py, 0.047), 0.18, "rotate")
        r.wait(0.24)
        r.move(None, 0.45, "release", 230)
        r.move((px, py, 0.19), 0.8, "lift")

    def fill():
        r.press((0.47, -0.327))
        r.wait(0.6)
        drag(0.650, -0.207, 0.049, 0.134)
        r.wait(0.7)

    drag(0.447, -0.221, 0.047, 0.062)
    turn(0.559, 0.19)
    fill()
    for index, y in ((1, 0.044), (2, -0.044)):
        r.pick(r.loose[index])
        r.place((0.464, y), height=0.071, seconds=1.7)
        r.wait(0.4)
    r.wait(2)
    r.pick((0.464, 0), height=0.075)
    r.place(r.plate, height=0.045, seconds=1.9)
    r.wait(0.7)
    r.pick(r.loose[0])
    r.place((0.464, -0.044), height=0.071, seconds=1.8)
    r.wait(0.5)
    r.pick(r.plate, height=0.049)
    r.place((0.464, 0.044), height=0.071, seconds=1.9)
    r.wait(0.5)
    drag(0.516, -0.207, 0.049, -0.134)
    fill()
    r.wait(2)
