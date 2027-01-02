"""Plans choose actions on observed puzzle state. Sensors, controller and timing are shared."""


def nothing(team):
    team.sim.hold(200)


def play(team, preventive=True, override=False):
    s = team.sim
    team.maintenance = preventive
    team.begin()
    # B can choose a scanning order from its own RGB observation.
    order = sorted(
        range(4), key=lambda i: ("red", "yellow", "green", "blue").index(team.observer.caps[i])
    )
    while not s.game.over and s.game.color < 4:
        previous = s.game.color
        k = order[previous]
        cmd = team.request(k)
        team.prepare("S" + str(k + 1))
        s.bank(team.selected, cmd)
        team.release()
        if s.game.color > previous:
            team.bus.send("A", "done", s.game.color)
        else:
            team.bus.send("A", "ask", "repeat")
    if not preventive and s.gauge() >= 2:
        s.service()
    while not s.game.over:
        previous = s.game.direction
        cmd = team.request()
        use_b = override and s.game.direction == 0
        if use_b:
            # Leave actual room for the helper's arm. No changes to collision masks.
            team.prepare("B override")
            if s.gauge() >= 4:
                s.service()
            s.move("A", (-0.162, -0.154, 0.191), 0.68)
            s.press(cmd, "B")
            s.current_pose = "panel"
            team.release()
        else:
            team.prepare("D" + str(s.game.direction + 1))
            s.press(cmd)
            team.release()
        if s.game.direction > previous:
            team.bus.send("A", "done", s.game.direction)
        else:
            team.bus.send("A", "ask", "repeat")


def nominal_stroke(team):
    team.sim.hand.adapt = False
    play(team)


def deep_stroke(team):
    team.sim.hand.adapt = False
    team.sim.hand.extra_stroke = True
    play(team)


def score_only(team):
    team.sim.hand.pressure_control = False
    play(team)


def no_touch(team):
    team.sim.hand.touch_enabled = False
    play(team)


def no_registration(team):
    team.sim.hand.align_enabled = False
    play(team)


def win(team):
    play(team)


def lose(team):
    play(team, preventive=False)


def shortcut(team):
    play(team, override=True)


def parked(team):
    team.parked = True
    play(team)


def no_gesture(team):
    team.no_vision = True
    play(team)


def no_point(team):
    team.bus.block = "code"
    play(team)


def no_color(team):
    team.bus.block = "cap"
    play(team)


def no_repair(team):
    team.power_restore = False
    play(team)


def direct(team):
    team.no_echo = True
    play(team)


def reversed_axes(team):
    team.wrong_frame = True
    team.no_echo = True
    play(team)


def no_card(team):
    team.no_reader = True
    play(team)


def mirrored_repair(team):
    team.wrong_frame = True
    play(team)


def solo(team):
    """Operator only, no color perception, manual, or mounting report."""
    sim = team.sim
    sim.open()
    sim.auto = True
    for i in range(4):
        team.prepare("S" + str(i + 1))
        sim.bank(i, ("up", "down")[i % 2])
        team.release()
    while not sim.game.over:
        team.prepare("D")
        cue = sim.cue()
        sim.press(("up", "left", "down", "right")[(cue or 0) % 4])
        team.release()
        sim.hold(0.2)


def equipped(team):
    """All camera feeds routed to the operator. B parks at the panel."""
    from env.read_chart import read
    from env.read_panel import read_insert, read_light
    from env.scene import PARK

    sim = team.sim
    sim.open()
    sim.move("A", PARK["A"], 0.68)
    sim.look("panel")
    card = read(sim.camera("reader"))
    swapped, colors = read_insert(sim.camera("station"), sim.mixed)
    sim.select_insert(swapped)
    sim.auto = True
    for i in sorted(range(4), key=lambda j: ("red", "yellow", "green", "blue").index(colors[j])):
        team.prepare("S" + str(i + 1))
        sim.bank(i, card["manual_color"][colors[i]])
        team.release()
        sim.hold(0.27)
    while not sim.game.over:
        team.prepare("D")
        n = sim.cue()
        sim.move("A", PARK["A"], 0.64)
        sim.hold(0.13)
        if not n or sim.warning("lamp"):
            team.release()
            sim.hold(0.53)
            continue
        c = read_light(sim.camera("station"), sim.mixed)
        sim.press(card["manual_dir"][str(n)][c])
        team.release()
        sim.hold(0.20)
