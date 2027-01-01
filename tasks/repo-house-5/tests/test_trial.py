"""How a recorded game becomes a row of the table, and whether the two games that come with the task fit it. Needs nothing."""

import csv
import json
import unittest
from pathlib import Path

from env.trial import report

TASK = Path(__file__).resolve().parents[1]
GAMES = TASK / "results/games"


def record(outcome="won", events=(), **more):
    things = [{"name": "camera", "worth": 2900}, {"name": "laptop", "worth": 2200}]
    base = {"outcome": outcome, "seconds": 12.5, "delivered": 5100, "score": 100.0, "problem": "", "valuables": things, "start": {"robot": [0.0]}}
    return {**base, "events": [{"time": 1.0, "row": -1, "dollars": 0.0, "note": "", **e} for e in events], **more}


class Report(unittest.TestCase):
    def test_only_a_won_game_is_completed(self):
        ends = {outcome: report(record(outcome)) for outcome in ("won", "dead", "late", "crushed", "gave up")}
        self.assertEqual([end for end, told in ends.items() if told["completed"]], ["won"])
        self.assertEqual([end for end, told in ends.items() if told["timed_out"]], ["late"])

    def test_the_score_of_the_game_is_what_was_delivered(self):
        told = report(record())
        self.assertEqual((told["source_score"], told["benchmark_score"], told["seconds"]), (5100, 100.0, 12.5))

    def test_an_event_names_the_thing_and_what_it_cost(self):
        told = report(record(events=[{"what": "bump", "row": 0, "dollars": 145.0, "note": "medium"}]))
        self.assertEqual(told["events"], [{"t": 1.0, "event": "bump", "thing": "camera 0", "dollars": 145.0, "note": "medium"}])

    def test_a_blow_costs_health_and_no_money(self):
        told = report(record("dead", [{"what": "hurt", "dollars": 35.0, "note": "a machine"}]))
        self.assertEqual(told["events"], [{"t": 1.0, "event": "hurt", "health": 35.0, "note": "a machine"}])

    def test_pressing_a_thing_through_a_wall_is_forbidden(self):
        told = report(record("dead", [{"what": "broken", "row": 1, "dollars": 2200.0, "note": "through a wall"}]))
        forbidden = json.loads((TASK / "task.json").read_text(encoding="utf-8"))["prohibited_events"]
        self.assertIn(told["events"][0]["event"], forbidden)


@unittest.skipUnless(GAMES.exists(), "the recorded games are not here")
class RecordedGames(unittest.TestCase):
    def test_they_are_the_games_of_the_table(self):
        with (TASK / "results/trials.csv").open(encoding="utf-8", newline="") as table:
            rows = {(row["condition"], row["seed"]): row for row in csv.DictReader(table)}
        for name, condition in (("win-0", "win"), ("lose-0", "lose")):
            told, row = report(json.loads((GAMES / f"{name}.json").read_text(encoding="utf-8"))), rows[condition, "0"]
            self.assertEqual(told["completed"], condition == "win")
            self.assertAlmostEqual(told["benchmark_score"], float(row["benchmark_score"]))
            self.assertAlmostEqual(told["seconds"], float(row["seconds"]))


if __name__ == "__main__":
    unittest.main()
