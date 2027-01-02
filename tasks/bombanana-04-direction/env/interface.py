"""Role-specific policy ports. An integration API, not a process sandbox."""

from .read_panel import observer_view


def ports(team, role):
    """Return observe() and step() callbacks. The driver advances shared time.

    Send only the dictionary to a learned agent. It never needs the simulation
    instance, the other agents' observations, or the evaluator event stream.
    """
    if role not in ("A", "B", "C"):
        raise ValueError("unknown role")
    sim = team.sim

    def observe():
        g = sim.game
        out = {
            "joints": sim.arm[role].q(),
            "motor_positions": sim.d.qpos[
                sim.encoder_ids[
                    [sim.m.actuator(i).name.startswith(role + "_") for i in sim.motor_ids]
                ]
            ].copy(),
            "clock": round(g.clock, 2),
            "strikes": g.strikes,
            "progress": (g.color, g.direction),
            "status": g.status,
        }
        if role == "A":
            out.update(wrist=sim.camera("wrist"), meter=sim.gauge(), probe_N=sim.force())
        elif role == "B":
            # One physical pan/tilt camera on the mobile base. The fixed
            # arms use a wrist camera and a separate work-cell camera.
            out.update(
                relay=sim.camera("relay"),
                lamp_warning=sim.warning("lamp"),
                radio_warning=sim.warning("radio"),
            )
            if sim.mixed:
                out["gyro_z_rad_s"] = float(sim.d.sensor("B_gyro").data[2])
            if not sim.mixed:
                out["panel"] = observer_view(sim.camera("station"))
        else:
            out["reader"] = sim.camera("reader") if sim.facing_chart() else None
        if role != "B":
            out["messages"] = [vars(p).copy() for p in team.bus.mail[role].values()]
        return out

    def step(tool, *args):
        if tool == "send":
            return team.bus.send(role, *args)
        if tool == "wait":
            return sim.hold(min(1.0, max(0.01, float(args[0]))))
        if tool == "reach" and (not sim.mixed or role == "A"):
            xyz, seconds = args
            if not 0.2 <= seconds <= 5:
                raise ValueError("duration out of bounds")
            return sim.move(role, xyz, seconds)
        if role == "B":
            if tool == "look" and args[0] in ("signal", "panel"):
                return sim.look(args[0])
            if tool == "recover" and args[0] in ("lamp", "radio"):
                return sim.recover(args[0])
        if role == "C":
            if tool == "read":
                return sim.sign("read", 0.84)
            if tool == "clear":
                return sim.sign("clear" if sim.mixed else "read", 0.69)
            if tool == "sign" and args[0] in ("up", "down", "left", "right", "check", "centre"):
                return sim.sign(args[0], 0.84 if sim.corner in ("read", "clear") else 0.46)
        if role == "A":
            if tool == "listen_layout":
                return sim.select_insert(team.bus.take("A", "layout") == "middle")
            tools = {
                "lift": sim.open,
                "slide": sim.bank,
                "press": lambda name: sim.press(name),
                "return": sim.service,
                "probe": sim.cue,
            }
            if tool in tools:
                return tools[tool](*args)
        raise PermissionError(tool)

    return observe, step
