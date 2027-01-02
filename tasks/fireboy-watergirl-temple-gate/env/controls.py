"""Shared two-Panda policy boundary. No layout, object query, contact or automatic target selection."""

from math import floor, isfinite

from env.robot import CONTROL_S, JOINTS, OPEN
from env.rules import ROBOTS, value
from env.skills import ZERO

PERIOD = 0.10


def instruction():
    """Public objective for a team policy, independent of the layout and the plans."""
    return (
        f"Clear the facility together in {value('time_limit'):g} s. "
        "Fire (copper) may cross the hot grating and lift red specimens. "
        "Water (slate) may cross the flooded grating and lift blue specimens. "
        "Toxic sludge disables either robot. "
        f"Grip each of the {value('gems')} crystals and raise it at least "
        f"{100 * value('gem_lift'):g} cm for {value('gem_hold_s'):.2f} s. "
        "Carry it without breaking the grip. Lower inside the rim of its matching "
        "colour and number, release and leave it resting in the basin for "
        f"{value('settle_s'):.2f} s. Leave all six in place. "
        "Gate A responds to pressure on either spring deck. "
        f"Gate B opens when the hinged lever latches at {value('lever_angle'):g} degrees. "
        f"Gate C needs the {value('crate_mass'):g} kg crate at rest. "
        f"Finish with both robots fully inside the matching exits for {value('exit_hold_s'):.2f} s. "
        "Do not obstruct a closing gate, leave the enclosure or lift the other colour."
    )


def tool(robot, request):
    """Compile numeric tool arguments to motor references without querying the scene."""
    if not request:
        return iter(())

    def named(commands):
        # A rejected partner motion must leave this arm's command state intact.
        robot.action = kind
        yield from commands

    kind = request["action"]
    params = {k: float(v) for k, v in request.items() if k != "action"}
    if not all(isfinite(v) for v in params.values()):
        raise ValueError("expected finite SI arguments")
    if kind == "drive" and set(params) == {"x", "y", "yaw"}:
        return robot.drive_to(**params, speed=0.67)
    if kind == "tool" and set(params) == {"z", "reach"}:
        if not 0.05 <= params["z"] <= 1.2 or not 0.28 <= params["reach"] <= 0.76:
            raise ValueError("outside the downward working envelope")
        return named(robot._tool(**params))
    if kind == "grip" and set(params) == {"gap"} and 0 <= params["gap"] <= 2 * OPEN:
        return named(robot._fingers(params["gap"] / 2))
    if kind == "hold" and set(params) == {"seconds"} and 0 < params["seconds"] <= 30:
        return robot.wait(params["seconds"], "hold")
    raise ValueError(
        "expected drive(x,y,yaw), tool(z,reach), grip(gap), or hold(seconds)"
    )


class Controller:
    """One team controller per episode. Choose raw targets or incremental tool calls at reset."""

    def __init__(self, env, render=True):
        self._env = env
        self._render = render
        self._mode = None

    def observe(self):
        return self._env.observe(render=self._render)

    def _validate(self, mode, actions):
        if self._mode and mode != self._mode:
            raise ValueError("select a single interface for the episode")
        if not set(actions) <= set(ROBOTS):
            raise ValueError("unknown robot")

    def step(self, targets):
        """10 Hz absolute joint references. Interpolate from the last command, not a measured contact."""
        self._validate("joint", targets)
        starts = {r: c.q for r, c in zip(ROBOTS, self._env._commands)}
        velocities = {}
        for r, end in targets.items():
            if len(end) != len(JOINTS) or not all(isfinite(x) for x in end):
                raise ValueError("expected 13 joint references")
            velocities[r] = tuple((b - a) / PERIOD for a, b in zip(starts[r], end))
        self._mode = "joint"
        for k in range(1, round(PERIOD / CONTROL_S) + 1):
            commands = {}
            for r, dq in velocities.items():
                commands[r] = (
                    tuple(a + k * CONTROL_S * v for a, v in zip(starts[r], dq)),
                    dq,
                )
            self._env.step(commands)
            if self._env.over:
                break
        return self.observe()

    def call(self, actions, budget_s=10.0):
        """Concurrent blocking tools. An obstructed drive stops after the budget, without a success bit."""
        self._validate("tool", actions)
        if not CONTROL_S <= budget_s <= 30.0:
            raise ValueError("choose a budget from one motor tick to 30 seconds")
        robots = self._env.pandas
        streams = [
            tool(panda, actions.get(name)) for panda, name in zip(robots, ROBOTS)
        ]
        self._mode = "tool"
        # A budget includes whole servo ticks only. Tolerate binary rounding at
        # exact tick boundaries, e.g. 0.29 / 0.01 just below 29.
        for _ in range(floor(budget_s / CONTROL_S + 1e-9)):
            if self._env.over:
                break
            commands = [next(stream, None) for stream in streams]
            if not any(commands):
                break
            self._env._advance(
                [
                    cmd or prev._replace(dq=ZERO, action="idle")
                    for cmd, prev in zip(commands, self._env._commands)
                ]
            )
        # Keep the next command continuous if a drive was blocked or a tool ran out of time.
        for panda in robots:
            x, y, yaw = panda.encoder()[:3]
            panda.q = (float(x), float(y), float(yaw), *panda.q[3:])
        return self.observe()
