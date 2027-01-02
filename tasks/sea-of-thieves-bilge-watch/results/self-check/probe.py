"""Player-side probes. Use Isaac Python inside one of the three task folders."""
from pathlib import Path
import runpy
import sys


def probe(mode, plans, robot, chart):
    if mode in {"depth20", "along20"}:
        # Exploratory split on both halves of the two pairs with a G1 failure.
        known = dict(chart)
        axes = ("x",) if mode == "depth20" else ("bay", "far")
        for key in axes:
            known[key] = round(chart[key] * 5) / 5
        known["leaks"] = robot.read()["leaks"]
        return plans.win(robot, known)
    if mode.startswith("grid"):
        # Only map precision changes. Live leaks are still on the public gauges.
        cells_per_m = {"grid05": 20, "grid10": 10, "grid20": 5}[mode]
        known = {key: round(chart[key] * cells_per_m) / cells_per_m
                 for key in ("x", "bay", "far")}
        known["leaks"] = robot.read()["leaks"]
        return plans.win(robot, known)
    if mode == "wrong_side":
        shifted = dict(chart, bay=-chart["bay"], far=-chart["far"])
        return plans.win(robot, shifted)
    if mode in {"repeat", "repeat_dry"}:
        plans.visit(robot, chart, "N")
        plans.visit(robot, chart, "N")
        return
    if mode in {"empty", "empty_dry"}:
        # A fifth tip cannot create another set of nine balls.
        return plans.execute(robot, chart, "BBBBBNF")
    if mode == "late":
        robot.wait(11.2)
        return plans.win(robot, chart)
    if mode == "outside":
        # Approach a point beside the rocker.
        return plans.visit(robot, dict(chart, bay=chart["bay"] * 0.45), "B")
    raise ValueError(mode)


def main():
    script, mode, seeds = sys.argv[1:]
    sys.path.insert(0, str(Path.cwd()))
    from policies import plans
    if mode not in {"short_board", "short_bail", "save_trip", "chart_only"}:
        setattr(plans, mode, lambda robot, chart: probe(mode, plans, robot, chart))
    sys.path.insert(0, str(Path(script).resolve().parent))
    sys.argv = [script, str(Path.cwd()), "--try", mode, "--seeds", seeds]
    if mode in {"repeat_dry", "empty_dry"}:
        sys.argv.extend(["--off", "inflow"])
    runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    main()
