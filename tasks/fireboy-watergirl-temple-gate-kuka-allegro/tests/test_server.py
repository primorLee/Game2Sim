"""Use an actual loopback HTTP client and inject extra fields at every boundary."""

import base64
import json
import struct
import threading
import unittest
import zlib
from http.client import HTTPConnection
from math import pi

from env.rules import ROBOTS
from env.server import EYES, LIMIT, Session, make_server


class Image:
    shape = (2, 3, 3)
    itemsize = 1

    def tobytes(self):
        return bytes(range(18))


class Stub:
    def __init__(self):
        self.sent = []
        self.done = False

    def observe(self):
        q = [2.75, -1.5, pi / 2, *[0.1] * 24]
        return {
            "seed": 42,
            "stations": [0, 0],
            "robots": {
                r: {"q": q, "dq": [0.0] * 27, "contacts": [1, 2]} for r in ROBOTS
            },
            "rgb": dict.fromkeys((*EYES, "overview"), Image()),
            "hud": {
                "clock": len(self.sent),
                "deadline": 300,
                "score": 0,
                "gems": [],
                "ended": self.done,
                "result": "timed_out" if self.done else "",
                "milestones": 0,
                "layout": {},
                "bilateral": True,
            },
        }

    def call(self, actions, budget_s):
        self.sent.append((actions, budget_s))
        return self.observe()

    def step(self, targets):
        self.sent.append(targets)
        return self.observe()


def request(port, path, body=None, method=None):
    client = HTTPConnection("localhost", port, timeout=100)
    try:
        data = (
            json.dumps(body).encode()
            if body is not None and not isinstance(body, bytes)
            else body
        )
        client.request(method or ("GET" if body is None else "POST"), path, data)
        response = client.getresponse()
        return response.status, json.loads(response.read())
    finally:
        client.close()


def assert_public(test, obs, shape):
    test.assertEqual(set(obs), {"data", "pictures"})
    test.assertEqual(set(obs["pictures"]), set(EYES))
    data = obs["data"]
    test.assertEqual(set(data), {"hud", "robots"})
    test.assertEqual(
        set(data["hud"]),
        {"clock", "deadline", "score", "gems", "ended", "result", "milestones"},
    )
    test.assertEqual(set(data["robots"]), set(ROBOTS))
    for state in data["robots"].values():
        test.assertEqual(set(state), {"q", "dq"})
        test.assertEqual([len(state[k]) for k in ("q", "dq")], [27, 27])
    for image in obs["pictures"].values():
        binary = base64.b64decode(image, validate=True)
        test.assertEqual(binary[:8], b"\x89PNG\r\n\x1a\n")
        test.assertEqual(struct.unpack(">II", binary[16:24]), shape)
        test.assertEqual(binary[24:26], bytes((8, 2)))
        pos = 8
        data = b""
        while pos < len(binary):
            n = struct.unpack(">I", binary[pos : pos + 4])[0]
            chunk = binary[pos + 4 : pos + n + 8]
            test.assertEqual(
                struct.unpack(">I", binary[pos + n + 8 : pos + n + 12])[0],
                zlib.crc32(chunk),
            )
            if chunk.startswith(b"IDAT"):
                data += chunk[4:]
            pos += 12 + n
        raw = zlib.decompress(data)
        test.assertEqual(len(raw), (1 + 3 * shape[0]) * shape[1])
        if shape == (3, 2):
            test.assertEqual(raw, b"\0" + bytes(range(9)) + b"\0" + bytes(range(9, 18)))
        else:
            test.assertGreater(len(set(raw)), 64)


class Protocol(unittest.TestCase):
    def setUp(self):
        self.backend = Stub()
        server = make_server(Session(self.backend), port=0)
        self.port = server.server_port
        worker = threading.Thread(
            target=server.serve_forever, kwargs={"poll_interval": 0.01}
        )
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(worker.join)
        self.addCleanup(server.shutdown)

    def query(self, path, body=None, status=200):
        code, result = request(self.port, path, body)
        self.assertEqual(code, status)
        return result

    def test_one_session_four_png_and_relative_odometry(self):
        public = self.query("/instructions")["instructions"]
        self.assertNotIn("seed", public)
        self.assertIn("basin", public)
        self.assertEqual([a["name"] for a in self.query("/tools")], ["act", "joints"])
        self.assertEqual(self.query("/summary"), {"outcome": "ready", "calls": 0})
        self.query("/call", {}, 409)
        first = self.query("/start", {})
        assert_public(self, first, (3, 2))
        self.assertEqual(first, self.query("/start", b""))
        self.assertEqual(first["data"]["robots"][ROBOTS[0]]["q"][:3], [0.0] * 3)
        self.backend.done = True
        action = {
            "name": "act",
            "arguments": {
                ROBOTS[0]: {"action": "drive", "ahead": 1, "left": 0.5, "turn": 0},
                ROBOTS[1]: {"action": "hold", "seconds": 1},
                "budget_s": 4,
            },
        }
        answer = self.query("/call", action)
        assert_public(self, answer, (3, 2))
        sent, budget = self.backend.sent[0]
        self.assertEqual(budget, 4)
        self.assertAlmostEqual(sent[ROBOTS[0]]["x"], 2.25)
        self.assertAlmostEqual(sent[ROBOTS[0]]["y"], -0.5)
        self.assertEqual(
            self.query("/summary"),
            {"outcome": "timed_out", "calls": 1, "hud": answer["data"]["hud"]},
        )
        self.query("/call", action, 409)
        self.assertEqual(self.query("/start", {}), answer)

    def test_paired_motion_validation_is_atomic(self):
        self.query("/start", {"seed": 1}, 400)
        self.query("/start", {})
        for body in [
            b"{",
            b"[1]",
            {},
            {"name": "reset", "arguments": {}},
            {"name": "act", "arguments": {"bad": {}}},
            {"name": "joints", "arguments": {ROBOTS[0]: [1.0] * 13}},
        ]:
            self.query("/call", body, 400)
        for motion in [
            {"action": "hold", "seconds": False},
            {"action": "grasp", "object": "gem"},
            {"action": "drive", "x": 0, "y": 0, "yaw": 0},
            {"action": "grip", "gap": 0.035},
            {"action": "grip", "index": 1, "middle": 1, "ring": 1},
            {"action": "grip", "index": 1, "middle": 1, "ring": -1, "thumb": 0.5},
            {
                "action": "grip",
                "index": 1,
                "middle": 1,
                "ring": 1,
                "thumb": float("nan"),
            },
            {"action": "tool", "reach": 1e100, "z": 0.6},
        ]:
            args = {ROBOTS[0]: {"action": "hold", "seconds": 0.2}, ROBOTS[1]: motion}
            self.query("/call", {"name": "act", "arguments": args}, 400)
        self.query("/call", b" " * (LIMIT + 1), 413)
        self.query("/survey", status=404)
        self.query("/unknown", {}, 404)
        self.assertEqual(self.backend.sent, [])

    def test_joint_references_are_local_to_each_start(self):
        self.query("/start", {})
        self.query("/call", {"name": "joints", "arguments": {ROBOTS[1]: [0.0] * 27}})
        self.assertEqual(self.backend.sent[0][ROBOTS[1]][:3], [2.75, -1.5, pi / 2])
        self.query(
            "/call",
            {"name": "act", "arguments": {ROBOTS[1]: {"action": "hold", "seconds": 1}}},
            400,
        )
        self.assertEqual(self.query("/summary")["calls"], 1)
