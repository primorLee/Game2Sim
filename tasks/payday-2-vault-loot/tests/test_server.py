"""Exercise the HTTP boundary over real loopback sockets without third-party imports."""

import base64
import json
import struct
import sys
import threading
import unittest
import zlib
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from types import SimpleNamespace
from unittest.mock import Mock, patch

from env.server import episode, make_server, pack

FIELDS = {"clock", "deadline", "detection", "opened", "bags", "score", "benchmark", "ended", "reason"}
EXTRAS = {"seed": 981, "schedule": "private", "bags_xy": [[1, 2]], "grasp": True, "vision": [True, False]}


class Pixels:
    shape = (1, 2, 3)

    def __init__(self, value):
        self.value = value

    def tobytes(self):
        return bytes([self.value, 128, 0, 16, 32, 48])


class Stub:
    """Deliberately supplies private extra keys at every level."""

    over = False
    ticks = 0

    def hud(self):
        return dict(
            EXTRAS,
            clock=self.ticks / 100,
            deadline=540,
            detection=0.0,
            opened=False,
            bags=0,
            score=0,
            benchmark=0.0,
            ended=self.over,
            reason="laser_alarm" if self.over else None,
        )

    def observe(self, render):
        assert render
        rgb = dict(EXTRAS, overview=Pixels(11), robot_head=Pixels(255), robot_wrist=Pixels(72))
        return dict(EXTRAS, q=[0.0] * 12, dq=[0.0] * 12, hud=self.hud(), rgb=rgb)

    def step(self, q, dq):
        assert not self.over
        self.last = (q, dq)
        self.ticks += 1
        self.over = self.ticks == 4


def request(address, path, body=None, status=200):
    conn = HTTPConnection(*address, timeout=120)
    try:
        if body is None:
            conn.request("GET", path)
        else:
            raw = body if isinstance(body, bytes) else json.dumps(body).encode()
            conn.request("POST", path, raw, {"Content-Type": "application/json"})
        response = conn.getresponse()
        assert response.status == status, (response.status, path)
        assert response.getheader("Content-Type") == "application/json"
        data = response.read()
        assert len(data) == int(response.getheader("Content-Length"))
        for key in (*EXTRAS, "overview", "private", "layout", "bilateral_contact", "guard", "cctv"):
            assert f'"{key}"'.encode() not in data
        return json.loads(data)
    finally:
        conn.close()


def check_observation(obs, size):
    assert set(obs) == {"data", "pictures"}
    data = obs["data"]
    assert set(data) == {"hud", "q", "dq"} and set(data["hud"]) == FIELDS
    assert len(data["dq"]) == len(data["q"]) == 12
    assert set(obs["pictures"]) == {"robot_head", "robot_wrist"}
    assert obs["pictures"]["robot_head"] != obs["pictures"]["robot_wrist"]
    for name, encoded in obs["pictures"].items():
        raw = base64.b64decode(encoded, validate=True)
        assert raw[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", raw[16:24]) == size
        assert raw[24:26] == b"\x08\x02"
        assert raw[37:41] == b"IDAT" and raw[-8:-4] == b"IEND"
        pixels = zlib.decompress(raw[41:-16])
        assert len(pixels) == (size[0] * 3 + 1) * size[1]
        if size == (2, 1):
            assert pixels == b"\0" + Pixels(255 if name == "robot_head" else 72).tobytes()
        else:
            from io import BytesIO

            from PIL import Image

            with Image.open(BytesIO(raw)) as image:
                assert image.mode == "RGB" and image.size == size
                assert max(b - a for a, b in image.getextrema()) > 40
    return data


def hold(q, **extra):
    return {"name": "step", "arguments": dict(q=q, **extra)}


def exercise(address, size):
    assert request(address, "/instructions")["instructions"]
    (tool,) = request(address, "/tools")
    assert tool["name"] == "step" and tool["input_schema"]["required"] == ["q"]
    start = check_observation(request(address, "/start", b""), size)
    assert start["hud"]["clock"] == 0
    after = check_observation(request(address, "/call", hold(start["q"], ticks=2)), size)
    assert after["hud"]["clock"] == 0.02
    assert request(address, "/summary") == {"hud": after["hud"]}
    return after["hud"]


class Server(unittest.TestCase):
    def setUp(self):
        self.bank = Stub()
        server = make_server(self.bank, port=0)
        self.address = server.server_address
        thread = threading.Thread(target=server.serve_forever, args=(0.01,))
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)

    def test_schema_png_and_privacy(self):
        exercise(self.address, (2, 1))
        self.assertEqual(self.bank.last, ([0.0] * 12, [0.0] * 12))
        again = request(self.address, "/start", {})
        self.assertEqual(again["data"]["hud"]["clock"], 0.02)

    def test_episode_requests_only_robot_cameras(self):
        factory = Mock(return_value=self.bank)
        with patch.dict(sys.modules, {"env.bank_env": SimpleNamespace(BankEnv=factory)}):
            self.assertIs(episode(41), self.bank)
        factory.assert_called_once_with(41, render=True, overview=False)

    def test_nested_metadata_cannot_escape(self):
        obs = self.bank.observe(render=True)
        for change in (
            {"hud": dict(obs["hud"], score=EXTRAS)},
            {"hud": dict(obs["hud"], reason="private")},
            {"q": obs["q"] + [981]},
            {"dq": [float("inf")] * 12},
        ):
            with self.assertRaises(ValueError):
                pack({**obs, **change})

    def test_validation_before_any_step(self):
        q = [0] * 12
        request(self.address, "/call", hold(q), 409)
        request(self.address, "/start", {"seed": 3}, 400)
        request(self.address, "/start", {})
        request(self.address, "/record", status=404)
        request(self.address, "/reset", {}, 404)
        request(self.address, "/call", b"x" * 8193, 413)
        for invalid in (
            [],
            {},
            b"{",
            b"\xff",
            {"name": "record", "arguments": {}},
            hold(q, seed=1),
            hold(q[:-1]),
            hold(q + [1]),
            hold(q, dq=[True] * 12),
            hold(q, ticks=101),
            hold(q, ticks=0),
            hold(q, ticks=1.0),
            hold(q, ticks=True),
            hold([[0]] * 12),
            hold(["0"] * 12),
            hold([float("nan")] * 12),
            hold([1e80] * 12),
        ):
            with self.subTest(invalid=invalid):
                request(self.address, "/call", invalid, 400)
        self.assertEqual(self.bank.ticks, 0)

    def test_terminal_call_stops_early(self):
        request(self.address, "/start", {})
        call = hold([1] * 12, dq=[0.01] * 12, ticks=100)
        result = check_observation(request(self.address, "/call", call), (2, 1))
        self.assertEqual(self.bank.last, ([1] * 12, [0.01] * 12))
        self.assertEqual(self.bank.ticks, 4)
        self.assertEqual(result["hud"]["reason"], "laser_alarm")
        request(self.address, "/call", call, 409)
        self.assertEqual(request(self.address, "/summary"), {"hud": result["hud"]})


def live(bank):
    # Only the client moves to another thread. Kit stays on the main thread.
    with make_server(bank, port=0) as server, ThreadPoolExecutor(max_workers=1) as pool:
        client = pool.submit(exercise, server.server_address, (640, 360))
        server.timeout = 0.1
        while not client.done():
            server.handle_request()
        return client.result()
