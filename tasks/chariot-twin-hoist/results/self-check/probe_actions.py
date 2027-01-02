"""Run temporary player interventions with the upstream --try path.

From a task directory, call this with the simulator's Python, the absolute path
to run_trials.py and one of the names below. Set G2S_RECORD to a fresh folder.
"""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from policies import plans


class Commands:
    """Change public requests only. No access to object poses, contacts or score."""

    def __init__(self, pair, test):
        self.pair, self.test, self.stops = pair, test, 0
        self.signs = {k: list(v) if isinstance(v, list) else v
                      for k, v in pair.signs.items()}
        self.ids = pair.ids
        if test == "beside":
            for i in (0, 1):
                self.signs["targets"][i] -= 95 * self.signs["direction"]
        if test == "twice":
            for k in ("targets", "heights"):
                self.signs[k][1] = self.signs[k][0]
        if test == "miss_bed":
            self.signs["targets"][2] -= 250 * self.signs["direction"]

    def move(self, *args):
        self.pair.move(*args)

    def grip(self, opening):
        self.pair.grip(0.08 if self.test == "empty" else opening)

    def drive(self, targets, speed, shape):
        self.stops += 1
        if self.test == "twice" and self.stops == 2:
            sign = self.signs["direction"]
            self.pair.drive([v + sign * 0.28 for v in targets], speed, shape=shape)
        self.pair.drive(targets, speed, shape=shape)

    def wait(self, seconds):
        self.pair.wait(seconds)
        if self.test == "drop_early" and self.stops == 1 and seconds == 2.94:
            self.pair.grip(0.08)
            self.pair.wait(2.0)
        if self.test == "shove" and self.stops == 0 and seconds == 0.50:
            self.pair.wheels(0.48 * self.signs["direction"], 0.50, accel=1.2)
            self.pair.grip(0.08)
            self.pair.wait(2.0)


def main():
    runner, label = sys.argv[1:]
    if label not in {"empty", "beside", "twice", "drop_early", "miss_bed", "shove"}:
        raise ValueError(label)
    setattr(plans, label, lambda pair: plans.win(Commands(pair, label)))
    sys.path.insert(0, str(Path(runner).resolve().parent))
    sys.argv = [runner, str(Path.cwd()), "--try", label, "--seeds", "52000"]
    runpy.run_path(runner, run_name="__main__")


if __name__ == "__main__":
    main()
