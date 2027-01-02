def play_astra(team):
    from env.player import Pad
    p = Pad(team)

    directions = ("up", "down", "left", "right")
    colors = ("blue", "red", "green", "yellow")

    a_layout = None
    a_code = None
    a_key = None

    b_layout = None
    b_caps = None
    b_view = None
    b_candidate = None

    c_chart = None
    c_answer = None

    def a_service(threshold=6):
        if not p.busy() and p.meter() >= threshold:
            p.service(background=True)

    def a_prepare(state):
        nonlocal a_code, a_key
        if state["colors"] < 4:
            return
        key = (state["directions"], state["strikes"])
        if key != a_key:
            a_key = key
            a_code = None
        if a_code is None:
            a_service(6)
            a_code = p.probe()
            a_service(7)
            p.park()

    def a_transmit(state):
        if state["colors"] == 4:
            if a_code in ("1", "2", "3", "4", "5", "6", "7", "8", "9"):
                p.send("A", "code", a_code)
            else:
                p.send("A", "ask", "repeat")

    def a_execute(state):
        nonlocal a_layout, a_code
        layout = p.hear("A", "layout")
        slot = p.hear("A", "slot")
        move = p.hear("A", "move")
        request = p.hear("A", "request")

        if layout in ("left", "middle"):
            if layout != a_layout:
                p.mount(layout)
                a_layout = layout

        if request == "refresh":
            a_service(7)
            p.park()
            return

        if a_layout is None or move not in directions:
            return

        if state["colors"] < 4:
            if slot != str(state["colors"] + 1):
                return
            if move not in ("up", "down"):
                return
            a_service(7)
            p.slide(int(slot), move)
        else:
            if a_code is None:
                return
            a_service(7)
            p.press(move)
            a_code = None

    def b_look(view):
        nonlocal b_view
        if b_view != view:
            p.look(view)
            b_view = view

    def b_recover():
        nonlocal b_view
        attempted = set()
        for _ in range(30):
            light_off, radio_off = p.warnings()
            if not light_off and not radio_off:
                return
            a_service(6)
            if light_off and "lamp" not in attempted:
                attempted.add("lamp")
                p.repair("lamp")
                b_view = None
            elif radio_off and "radio" not in attempted:
                attempted.add("radio")
                p.repair("radio")
                b_view = None
            else:
                p.wait(0.5)

    def b_prepare(state):
        nonlocal b_layout, b_caps, b_candidate, b_view
        b_candidate = None
        b_recover()
        a_service(6)

        if state["colors"] < 4:
            if b_caps is None:
                b_look("panel")
                observation = p.caps()
                if observation is not None:
                    layout, bank = observation
                    if (layout in ("left", "middle")
                            and len(bank) == 4
                            and all(color in colors for color in bank)):
                        b_layout = layout
                        b_caps = tuple(bank)

            if b_caps is None:
                p.send("B", "request", "refresh")
                p.send("B", "repeat", "again")
                b_view = None
                return

            slot = state["colors"] + 1
            a_service(6)
            b_look("signal")
            p.seen()
            p.send("B", "layout", b_layout)
            p.send("B", "slot", str(slot))
            p.send("B", "cap", b_caps[slot - 1])
        else:
            b_look("panel")
            lamp = p.lamp()
            if lamp not in colors:
                p.send("B", "request", "refresh")
                p.send("B", "repeat", "again")
                b_view = None
                return

            a_service(6)
            b_look("signal")
            p.seen()
            p.send("B", "lamp", lamp)

    def b_echo(state):
        nonlocal b_candidate
        sign = p.seen()
        b_candidate = None
        if sign in directions:
            if state["colors"] == 4 or sign in ("up", "down"):
                b_candidate = sign
                p.send("B", "echo", sign)
                return
        p.send("B", "repeat", "again")

    def b_forward():
        nonlocal b_candidate
        confirmation = p.seen()
        if confirmation == "yes" and b_candidate in directions:
            p.send("B", "move", b_candidate)
        b_candidate = None

    def c_read():
        nonlocal c_chart
        if c_chart is None:
            chart = p.page(clear=True)
            if chart is None:
                chart = p.page()
            if chart is not None:
                if "manual_color" in chart and "manual_dir" in chart:
                    c_chart = chart

    def c_signal(state):
        nonlocal c_answer
        c_answer = None
        cap = p.hear("C", "cap")
        lamp = p.hear("C", "lamp")
        code = p.hear("C", "code")
        repeat = p.hear("C", "repeat")
        ask = p.hear("C", "ask")

        if c_chart is not None and repeat is None and ask is None:
            if state["colors"] < 4:
                if cap in colors:
                    answer = c_chart["manual_color"].get(cap)
                    if answer in ("up", "down"):
                        c_answer = answer
            else:
                if code is not None and lamp in colors:
                    row = c_chart["manual_dir"].get(code)
                    if row is not None:
                        answer = row.get(lamp)
                        if answer in directions:
                            c_answer = answer

        if c_answer is None:
            p.show("again")
        else:
            p.show(c_answer)

    def c_confirm():
        echo = p.hear("C", "echo")
        repeat = p.hear("C", "repeat")
        if c_answer is not None and echo == c_answer and repeat is None:
            p.show("yes")
        else:
            p.show("again")

    if not p.status()["open"]:
        p.open()
    p.park()
    c_read()

    while p.status()["clock"] > 0:
        state = p.status()
        if state["colors"] == 4 and state["directions"] == 4:
            return
        if state["strikes"] >= 3:
            return

        p.clear()
        a_service(6)
        c_read()

        a_service(6)
        a_prepare(state)

        a_service(6)
        b_prepare(state)
        a_transmit(state)

        a_service(6)
        c_signal(state)

        a_service(6)
        b_echo(state)

        a_service(6)
        c_confirm()

        a_service(6)
        b_forward()
        a_execute(state)
