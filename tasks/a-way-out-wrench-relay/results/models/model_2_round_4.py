def attempt(r):
    sign = r.sign

    def move(side, x, y, z, duration=1.0, grip=None):
        r.move(side, (x, y, z), duration, "position", grip)

    def grasp(side):
        r.move(side, None, 0.6, "hold", 0)
        r.wait(0.12)

    def release(side):
        r.move(side, None, 0.5, "open", 230)
        r.wait(0.16)

    def inspect(side):
        move(side, 0.335 * (2 * side - 1), -sign * 0.26, 0.19, 1.4, 230)
        r.wait(0.4)

    def cross(sender, direction):
        receiver = 1 - sender
        side = 2 * sender - 1
        y = direction * 0.162
        move(receiver, -side * 0.25, y, 0.215, 1.2, 230)
        move(sender, side * 0.32, y, 0.125, 1.65)
        move(sender, side * 0.12, y, 0.125, 1.5)
        move(receiver, -side * 0.12, y, 0.185, 0.75)
        move(receiver, -side * 0.12, y, 0.119, 0.65)
        grasp(receiver)
        release(sender)
        move(sender, side * 0.12, y, 0.195, 0.6)
        move(receiver, -side * 0.32, y, 0.125, 1.6)
        r.wait(0.25)
        move(receiver, -side * 0.32, 0, 0.125, 1.3)

    move(1, 0.205, sign * 0.015, 0.245, 1.2, 0)
    move(1, 0.205, sign * 0.015, 0.115, 0.8)
    for step in range(1, 11):
        move(1, 0.205, sign * (0.015 + 0.029 * step), 0.115, 0.23)
    move(1, 0.205, sign * 0.305, 0.25, 0.85)
    move(0, -0.216, sign * 0.162, 0.25, 1.3, 230)
    move(0, -0.216, sign * 0.162, 0.155, 0.8)
    grasp(0)
    for step in range(1, 11):
        move(0, -0.216, sign * (0.162 + 0.0255 * step), 0.155, 0.26)
    r.wait(0.22)
    release(0)
    move(0, -0.216, sign * 0.417, 0.23, 0.8)
    inspect(1)
    x, y = r.pickup
    move(0, x - 0.12, y, 0.155, 1.7)
    move(0, x - 0.12, y, 0.031, 1.2)
    grasp(0)
    move(0, x - 0.12, y, 0.125, 0.85)
    move(0, -0.414, sign * 0.162, 0.125, 1.7)
    cross(0, sign)
    r.travel(1)
    inspect(0)
    cross(1, -sign)
    inspect(1)
    r.travel(2)
    cross(0, r.free)
    x, y = 0.32, 0
    for step in range(5):
        dx, dy = r.delivery_offset()
        x += dx
        y += dy
        move(1, x, y, 0.125, 1.1)
        r.wait(0.15)
    move(1, x, y, 0.041, 1.1)
    release(1)
    move(1, x, y, 0.21, 1.2)
    r.wait(0.6)
