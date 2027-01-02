"""Model / VLM robot-use agent interface for Portal: Weighted Cube & Aperture Chamberlock.

Pure Python 3.9+ standard library at import time (`env/sim.py` and `PIL` are
imported lazily). Exposes ONLY player-visible observations: RGB frames from
`main_cam` and `wrist_cam`, robot proprioception, and visible Aperture chamber
HUD readouts (clock, milestone score, visible button/gate/lever/dropper/hazard
lamp states). Never leaks hidden ground-truth object poses, seeds, or timetables.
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
        "description": "Capture main_cam and wrist_cam PNG frames plus player-visible Aperture HUD and robot proprioception.",
        "parameters": {},
    },
    {
        "name": "drive_to",
        "description": "Drive wheeled UR5e + Allegro rover to chamber floor coordinates (x, y) with optional yaw.",
        "parameters": {
            "x": "float (chamber X in [-4.3, 4.3] m)",
            "y": "float (chamber Y in [-2.8, 2.8] m)",
            "yaw": "optional float (radians)",
        },
    },
    {
        "name": "grasp_cube",
        "description": "Approach a Weighted Cube ('cube_a' Storage Cube or 'cube_b' Companion Cube), pinch its top grip bar by pure friction, and lift.",
        "parameters": {
            "cube_name": "string ('cube_a' or 'cube_b')",
        },
    },
    {
        "name": "place_on_button",
        "description": "Carry the currently held Weighted Cube to 'button_1' or 'button_2', lower it cleanly onto the red spring plate, and release.",
        "parameters": {
            "button_name": "string ('button_1' or 'button_2')",
        },
    },
    {
        "name": "cross_hazard_corridor",
        "description": "Cross the central Emancipation / Crusher Hazard Bar corridor Eastbound or Westbound, optionally staging for the green safe transit window.",
        "parameters": {
            "direction": "string ('east' or 'west')",
            "wait_for_hazard": "optional bool (default true: wait for green safe transit window)",
        },
    },
    {
        "name": "pull_release_lever",
        "description": "Drive to the Hinged Aperture Release Lever inside the East Vault and physically swing it past 45 deg detent to drop Companion Cube B.",
        "parameters": {},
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
    hazard_safe_lamp: bool,
    main_b64: str | None = None,
    wrist_b64: str | None = None,
    hand_q: list[float] | None = None,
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
            "button_1_lamp_cyan": bool(game.button_1_pressed),
            "button_2_lamp_cyan": bool(game.button_2_pressed),
            "security_gate_open": bool(game.security_gate_open),
            "release_lever_latched": bool(game.release_lever_latched),
            "companion_cube_dropped": bool(game.companion_cube_dropped),
            "hazard_transit_lamp_green": bool(hazard_safe_lamp),
            "chamberlock_unlocked": bool(game.chamberlock_unlocked),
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
            **({"hand_q": [round(float(q), 3) for q in hand_q]} if hand_q is not None else {}),
        },
        "instruction": (
            "Solve the Aperture Science Test Chamber and open the Chamberlock Exit Door: "
            "seat Weighted Storage Cube A (2.2 kg) onto 1500 MW Super Button 1 to keep the Sliding "
            "Glass Security Gate open, time your crossing around the sweeping Emancipation / Crusher "
            "Hazard Bar, pull the Hinged Aperture Release Lever past 45 deg to drop Weighted Companion "
            "Cube B (2.2 kg) from the elevated Pedestal Dropper, carry Companion Cube B back through the "
            "hazard corridor, and seat it on Super Button 2 while Cube A keeps Button 1 compressed."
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


class PortalChamberAgentInterface:
    """High-level tool-calling wrapper around `PortalChamberEnv` for VLM / embodied agents."""

    def __init__(self, seed: int = 100, rules_off: tuple[str, ...] = (), render_images: bool = True):
        from env.sim import PortalChamberEnv

        self.seed = int(seed)
        self.render_images = bool(render_images)
        self.layout = make_layout(self.seed)
        self.game = Game(off=rules_off)
        self.env = PortalChamberEnv(self.layout, self.game)

    def close(self) -> None:
        self.env.close()

    def tools(self) -> list[dict]:
        return TOOL_SCHEMAS

    def observe(self) -> dict:
        env = self.env
        arm_q = [float(env.data.qpos[a]) for a in env.arm_qadr]
        hand_q = [float(env.data.qpos[a]) for a in env.hand_qadr]
        gap = env.hand_aperture_m()
        main_b64 = _rgb_to_base64_png(env.render_camera("main_cam", 640, 360)) if self.render_images else None
        wrist_b64 = _rgb_to_base64_png(env.render_camera("wrist_cam", 320, 240)) if self.render_images else None
        return format_public_observation(
            self.game,
            env.robot_xy(),
            env.robot_yaw(),
            env.robot_speed(),
            arm_q,
            gap,
            hazard_safe_lamp=env.hazard_is_safe_window(min_remaining_s=1.0),
            main_b64=main_b64,
            wrist_b64=wrist_b64,
            hand_q=hand_q,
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
        if name == "grasp_cube":
            ok = self.env.grasp_cube(str(kwargs["cube_name"]))
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "place_on_button":
            ok = self.env.place_on_button(str(kwargs["button_name"]))
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "cross_hazard_corridor":
            ok = self.env.cross_hazard_corridor(
                direction=str(kwargs.get("direction", "east")),
                wait_for_hazard=bool(kwargs.get("wait_for_hazard", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "pull_release_lever":
            ok = self.env.pull_release_lever()
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "wait_seconds":
            dur = max(0.1, min(15.0, float(kwargs.get("duration", 1.0))))
            ok = self.env.wait_seconds(dur)
            return {"ok": bool(ok), "observation": self.observe()}
        raise ValueError(f"unknown tool: {name}")


def serve_http(host: str = "127.0.0.1", port: int = 8765, seed: int = 100, render_images: bool = True) -> None:
    """Lightweight stdlib JSON HTTP server exposing /tools, /observe, and /tool."""
    iface = PortalChamberAgentInterface(seed=seed, render_images=render_images)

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
    ap = argparse.ArgumentParser(description="Serve Portal Weighted Cube Chamber JSON HTTP agent bridge.")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--seed", type=int, default=100)
    ap.add_argument("--no-images", action="store_true")
    ns = ap.parse_args()
    serve_http(host=ns.host, port=ns.port, seed=ns.seed, render_images=not ns.no_images)
