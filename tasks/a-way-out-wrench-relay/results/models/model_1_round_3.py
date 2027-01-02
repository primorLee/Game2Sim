def attempt(r):
    s = r.sign

    def go(hand, x, y, z, t, grip=None):
        r.move(hand, (x, y, z), t, "position", grip)

    def grasp(hand):
        r.move(hand, None, 0.42, "grasp", 0)
        r.wait(0.22)

    def release(hand):
        r.move(hand, None, 0.41, "open", 230)
        r.wait(0.09)

    def show(hand):
        go(hand, (2 * hand - 1) * 0.335, -s * 0.26, 0.19, 1.35, 230)
        r.wait(0.46)

    go(1, 0.166, s * 0.043, 0.16, 1.4, 0)
    go(1, 0.166, s * 0.043, 0.114, 0.5)
    for i in range(1, 7):
        go(1, 0.166, s * (0.043 + 0.042 * i), 0.114, 0.38)
    go(1, 0.186, s * 0.260, 0.20, 0.65)
    show(1)
    go(0, -0.216, s * 0.162, 0.198, 1.2, 230)
    go(0, -0.216, s * 0.162, 0.148, 0.65)
    grasp(0)
    for i in range(1, 14):
        go(0, -0.216, s * (0.162 + 0.020 * i), 0.148, 0.26)
    r.wait(0.65)
    release(0)
    go(0, -0.222, s * 0.420, 0.196, 0.5)
    x, y = r.pickup
    go(0, x - 0.120, y, 0.181, 1.8, 230)
    go(0, x - 0.120, y, 0.035, 0.86)
    grasp(0)
    go(0, x - 0.120, y, 0.166, 1)

    def cross(h, opening):
        d = 2 * h - 1
        b = 1 - h
        yy = 0.162 * opening
        go(h, d * 0.37, yy, 0.166, 1.6)
        go(b, -d * 0.255, yy, 0.198, 1.55, 230)
        for i in range(1, 6):
            go(h, d * (0.37 - 0.05 * i), yy, 0.166, 0.36)
        go(b, -d * 0.12, yy, 0.20, 0.86)
        go(b, -d * 0.12, yy, 0.166, 0.4)
        grasp(b)
        release(h)
        go(h, d * 0.12, yy, 0.202, 0.4)
        go(h, d * 0.31, yy, 0.20, 1)
        for i in range(1, 6):
            go(b, -d * (0.12 + 0.05 * i), yy, 0.166, 0.36)
        r.wait(0.22)

    cross(0, s)
    go(1, 0.396, -s * 0.04, 0.199, 1.25)
    go(1, 0.426, -s * 0.235, 0.199, 1.2)
    go(1, 0.561, -s * 0.301, 0.199, 1.15)
    r.wait(0.24)
    r.travel(1)
    show(0)
    go(1, 0.426, -s * 0.235, 0.185, 1.2)
    cross(1, -s)
    show(1)
    go(0, -0.405, -s * 0.165, 0.198, 0.7)
    r.travel(2)
    cross(0, r.free)
    x, y = 0.370, 0.162 * r.free
    for i in range(6):
        dx, dy = r.delivery_offset()
        if dx * dx + dy * dy < 0.000009:
            break
        x, y = x + dx, y + dy
        go(1, x, y, 0.166, 0.85)
        r.wait(0.13)
    go(1, x, y, 0.041, 0.95)
    release(1)
    go(1, x, y, 0.18, 0.85)
    r.wait(0.5)
