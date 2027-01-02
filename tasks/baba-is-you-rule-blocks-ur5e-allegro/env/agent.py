"""Model / VLM robot-use agent interface for Baba Is You: Physical Rule-Block Chamber.

Pure Python 3.9+ standard library at import time (`env/sim.py` and `PIL` are
imported lazily). Exposes ONLY player-visible observations: RGB frames from
`main_cam` and `wrist_cam`, robot proprioception, and player-visible chamber HUD
lamps (clock, milestone score, live WALL IS STOP / DOOR IS OPEN / FLAG IS WIN
states, door open lamps, and SKULL aisle transit beacon). Never leaks hidden
ground-truth object poses, seeds, or patrol schedules.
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
        "description": "Capture main_cam and wrist_cam PNG frames plus player-visible Baba chamber HUD and robot proprioception.",
        "parameters": {},
    },
    {
        "name": "drive_to",
        "description": "Drive wheeled UR5e + Wonik Allegro rover to chamber floor coordinates (x, y) with optional yaw.",
        "parameters": {
            "x": "float (chamber X in [-4.8, 4.8] m)",
            "y": "float (chamber Y in [-2.9, 2.9] m)",
            "yaw": "optional float (radians)",
        },
    },
    {
        "name": "grasp_object",
        "description": "Approach a physical Word Block ('block_stop', 'block_open', 'block_win') or 'baba_token', pinch its top grip bar with the 4-finger Allegro hand by pure friction, and lift.",
        "parameters": {
            "object_name": "string ('block_stop', 'block_open', 'block_win', or 'baba_token')",
        },
    },
    {
        "name": "place_in_rule_slot",
        "description": "Carry the currently held Word Block onto a spring-loaded Floor Rule-Slot Pedestal ('slot_wall', 'slot_door', or 'slot_flag') and release.",
        "parameters": {
            "slot_name": "string ('slot_wall', 'slot_door', or 'slot_flag')",
        },
    },
    {
        "name": "place_on_stop_park",
        "description": "Set the currently held block cleanly onto the marked parking pad beside Slot 1.",
        "parameters": {},
    },
    {
        "name": "place_on_flag_pad",
        "description": "Deliver the currently held Baba Token onto the Golden Victory Flag Pad.",
        "parameters": {},
    },
    {
        "name": "cross_skull_aisle",
        "description": "Cross the patrolling SKULL IS DEFEAT aisle Eastbound or Westbound, optionally waiting for the green safe-transit window.",
        "parameters": {
            "direction": "string ('east' or 'west')",
            "wait_for_skull": "optional bool (default true: stage for green safe transit window)",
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
    skull_safe_lamp: bool,
    hand_q: list[float] | None = None,
    main_b64: str | None = None,
    wrist_b64: str | None = None,
) -> dict:
    """Build strictly player-visible observation payload (zero hidden ground-truth state)."""
    obs = {
        "hud": {
            "clock_label": game.clock_str,
            "seconds": round(float(game.seconds), 2),
            "time_remaining_s": round(float(game.time_remaining_s), 2),
            "source_score": float(game.source_score),
            "target_source_score": 6.0,
            "benchmark_score": float(game.benchmark_score),
            "wall_is_stop_active": bool(game.wall_is_stop),
            "barrier_wall_open": bool(game.barrier_wall_open),
            "door_is_open_active": bool(game.door_is_open),
            "vault_door_open": bool(game.vault_door_open),
            "flag_is_win_active": bool(game.flag_is_win),
            "skull_aisle_lamp_green": bool(skull_safe_lamp),
            "over": bool(game.over),
            "completed": bool(game.completed),
            "timed_out": bool(game.timed_out),
        },
        "robot": {
            "base_xy": [round(float(robot_xy[0]), 3), round(float(robot_xy[1]), 3)],
            "base_yaw": round(float(robot_yaw), 3),
            "base_speed_mps": round(float(robot_speed), 3),
            "arm_q": [round(float(q), 3) for q in arm_q],
            "hand_q": [round(float(q), 3) for q in (hand_q if hand_q is not None else [])],
            "finger_gap_m": round(float(finger_gap), 4),
        },
        "instruction": (
            "Rewrite the chamber's physical floor rules to reach victory: lift STOP off Slot 1 "
            "(WALL IS [slot]) to retract the Brick Barrier Wall, carry OPEN from the West Corridor "
            "into Slot 2 (DOOR IS [slot]) to open the Locked Vault Door, time your crossing past "
            "the patrolling SKULL IS DEFEAT monolith to fetch WIN from the East Vault, seat WIN into "
            "Slot 3 (FLAG IS [slot]) to activate the Golden Victory Flag, and deliver the Baba Token "
            "onto the activated Golden Flag Pad before the timer expires."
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


class BabaChamberAgentInterface:
    """High-level tool-calling wrapper around `BabaRuleChamberEnv` for VLM / embodied agents."""

    def __init__(self, seed: int = 100, rules_off: tuple[str, ...] = (), render_images: bool = True):
        from env.sim import BabaRuleChamberEnv

        self.seed = int(seed)
        self.render_images = bool(render_images)
        self.layout = make_layout(self.seed)
        self.game = Game(off=rules_off)
        self.env = BabaRuleChamberEnv(self.layout, self.game)

    def close(self) -> None:
        self.env.close()

    def tools(self) -> list[dict]:
        return TOOL_SCHEMAS

    def observe(self) -> dict:
        env = self.env
        arm_q = [float(env.data.qpos[a]) for a in env.arm_qadr]
        hand_q = [float(env.data.qpos[a]) for a in env.hand_qadr]
        gap = env.finger_aperture_m()
        main_b64 = _rgb_to_base64_png(env.render_camera("main_cam", 640, 360)) if self.render_images else None
        wrist_b64 = _rgb_to_base64_png(env.render_camera("wrist_cam", 320, 240)) if self.render_images else None
        return format_public_observation(
            self.game,
            env.robot_xy(),
            env.robot_yaw(),
            env.robot_speed(),
            arm_q,
            gap,
            skull_safe_lamp=env.skull_is_safe_window(min_remaining_s=1.0),
            hand_q=hand_q,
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
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "grasp_object":
            ok = self.env.grasp_object(str(kwargs["object_name"]))
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "place_in_rule_slot":
            ok = self.env.place_in_rule_slot(str(kwargs["slot_name"]))
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "place_on_stop_park":
            ok = self.env.place_on_stop_park()
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "place_on_flag_pad":
            ok = self.env.place_on_flag_pad()
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "cross_skull_aisle":
            ok = self.env.cross_skull_aisle(
                direction=str(kwargs.get("direction", "east")),
                wait_for_skull=bool(kwargs.get("wait_for_skull", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "wait_seconds":
            dur = max(0.1, min(15.0, float(kwargs.get("duration", 1.0))))
            ok = self.env.wait_seconds(dur)
            return {"ok": bool(ok), "observation": self.observe()}
        raise ValueError(f"unknown tool: {name}")


def serve_http(host: str = "127.0.0.1", port: int = 8765, seed: int = 100, render_images: bool = True) -> None:
    """Lightweight stdlib JSON HTTP server exposing /tools, /observe, and /tool."""
    iface = BabaChamberAgentInterface(seed=seed, render_images=render_images)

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
    ap = argparse.ArgumentParser(description="Serve Baba Is You Rule-Block Chamber JSON HTTP agent bridge.")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--seed", type=int, default=100)
    ap.add_argument("--no-images", action="store_true")
    ns = ap.parse_args()
    serve_http(host=ns.host, port=ns.port, seed=ns.seed, render_images=not ns.no_images)
