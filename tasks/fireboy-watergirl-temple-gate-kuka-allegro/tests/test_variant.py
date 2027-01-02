"""Protect the original comparison without importing a sibling task.

The four values below were measured by running the same JSON projections
inside the reference task at 49cf127. They cover the contents of the
layouts, not just uniqueness, counts or aggregate statistics.
"""

import hashlib
import json
import re
import unittest
from pathlib import Path
from unittest.mock import patch

from analysis import sweep
from analysis.audit import blocked_drive
from analysis.release import MEDIA
from env.calibrate_time import BUILD
from env.layout import CHAMBERS, HALF, HEIGHT, LENGTH, build
from env.rules import MILESTONES, NUMBERS, RULES

ROOT = Path(__file__).resolve().parents[1]


def fingerprint(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


class TempleComparison(unittest.TestCase):
    def test_all_reference_layouts(self):
        self.assertEqual(
            (LENGTH, 2 * HALF, HEIGHT, len(CHAMBERS)), (24.8, 11.6, 3.8, 6)
        )
        self.assertEqual(
            fingerprint([build(seed) for seed in range(160)]),
            "a29e4dcc27ae0c55361a17a7d84e75b58a7ede649613ac43881341f27c5dddf7",
        )

    def test_same_rule_switches_and_physical_thresholds(self):
        self.assertEqual(MILESTONES, 13)
        # Allow the rationale text to name the new hand and build run.
        self.assertEqual(
            fingerprint({k: v[:3] for k, v in NUMBERS.items()}),
            "e8854362c34cbdb03fd082597159cebb4ef7dff8095eb901bdcb3de0c8d1ea0b",
        )
        self.assertEqual(
            fingerprint(RULES),
            "52d5547f03de7d9b998c9030c767fb53d714a8d3f9d8eda1fe3696b09decb3b0",
        )

    def test_same_scenery_and_typefaces(self):
        manifest = json.loads((ROOT / "env/assets.json").read_text(encoding="utf-8"))
        self.assertEqual(
            fingerprint(
                {k: manifest[k] for k in ("models", "surfaces", "skies", "fonts")}
            ),
            "5fdd38acda154205834fb42906636e8fa510ab8c4557c3a11b07dcf07974922b",
        )

    def test_team_and_decision(self):
        task = json.loads((ROOT / "task.json").read_text(encoding="utf-8"))
        self.assertEqual(task["id"], "fireboy-watergirl-temple-gate-kuka-allegro")
        self.assertEqual(
            task["robot"], {"base": "wheeled", "hand": "dexterous", "robots": 2}
        )
        self.assertEqual(task["game"], "Fireboy and Watergirl")
        self.assertEqual(task["ability"], "Cooperation")
        self.assertEqual(task["simulator"], "Isaac Sim 5.1.0 with Isaac Lab 2.3.2")
        self.assertEqual(task["tested_rule"], "button_requires_hold")
        self.assertEqual(
            task["prohibited_events"],
            ["through_a_wall", "gate_wedged", "wrong_element_gem"],
        )
        self.assertIsNone(task["on_github"])
        self.assertEqual(task["seeds"], list(range(16)))
        self.assertEqual(list(BUILD), list(range(20, 36)))
        self.assertEqual(
            task["plans"],
            {
                "win": "cooperate_and_hold",
                "lose": "rush_without_holding",
                "shortcut": "cross_goo_bypass",
            },
        )

    def test_both_guides_point_to_the_same_release_subtree(self):
        dataset = "lyang116/fireboy-watergirl-temple-gate"
        prefix = f"https://huggingface.co/datasets/{dataset}/resolve/v3/kuka-allegro/"
        files = set(MEDIA) | {
            f"recordings/cooperate_and_hold-{s}.json.gz" for s in range(16)
        }
        self.assertEqual(len(files), 22)
        for name in ("README.md", "ASSETS.md"):
            guide = (ROOT / name).read_text(encoding="utf-8")
            with self.subTest(guide=name):
                urls = set(
                    re.findall(
                        r"https://huggingface[.]co/[^ )\n]+/resolve/[^ )\n]+", guide
                    )
                )
                self.assertEqual(urls, {prefix + f for f in files})
                self.assertIn(
                    f"hf download {dataset} --repo-type dataset --revision v3 "
                    '--include "kuka-allegro/*" --local-dir '
                    "tasks/fireboy-watergirl-temple-gate-kuka-allegro/downloads",
                    guide,
                )


class SurveyReceipts(unittest.TestCase):
    def setUp(self):
        self.data = [
            {"seed": str(i), "start": f"{i:010x}", "sha256": f"{i:064x}"}
            for i in range(160)
        ]
        self.wins = [
            dict(self.data[i], condition="win", same_bytes="1", same_row_and_events="1")
            for i in (*range(16), *range(100, 104))
        ]

    def test_only_exact_replays_identify_the_reference_wins(self):
        with patch.object(sweep, "rows", return_value=self.wins):
            self.assertEqual(len(sweep.replay_hashes()), 20)
        for bad in [
            self.wins[:-1],
            self.wins + [self.wins[0]],
            [dict(self.wins[0], same_bytes="0"), *self.wins[1:]],
            [dict(self.wins[0], same_row_and_events="0"), *self.wins[1:]],
        ]:
            with (
                patch.object(sweep, "rows", return_value=bad),
                self.assertRaises(ValueError),
            ):
                sweep.replay_hashes()

    def test_survey_binds_declared_and_unseen_seeds(self):
        official = {int(r["seed"]): r["sha256"] for r in self.wins}
        hashes = sweep.survey_hashes(self.data, official)
        self.assertEqual(sorted(hashes), list(range(160)))
        for seed in (0, 15, 100, 103):
            with self.subTest(seed=seed), self.assertRaises(ValueError):
                sweep.survey_hashes(self.data, {**official, seed: "f" * 64})
        for column in ("seed", "start", "sha256"):
            data = [r.copy() for r in self.data]
            data[159][column] = data[158][column]
            with self.subTest(column=column), self.assertRaises(ValueError):
                sweep.survey_hashes(data, official)


class DriveRetryAudit(unittest.TestCase):
    def test_accept_only_guarded_retries_of_the_receiving_robot(self):
        drive = {
            "t": 15.13,
            "robot": "kuka_water",
            "action": "drive",
            "score": 0,
            "milestones": 1,
        }
        stop = dict(drive, t=17.77, action="drive blocked")
        resume = dict(drive, t=18.07)
        again = dict(stop, t=18.08)

        def audit(*events):
            return blocked_drive(list(events), [drive], "kuka_water", "fixture")

        self.assertEqual(audit(drive, stop), [stop])
        self.assertEqual(audit(drive, stop, resume, again), [stop, resume, again])
        for invalid in (
            (dict(drive, t=15.12), stop),
            (drive, dict(stop, robot="kuka_fire")),
            (drive, stop, resume),
            (drive, stop, dict(resume, action="grasp red_gem_2"), again),
            (drive, stop, dict(resume, t=18.06), again),
            (drive, stop, dict(resume, t=18.0699), again),
            (drive, stop, resume, dict(again, t=18.075)),
            (drive, stop, dict(resume, milestones=2), again),
        ):
            with self.subTest(events=invalid), self.assertRaises(ValueError):
                audit(*invalid)
