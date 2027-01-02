"""Exercise the real Kit process, HTTP transport, four live sensors and a paired call."""

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from env.rules import ROBOTS
from tests import ISAAC
from tests.test_server import assert_public, request


@unittest.skipUnless(
    ISAAC and "FW_RENDER_GPU" in os.environ,
    "needs an isolated RTX device and Isaac Lab",
)
class LivePolicy(unittest.TestCase):
    def test_live_rtx_over_http(self):
        root = Path(__file__).resolve().parents[1]
        scratch = root / "recordings"
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as work:
            log = Path(work) / "http.log"
            with log.open("w", encoding="utf-8") as stream:
                process = subprocess.Popen(
                    [sys.executable, "-m", "env.server", "--seed", "0", "--port", "0"],
                    cwd=root,
                    stdout=stream,
                    stderr=subprocess.STDOUT,
                )
                try:
                    deadline = time.monotonic() + 600
                    while True:
                        lines = log.read_text(encoding="utf-8", errors="replace")
                        ready = [
                            line
                            for line in lines.splitlines()
                            if line.startswith("Temple ready on port ")
                        ]
                        if ready:
                            port = int(ready[-1].split()[-1])
                            break
                        if process.poll() is not None or time.monotonic() > deadline:
                            self.fail(lines[-2000:])
                        time.sleep(0.25)
                    code, first = request(port, "/start", {})
                    self.assertEqual(code, 200)
                    assert_public(self, first, (640, 360))
                    for robot in first["data"]["robots"].values():
                        self.assertEqual(robot["q"][:3], [0.0, 0.0, 0.0])
                    args = {
                        ROBOTS[0]: {
                            "action": "drive",
                            "ahead": 0.18,
                            "left": 0,
                            "turn": 0,
                        },
                        ROBOTS[1]: {"action": "hold", "seconds": 1.2},
                    }
                    code, second = request(
                        port, "/call", {"name": "act", "arguments": args}
                    )
                    self.assertEqual(code, 200)
                    assert_public(self, second, (640, 360))
                    self.assertGreater(
                        second["data"]["robots"][ROBOTS[0]]["q"][0], 0.14
                    )
                    self.assertEqual(second["data"]["hud"]["clock"], 1.2)
                    self.assertNotEqual(
                        first["pictures"]["fire_head"], second["pictures"]["fire_head"]
                    )
                    self.assertEqual(request(port, "/summary")[1]["calls"], 1)

                    # An intermediate pose violates a joint limit despite two
                    # reachable endpoints. Neither teammate may move on rejection.
                    def act(commands):
                        return request(
                            port, "/call", {"name": "act", "arguments": commands}
                        )

                    arm = {"action": "tool", "reach": 0.51, "z": 0.65}
                    code, before = act({ROBOTS[1]: arm})
                    self.assertEqual(code, 200)
                    code, error = act(
                        {ROBOTS[0]: args[ROBOTS[0]], ROBOTS[1]: dict(arm, z=0.25)}
                    )
                    self.assertEqual(code, 400)
                    self.assertEqual(set(error), {"error"})
                    self.assertEqual(request(port, "/summary")[1]["calls"], 2)
                    code, after = act({ROBOTS[1]: {"action": "hold", "seconds": 0.1}})
                    self.assertEqual(code, 200)
                    self.assertAlmostEqual(
                        after["data"]["hud"]["clock"] - before["data"]["hud"]["clock"],
                        0.1,
                    )
                    self.assertAlmostEqual(
                        before["data"]["robots"][ROBOTS[0]]["q"][0],
                        after["data"]["robots"][ROBOTS[0]]["q"][0],
                        delta=0.001,
                    )
                    closures = (
                        {"index": 0.9, "middle": 0.5, "ring": 0.1, "thumb": 0.7},
                        {"index": 0.2, "middle": 0.4, "ring": 0.8, "thumb": 0.3},
                    )
                    code, response = act(
                        {
                            role: dict(action="grip", **shape)
                            for role, shape in zip(ROBOTS, closures)
                        }
                    )
                    self.assertEqual(code, 200)
                    assert_public(self, response, (640, 360))
                    from env.allegro import flex

                    for role, shape in zip(ROBOTS, closures):
                        target = flex(**shape)
                        actual = response["data"]["robots"][role]["q"][11:]
                        self.assertLess(
                            max(abs(a - b) for a, b in zip(actual, target)), 0.01
                        )
                    self.assertEqual(
                        request(port, "/call", {"name": "reveal", "arguments": {}})[0],
                        400,
                    )
                finally:
                    process.terminate()
                    try:
                        process.wait(timeout=20)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
