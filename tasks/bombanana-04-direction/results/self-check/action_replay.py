"""Matched open-loop replay. Never copy poses, forces, chip commands, or game events.

The only input from the successful run is (actuator names, 100 Hz references).
The test fixture is reconstructed independently for each trial.
"""

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np


def replay(path, seed, fit="shifted", save=None):
    from env.control import JointSession

    with np.load(path, allow_pickle=False) as src:
        names = tuple(json.loads(str(src["metadata"]))["robot_motors"])
        commands = src["motor_commands"]
        if int(src["controller_hz"]) != 100:
            raise ValueError("wrong frequency")
    session = JointSession(seed, profile=fit, record=save is not None)
    if names != session.motors or commands.shape[1] != len(names):
        raise ValueError("different morphology")
    if not all(n.startswith(("A_", "B_", "C_")) for n in names):
        raise ValueError("unexpected channel")
    try:
        for i, row in enumerate(commands):
            color, step, marks, status, t = session.tick(
                {r: row[indices] for r, indices in session.groups.items()}
            )
            if session.done:
                break
        at_end = status
        progress = color + step
        # If an action tape runs out early hold its final motor references.
        # Report the score there separately from the eventual deadline.
        while not session.done:
            color, step, marks, status, t = session.tick({})
        return dict(
            seed=seed,
            mount=fit,
            commands_used=i + 1,
            commands_total=len(commands),
            at_last_command=at_end,
            progress_at_last_command=progress,
            completed=int(status == "cleared"),
            steps=color + step,
            strikes=marks,
            status=status,
            seconds=t,
            terminal=session._sim.game.events[-1]["event"],
        )
    finally:
        session.close(save)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", type=Path)
    parser.add_argument("--seeds", type=int, nargs="+", default=list(range(16)))
    parser.add_argument("--dir", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--record-example", action="store_true")
    args = parser.parse_args()
    task = args.task.resolve()
    sys.path.insert(0, str(task))
    model = json.loads((task / "task.json").read_text())["arm_model"]
    base = args.dir or task / "recordings"
    dest = args.out or Path(__file__).resolve().parent / "observations" / (model + "-tapes.csv")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with dest.open("w", newline="") as stream:
        writer = None
        for seed in args.seeds:
            for fit in ("shifted", "refit"):
                save = base / f"tape-{fit}-{seed}.npz" if args.record_example and seed == 0 else None
                row = replay(base / f"win-{seed}.npz", seed, fit, save)
                if writer is None:
                    writer = csv.DictWriter(stream, fieldnames=list(row))
                    writer.writeheader()
                writer.writerow(row)
                stream.flush()
                print(model, seed, fit, row["terminal"], row["steps"], row["seconds"], flush=True)


if __name__ == "__main__":
    main()
