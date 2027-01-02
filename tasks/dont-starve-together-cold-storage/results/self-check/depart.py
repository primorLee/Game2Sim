"""Temporary --try plans for the departure test. Run in a cold task directory."""
from pathlib import Path
import sys
import runpy

sys.path.insert(0, str(Path.cwd()))
from policies import plans
from env.rules import BOARD, SLOTS, HALF, HEIGHT, PRESS, TOP
from env.skills import Skills


def attempt(motion, panel, mode):
    if hasattr(motion, "drive_to") and not mode.startswith("undocked-"):
        motion.drive_to(0.0)
    mode = mode.removeprefix("undocked-")
    tools = Skills(motion)
    if mode == "premature":
        tools.press(PRESS, TOP)
        return
    tools.open_lid()
    cells = iter((0, 1))
    cold = iter((2, 3, 4))
    selected = plans.allocate(panel)
    if mode != "empty":
        for i, (x, y) in enumerate(BOARD):
            dst = next(cells if i in selected else cold)
            if mode == "repeat_first":
                if i == 0:
                    first = dst
                x, y = BOARD[0]
                dst = first
                if i >= 2:
                    break
            tools.pick((x, y, 0.034), force=0.12 if mode == "weak" else 6.0)
            tools.place((*SLOTS[dst], HEIGHT + HALF))
    if mode != "unsealed":
        tools.seal_lid()
    tools.press(PRESS, TOP + (0.021 if mode == "hover" else 0))


def main():
    script, mode = sys.argv[1:]
    if mode.removeprefix("undocked-") not in ("premature", "empty", "repeat_first", "weak", "unsealed", "hover"):
        raise ValueError(mode)
    # Keep the same plan name in the recording for the off-base comparison.
    label = mode.removeprefix("undocked-")
    setattr(plans, label, lambda motion, panel: attempt(motion, panel, mode))
    sys.path.insert(0, str(Path(script).resolve().parent))
    sys.argv = [script, str(Path.cwd()), "--try", label, "--seeds", "12000"]
    runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    main()
