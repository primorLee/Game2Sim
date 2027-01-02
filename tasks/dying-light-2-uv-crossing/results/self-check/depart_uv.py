"""Temporary --try plans for the UV crossing. Run in a crossing task directory."""
from pathlib import Path
import sys
import runpy

sys.path.insert(0, str(Path.cwd()))
from policies import plans


def attempt(robot, points, mode):
    route = points.copy()
    x, y = route["uv"]
    if mode == "other_side":
        route["uv"] = (x, -y)
    elif mode == "short_stop":
        route["end"] -= 0.82
    elif mode == "miss_uv":
        route["uv"] = (x, y * 0.25)
    elif mode == "hesitate":
        robot.wait(5.0)
    else:
        raise ValueError(mode)
    plans.win(robot, route)


def main():
    script, mode, *extra = sys.argv[1:]
    seeds = extra[0] if extra else "12000"
    if mode not in ("bump", "sprint"):
        setattr(plans, mode, lambda robot, points: attempt(robot, points, mode))
    sys.path.insert(0, str(Path(script).resolve().parent))
    sys.argv = [script, str(Path.cwd()), "--try", mode, "--seeds", seeds]
    runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    main()
