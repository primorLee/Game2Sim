"""Model / VLM robot-use agent interface for Left 4 Dead 2 Scavenge generator fueling.

Exposes ONLY what a human player or embodied agent can see: RGB images from `main_cam`
and `wrist_cam`, robot proprioception (joint angles, base pose/velocity), and visible
HUD readouts (clock, cans poured, health, alert status). Never exposes hidden ground-truth
object positions, seeds, or patrol timetables.
"""

import base64
import io
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from env.layout import make_layout
from env.rules import Game


TOOL_SCHEMAS = [
    {
        "name": "observe",
        "description": "Capture main_cam (1280x720) and wrist_cam (640x480) PNG images plus visible HUD and robot state.",
        "parameters": {},
    },
    {
        "name": "drive_to",
        "description": "Drive mobile base to target (x, y) meters and optional yaw (radians).",
        "parameters": {
            "x": "float (arena X in [-6.0, 6.0])",
            "y": "float (arena Y in [-5.1, 5.1])",
            "yaw": "optional float (radians)",
            "allow_central": "bool (default True; False routes around central patrol lane)",
        },
    },
    {
        "name": "grasp_can",
        "description": "Approach and physically grasp a fuel jerrycan handle by friction.",
        "parameters": {"can_name": "string (e.g. 'can_0'..'can_4')"},
    },
    {
        "name": "pour_at_generator",
        "description": "Drive held jerrycan to generator intake funnel, tilt >= 55 deg for pour duration, and set down.",
        "parameters": {},
    },
    {
        "name": "pull_lever",
        "description": "Drive to generator starter lever, grasp T-handle, and pull past ignition angle.",
        "parameters": {},
    },
    {
        "name": "wait_seconds",
        "description": "Hold position stationary (silent behind cover) for `duration` seconds.",
        "parameters": {"duration": "float (seconds, 0.1 to 15.0)"},
    },
]


def format_public_observation(
    game, robot_xy, robot_yaw, robot_speed, arm_q, finger_gap, main_b64=None, wrist_b64=None, hand_q=None
):
    """Build a strictly player-visible observation dictionary (zero leaked hidden state)."""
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
            "clock_s": round(float(game.clock_s), 2),
            "cans_poured": int(game.cans_poured),
            "quota": int(game.quota),
            "health": int(game.health),
            "score": float(game.score),
            "generator_started": bool(game.generator_started),
            "infected_alert_warning": game.infected_state in ("alert", "chase"),
            "over": bool(game.over),
            "completed": bool(game.completed),
            "timed_out": bool(game.timed_out),
        },
        "robot": robot_obs,
        "instruction": (
            f"Collect and pour {game.quota} yellow fuel jerrycans into the red diesel generator intake funnel "
            f"(tilt >= {int(game.number['pour_tilt_min_deg'])} deg for {game.number['pour_duration_s']:.1f} s each), "
            "then pull the yellow starter lever before the Scavenge clock hits 0 s. "
            "Stay out of the patrolling Infected's line of sight and movement-noise range."
        ),
    }
    if main_b64 is not None:
        obs["main_cam_png_base64"] = main_b64
    if wrist_b64 is not None:
        obs["wrist_cam_png_base64"] = wrist_b64
    return obs


def _rgb_to_base64_png(rgb_array):
    from PIL import Image

    buf = io.BytesIO()
    Image.fromarray(rgb_array).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


class ScavengeAgentInterface:
    """High-level tool-calling wrapper around `ScavengeEnv` for VLM / embodied agents."""

    def __init__(self, seed=100, rules_off=(), render_images=True):
        from env.sim import ScavengeEnv

        self.seed = int(seed)
        self.render_images = bool(render_images)
        self.layout = make_layout(self.seed)
        self.game = Game(off=rules_off)
        self.env = ScavengeEnv(self.layout, self.game)

    def close(self):
        self.env.close()

    def tools(self):
        return TOOL_SCHEMAS

    def observe(self):
        env = self.env
        arm_q = [float(env.data.qpos[a]) for a in env.arm_qadr]
        hand_q = [float(env.data.qpos[a]) for a in env.al_qadr]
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
            main_b64=main_b64,
            wrist_b64=wrist_b64,
            hand_q=hand_q,
        )

    def call_tool(self, name, **kwargs):
        """Dispatch one named agent tool and return human-perceivable outcome + fresh observation."""
        if name == "observe":
            return {"ok": True, "observation": self.observe()}
        if name == "drive_to":
            ok = self.env.drive_to(
                (float(kwargs["x"]), float(kwargs["y"])),
                target_yaw=None if kwargs.get("yaw") is None else float(kwargs["yaw"]),
                allow_central=bool(kwargs.get("allow_central", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "grasp_can":
            ok = self.env.grasp_can(str(kwargs["can_name"]))
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "pour_at_generator":
            ok = self.env.pour_at_generator()
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "pull_lever":
            ok = self.env.pull_lever()
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "wait_seconds":
            dur = max(0.1, min(15.0, float(kwargs.get("duration", 1.0))))
            ok = self.env.wait_seconds(dur)
            return {"ok": bool(ok), "observation": self.observe()}
        raise ValueError(f"unknown tool: {name}")


def serve_http(host="127.0.0.1", port=8765, seed=100, render_images=True):
    """Lightweight stdlib JSON HTTP server exposing /observe, /tools, and /tool."""
    iface = ScavengeAgentInterface(seed=seed, render_images=render_images)

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, payload):
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/tools":
                self._send(200, {"tools": iface.tools()})
            elif self.path == "/observe":
                self._send(200, iface.observe())
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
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
