"""Model / VLM robot-use agent interface for DayZ quiet village scavenging (UR5e + Allegro).

Pure stdlib at import time (`env/sim.py` and `PIL` are imported lazily). Exposes
ONLY player-visible observations: RGB frames from `main_cam` and `wrist_cam`,
robot proprioception, and visible HUD readouts (dusk clock, health, supplies
packed, cottage doors opened, alert state, survival score). Never exposes hidden
ground-truth object poses, patrol phases, or grasp-contact cheat flags.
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
        "description": "Capture main_cam and wrist_cam PNG images plus visible HUD and robot proprioception.",
        "parameters": {},
    },
    {
        "name": "drive_to",
        "description": "Drive mobile base along a collision-free village path to (x, y) and optional yaw.",
        "parameters": {
            "x": "float (village X in [-5.5, 5.5] m)",
            "y": "float (village Y in [-4.3, 4.3] m)",
            "yaw": "optional float (radians)",
            "allow_street": "optional bool (default false to stay in quiet rear hedge corridors)",
        },
    },
    {
        "name": "open_cottage_door",
        "description": "Approach a hinged cottage door, pinch its handle with the 4-finger dexterous hand, and swing it open past 55 deg.",
        "parameters": {
            "door_name": "string ('door_1' or 'door_2')",
        },
    },
    {
        "name": "grasp_supply",
        "description": "Approach a supply on an accessible cottage shelf and grasp it upright with opposing thumb and fingers.",
        "parameters": {
            "supply_name": "string ('food_1', 'food_2', 'med_1', or 'tool_1')",
        },
    },
    {
        "name": "pack_supply",
        "description": "Carry the currently held supply to the treeline Extraction Stash Crate and seat it upright in slot_index.",
        "parameters": {
            "slot_index": "int (0..3)",
        },
    },
    {
        "name": "wait_seconds",
        "description": "Hold position quietly behind cover for `duration` seconds while waiting for the patrolling Infected.",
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
    hand_q: list[float] | None = None,
    main_b64: str | None = None,
    wrist_b64: str | None = None,
) -> dict:
    """Build strictly player-visible observation payload (zero hidden ground-truth state)."""
    robot_dict: dict = {
        "base_xy": [round(float(robot_xy[0]), 3), round(float(robot_xy[1]), 3)],
        "base_yaw": round(float(robot_yaw), 3),
        "base_speed_mps": round(float(robot_speed), 3),
        "arm_q": [round(float(q), 3) for q in arm_q],
        "finger_gap_m": round(float(finger_gap), 4),
    }
    if hand_q is not None:
        robot_dict["hand_q"] = [round(float(q), 3) for q in hand_q]
    obs = {
        "hud": {
            "clock_label": game.in_game_clock_str,
            "seconds": round(float(game.seconds), 2),
            "time_remaining_s": round(float(game.time_remaining_s), 2),
            "health": int(game.health),
            "infected_alert_state": str(game.infected_state),
            "doors_opened": len(game.opened_doors),
            "supplies_packed": len(game.packed_supplies),
            "supplies_total": int(game.supply_total),
            "survival_score": float(game.score),
            "benchmark_score": float(game.benchmark_score),
            "over": bool(game.over),
            "completed": bool(game.completed),
            "timed_out": bool(game.timed_out),
        },
        "robot": robot_dict,
        "instruction": (
            f"Quietly scavenge all {game.supply_total} essential supplies (Canned Beans, Water Canteen, "
            "Bandage Roll, Crowbar Tool) from the village cottages and pack each upright inside the "
            "SW treeline Extraction Stash Crate before dusk expires without alerting the patrolling "
            "Infected on the central village gravel road. Open the two hinged cottage doors cleanly "
            "and use the quiet rear hedge corridor and fence cover when crossing."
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


class DayZScavengeAgentInterface:
    """High-level tool-calling wrapper around `DayZScavengeEnv` for VLM / embodied agents."""

    def __init__(self, seed: int = 100, rules_off: tuple[str, ...] = (), render_images: bool = True):
        from env.sim import DayZScavengeEnv

        self.seed = int(seed)
        self.render_images = bool(render_images)
        self.layout = make_layout(self.seed)
        self.game = Game(off=rules_off)
        self.env = DayZScavengeEnv(self.layout, self.game)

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
                allow_street=bool(kwargs.get("allow_street", False)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "open_cottage_door":
            ok = self.env.open_cottage_door(str(kwargs["door_name"]), allow_street=False)
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "grasp_supply":
            ok = self.env.grasp_supply(str(kwargs["supply_name"]), allow_street=False)
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "pack_supply":
            ok = self.env.pack_supply(int(kwargs["slot_index"]), allow_street=False)
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "wait_seconds":
            dur = max(0.1, min(15.0, float(kwargs.get("duration", 1.0))))
            ok = self.env.wait_seconds(dur)
            return {"ok": bool(ok), "observation": self.observe()}
        raise ValueError(f"unknown tool: {name}")


def serve_http(host: str = "127.0.0.1", port: int = 8765, seed: int = 100, render_images: bool = True) -> None:
    """Lightweight stdlib JSON HTTP bridge exposing /tools, /observe, and /tool."""
    iface = DayZScavengeAgentInterface(seed=seed, render_images=render_images)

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
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--seed", type=int, default=100)
    parser.add_argument("--no-images", action="store_true")
    args = parser.parse_args()
    serve_http(host=args.host, port=args.port, seed=args.seed, render_images=not args.no_images)
