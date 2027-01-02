"""Check targets and command time only. No contacts or game outcomes are simulated."""

from env.geometry import layout
from env.motion import DT, HOME, LIMITS, SPEED, tool
from env.skills import Skills
from policies import plans


class Check(Skills):
    done = False
    action = "settle"
    opening = 0.04

    def __init__(self, seed):
        self.start = layout(seed)
        self.q = HOME.copy()
        self.steps = 0
        self.when = {}

    def pick_position(self, i):
        return self.start[i]

    def wait(self, seconds):
        self.steps += round(seconds / DT)

    def advance(self, q=None, opening=None):
        self.steps += 1
        if q is not None:
            if (
                (q < LIMITS[:, 0])
                | (q > LIMITS[:, 1])
                | (abs(q - self.q) > SPEED * DT + 1e-9)
            ).any():
                raise ValueError(f"Joint limit at {self.action}")
            self.q = q
        if opening is not None:
            self.opening = opening
        if (
            self.action.startswith("press")
            and self.action not in self.when
            and tool(self.q)[0][2] < 0.055
        ):
            self.when[self.action] = self.steps * DT


if __name__ == "__main__":
    for seed in range(16):
        check = Check(seed)
        plans.win(check)
        delta = check.when["press constructor"] - check.when["press smelter"]
        if not (12 <= delta <= 17 and delta - 12 < 6):
            raise RuntimeError(f"Seed {seed} unsuitable press timing {delta}")
        shortcut = Check(seed)
        plans.shortcut(shortcut)
        if shortcut.steps * DT > 180:
            raise RuntimeError("Shortcut exceeds watchdog")
        print(
            seed,
            round(check.steps * DT, 3),
            round(delta, 3),
            round(shortcut.steps * DT, 3),
            flush=True,
        )
