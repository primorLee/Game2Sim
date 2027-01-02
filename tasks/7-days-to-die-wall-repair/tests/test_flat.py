"""The flat world against whole evenings in the simulator, which pilot/fresh.py wrote down."""

import json
import unittest
from pathlib import Path

from env import flat

PILOT = Path(__file__).resolve().parent.parent / "pilot"


class Flat(unittest.TestCase):
    def test_it_is_close_to_the_simulator(self):
        for name in ("evening-100-115.json", "evening-200-215.json"):
            for row in json.loads((PILOT / name).read_text(encoding="utf-8")):
                if row["completed"]:  # an evening without an end, which a plan finished
                    guess = flat.play(row["seed"], getattr(flat, row["plan"]), off=["blood_moon", *row["off"]]).seconds
                    self.assertAlmostEqual(guess, row["seconds"], delta=1.0, msg=f"{row['plan']} {row['seed']}")


if __name__ == "__main__":
    unittest.main()
