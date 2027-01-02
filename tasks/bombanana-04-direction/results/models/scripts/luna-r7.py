def play_luna(team):
    from env.player import Pad

    p = Pad(team)
    p.clear()

    opened = False

    def service_if_needed():
        if opened and not p.busy() and p.meter() >= 1:
            p.service(background=True)

    def recover():
        light_off, radio_off = p.warnings()
        if light_off:
            p.repair("lamp")
        _, radio_off_after = p.warnings()
        if radio_off_after:
            p.repair("radio")

    def transfer(sender, tag, value, recipient, tries=10):
        for _ in range(tries):
            recover()
            p.send(sender, tag, value)
            p.wait(0.18)
            received = p.hear(recipient, tag)
            if received is not None:
                return received
            service_if_needed()
        return None

    def read_page():
        for _ in range(4):
            page = p.page()
            if page is not None:
                return page
            page = p.page(clear=True)
            if page is not None:
                return page
        return None

    def gesture(word, valid):
        recover()
        p.look("signal")
        for _ in range(4):
            p.show(word)
            seen = p.seen()
            if seen in valid:
                return seen
            recover()
            service_if_needed()
        return None

    page = read_page()
    if page is None:
        return

    manual_color = page["manual_color"]
    manual_dir = page["manual_dir"]

    p.open()
    opened = True
    service_if_needed()

    caps = None
    for _ in range(8):
        recover()
        p.look("panel")
        caps = p.caps()
        if caps is not None:
            break
        p.wait(0.25)
        service_if_needed()

    if caps is None:
        return

    layout, colors = caps

    received_layout = transfer("B", "layout", layout, "A")
    if received_layout is None:
        return

    p.mount(received_layout)
    service_if_needed()

    for index in range(4):
        received_slot = transfer("B", "slot", str(index + 1), "A")
        received_color = transfer("B", "cap", colors[index], "C")

        if received_slot is None or received_color is None:
            continue

        desired = manual_color[received_color]
        observed = gesture(desired, ("up", "down"))

        if observed not in ("up", "down"):
            continue

        received_move = transfer("B", "move", observed, "A")
        if received_move in ("up", "down"):
            service_if_needed()
            p.slide(int(received_slot), received_move)
            service_if_needed()

    for _ in range(4):
        service_if_needed()

        digit = None
        for _ in range(3):
            digit = p.probe()
            if digit is not None:
                break
            service_if_needed()

        p.park()
        service_if_needed()

        if digit is None:
            continue

        received_digit = transfer("A", "code", digit, "C")
        if received_digit is None:
            continue

        lamp = None
        for _ in range(8):
            recover()
            p.look("panel")
            lamp = p.lamp()
            if lamp is not None:
                break
            p.wait(0.2)
            service_if_needed()

        if lamp is None:
            continue

        received_lamp = transfer("B", "lamp", lamp, "C")
        if received_lamp is None:
            continue

        desired = manual_dir[received_digit][received_lamp]
        observed = gesture(desired, ("up", "down", "left", "right"))

        if observed not in ("up", "down", "left", "right"):
            continue

        received_move = transfer("B", "move", observed, "A")
        if received_move in ("up", "down", "left", "right"):
            service_if_needed()
            p.press(received_move)
            service_if_needed()
