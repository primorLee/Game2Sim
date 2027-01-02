"""Model / VLM robot-use agent interface for Fall Guys: Egg Scramble (UR5e + Wonik Allegro).

Pure stdlib at import time (`env/sim.py` and `PIL` are imported lazily). Exposes
ONLY player-visible observations: RGB images from `main_cam` and `wrist_cam`,
robot proprioception (6 UR5e arm joints + 16 Allegro finger joints + thumb-to-middle
tip aperture), visible scoreboard HUD (clock, Blue vs Red points, eggs remaining),
and visible Rival Raider state. Never leaks hidden seeds or internal grasp flags.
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
        "description": "Capture main_cam and wrist_cam PNG frames plus visible scoreboard HUD and robot proprioception.",
        "parameters": {},
    },
    {
        "name": "drive_to",
        "description": "Drive Blue wheeled rover base along collision-free arena path to (x, y) and optional yaw.",
        "parameters": {
            "x": "float (arena X in [-4.2, 4.2] m)",
            "y": "float (arena Y in [-3.1, 3.1] m)",
            "yaw": "optional float (radians)",
            "avoid_rival": "optional bool (default True — yield/route around visible Rival Red Raider)",
        },
    },
    {
        "name": "grasp_egg",
        "description": "Approach an uncollected pit egg and physically grasp its sculpted crown by bilateral 4-finger Allegro contact.",
        "parameters": {
            "egg_name": "string ('gold_0', 'gold_1', or 'white_0'..'white_6')",
            "avoid_rival": "optional bool (default True)",
        },
    },
    {
        "name": "deposit_egg",
        "description": "Carry the currently held egg to the Blue Nest rim, reach over the rim, and gently release it into the recessed Blue basin.",
        "parameters": {
            "avoid_rival": "optional bool (default True)",
        },
    },
    {
        "name": "press_nest_buzzer",
        "description": "Drive to the Blue Nest Score-Lock Buzzer podium and physically depress the spring-loaded dome plunger.",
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
    rival_xy: tuple[float, float],
    rival_yaw: float,
    hand_q: list[float] | None = None,
    main_b64: str | None = None,
    wrist_b64: str | None = None,
) -> dict:
    """Build strictly player-visible observation payload (zero hidden ground-truth cheats)."""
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
            "clock_label": game.clock_str,
            "seconds": round(float(game.seconds), 2),
            "time_remaining_s": round(float(game.time_remaining_s), 2),
            "blue_score": float(game.blue_score),
            "red_score": float(game.red_score),
            "blue_eggs": len(game.blue_eggs),
            "red_eggs": len(game.red_eggs),
            "eggs_remaining": int(game.eggs_remaining),
            "buzzer_pressed": bool(game.buzzer_pressed),
            "benchmark_score": float(game.benchmark_score),
            "over": bool(game.over),
            "completed": bool(game.completed),
            "timed_out": bool(game.timed_out),
        },
        "robot": robot_obs,
        "visible_rival": {
            "xy": [round(float(rival_xy[0]), 3), round(float(rival_xy[1]), 3)],
            "yaw": round(float(rival_yaw), 3),
        },
        "instruction": (
            "Fall Guys Egg Scramble: collect 5-pt Golden Eggs and 1-pt White Eggs from the central pit "
            "into the recessed West Blue Nest while outscoring the autonomous Rival Red Raider (East Red Nest) "
            "before the 120 s match clock ends. Avoid bumping the Rival while carrying an egg, never throw eggs "
            "from outside the Blue Nest perimeter, and press the Blue Nest Score-Lock Buzzer once all eggs are nested."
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


class EggScrambleAgentInterface:
    """High-level tool-calling wrapper around `EggScrambleEnv` for VLM / embodied agents."""

    def __init__(self, seed: int = 100, rules_off: tuple[str, ...] = (), render_images: bool = True):
        from env.sim import EggScrambleEnv

        self.seed = int(seed)
        self.render_images = bool(render_images)
        self.layout = make_layout(self.seed)
        self.game = Game(off=rules_off)
        self.env = EggScrambleEnv(self.layout, self.game)

    def close(self) -> None:
        self.env.close()

    def tools(self) -> list[dict]:
        return TOOL_SCHEMAS

    def observe(self) -> dict:
        env = self.env
        arm_q = [float(env.data.qpos[a]) for a in env.arm_qadr]
        hand_q = [float(env.data.qpos[a]) for a in env.al_qadr]
        gap = env.hand_aperture()
        r_xy, r_yaw = env.rival_xy(), env.rival_yaw()
        main_b64 = _rgb_to_base64_png(env.render_camera("main_cam", 640, 360)) if self.render_images else None
        wrist_b64 = _rgb_to_base64_png(env.render_camera("wrist_cam", 320, 240)) if self.render_images else None
        return format_public_observation(
            self.game,
            env.robot_xy(),
            env.robot_yaw(),
            env.robot_speed(),
            arm_q,
            gap,
            r_xy,
            r_yaw,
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
                avoid_rival=bool(kwargs.get("avoid_rival", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "grasp_egg":
            ok = self.env.grasp_egg(
                str(kwargs["egg_name"]),
                avoid_rival=bool(kwargs.get("avoid_rival", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "deposit_egg":
            ok = self.env.deposit_egg(avoid_rival=bool(kwargs.get("avoid_rival", True)))
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "press_nest_buzzer":
            ok = self.env.press_nest_buzzer()
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "wait_seconds":
            dur = max(0.1, min(15.0, float(kwargs.get("duration", 1.0))))
            ok = self.env.wait_seconds(dur)
            return {"ok": bool(ok), "observation": self.observe()}
        raise ValueError(f"unknown tool: {name}")


def serve_http(host: str = "127.0.0.1", port: int = 8765, seed: int = 100, render_images: bool = True) -> None:
    """Lightweight stdlib JSON HTTP server exposing /tools, /observe, and /tool."""
    iface = EggScrambleAgentInterface(seed=seed, render_images=render_images)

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
