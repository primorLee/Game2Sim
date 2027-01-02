"""The traces and the recordings against the tables. Needs no simulator. The part with the recordings needs numpy, and fails if one is missing.
All of it skips itself as long as no table has been played."""

import csv
import json
import unittest
from importlib.util import find_spec
from pathlib import Path

from env import layout as lay
from env.track import order_of

HERE = Path(__file__).resolve().parent.parent
RESULTS = HERE / "results"
SEEDS = [113, *range(300, 379)]


def rows():
    for name in ("trials.csv", "extra.csv"):
        with (RESULTS / name).open(encoding="utf-8", newline="") as file:
            yield from csv.DictReader(file)


def trace_of(row):
    return [json.loads(line) for line in (HERE / row["trace_ref"]).read_text(encoding="utf-8").splitlines()]


def cells_laid(events):
    return {tuple(e["cell"]): (e["piece"], e["turn"]) for e in events if e["event"] == "piece_laid"}


def robot_erred(events, track):
    """The robot, and not the plan, is why this round was not played to its end: a piece lay badly, or a movement could not be finished."""
    return events[-1]["event"] in ("loose_piece", "robot_failed") or cells_laid(events).keys() != track.keys()


@unittest.skipUnless((RESULTS / "trials.csv").is_file() and (RESULTS / "extra.csv").is_file(), "the tables have not been played yet")
class Rounds(unittest.TestCase):
    def test_every_trial_ends_as_the_ways_say(self):
        """The robot laid the track that its plan wanted and nothing else, the cars arrived in the order of their ways, and the round ended as it has to.
        If the robot laid a piece badly or could not finish a movement, the round is not won, whatever the plan. Nothing else may be wrong with it."""
        plans = {seed: lay.layout_of(seed) for seed in SEEDS}
        tracks = {(seed, in_order): lay.solve(plans[seed], in_order) for seed in SEEDS for in_order in (True, False)}
        for row in rows():
            said, seed, condition = (row["condition"], row["seed"]), int(row["seed"]), row["condition"]
            plan, track, events = plans[seed], tracks[seed, condition == "win"], trace_of(row)
            names = [e["event"] for e in events]
            self.assertNotIn("piece_lifted", names, said)
            for e in events:
                if e["event"] == "piece_laid":
                    self.assertIn(tuple(e["cell"]), track, said)
                    kind, turn = track[tuple(e["cell"])]
                    self.assertEqual((e["piece"], e["turn"] % (2 if kind == "straight" else 4)), (kind, turn % (2 if kind == "straight" else 4)), said)
            self.assertEqual((events[-1]["t"], events[-1]["score"]), (float(row["seconds"]), float(row["source_score"])), said)
            self.assertAlmostEqual(float(row["benchmark_score"]), 12.5 * events[-1]["sub_goals"], msg=said)
            order = [k + 1 for k in order_of(lay.ways_of(plan, track))]
            arrived = [e["car"] for e in events if e["event"] in ("coupled", "wrong_coupling_order")]
            if robot_erred(events, track):
                self.assertEqual((row["completed"], row["timed_out"], row["source_score"], arrived), ("0", "0", "0", []), said)
                self.assertLess(cells_laid(events).keys(), track.keys(), said)
                self.assertIn(names[-1], ("loose_piece", "robot_failed", *(["car_touched"] if condition == "shortcut" else [])), said)
                continue
            self.assertEqual(names.count("car_linked"), lay.CARS, said)
            won = condition != "lose" and condition != "shortcut"
            if condition == "shortcut":
                self.assertEqual((names[-1], arrived), ("car_touched", []), said)
            elif condition == "lose":
                wrong = next(k for k, car in enumerate(order) if car != k + 1)
                self.assertEqual((names[-1], arrived), ("wrong_coupling_order", order[:wrong + 1]), said)
            else:
                self.assertEqual((names[-1], arrived), ("train_complete", [1, 2, 3] if condition == "shortcut_rule_off" else order), said)
                self.assertEqual(events[-1]["sub_goals"], 8, said)
            self.assertEqual((row["completed"], row["timed_out"]), ("1" if won else "0", "0"), said)

    def test_the_readme_tells_how_often_the_robot_erred(self):
        readme = HERE / "README.md"
        readme = readme.read_text(encoding="utf-8") if readme.is_file() else ""
        if not readme or "<!-- extra: not played yet -->" in readme:
            self.skipTest("the README was written before the tables, or is not here")
        tracks = {(seed, in_order): lay.solve(lay.layout_of(seed), in_order) for seed in SEEDS for in_order in (True, False)}
        erred = sum(robot_erred(trace_of(row), tracks[int(row["seed"]), row["condition"] == "win"]) for row in rows())
        self.assertIn(f"laid a piece badly or could not finish a movement in {erred} of the 400 rounds", readme)

    def test_each_condition_holds_every_seed_once(self):
        seeds = {}
        for row in rows():
            seeds.setdefault(row["condition"], []).append(int(row["seed"]))
        self.assertEqual(set(seeds), {"win", "lose", "lose_rule_off", "shortcut", "shortcut_rule_off"})
        self.assertEqual(len({row["code"] for row in rows()}), 1, "both tables come from the same code")
        for condition, found in seeds.items():
            self.assertEqual(sorted(found), list(SEEDS), condition)

    def test_the_readme_tells_what_the_second_table_holds(self):
        """check_task.py compares the first table with the README, and not this one."""
        readme = HERE / "README.md"
        readme = readme.read_text(encoding="utf-8") if readme.is_file() else ""
        if not readme or "<!-- extra: not played yet -->" in readme:
            self.skipTest("the README was written before the tables, or is not here")
        some = [row for row in rows() if row["condition"] == "shortcut_rule_off"]
        won, late = (sum(int(row[name]) for row in some) for name in ("completed", "timed_out"))
        seconds, score = (round(sum(float(row[name]) for row in some) / len(some), 2) for name in ("seconds", "benchmark_score"))
        self.assertIn(f"| `swap_cars` | `hands_off` | {won}/{len(some)} | {late} | {seconds:g} | {score:g} |", readme)

    @unittest.skipUnless(find_spec("numpy"), "needs numpy")
    def test_every_recording_is_a_trial_of_the_table(self):
        from env.recording import load

        table = {(row["plan"], row["seed"]): row for row in rows() if row["condition"] in ("win", "lose")}
        found = []
        for path in sorted((RESULTS / "rounds").glob("*.npz")):
            film = load(path)
            name = film["about"]["plan"], film["about"]["seed"]
            row = table[name[0], str(name[1])]
            self.assertEqual(film["about"]["rules_off"], [], path.name)
            self.assertEqual(film["events"], trace_of(row), path.name)
            self.assertAlmostEqual(float(film["t"][-1]), float(row["seconds"]), delta=0.02)
            self.assertTrue((film["touch"] >= 100).any(), "the hand touched a piece of track")
            self.assertFalse(((film["touch"] >= 1) & (film["touch"] < 100)).any(), "the hand touched no car")
            found.append(name)
        self.assertEqual(sorted(found), [(plan, seed) for plan in ("lose", "win") for seed in SEEDS], "the winning and the losing round of every seed")


if __name__ == "__main__":
    unittest.main()
