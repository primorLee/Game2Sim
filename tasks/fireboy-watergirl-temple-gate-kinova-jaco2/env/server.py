"""Run one team episode over HTTP. All simulation and rendering stays on the serving thread."""

import argparse
import base64
import json
import math
import struct
import zlib
from http.server import BaseHTTPRequestHandler, HTTPServer

from env.controls import Controller, instruction
from env.robot import CONTROL_S, JOINTS
from env.rules import ROBOTS

EYES = ("fire_head", "fire_wrist", "water_head", "water_wrist")
HUD = ("clock", "deadline", "gems", "score", "milestones", "ended", "result")
LIMIT = 16384
RANGES = {
    "drive": {"ahead": (-8, 8), "left": (-8, 8), "turn": (-math.pi, math.pi)},
    "tool": {"z": (0.05, 1.20), "reach": (0.28, 0.76)},
    "grip": {"gap": (0, 0.08)},
    "hold": {"seconds": (CONTROL_S, 30)},
}


def number(limits):
    return {"type": "number", "minimum": limits[0], "maximum": limits[1]}


def tools():
    """Strict JSON schemas. All positions are relative to a robot, never to the room."""
    actions = [
        {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "action": {"const": name},
                **{k: number(v) for k, v in fields.items()},
            },
            "required": ["action", *fields],
        }
        for name, fields in RANGES.items()
    ]
    parameters = {
        "type": "object",
        "additionalProperties": False,
        "anyOf": [{"required": [r]} for r in ROBOTS],
    }
    joints = {
        "type": "array",
        "minItems": len(JOINTS),
        "maxItems": len(JOINTS),
        "items": number((-100, 100)),
    }
    return [
        {
            "name": "act",
            "description": "One simultaneous motion per named robot. Omitted robots hold. Drive in body axes "
            "(ahead, left in metres, turn in radians). Set downward grip centre z above floor "
            "and reach from column in metres. The full path must fit arm joint limits. "
            "Nominal pad separation in metres commands all three fingers. 0.080 opens, "
            "0.0484 applies preload on a 50 mm waist. Hold in seconds. Calls use whole 10 ms ticks "
            "within budget_s (default 10). An invalid motion cancels both commands.",
            "parameters": {
                **parameters,
                "properties": {
                    "budget_s": number((CONTROL_S, 30)),
                    **{r: {"oneOf": actions} for r in ROBOTS},
                },
            },
        },
        {
            "name": "joints",
            "description": f"Set {len(JOINTS)} joint references over 0.10 s. Base translations and yaw relative to each "
            "robot's own start, then column, seven arm joints, three finger bases and three distal joints. SI units. Order is "
            + ", ".join(JOINTS),
            "parameters": {**parameters, "properties": dict.fromkeys(ROBOTS, joints)},
        },
    ]


def png(rgb):
    """Encode native 8-bit RGB rows with PNG filter 0 using only the standard library."""
    height, width, channels = rgb.shape
    if channels != 3 or rgb.itemsize != 1 or min(height, width) < 1:
        raise ValueError("invalid RGB frame")

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data))
        )

    raw = rgb.tobytes()
    step = width * 3
    pixels = b"".join(b"\0" + raw[i : i + step] for i in range(0, len(raw), step))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    data = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(pixels, 3))
        + chunk(b"IEND", b"")
    )
    return base64.b64encode(data).decode("ascii")


def bounded(value, limits):
    if type(value) not in (int, float) or not limits[0] <= value <= limits[1]:
        raise ValueError("invalid numeric argument")
    return float(value)


class Session:
    """Whitelist every public field, including on repeated starts and at termination."""

    def __init__(self, controller):
        self.policy = controller
        self.calls = 0
        self.current = None
        self.origins = {}
        self.mode = None

    def _pack(self, obs):
        robots = {}
        for name in ROBOTS:
            state = obs["robots"][name]
            q = list(state["q"])
            origin = self.origins.setdefault(name, tuple(q[:3]))
            q[:3] = [a - b for a, b in zip(q, origin)]
            robots[name] = {"q": q, "dq": list(state["dq"])}
        hud = {key: obs["hud"][key] for key in HUD}
        self.current = {
            "data": {"hud": hud, "robots": robots},
            "pictures": {name: png(obs["rgb"][name]) for name in EYES},
        }
        return self.current

    def start(self):
        return self.current or self._pack(self.policy.observe())

    @property
    def done(self):
        return self.current is not None and self.current["data"]["hud"]["ended"]

    def summary(self):
        if self.current is None:
            return {"outcome": "ready", "calls": 0}
        hud = self.current["data"]["hud"]
        return {
            "outcome": hud["result"] if self.done else "running",
            "calls": self.calls,
            "hud": hud,
        }

    def _motion(self, name, action):
        if not isinstance(action, dict) or not isinstance(action.get("action"), str):
            raise TypeError
        kind = action["action"]
        fields = RANGES[kind]
        if set(action) != {"action", *fields}:
            raise ValueError
        p = {k: bounded(action[k], v) for k, v in fields.items()}
        if kind == "drive":
            q = self.current["data"]["robots"][name]["q"]
            x, y, yaw = (a + b for a, b in zip(q, self.origins[name]))
            c, s = math.cos(yaw), math.sin(yaw)
            p = {
                "x": x + c * p["ahead"] - s * p["left"],
                "y": y + s * p["ahead"] + c * p["left"],
                "yaw": yaw + p["turn"],
            }
        return dict(action=kind, **p)

    def call(self, request):
        if set(request) != {"name", "arguments"}:
            raise ValueError
        mode, args = request["name"], request["arguments"]
        if (
            mode not in ("act", "joints")
            or self.mode not in (None, mode)
            or not isinstance(args, dict)
        ):
            raise ValueError
        named = set(ROBOTS).intersection(args)
        if not named:
            raise ValueError
        if mode == "act":
            if set(args) - named - {"budget_s"}:
                raise ValueError
            budget = bounded(args.get("budget_s", 10), (CONTROL_S, 30))
            actions = {r: self._motion(r, args[r]) for r in ROBOTS if r in named}
            answer = self.policy.call(actions, budget_s=budget)
        else:
            if set(args) != named:
                raise ValueError
            targets = {}
            for r in named:
                if not isinstance(args[r], list) or len(args[r]) != len(JOINTS):
                    raise ValueError
                q = [bounded(v, (-100, 100)) for v in args[r]]
                q[:3] = [a + b for a, b in zip(q, self.origins[r])]
                targets[r] = q
            answer = self.policy.step(targets)
        self.calls += 1
        self.mode = mode
        return self._pack(answer)


def make_server(session, host="localhost", port=8770):
    class Handler(BaseHTTPRequestHandler):
        timeout = 5

        def _send(self, code, obj):
            data = json.dumps(obj, allow_nan=False, separators=(",", ":")).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/instructions":
                self._send(
                    200,
                    {
                        "instructions": instruction()
                        + " Choose act or joints for the episode. Each base encoder starts at zero. "
                        "Simulation pauses between requests."
                    },
                )
            elif self.path == "/tools":
                self._send(200, tools())
            elif self.path == "/summary":
                self._send(200, session.summary())
            else:
                self._send(404, {"error": "unknown endpoint"})

        def do_POST(self):
            if self.path not in ("/start", "/call"):
                self._send(404, {"error": "unknown endpoint"})
                return
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 <= size <= LIMIT or "Transfer-Encoding" in self.headers:
                    self._send(413, {"error": "invalid request size"})
                    return
                body = json.loads(self.rfile.read(size)) if size else {}
                if not isinstance(body, dict):
                    raise TypeError
                if self.path == "/start":
                    if body:
                        raise ValueError
                    answer = session.start()
                elif session.current is None or session.done:
                    self._send(409, {"error": "episode is not running"})
                    return
                else:
                    answer = session.call(body)
            except (ValueError, KeyError, TypeError, OverflowError, RecursionError):
                self._send(400, {"error": "invalid request or motion"})
                return
            self._send(200, answer)

        def log_message(self, *args):
            pass

    return HTTPServer((host, port), Handler)


def main():
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("--seed", type=int, default=0)
    options.add_argument("--port", type=int, default=8770)
    options.add_argument("--host", default="localhost")
    chosen = options.parse_args()
    from env.temple_env import TempleEnv

    session = Session(Controller(TempleEnv(chosen.seed, render=True)))
    with make_server(session, chosen.host, chosen.port) as server:
        print("Temple ready on port", server.server_port, flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
