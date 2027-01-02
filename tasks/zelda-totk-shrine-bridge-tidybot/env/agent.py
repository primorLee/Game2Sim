"""External model and robot-use agent interface for zelda-totk-shrine-bridge-tidybot.

Exposes only what a player or embodied agent can legitimately observe:
- RGB images from `main_cam` and `wrist_cam` (base64 PNG)
- Visible HUD metrics (clock, score, bridge angle, seated counts, robot proprioception)
- A neutral player-level task instruction that does not spoil the mechanism solution

Actions execute directly through the MuJoCo physics controller using geometric targets
(no hidden object coordinates or contact-truth flags are leaked in observations or replies).

Optional lightweight JSON HTTP server:
    python -m env.agent --serve --host 127.0.0.1 --port 8765 --seed 100
"""

import argparse
import base64
import io
import json
import math
from http.server import BaseHTTPRequestHandler, HTTPServer

INSTRUCTION = (
    "You control a Stanford TidyBot mobile manipulator (holonomic wheeled base, Kinova Gen3 "
    "7-DoF arm, and Robotiq 2F-85 parallel gripper) inside an ancient shrine chamber divided "
    "by a chasm. A timber-and-bronze bridge spans the chasm on a central fulcrum, two carved "
    "stone blocks and three glowing energy orbs rest on the near terrace, and three recessed "
    "sockets plus a stone pedestal stand before the shrine archway on the far side. Seat all "
    "three energy orbs into the far sockets and depress the pedestal switch before the timer expires."
)

TOOL_SCHEMA = [
    {
        "name": "observe",
        "description": "Capture fresh main_cam and wrist_cam RGB images plus public HUD numbers.",
        "parameters": {},
    },
    {
        "name": "drive_to",
        "description": "Drive the wheeled mobile base to target terrace coordinates (x, y) and optional heading yaw (rad).",
        "parameters": {"x": "float (m)", "y": "float (m)", "yaw": "optional float (rad)"},
    },
    {
        "name": "grasp_at",
        "description": "Move Robotiq 2F-85 gripper above (x, y, z), descend, close bilateral silicone pads by friction, and lift.",
        "parameters": {"x": "float (m)", "y": "float (m)", "z": "float (m)", "finger_yaw": "optional float (rad)"},
    },
    {
        "name": "place_at",
        "description": "Lower held payload to (x, y, z), open gripper, lift clear, and return to home posture.",
        "parameters": {"x": "float (m)", "y": "float (m)", "z": "float (m)", "finger_yaw": "optional float (rad)"},
    },
    {
        "name": "push_sweep",
        "description": "Close gripper into a push block and sweep linearly from (x0, y0, z0) to (x1, y1, z1).",
        "parameters": {
            "x0": "float (m)", "y0": "float (m)", "z0": "float (m)",
            "x1": "float (m)", "y1": "float (m)", "z1": "float (m)",
            "duration": "optional float (s, default 0.9)",
        },
    },
    {
        "name": "wait",
        "description": "Hold current robot pose for the requested duration in seconds (0.1 to 10.0).",
        "parameters": {"seconds": "float (s)"},
    },
]


def _encode_png_b64(rgb_array):
    from PIL import Image

    buf = io.BytesIO()
    Image.fromarray(rgb_array).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


class ShrineAgentEnv:
    """Visual + proprioceptive agent wrapper around ShrineSim (no privileged state leaked)."""

    def __init__(self, seed=100, rules_off=(), main_size=(640, 480), wrist_size=(320, 240), render_cameras=True):
        self.seed = int(seed)
        self.rules_off = tuple(rules_off)
        self.main_size = tuple(main_size)
        self.wrist_size = tuple(wrist_size)
        self.render_cameras = bool(render_cameras)
        self._sim = None
        self.reset(seed=self.seed, rules_off=self.rules_off)

    def reset(self, seed=None, rules_off=None):
        from env.sim import ShrineSim

        if self._sim is not None:
            self._sim.close()
        if seed is not None:
            self.seed = int(seed)
        if rules_off is not None:
            self.rules_off = tuple(rules_off)
        self._sim = ShrineSim(seed=self.seed, rules_off=self.rules_off)
        return self.observe()

    def observe(self):
        """Return camera images, visible HUD numbers, instruction, and tool schema."""
        main_b64 = None
        wrist_b64 = None
        if self.render_cameras:
            try:
                main_img = self._sim.render_camera("main_cam", width=self.main_size[0], height=self.main_size[1])
                wrist_img = self._sim.render_camera("wrist_cam", width=self.wrist_size[0], height=self.wrist_size[1])
                main_b64 = _encode_png_b64(main_img)
                wrist_b64 = _encode_png_b64(wrist_img)
            except Exception:
                self.render_cameras = False
        return {
            "instruction": INSTRUCTION,
            "hud": self._sim.get_public_hud(),
            "main_cam_png_b64": main_b64,
            "wrist_cam_png_b64": wrist_b64,
            "tools": TOOL_SCHEMA,
        }

    def act(self, tool_name, **kwargs):
        """Execute one physical tool call and return observable telemetry + fresh observation."""
        from env.sim import CARRY_ARM, GRIP_CLOSE, GRIP_OPEN, HOME_ARM

        sim = self._sim
        if sim.game.over:
            return {"ok": False, "feedback": "trial already ended", "observation": self.observe()}

        ok = True
        if tool_name == "observe":
            feedback = "observation captured"
        elif tool_name == "drive_to":
            x = float(kwargs["x"])
            y = float(kwargs["y"])
            yaw = None if kwargs.get("yaw") is None else float(kwargs["yaw"])
            ok = sim.drive_to(x, y, yaw, carrying=sim.cmd_grip > 100.0)
            pose = [round(float(v), 3) for v in sim.base_pose()]
            feedback = f"base reached {pose}"
        elif tool_name == "grasp_at":
            x, y, z = float(kwargs["x"]), float(kwargs["y"]), float(kwargs["z"])
            fyaw = float(kwargs.get("finger_yaw", sim.base_pose()[2]))
            ok = (
                sim.move_ee([x, y, z + 0.15], finger_axis_yaw=fyaw, duration=0.65, grip=GRIP_OPEN)
                and sim.move_ee([x, y, z], finger_axis_yaw=fyaw, duration=0.55, grip=GRIP_OPEN)
            )
            if ok:
                sim.cmd_grip = GRIP_CLOSE
                ok = sim.wait(0.45)
            if ok:
                ok = (
                    sim.move_ee([x, y, z + 0.22], finger_axis_yaw=fyaw, duration=0.65, grip=GRIP_CLOSE)
                    and sim.move_arm_smooth(CARRY_ARM, duration=0.65, grip=GRIP_CLOSE)
                )
            gap = round(sim.gripper_gap_m(), 4)
            feedback = f"grasp maneuver complete; gripper_gap_m={gap}"
        elif tool_name == "place_at":
            x, y, z = float(kwargs["x"]), float(kwargs["y"]), float(kwargs["z"])
            fyaw = float(kwargs.get("finger_yaw", sim.base_pose()[2]))
            ok = (
                sim.move_ee([x, y, z + 0.16], finger_axis_yaw=fyaw, duration=0.70, grip=GRIP_CLOSE)
                and sim.move_ee([x, y, z], finger_axis_yaw=fyaw, duration=0.55, grip=GRIP_CLOSE)
            )
            if ok:
                sim.cmd_grip = GRIP_OPEN
                ok = sim.wait(0.40)
            if ok:
                ok = (
                    sim.move_ee([x, y, z + 0.18], finger_axis_yaw=fyaw, duration=0.45, grip=GRIP_OPEN)
                    and sim.move_arm_smooth(HOME_ARM, duration=0.55, grip=GRIP_OPEN)
                )
            feedback = f"place maneuver complete at ({x:.2f}, {y:.2f}, {z:.2f})"
        elif tool_name == "push_sweep":
            p0 = [float(kwargs["x0"]), float(kwargs["y0"]), float(kwargs["z0"])]
            p1 = [float(kwargs["x1"]), float(kwargs["y1"]), float(kwargs["z1"])]
            dur = max(0.2, min(4.0, float(kwargs.get("duration", 0.9))))
            fyaw = math.atan2(p1[1] - p0[1], p1[0] - p0[0]) if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 0.02 else sim.base_pose()[2]
            ok = (
                sim.move_ee([p0[0], p0[1], p0[2] + 0.14], finger_axis_yaw=fyaw, duration=0.60, grip=GRIP_CLOSE)
                and sim.move_ee(p0, finger_axis_yaw=fyaw, duration=0.50, grip=GRIP_CLOSE)
                and sim.move_ee(p1, finger_axis_yaw=fyaw, duration=dur, grip=GRIP_CLOSE)
                and sim.wait(0.35)
                and sim.move_ee([p1[0], p1[1], p1[2] + 0.18], finger_axis_yaw=fyaw, duration=0.45, grip=GRIP_OPEN)
                and sim.move_arm_smooth(HOME_ARM, duration=0.50, grip=GRIP_OPEN)
            )
            feedback = f"push_sweep complete ({p0[0]:.2f},{p0[1]:.2f},{p0[2]:.2f})->({p1[0]:.2f},{p1[1]:.2f},{p1[2]:.2f})"
        elif tool_name == "wait":
            secs = max(0.1, min(10.0, float(kwargs.get("seconds", 1.0))))
            ok = sim.wait(secs)
            feedback = f"waited {secs:.2f} s"
        else:
            raise ValueError(f"unknown tool: {tool_name}")

        return {"ok": bool(ok), "feedback": feedback, "observation": self.observe()}

    def close(self):
        if self._sim is not None:
            self._sim.close()
            self._sim = None


def serve_http(host="127.0.0.1", port=8765, seed=100):
    """Run a lightweight stdlib HTTP JSON server for external agent clients."""
    env = ShrineAgentEnv(seed=seed)

    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, payload, status=200):
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/observe":
                self._send_json(env.observe())
            else:
                self._send_json({"error": "not found"}, status=404)

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            req = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
            if self.path == "/reset":
                obs = env.reset(seed=req.get("seed", env.seed), rules_off=req.get("rules_off", ()))
                self._send_json(obs)
            elif self.path == "/act":
                tool = req.get("tool", "observe")
                params = req.get("params", {})
                self._send_json(env.act(tool, **params))
            else:
                self._send_json({"error": "not found"}, status=404)

        def log_message(self, format, *args):
            return

    server = HTTPServer((host, int(port)), Handler)
    try:
        server.serve_forever()
    finally:
        server.server_close()
        env.close()


def main():
    parser = argparse.ArgumentParser(description="Shrine Bridge (TidyBot) external agent interface")
    parser.add_argument("--serve", action="store_true", help="start HTTP JSON server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--seed", type=int, default=100)
    args = parser.parse_args()
    if args.serve:
        serve_http(host=args.host, port=args.port, seed=args.seed)
    else:
        print(json.dumps({"instruction": INSTRUCTION, "tools": TOOL_SCHEMA}, indent=2))


if __name__ == "__main__":
    main()
