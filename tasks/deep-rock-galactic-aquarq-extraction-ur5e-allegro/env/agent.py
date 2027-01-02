"""Model / VLM robot-use agent interface for Deep Rock Galactic Aquarq Extraction (UR5e + Allegro).

Pure stdlib at import time (`env/sim.py` and `PIL` are imported lazily). Exposes
ONLY player-visible observations: RGB images from `main_cam` and `wrist_cam`,
robot proprioception (6-DOF UR5e arm + 16-DOF Allegro hand), visible Glyphid
Praetorian pose/heading/speed, and visible HUD readouts. Never leaks hidden
seeds or internal grasp-contact flags.
"""

from __future__ import annotations

import base64
import io
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from env.layout import make_layout
from env.rules import Game

TOOL_SCHEMAS = [
    {
        "name": "observe",
        "description": "Capture main_cam and wrist_cam PNG frames plus visible HUD, robot proprioception, and visible Glyphid Praetorian state.",
        "parameters": {},
    },
    {
        "name": "drive_to",
        "description": "Drive wheeled mining rover along collision-free cavern path to (x, y) and optional yaw.",
        "parameters": {
            "x": "float (cavern X in [-5.0, 5.0] m)",
            "y": "float (cavern Y in [-4.4, 4.4] m)",
            "yaw": "optional float (radians)",
        },
    },
    {
        "name": "extract_aquarq",
        "description": "Drive to an outer cavern basalt mineral pocket, grasp the glowing Aquarq crystal with the 4-finger Allegro hand, and pull it free.",
        "parameters": {
            "aquarq_name": "string ('aquarq_0'..'aquarq_4')",
        },
    },
    {
        "name": "deposit_aquarq",
        "description": "Carry the grasped Aquarq (under 25% carry-speed penalty) to a Minehead deposit chute, lift over collar, and release.",
        "parameters": {
            "chute_idx": "int (0..4)",
        },
    },
    {
        "name": "press_launch_button",
        "description": "Drive to the Minehead Launch Console and physically depress the red Launch Button once all 5 Aquarqs are deposited.",
        "parameters": {},
    },
    {
        "name": "wait_seconds",
        "description": "Hold position stationary (e.g., behind basalt pillar cover while the Glyphid Praetorian passes) for `duration` seconds.",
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
    glyphid_state: dict,
    hand_q: list[float] | None = None,
    main_b64: str | None = None,
    wrist_b64: str | None = None,
) -> dict:
    """Build strictly player-visible observation payload (zero hidden seeds or cheat flags)."""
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
            "seconds": round(float(game.seconds), 2),
            "time_remaining_s": round(float(game.time_remaining_s), 2),
            "aquarqs_extracted": len(game.extracted_aquarqs),
            "aquarqs_deposited": len(game.deposited_aquarqs),
            "aquarqs_required": int(game.aquarqs_required),
            "launch_button_armed": bool(game.launch_armed),
            "minehead_launched": bool(game.minehead_launched),
            "score_xp": float(game.score),
            "benchmark_score": float(game.benchmark_score),
            "over": bool(game.over),
            "completed": bool(game.completed),
            "timed_out": bool(game.timed_out),
            "end_reason": game.end_reason,
        },
        "robot": robot_obs,
        "visible_glyphid": {
            "xy": [round(float(glyphid_state["xy"][0]), 3), round(float(glyphid_state["xy"][1]), 3)],
            "yaw": round(float(glyphid_state["yaw"]), 3),
            "speed_mps": round(float(glyphid_state["speed_mps"]), 3),
            "patrol_active": bool(glyphid_state["patrol_active"]),
        },
        "instruction": (
            f"Extract all {game.aquarqs_required} glowing blue Aquarq crystals from outer cavern rock pockets "
            "and deposit them into the central Minehead chutes (+25 XP each), then press the red Minehead "
            "Launch Button. Carrying an Aquarq reduces movement speed by 25% (0.80 -> 0.60 m/s). Avoid the "
            "patrolling Glyphid Praetorian's green perception cone and close proximity by using basalt cover "
            "and timing your crossings into the central Minehead bay."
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


class AquarqAgentInterface:
    """High-level tool-calling wrapper around `AquarqExtractionEnv` for VLM / embodied agents."""

    def __init__(self, seed: int = 100, rules_off: tuple[str, ...] = (), render_images: bool = True):
        from env.sim import AquarqExtractionEnv

        self.seed = int(seed)
        self.render_images = bool(render_images)
        self.layout = make_layout(self.seed)
        self.game = Game(off=rules_off)
        self.env = AquarqExtractionEnv(self.layout, self.game)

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
            env.visible_glyphid_state(),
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
        if name == "extract_aquarq":
            ok = self.env.extract_aquarq(str(kwargs["aquarq_name"]))
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "deposit_aquarq":
            ok = self.env.deposit_aquarq(int(kwargs["chute_idx"]))
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "press_launch_button":
            ok = self.env.press_launch_button()
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "wait_seconds":
            dur = max(0.1, min(15.0, float(kwargs.get("duration", 1.0))))
            ok = self.env.wait_seconds(dur)
            return {"ok": bool(ok), "observation": self.observe()}
        raise ValueError(f"unknown tool: {name}")


def serve_http(host: str = "127.0.0.1", port: int = 8765, seed: int = 100, render_images: bool = True) -> None:
    """Lightweight stdlib JSON HTTP server exposing /tools, /observe, and /tool."""
    iface = AquarqAgentInterface(seed=seed, render_images=render_images)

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
