"""Model / VLM robot-use agent interface for Outer Wilds: Ash Twin Project Warp Core Extraction.

Pure Python 3.9+ standard library at import time (`env/sim.py` and `PIL` are
imported lazily). Exposes ONLY player-visible observations: RGB frames from
`main_cam` and `wrist_cam`, robot proprioception, and visible Ash Twin HUD
readouts (supernova countdown clock, milestone score, socket/lever/shutter/
thermal-beacon crystal states). Never leaks hidden ground-truth object poses,
seeds, or pulse timetables.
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
        "description": "Capture main_cam and wrist_cam PNG frames plus player-visible Ash Twin HUD and robot proprioception.",
        "parameters": {},
    },
    {
        "name": "drive_to",
        "description": "Drive wheeled UR5e + Wonik Allegro rover to Ash Twin chamber floor coordinates (x, y) with optional yaw.",
        "parameters": {
            "x": "float (chamber X in [-4.3, 4.3] m)",
            "y": "float (chamber Y in [-2.8, 2.8] m)",
            "yaw": "optional float (radians)",
        },
    },
    {
        "name": "grasp_stone",
        "description": "Approach a Nomai Projection Stone ('stone_a' or 'stone_b'), pinch its top grip crown by pure friction, and lift.",
        "parameters": {
            "stone_name": "string ('stone_a' or 'stone_b')",
        },
    },
    {
        "name": "place_on_socket",
        "description": "Carry the currently held Projection Stone to 'socket_1' or 'socket_2', lower it cleanly onto the spring pedestal, and release.",
        "parameters": {
            "socket_name": "string ('socket_1' or 'socket_2')",
        },
    },
    {
        "name": "pull_orb_lever",
        "description": "Drive to the Hinged Nomai Orb-Track Lever and physically swing it past its 45 deg detent to unlock the armored containment shutter.",
        "parameters": {},
    },
    {
        "name": "grasp_warp_core",
        "description": "Approach the open Armored Core Containment Chamber and gently lift the fragile Advanced Warp Core by pure fingertip friction.",
        "parameters": {},
    },
    {
        "name": "cross_thermal_corridor",
        "description": "Cross the central Ash Twin Sand-Column / Solar-Flare Thermal Pulse corridor Eastbound or Westbound, optionally staging for the cyan-green safe window.",
        "parameters": {
            "direction": "string ('east' or 'west')",
            "wait_for_thermal_pulse": "optional bool (default true: wait for safe transit crystal beacon)",
        },
    },
    {
        "name": "seat_warp_core",
        "description": "Carry the fragile Advanced Warp Core to the East Vessel Docking Platform and lower it gently upright into the recessed Vessel Warp Socket.",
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
    hand_q: list[float],
    thermal_safe_beacon: bool,
    main_b64: str | None = None,
    wrist_b64: str | None = None,
) -> dict:
    """Build strictly player-visible observation payload (zero hidden ground-truth state)."""
    obs = {
        "hud": {
            "supernova_clock": game.clock_str,
            "seconds": round(float(game.seconds), 2),
            "supernova_remaining_s": round(float(game.time_remaining_s), 2),
            "source_score": float(game.source_score),
            "target_source_score": 6.0,
            "benchmark_score": float(game.benchmark_score),
            "socket_1_crystal_cyan": bool(game.socket_1_seated),
            "socket_2_crystal_cyan": bool(game.socket_2_seated),
            "orb_lever_engaged": bool(game.orb_lever_engaged),
            "containment_shutter_open": bool(game.containment_shutter_open),
            "warp_core_extracted": bool(game.warp_core_extracted),
            "thermal_corridor_beacon_safe": bool(thermal_safe_beacon),
            "vessel_warp_core_seated": bool(game.vessel_warp_core_seated),
            "over": bool(game.over),
            "completed": bool(game.completed),
            "timed_out": bool(game.timed_out),
        },
        "robot": {
            "base_xy": [round(float(robot_xy[0]), 3), round(float(robot_xy[1]), 3)],
            "base_yaw": round(float(robot_yaw), 3),
            "base_speed_mps": round(float(robot_speed), 3),
            "arm_q": [round(float(q), 3) for q in arm_q],
            "hand_q": [round(float(q), 3) for q in hand_q],
        },
        "instruction": (
            "Extract the fragile Advanced Warp Core from the Ash Twin Project and seat it upright "
            "in the Vessel Warp Socket before the Supernova countdown expires: seat both Nomai "
            "Projection Stones (1.90 kg each) into the two spring-loaded Pedestal Sockets, swing "
            "the Hinged Nomai Orb-Track Lever past 45 deg to open the Split Armored Core Containment "
            "Shutter, gently lift the fragile Advanced Warp Core (1.45 kg) without dropping or shock, "
            "time your transit across the sweeping Sand-Column / Solar-Flare Thermal Pulse corridor, "
            "and lower the Warp Core upright into the recessed Vessel Warp Socket."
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


class AshTwinAgentInterface:
    """High-level tool-calling wrapper around `AshTwinVaultEnv` for VLM / embodied agents."""

    def __init__(self, seed: int = 100, rules_off: tuple[str, ...] = (), render_images: bool = True):
        from env.sim import AshTwinVaultEnv

        self.seed = int(seed)
        self.render_images = bool(render_images)
        self.layout = make_layout(self.seed)
        self.game = Game(off=rules_off)
        self.env = AshTwinVaultEnv(self.layout, self.game)

    def close(self) -> None:
        self.env.close()

    def tools(self) -> list[dict]:
        return TOOL_SCHEMAS

    def observe(self) -> dict:
        env = self.env
        arm_q = [float(env.data.qpos[a]) for a in env.arm_qadr]
        hand_q = [float(env.data.qpos[a]) for a in env.al_qadr]
        main_b64 = _rgb_to_base64_png(env.render_camera("main_cam", 640, 360)) if self.render_images else None
        wrist_b64 = _rgb_to_base64_png(env.render_camera("wrist_cam", 320, 240)) if self.render_images else None
        return format_public_observation(
            self.game,
            env.robot_xy(),
            env.robot_yaw(),
            env.robot_speed(),
            arm_q,
            hand_q,
            thermal_safe_beacon=env.thermal_pulse_is_safe_window(min_remaining_s=1.0),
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
        if name == "grasp_stone":
            ok = self.env.grasp_stone(str(kwargs["stone_name"]))
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "place_on_socket":
            ok = self.env.place_on_socket(str(kwargs["socket_name"]))
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "pull_orb_lever":
            ok = self.env.pull_orb_lever()
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "grasp_warp_core":
            ok = self.env.grasp_warp_core()
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "cross_thermal_corridor":
            ok = self.env.cross_thermal_corridor(
                direction=str(kwargs.get("direction", "east")),
                wait_for_thermal_pulse=bool(kwargs.get("wait_for_thermal_pulse", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "seat_warp_core":
            ok = self.env.seat_warp_core()
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "wait_seconds":
            dur = max(0.1, min(15.0, float(kwargs.get("duration", 1.0))))
            ok = self.env.wait_seconds(dur)
            return {"ok": bool(ok), "observation": self.observe()}
        raise ValueError(f"unknown tool: {name}")


def serve_http(host: str = "127.0.0.1", port: int = 8765, seed: int = 100, render_images: bool = True) -> None:
    """Lightweight stdlib JSON HTTP server exposing /tools, /observe, and /tool."""
    iface = AshTwinAgentInterface(seed=seed, render_images=render_images)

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
    ap = argparse.ArgumentParser(description="Serve Outer Wilds Ash Twin Vault JSON HTTP agent bridge.")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--seed", type=int, default=100)
    ap.add_argument("--no-images", action="store_true")
    ns = ap.parse_args()
    serve_http(host=ns.host, port=ns.port, seed=ns.seed, render_images=not ns.no_images)
