"""Model / VLM robot-use agent interface for Party Animals: Lollipop Factory (UR5e + Allegro).

Pure stdlib at import time (`env/sim.py` and `PIL` are imported lazily). Exposes
ONLY player-visible observations: RGB images from `main_cam` and `wrist_cam`,
robot proprioception (base pose, 6-DOF UR5e arm joints, 16-DOF Allegro hand
joints and thumb-to-finger aperture), and visible factory HUD readouts. Never
leaks hidden ground-truth coordinates, seeds, or patrol timetables.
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
        "description": "Capture main_cam and wrist_cam PNG frames plus player-visible factory HUD and robot proprioception.",
        "parameters": {},
    },
    {
        "name": "drive_to",
        "description": "Drive wheeled mobile base to factory floor coordinates (x, y) with optional yaw and rival-turf avoidance.",
        "parameters": {
            "x": "float (factory X in [-3.9, 3.9] m)",
            "y": "float (factory Y in [-3.1, 3.1] m)",
            "yaw": "optional float (radians)",
            "avoid_rival_turf": "optional bool (default true: route via safe side bypass aisle)",
        },
    },
    {
        "name": "throw_chute_lever",
        "description": "Drive to the Blue Team trapdoor lever console and physically swing the lever past 45 deg to open the double trapdoor.",
        "parameters": {
            "avoid_rival_turf": "optional bool (default true)",
        },
    },
    {
        "name": "grasp_candy",
        "description": "Drive to a candy on the North supply rack and grasp its top handle with the 4-finger Allegro hand by pure contact friction.",
        "parameters": {
            "candy_name": "string ('lollipop_0' for +3 pts, or 'candy_0'..'candy_3' for +1 pt each)",
            "avoid_rival_turf": "optional bool (default true)",
        },
    },
    {
        "name": "deposit_candy",
        "description": "Carry the currently held candy to the Blue Team trapdoor chute, align over slot_index (0..4), and release.",
        "parameters": {
            "slot_index": "int (0..4 across the trapdoor chute width)",
            "avoid_rival_turf": "optional bool (default true)",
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
    hand_q: list[float] | None = None,
) -> dict:
    """Build strictly player-visible observation payload (zero hidden ground-truth state)."""
    robot_state = {
        "base_xy": [round(float(robot_xy[0]), 3), round(float(robot_xy[1]), 3)],
        "base_yaw": round(float(robot_yaw), 3),
        "base_speed_mps": round(float(robot_speed), 3),
        "arm_q": [round(float(q), 3) for q in arm_q],
        "finger_gap_m": round(float(finger_gap), 4),
    }
    if hand_q is not None:
        robot_state["hand_q"] = [round(float(q), 3) for q in hand_q]
    obs = {
        "hud": {
            "clock_label": game.clock_str,
            "seconds": round(float(game.seconds), 2),
            "time_remaining_s": round(float(game.time_remaining_s), 2),
            "score_pts": float(game.score),
            "target_score_pts": float(game.target_score),
            "benchmark_score": float(game.benchmark_score),
            "candies_delivered": len(game.delivered_candies),
            "candies_total": int(game.candies_total),
            "trapdoor_open": bool(game.trapdoor_open),
            "rival_alert_warning": bool(game.rival_alerted),
            "over": bool(game.over),
            "completed": bool(game.completed),
            "timed_out": bool(game.timed_out),
        },
        "robot": robot_state,
        "instruction": (
            f"Score {game.target_score:.0f} points in Lollipop Factory by hauling the Giant Lollipop (+3 pts) "
            f"and all {game.wrapped_total} wrapped candies (+1 pt each) from the North supply conveyor to the "
            "South Blue Team trapdoor chute. First swing the physical trapdoor lever past 45 deg so the green "
            "signal illuminates and the double trapdoor opens. Watch out for the patrolling Red Rival Brawler "
            "guarding the central corridor — route through the safe side bypass aisle behind the Factory Divider Vat."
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


class LollipopFactoryAgentInterface:
    """High-level tool-calling wrapper around `LollipopFactoryEnv` for VLM / embodied agents."""

    def __init__(self, seed: int = 100, rules_off: tuple[str, ...] = (), render_images: bool = True):
        from env.sim import LollipopFactoryEnv

        self.seed = int(seed)
        self.render_images = bool(render_images)
        self.layout = make_layout(self.seed)
        self.game = Game(off=rules_off)
        self.env = LollipopFactoryEnv(self.layout, self.game)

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
                avoid_rival_turf=bool(kwargs.get("avoid_rival_turf", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "throw_chute_lever":
            ok = self.env.throw_chute_lever(avoid_rival_turf=bool(kwargs.get("avoid_rival_turf", True)))
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "grasp_candy":
            ok = self.env.grasp_candy(
                str(kwargs["candy_name"]),
                avoid_rival_turf=bool(kwargs.get("avoid_rival_turf", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "deposit_candy":
            ok = self.env.deposit_candy(
                slot_index=int(kwargs.get("slot_index", 0)),
                avoid_rival_turf=bool(kwargs.get("avoid_rival_turf", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "wait_seconds":
            dur = max(0.1, min(15.0, float(kwargs.get("duration", 1.0))))
            ok = self.env.wait_seconds(dur)
            return {"ok": bool(ok), "observation": self.observe()}
        raise ValueError(f"unknown tool: {name}")


def serve_http(host: str = "127.0.0.1", port: int = 8765, seed: int = 100, render_images: bool = True) -> None:
    """Lightweight stdlib JSON HTTP server exposing /tools, /observe, and /tool."""
    iface = LollipopFactoryAgentInterface(seed=seed, render_images=render_images)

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
    ap = argparse.ArgumentParser(description="Serve Lollipop Factory (UR5e + Allegro) JSON HTTP agent bridge.")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--seed", type=int, default=100)
    ap.add_argument("--no-images", action="store_true")
    ns = ap.parse_args()
    serve_http(host=ns.host, port=ns.port, seed=ns.seed, render_images=not ns.no_images)
