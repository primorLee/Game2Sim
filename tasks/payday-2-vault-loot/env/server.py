"""One camera-only policy client per Kit process. Run with python -m env.server.

GET /instructions, /tools and /summary. POST /start, then /call with a tool
name and arguments. The physics clock runs only inside a step request.
The JSON envelope follows Game2Sim Arctic Station's HTTP interface.
"""

import argparse
import base64
import json
import math
import struct
import zlib
from http.server import BaseHTTPRequestHandler, HTTPServer

from env.robot import CONTROL_S, JOINTS
from env.rules import LOSSES

CAMERAS = ("robot_head", "robot_wrist")
HUD = ("clock", "deadline", "detection", "opened", "bags", "score", "benchmark", "ended", "reason")
MAX_TICKS = 100
MAX_BYTES = 8192
VECTOR = {"type": "array", "items": {"type": "number"}, "minItems": len(JOINTS), "maxItems": len(JOINTS)}
TOOLS = [
    {
        "name": "step",
        "description": "Apply a target and optional feedforward velocities. Stop early on termination.",
        "input_schema": {
            "type": "object",
            "properties": {
                "q": VECTOR,
                "dq": VECTOR,
                "ticks": {"type": "integer", "minimum": 1, "maximum": MAX_TICKS, "default": 1},
            },
            "required": ["q"],
            "additionalProperties": False,
        },
    }
]
INSTRUCTIONS = (
    "Stay out of sight, pull the vault release, carry five bags by their handles to the van "
    "and stop on the exit mark. Avoid the laser, the guard and throwing bags. "
    "Read the two RGB images, HUD and measured joints. Send absolute targets in metres or radians "
    f"and optional velocities per second (default zero). Each tick takes {CONTROL_S:g} s. "
    "The joint order for q and dq is " + ", ".join(JOINTS) + "."
)


def png(rgb):
    """Encode a dense uint8 RGB array without embedding source metadata."""
    height, width, channels = rgb.shape
    data = rgb.tobytes()
    stride = width * 3
    if channels != 3 or len(data) != height * stride:
        raise ValueError("expected 8-bit RGB")

    def chunk(kind, payload):
        body = kind + payload
        return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    rows = b"".join(b"\0" + data[i : i + stride] for i in range(0, len(data), stride))
    return (
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows, 1)) + chunk(b"IEND", b"")
    )


def public_hud(hud):
    result = {key: hud[key] for key in HUD}
    if result["reason"] not in (None, *LOSSES) or any(
        value is not None and type(value) not in (float, int, bool)
        for key, value in result.items()
        if key != "reason"
    ):
        raise ValueError("unexpected HUD value")
    return result


def pack(obs):
    """Project explicitly at each level, including if the simulator gains new fields."""
    data = {key: [float(v) for v in obs[key]] for key in ("q", "dq")}
    for values in data.values():
        if len(values) != len(JOINTS) or not all(map(math.isfinite, values)):
            raise ValueError("invalid joint observation")
    data["hud"] = public_hud(obs["hud"])
    pictures = {key: base64.b64encode(png(obs["rgb"][key])).decode("ascii") for key in CAMERAS}
    return {"data": data, "pictures": pictures}


def command(body):
    if not isinstance(body, dict) or set(body) != {"name", "arguments"} or body["name"] != "step":
        raise ValueError
    args = body["arguments"]
    if not isinstance(args, dict) or args.keys() - {"q", "dq", "ticks"}:
        raise ValueError
    ticks = args.get("ticks", 1)
    if type(ticks) is not int or not 1 <= ticks <= MAX_TICKS:
        raise ValueError
    q, dq = args.get("q"), args.get("dq", [0.0] * len(JOINTS))
    for vector in (q, dq):
        if not isinstance(vector, list) or len(vector) != len(JOINTS):
            raise ValueError
        # Reject booleans, nested values and numbers outside the float32 drive representation.
        if any(type(v) not in (int, float) or not math.isfinite(v) or abs(v) > 3.4028234e38 for v in vector):
            raise ValueError
    return q, dq, ticks


def make_server(bank, host="localhost", port=8770):
    """Keep every call on the thread that owns Kit. One episode, no network reset."""

    class Handler(BaseHTTPRequestHandler):
        timeout = 5

        def send_json(self, status, body):
            payload = json.dumps(body, allow_nan=False, separators=(",", ":")).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            if self.path == "/instructions":
                self.send_json(200, {"instructions": INSTRUCTIONS})
            elif self.path == "/tools":
                self.send_json(200, TOOLS)
            elif self.path == "/summary":
                self.send_json(200, {"hud": public_hud(bank.hud())})
            else:
                self.send_json(404, {"error": "unknown endpoint"})

        def do_POST(self):
            if self.path not in ("/start", "/call"):
                return self.send_json(404, {"error": "unknown endpoint"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length < 0 or "Transfer-Encoding" in self.headers:
                    raise ValueError
                if length > MAX_BYTES:
                    return self.send_json(413, {"error": "request too large"})
                body = json.loads(self.rfile.read(length)) if length else {}
                if self.path == "/start":
                    if body != {}:
                        raise ValueError
                    self.server.started = True
                else:
                    q, dq, ticks = command(body)
            except (ValueError, OverflowError, RecursionError):
                return self.send_json(400, {"error": "invalid request"})
            if self.path == "/call":
                if not self.server.started or bank.over:
                    return self.send_json(409, {"error": "episode is not running"})
                for _ in range(ticks):
                    bank.step(q, dq)
                    if bank.over:
                        break
            self.send_json(200, pack(bank.observe(render=True)))

        def log_message(self, *args):
            pass

    server = HTTPServer((host, port), Handler)
    server.started = False
    return server


def episode(seed):
    """Do not create an external camera or copy its pixels to the host."""
    from env.bank_env import BankEnv

    return BankEnv(seed, render=True, overview=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--port", type=int, default=8770)
    args = parser.parse_args()
    bank = episode(args.seed)
    with make_server(bank, port=args.port) as server:
        print(f"Bank ready on localhost port {server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
