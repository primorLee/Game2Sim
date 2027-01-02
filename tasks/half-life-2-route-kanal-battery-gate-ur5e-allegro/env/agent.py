"""Model / VLM robot-use agent interface for Half-Life 2: Route Kanal Battery Gate.

Pure Python 3.9+ standard library at import time (`env/sim.py` and `PIL` are
imported lazily). Exposes ONLY player-visible observations: RGB renders from
`main_cam` and `wrist_cam`, robot proprioception, and visible Route Kanal HUD
and beacon indicators. Never leaks hidden object coordinates, seeds, or timetables.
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
        "description": "Capture main_cam and wrist_cam PNG frames plus player-visible Route Kanal HUD and robot proprioception.",
        "parameters": {},
    },
    {
        "name": "drive_to",
        "description": "Drive wheeled UR5e + Allegro rover to canal deck coordinates (x, y) with optional yaw.",
        "parameters": {
            "x": "float (canal X in [-4.6, 4.6] m)",
            "y": "float (canal Y in [-2.9, 2.9] m)",
            "yaw": "optional float (radians)",
        },
    },
    {
        "name": "grasp_object",
        "description": "Approach and lift a Concrete Cinderblock ('block_1'..'block_3'), Combine Energy Plug ('battery_1'..'battery_2'), or Lambda HEV Supply Crate ('supply_crate') by real 4-finger Allegro pinch friction.",
        "parameters": {
            "object_name": "string ('block_1', 'block_2', 'block_3', 'battery_1', 'battery_2', or 'supply_crate')",
        },
    },
    {
        "name": "load_cinderblock_bay",
        "description": "Carry the held Concrete Cinderblock to seesaw counterweight cradle bay 0, 1, or 2 and seat it inside.",
        "parameters": {
            "bay_index": "int (0, 1, or 2)",
        },
    },
    {
        "name": "insert_battery",
        "description": "Carry the held Combine Energy Plug to recessed Combine socket 'socket_1' or 'socket_2' and seat it upright.",
        "parameters": {
            "socket_name": "string ('socket_1' or 'socket_2')",
        },
    },
    {
        "name": "cross_manhack_walkway",
        "description": "Cross the patrolling Combine Manhack corridor Eastbound or Westbound, optionally staging for the green safe window.",
        "parameters": {
            "direction": "string ('east' or 'west')",
            "wait_for_manhack": "optional bool (default true)",
        },
    },
    {
        "name": "pull_sluice_lever",
        "description": "Drive to the Hinged Canal Sluice Valve Lever in the East Sluice Bay and swing it past 45 deg detent.",
        "parameters": {},
    },
    {
        "name": "deliver_supply_crate",
        "description": "Carry the held Lambda HEV Supply Crate through the unlocked Canal Bulkhead Gate onto the East Extraction Dock.",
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
    manhack_safe_lamp: bool,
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
            "seesaw_tipped": bool(game.seesaw_tipped),
            "socket_1_powered": game.socket_1_battery is not None,
            "socket_2_powered": game.socket_2_battery is not None,
            "forcefield_deactivated": bool(game.forcefield_deactivated),
            "manhack_transit_lamp_green": bool(manhack_safe_lamp),
            "sluice_lever_latched": bool(game.sluice_lever_latched),
            "sluice_gate_open": bool(game.sluice_gate_open),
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
            "Clear the Route Kanal Combine checkpoint and extract the Lambda HEV Supply Crate: "
            "load all 3 Concrete Cinderblocks (1.85 kg each) into the Hinged Counterweight Seesaw cradle "
            "to physically tip the beam and lower the Combine Battery Dispenser Tray, extract and seat "
            "both glowing Combine Energy Plugs upright into the two recessed Forcefield Sockets to retract "
            "the pulsing Combine Energy Barrier, time your transit past the patrolling Combine Manhack drone, "
            "pull the Hinged Canal Sluice Valve Lever past 45 deg to slide open the Rusted Canal Bulkhead Gate, "
            "and deliver the Lambda HEV Supply Crate onto the East Extraction Dock before lockdown."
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


class RouteKanalAgentInterface:
    """High-level tool-calling wrapper around `RouteKanalEnv` for VLM / embodied agents."""

    def __init__(self, seed: int = 100, rules_off: tuple[str, ...] = (), render_images: bool = True):
        from env.sim import RouteKanalEnv

        self.seed = int(seed)
        self.render_images = bool(render_images)
        self.layout = make_layout(self.seed)
        self.game = Game(off=rules_off)
        self.env = RouteKanalEnv(self.layout, self.game)

    def close(self) -> None:
        self.env.close()

    def tools(self) -> list[dict]:
        return TOOL_SCHEMAS

    def observe(self) -> dict:
        env = self.env
        arm_q = [float(env.data.qpos[a]) for a in env.arm_qadr]
        hand_q = [float(env.data.qpos[a]) for a in env.hand_qadr]
        gap = float(env.hand_aperture_m())
        main_b64 = _rgb_to_base64_png(env.render_camera("main_cam", 640, 360)) if self.render_images else None
        wrist_b64 = _rgb_to_base64_png(env.render_camera("wrist_cam", 320, 240)) if self.render_images else None
        return format_public_observation(
            self.game,
            env.robot_xy(),
            env.robot_yaw(),
            env.robot_speed(),
            arm_q,
            gap,
            manhack_safe_lamp=env.manhack_is_safe_window(min_remaining_s=1.0),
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
        if name == "grasp_object":
            ok = self.env.grasp_object(str(kwargs["object_name"]))
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "load_cinderblock_bay":
            ok = self.env.load_cinderblock_bay(int(kwargs["bay_index"]))
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "insert_battery":
            ok = self.env.insert_battery(str(kwargs["socket_name"]))
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "cross_manhack_walkway":
            ok = self.env.cross_manhack_walkway(
                direction=str(kwargs.get("direction", "east")),
                wait_for_manhack=bool(kwargs.get("wait_for_manhack", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "pull_sluice_lever":
            ok = self.env.pull_sluice_lever()
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "deliver_supply_crate":
            ok = self.env.deliver_supply_crate()
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "wait_seconds":
            dur = max(0.1, min(15.0, float(kwargs.get("duration", 1.0))))
            ok = self.env.wait_seconds(dur)
            return {"ok": bool(ok), "observation": self.observe()}
        raise ValueError(f"unknown tool: {name}")


def serve_http(host: str = "127.0.0.1", port: int = 8765, seed: int = 100, render_images: bool = True) -> None:
    """Lightweight stdlib JSON HTTP server exposing /tools, /observe, and /tool."""
    iface = RouteKanalAgentInterface(seed=seed, render_images=render_images)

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
    ap = argparse.ArgumentParser(description="Serve Half-Life 2 Route Kanal JSON HTTP agent bridge.")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--seed", type=int, default=100)
    ap.add_argument("--no-images", action="store_true")
    ns = ap.parse_args()
    serve_http(host=ns.host, port=ns.port, seed=ns.seed, render_images=not ns.no_images)
