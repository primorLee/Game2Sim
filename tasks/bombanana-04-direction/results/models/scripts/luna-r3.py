def play_luna(team):
    from env.player import Pad

    p = Pad(team)
    p.clear()

    def maintain():
        if opened and not p.busy() and p.meter() >= 1:
            p.service(background=True)

    def recover():
        light_off, radio_off = p.warnings()
        if light_off:
            p.repair("lamp")
        if radio_off:
            p.repair("radio")

    def deliver(sender, tag, value, recipient, attempts=14):
        for _ in range(attempts):
            p.send(sender, tag, value)
            p.wait(0.16)
            got = p.hear(recipient, tag)
            if got is not None:
                return got
            maintain()
        return None

    def receive_tag(recipient, tag, attempts=14):
        for _ in range(attempts):
            got = p.hear(recipient, tag)
            if got is not None:
                return got
            p.wait(0.16)
            maintain()
        return None

    def gesture(direction, valid):
        recover()
        p.look("signal")

        for attempt in range(5):
            p.show(direction)
            seen = p.seen()
            if seen in valid:
                return seen

            if attempt == 4:
                break

            repeat = None
            for _ in range(14):
                p.send("B", "repeat", "again")
                p.wait(0.16)
                repeat = p.hear("C", "repeat")
                if repeat is not None:
                    break
                maintain()

        return None

    opened = False

    c_page = None
    for _ in range(16):
        c_page = p.page()
        if c_page is not None:
            break
        c_page = p.page(clear=True)
        if c_page is not None:
            break

    if c_page is None:
        return

    c_manual_color = c_page["manual_color"]
    c_manual_dir = c_page["manual_dir"]

    p.open()
    opened = True
    p.wait(0.2)
    maintain()

    b_caps = None
    for _ in range(14):
        recover()
        p.look("panel")
        b_caps = p.caps()
        if b_caps is not None:
            break
        p.wait(0.25)
        maintain()

    if b_caps is None:
        return

    b_layout, b_colors = b_caps

    a_layout = deliver("B", "layout", b_layout, "A")
    if a_layout is None:
        return

    p.mount(a_layout)
    maintain()

    for index in range(4):
        slot = str(index + 1)
        color = b_colors[index]

        a_slot = deliver("B", "slot", slot, "A")
        c_cap = deliver("B", "cap", color, "C")

        if a_slot is None or c_cap is None:
            continue

        c_direction = c_manual_color[c_cap]
        observed = gesture(c_direction, ("up", "down"))

        if observed is None:
            continue

        a_move = deliver("B", "move", observed, "A")
        if a_move in ("up", "down"):
            maintain()
            p.slide(int(a_slot), a_move)
            maintain()

    for _ in range(4):
        maintain()

        digit = None
        for _ in range(5):
            digit = p.probe()
            if digit is not None:
                break

        p.park()

        if digit is None:
            continue

        c_digit = deliver("A", "code", digit, "C")
        if c_digit is None:
            continue

        lamp = None
        for _ in range(12):
            recover()
            p.look("panel")
            lamp = p.lamp()
            if lamp is not None:
                break
            p.wait(0.2)
            maintain()

        if lamp is None:
            continue

        c_lamp = deliver("B", "lamp", lamp, "C")
        if c_lamp is None:
            continue

        c_direction = c_manual_dir[c_digit][c_lamp]
        observed = gesture(c_direction, ("up", "down", "left", "right"))

        if observed is None:
            continue

        a_move = deliver("B", "move", observed, "A")
        if a_move in ("up", "down", "left", "right"):
            maintain()
            p.press(a_move)
            maintain()
