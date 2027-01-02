"""Model / VLM robot-use agent interface for Minecraft first-night shelter.

Pure stdlib at import time (`env/sim.py` and `PIL` are imported lazily). Exposes
ONLY player-visible observations: RGB images from `main_cam` and `wrist_cam`,
robot proprioception, and visible HUD readouts (Day-1 sun clock, logs remaining,
door craft/hang/close status, walls sealed, score). Never leaks hidden ground-truth
object poses, seeds, or grasp-contact cheat flags.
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
        "description": "Capture main_cam and wrist_cam PNG frames plus visible HUD status and robot proprioception.",
        "parameters": {},
    },
    {
        "name": "drive_to",
        "description": "Drive the wheeled mobile base along a collision-free clearing path to (x, y) and optional yaw.",
        "parameters": {
            "x": "float (clearing X in [-4.3, 4.0] m)",
            "y": "float (clearing Y in [-3.3, 2.3] m)",
            "yaw": "optional float (radians)",
        },
    },
    {
        "name": "grasp_timber",
        "description": "Approach an oak log on the woodpile or the crafted Wooden Door on the bench cradle and grasp its top handle by friction.",
        "parameters": {
            "item_name": "string ('log_0'..'log_5', 'reserve_0'..'reserve_1', or 'wooden_door')",
        },
    },
    {
        "name": "insert_timber",
        "description": "Carry the currently grasped oak log into a Crafting Bench jig ('jig_0'..'jig_1'), shelter wall bay ('wall_0'..'wall_3'), optional parapet bolster ('bolster_0'..'bolster_1'), or doorway threshold ('doorway').",
        "parameters": {
            "target_name": "string ('jig_0'|'jig_1'|'wall_0'..'wall_3'|'bolster_0'|'bolster_1'|'doorway')",
        },
    },
    {
        "name": "pull_craft_lever",
        "description": "Grasp the Crafting Bench hinged lever and swing it past 50 deg to craft the Wooden Door from 2 seated jig logs.",
        "parameters": {},
    },
    {
        "name": "hang_door",
        "description": "Carry the crafted Wooden Door to the shelter doorway hinge receiver and seat it upright on the hinges.",
        "parameters": {},
    },
    {
        "name": "close_door",
        "description": "Grasp the hinged Wooden Door's brass handle and swing the door leaf shut past 75 deg across the doorway.",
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
    hand_q: list[float] | None = None,
    main_b64: str | None = None,
    wrist_b64: str | None = None,
) -> dict:
    """Build strictly player-visible observation payload (zero hidden ground-truth state)."""
    robot_obs = {
        "base_xy": [round(float(robot_xy[0]), 3), round(float(robot_xy[1]), 3)],
        "base_yaw": round(float(robot_yaw), 3),
        "base_speed_mps": round(float(robot_speed), 3),
        "arm_q": [round(float(q), 3) for q in arm_q],
        "finger_gap_m": round(float(finger_gap), 4),
    }
    if hand_q is not None:
        robot_obs["hand_q"] = [round(float(q), 3) for q in hand_q]
    obs = {
        "hud": {
            "clock_label": game.in_game_clock_str,
            "seconds": round(float(game.seconds), 2),
            "time_remaining_s": round(float(game.time_remaining_s), 2),
            "logs_remaining_budget": int(game.logs_remaining_budget),
            "jig_logs_loaded": len(game.jig_slots),
            "door_crafted": bool(game.door_crafted),
            "door_hung": bool(game.door_hung),
            "door_closed": bool(game.door_closed),
            "walls_sealed": len(game.sealed_walls),
            "walls_total": int(game.wall_bays_total),
            "bolsters_filled": len(game.filled_bolsters),
            "score_pts": float(game.score),
            "benchmark_score": float(game.benchmark_score),
            "over": bool(game.over),
            "completed": bool(game.completed),
            "timed_out": bool(game.timed_out),
        },
        "robot": robot_obs,
        "instruction": (
            f"Before first nightfall ({game.deadline_s:.0f} s), use the 6 finite oak logs from the woodpile "
            "to craft a Wooden Door at the Crafting Bench (2 logs in jig + pull craft lever), hang and close "
            f"the door past 75 deg on the shelter doorway, and seal all {game.wall_bays_total} wall breach bays. "
            "Avoid spending your limited logs on the optional front parapet bolsters before crafting the door."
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


class ShelterAgentInterface:
    """High-level tool-calling wrapper around `ShelterEnv` for VLM / embodied agents."""

    def __init__(self, seed: int = 100, rules_off: tuple[str, ...] = (), render_images: bool = True):
        from env.sim import ShelterEnv

        self.seed = int(seed)
        self.render_images = bool(render_images)
        self.layout = make_layout(self.seed)
        self.game = Game(off=rules_off)
        self.env = ShelterEnv(self.layout, self.game)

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
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "grasp_timber":
            ok = self.env.grasp_timber(str(kwargs["item_name"]))
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "insert_timber":
            ok = self.env.insert_timber(str(kwargs["target_name"]))
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "pull_craft_lever":
            ok = self.env.pull_craft_lever()
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "hang_door":
            ok = self.env.hang_door()
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "close_door":
            ok = self.env.close_door()
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "wait_seconds":
            dur = max(0.1, min(15.0, float(kwargs.get("duration", 1.0))))
            ok = self.env.wait_seconds(dur)
            return {"ok": bool(ok), "observation": self.observe()}
        raise ValueError(f"unknown tool: {name}")


def serve_http(host: str = "127.0.0.1", port: int = 8765, seed: int = 100, render_images: bool = True) -> None:
    """Lightweight stdlib JSON HTTP server exposing /tools, /observe, and /tool."""
    iface = ShelterAgentInterface(seed=seed, render_images=render_images)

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
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--seed", type=int, default=100)
    ap.add_argument("--no-images", action="store_true")
    args = ap.parse_args()
    serve_http(host=args.host, port=args.port, seed=args.seed, render_images=not args.no_images)
