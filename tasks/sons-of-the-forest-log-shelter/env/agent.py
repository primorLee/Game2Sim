"""Model / VLM robot-use agent interface for Sons of the Forest: Log Shelter.

Pure stdlib at import time (`env/sim.py` and `PIL` are imported lazily). Exposes
ONLY player-visible observations: RGB images from `main_cam` and `wrist_cam`,
robot proprioception, and visible forest survival HUD readouts (daylight clock,
saplings felled, logs seated, gate latch state, raider alert warning, score).
Never leaks hidden ground-truth coordinates, seeds, or patrol timetables.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from env.layout import make_layout
from env.rules import Game

TOOL_SCHEMAS = [
    {
        "name": "observe",
        "description": "Capture main_cam and wrist_cam PNG frames plus player-visible forest HUD and robot proprioception.",
        "parameters": {},
    },
    {
        "name": "drive_to",
        "description": "Drive wheeled mobile base to forest clearing coordinates (x, y) with optional yaw and stealth-corridor routing.",
        "parameters": {
            "x": "float (clearing X in [-4.1, 4.1] m)",
            "y": "float (clearing Y in [-3.3, 3.3] m)",
            "yaw": "optional float (radians)",
            "avoid_raider_trail": "optional bool (default true: route via boulder-screened treeline stealth corridor)",
        },
    },
    {
        "name": "fell_sapling",
        "description": "Drive to a notched young pine sapling and physically pull its hinged trunk past 65 deg to fell it.",
        "parameters": {
            "sapling_name": "string ('sapling_0' or 'sapling_1')",
            "avoid_raider_trail": "optional bool (default true)",
        },
    },
    {
        "name": "grasp_log",
        "description": "Drive to a cut timber log in the North harvest zone and grasp its carry bail by pure finger-pad friction.",
        "parameters": {
            "log_name": "string ('log_0'..'log_4')",
            "avoid_raider_trail": "optional bool (default true)",
        },
    },
    {
        "name": "seat_log",
        "description": "Carry the currently held timber log to the 5-bay log-cabin shelter wall frame, align over bay_index (0..4), and release.",
        "parameters": {
            "bay_index": "int (0..4 across the shelter wall bays)",
            "avoid_raider_trail": "optional bool (default true)",
        },
    },
    {
        "name": "throw_gate_latch",
        "description": "Drive to the defensive shelter gate post and physically swing the hinged timber crossbar past 45 deg to secure the shelter.",
        "parameters": {
            "avoid_raider_trail": "optional bool (default true)",
        },
    },
    {
        "name": "wait_seconds",
        "description": "Hold position stationary for `duration` seconds.",
        "parameters": {
            "duration": "float (seconds, 0.1 to 15.0)",
        },
    },
]


def format_public_observation(
    game: Game,
    robot_xy: tuple[float, float],
    robot_yaw: float,
    robot_speed: float,
    arm_q: list[float],
    finger_gap: float,
    main_b64: str | None = None,
    wrist_b64: str | None = None,
) -> dict:
    """Build strictly player-visible observation payload (zero hidden ground-truth state)."""
    obs = {
        "hud": {
            "clock_label": game.clock_str,
            "seconds": round(float(game.seconds), 2),
            "time_remaining_s": round(float(game.time_remaining_s), 2),
            "score_pts": float(game.score),
            "target_score_pts": float(game.target_score),
            "benchmark_score": float(game.benchmark_score),
            "saplings_felled": len(game.felled_saplings),
            "saplings_total": int(game.saplings_total),
            "logs_seated": len(game.seated_logs),
            "logs_total": int(game.logs_total),
            "gate_latched": bool(game.gate_latched),
            "raider_alert_warning": bool(game.raider_alerted),
            "over": bool(game.over),
            "completed": bool(game.completed),
            "timed_out": bool(game.timed_out),
        },
        "robot": {
            "base_xy": [round(float(robot_xy[0]), 3), round(float(robot_xy[1]), 3)],
            "base_yaw": round(float(robot_yaw), 3),
            "base_speed_mps": round(float(robot_speed), 3),
            "arm_q": [round(float(q), 3) for q in arm_q],
            "finger_gap_m": round(float(finger_gap), 4),
        },
        "instruction": (
            f"Build and secure the {game.logs_total}-bay log shelter before dusk ({game.target_score:.0f} milestones): "
            f"fell both notched pine saplings past 65 deg, haul all {game.logs_total} timber logs from the North harvest "
            "zone into the South cabin wall bays, and swing the hinged defensive gate crossbar past 45 deg. "
            "Watch out for the patrolling Forest Raider on the open central dirt trail — route through the "
            "boulder-screened treeline stealth corridor behind the mossy outcrop ridge."
        ),
    }
    if main_b64 is not None:
        obs["main_cam_png_base64"] = main_b64
    if wrist_b64 is not None:
        obs["wrist_cam_png_base64"] = wrist_b64
    return obs


def _rgb_to_base64_png(rgb_array) -> str:
    from PIL import Image

    buf = io.BytesIO()
    Image.fromarray(rgb_array).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


class LogShelterAgentInterface:
    """High-level tool-calling wrapper around `LogShelterEnv` for VLM / embodied agents."""

    def __init__(self, seed: int = 100, rules_off: tuple[str, ...] = (), render_images: bool = True):
        from env.sim import LogShelterEnv

        self.seed = int(seed)
        self.render_images = bool(render_images)
        self.layout = make_layout(self.seed)
        self.game = Game(off=rules_off)
        self.env = LogShelterEnv(self.layout, self.game)

    def close(self) -> None:
        self.env.close()

    def tools(self) -> list[dict]:
        return TOOL_SCHEMAS

    def observe(self) -> dict:
        env = self.env
        arm_q = [float(env.data.qpos[a]) for a in env.arm_qadr]
        gap = float(env.data.qpos[env.f1_qadr] + env.data.qpos[env.f2_qadr])
        main_b64 = _rgb_to_base64_png(env.render_camera("main_cam", 640, 360)) if self.render_images else None
        wrist_b64 = _rgb_to_base64_png(env.render_camera("wrist_cam", 320, 240)) if self.render_images else None
        return format_public_observation(
            self.game,
            env.robot_xy(),
            env.robot_yaw(),
            env.robot_speed(),
            arm_q,
            gap,
            main_b64=main_b64,
            wrist_b64=wrist_b64,
        )

    def call_tool(self, name: str, **kwargs) -> dict:
        if name == "observe":
            return {"ok": True, "observation": self.observe()}
        if name == "drive_to":
            ok = self.env.drive_to(
                (float(kwargs["x"]), float(kwargs["y"])),
                target_yaw=None if kwargs.get("yaw") is None else float(kwargs["yaw"]),
                avoid_raider_trail=bool(kwargs.get("avoid_raider_trail", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "fell_sapling":
            ok = self.env.fell_sapling(
                str(kwargs["sapling_name"]),
                avoid_raider_trail=bool(kwargs.get("avoid_raider_trail", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "grasp_log":
            ok = self.env.grasp_log(
                str(kwargs["log_name"]),
                avoid_raider_trail=bool(kwargs.get("avoid_raider_trail", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "seat_log":
            ok = self.env.seat_log(
                bay_index=int(kwargs.get("bay_index", 0)),
                avoid_raider_trail=bool(kwargs.get("avoid_raider_trail", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "throw_gate_latch":
            ok = self.env.throw_gate_latch(
                avoid_raider_trail=bool(kwargs.get("avoid_raider_trail", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "wait_seconds":
            dur = max(0.1, min(15.0, float(kwargs.get("duration", 1.0))))
            ok = self.env.wait_seconds(dur)
            return {"ok": bool(ok), "observation": self.observe()}
        raise ValueError(f"unknown tool: {name}")


def serve_http(host: str = "127.0.0.1", port: int = 8765, seed: int = 100, render_images: bool = True) -> None:
    """Lightweight stdlib JSON HTTP server exposing /tools, /observe, and /tool."""
    iface = LogShelterAgentInterface(seed=seed, render_images=render_images)

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, payload: dict) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path == "/tools":
                self._send(200, {"tools": iface.tools()})
            elif self.path == "/observe":
                self._send(200, iface.observe())
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self) -> None:
            if self.path != "/tool":
                self._send(404, {"error": "not found"})
                return
            length = int(self.headers.get("Content-Length", "0"))
            req = json.loads(self.rfile.read(length).decode("utf-8"))
            try:
                res = iface.call_tool(req["name"], **req.get("arguments", {}))
                self._send(200, res)
            except Exception as exc:
                self._send(400, {"error": str(exc)})

    server = HTTPServer((host, port), Handler)
    try:
        server.serve_forever()
    finally:
        iface.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Serve Sons of the Forest Log Shelter JSON HTTP agent bridge.")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--seed", type=int, default=100)
    ap.add_argument("--no-images", action="store_true")
    ns = ap.parse_args()
    serve_http(host=ns.host, port=ns.port, seed=ns.seed, render_images=not ns.no_images)
