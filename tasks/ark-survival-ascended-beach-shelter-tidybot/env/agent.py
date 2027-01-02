"""Model / VLM robot-use agent interface for ARK: Survival Ascended beach shelter task.

Pure stdlib at import time (`env/sim.py` and `PIL` are imported lazily). Exposes
ONLY player-visible observations: RGB images from `main_cam` and `wrist_cam`,
robot proprioception, and visible beach-camp HUD readouts (island dusk clock,
XP score out of 800, panels seated, doorway latch state, dinosaur aggro warning).
Never leaks hidden ground-truth coordinates, seeds, or dinosaur patrol timetables.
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
        "description": "Capture main_cam and wrist_cam PNG frames plus player-visible survival HUD and robot proprioception.",
        "parameters": {},
    },
    {
        "name": "drive_to",
        "description": "Drive wheeled mobile base to beach clearing coordinates (x, y) with optional yaw and dinosaur-corridor avoidance.",
        "parameters": {
            "x": "float (beach X in [-4.1, 4.1] m)",
            "y": "float (beach Y in [-3.3, 3.3] m)",
            "yaw": "optional float (radians)",
            "avoid_dinosaur_corridor": "optional bool (default true: route via Coastal Boulder Ridge Bypass Trail)",
        },
    },
    {
        "name": "grasp_material",
        "description": "Drive to a timber wall beam or woven thatch door panel on the North driftwood rack and grasp its top handle by pure finger-pad friction.",
        "parameters": {
            "material_name": "string ('beam_0'..'beam_3' for wall beams, or 'door_panel_0' for the woven thatch door)",
            "avoid_dinosaur_corridor": "optional bool (default true)",
        },
    },
    {
        "name": "seat_panel",
        "description": "Carry the currently held shelter panel to a recessed foundation slot, lower it cleanly upright, and release.",
        "parameters": {
            "slot_name": "string ('wall_slot_0'..'wall_slot_3' for wall beams, or 'door_slot' for the thatch door)",
            "avoid_dinosaur_corridor": "optional bool (default true)",
        },
    },
    {
        "name": "ignite_campfire",
        "description": "Drive to the South beach campfire stone hearth and push the sliding flint-striker carriage along the hearth rail (>= 0.20 m) with a closed hand to strike sparks and light the campfire.",
        "parameters": {
            "avoid_dinosaur_corridor": "optional bool (default true)",
        },
    },
    {
        "name": "throw_shelter_latch",
        "description": "Drive to the shelter doorway post, grasp the physical hinged wooden security crossbar, and swing it past 45 deg across the doorway.",
        "parameters": {
            "avoid_dinosaur_corridor": "optional bool (default true)",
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
) -> dict:
    """Build strictly player-visible observation payload (zero hidden ground-truth state)."""
    obs = {
        "hud": {
            "clock_label": game.clock_str,
            "seconds": round(float(game.seconds), 2),
            "time_remaining_s": round(float(game.time_remaining_s), 2),
            "score_xp": float(game.score),
            "max_score_xp": float(game.max_score),
            "benchmark_score": float(game.benchmark_score),
            "slots_seated": len(game.seated_slots),
            "slots_total": int(game.slots_total),
            "campfire_ignited": bool(game.campfire_ignited),
            "shelter_latched": bool(game.shelter_latched),
            "dinosaur_aggro_warning": bool(game.dinosaur_aggroed),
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
        },
        "instruction": (
            f"Build and secure the beach-camp shelter before nightfall ({game.max_score:.0f} XP target): "
            f"gather all {game.wall_beams_total} driftwood timber wall beams (+100 XP each) and the woven "
            "thatch door panel (+150 XP) from the North coastal rack, seat each upright into its matching "
            "recessed foundation slot, push the sliding flint-striker carriage along the stone beach campfire "
            "hearth rail to ignite the campfire (+100 XP), then swing the physical hinged wooden doorway "
            "security bar past 45 deg (+150 XP) to lock camp. Respect the roaming Territorial Raptor "
            "patrolling the central sandy corridor by routing along the screened Coastal Boulder Ridge Bypass Trail."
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


class BeachShelterAgentInterface:
    """High-level tool-calling wrapper around `BeachShelterEnv` for VLM / embodied agents."""

    def __init__(self, seed: int = 100, rules_off: tuple[str, ...] = (), render_images: bool = True):
        from env.sim import BeachShelterEnv

        self.seed = int(seed)
        self.render_images = bool(render_images)
        self.layout = make_layout(self.seed)
        self.game = Game(off=rules_off)
        self.env = BeachShelterEnv(self.layout, self.game)

    def close(self) -> None:
        self.env.close()

    def tools(self) -> list[dict]:
        return TOOL_SCHEMAS

    def observe(self) -> dict:
        env = self.env
        arm_q = [float(env.data.qpos[a]) for a in env.arm_qadr]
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
        )

    def call_tool(self, name: str, **kwargs) -> dict:
        if name == "observe":
            return {"ok": True, "observation": self.observe()}
        if name == "drive_to":
            ok = self.env.drive_to(
                (float(kwargs["x"]), float(kwargs["y"])),
                target_yaw=None if kwargs.get("yaw") is None else float(kwargs["yaw"]),
                avoid_dinosaur_corridor=bool(kwargs.get("avoid_dinosaur_corridor", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "grasp_material":
            ok = self.env.grasp_material(
                str(kwargs["material_name"]),
                avoid_dinosaur_corridor=bool(kwargs.get("avoid_dinosaur_corridor", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "seat_panel":
            ok = self.env.seat_panel(
                str(kwargs["slot_name"]),
                avoid_dinosaur_corridor=bool(kwargs.get("avoid_dinosaur_corridor", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "ignite_campfire":
            ok = self.env.ignite_campfire(
                avoid_dinosaur_corridor=bool(kwargs.get("avoid_dinosaur_corridor", True))
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "throw_shelter_latch":
            ok = self.env.throw_shelter_latch(
                avoid_dinosaur_corridor=bool(kwargs.get("avoid_dinosaur_corridor", True))
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "wait_seconds":
            dur = max(0.1, min(15.0, float(kwargs.get("duration", 1.0))))
            ok = self.env.wait_seconds(dur)
            return {"ok": bool(ok), "observation": self.observe()}
        raise ValueError(f"unknown tool: {name}")


def serve_http(host: str = "127.0.0.1", port: int = 8765, seed: int = 100, render_images: bool = True) -> None:
    """Lightweight stdlib JSON HTTP server exposing /tools, /observe, and /tool."""
    iface = BeachShelterAgentInterface(seed=seed, render_images=render_images)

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
    ap = argparse.ArgumentParser(description="Serve ARK beach shelter JSON HTTP agent bridge.")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--seed", type=int, default=100)
    ap.add_argument("--no-images", action="store_true")
    ns = ap.parse_args()
    serve_http(host=ns.host, port=ns.port, seed=ns.seed, render_images=not ns.no_images)
