"""Model / VLM robot-use agent interface for Subnautica: Cyclops Engine Room Power Cells.

Pure stdlib at import time (`env/sim.py` and `PIL` are imported lazily). Exposes
ONLY player-visible observations: RGB images from `main_cam` and `wrist_cam`,
robot proprioception, and visible Cyclops engine-room HUD readouts (reserve power
clock, hull flood percentage, hull breach sealed state, depleted cells discharged,
charged bays powered, breaker engaged / fault count, arc hazard alert, score).
Never leaks hidden ground-truth coordinates, seeds, or arc patrol timetables.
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
        "description": "Capture main_cam and wrist_cam PNG frames plus player-visible Cyclops HUD and robot proprioception.",
        "parameters": {},
    },
    {
        "name": "drive_to",
        "description": "Drive wheeled submarine rover to engine-room coordinates (x, y) with optional yaw and arc-hazard bypass routing.",
        "parameters": {
            "x": "float (engine-room X in [-4.1, 4.1] m)",
            "y": "float (engine-room Y in [-3.3, 3.3] m)",
            "yaw": "optional float (radians)",
            "avoid_arc_hazard": "optional bool (default true: route via turbine-shielded bypass corridor)",
        },
    },
    {
        "name": "grasp_item",
        "description": "Drive to a power cell ('depleted_0', 'depleted_1', 'charged_0'..'charged_3') or 'hull_patch' and lift it by pure finger-pad friction.",
        "parameters": {
            "item_name": "string ('hull_patch', 'depleted_0', 'depleted_1', 'charged_0'..'charged_3')",
            "avoid_arc_hazard": "optional bool (default true)",
        },
    },
    {
        "name": "seat_hull_patch",
        "description": "Carry the currently held Hull Breach Patch Plate to the leaking bulkhead hull breach frame and release it cleanly to halt flooding.",
        "parameters": {
            "avoid_arc_hazard": "optional bool (default true)",
        },
    },
    {
        "name": "deposit_depleted_cell",
        "description": "Carry the currently held depleted power cell to the North Discharge Bin and deposit it into slot_index (0 or 1).",
        "parameters": {
            "slot_index": "int (0 or 1 inside the Discharge Bin)",
            "avoid_arc_hazard": "optional bool (default true)",
        },
    },
    {
        "name": "seat_charged_cell",
        "description": "Carry the currently held charged power cell to the North Engine Power-Cell Bank and seat it upright into cleared bay_index (0..3).",
        "parameters": {
            "bay_index": "int (0..3: 0-1 Port bank, 2-3 Starboard bank)",
            "avoid_arc_hazard": "optional bool (default true)",
        },
    },
    {
        "name": "flip_propulsion_breaker",
        "description": "Drive to the South Engine Control Console and physically pull the hinged Main Propulsion Breaker lever past 50 deg ON.",
        "parameters": {
            "avoid_arc_hazard": "optional bool (default true)",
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
    obs = {
        "hud": {
            "clock_label": game.clock_str,
            "seconds": round(float(game.seconds), 2),
            "time_remaining_s": round(float(game.time_remaining_s), 2),
            "hull_flood_pct": round(float(game.flood_pct), 1),
            "hull_integrity_pct": round(float(game.integrity_pct), 1),
            "hull_patched": bool(game.hull_patched),
            "depleted_discharged": len(game.discharged_depleted),
            "depleted_total": int(game.depleted_total),
            "charged_bays_seated": len(game.charged_bays),
            "charged_bays_total": int(game.charged_total),
            "breaker_engaged": bool(game.breaker_engaged),
            "breaker_faults": int(game.breaker_fault_count),
            "arc_hazard_warning": bool(game.arc_alerted),
            "score_pts": round(float(game.score), 2),
            "target_score_pts": round(float(game.target_score), 2),
            "benchmark_score": round(float(game.benchmark_score), 2),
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
            "Restore Cyclops engine-room propulsion before critical hull flooding or reserve power exhaustion "
            f"({game.target_score:.0f} milestones): seal the leaking bulkhead hull breach with the Hull Patch Plate "
            "immediately to halt rising floodwater, pull both depleted power cells out of their blocked engine bays "
            "into the Discharge Bin, seat all 4 charged cyan power cells upright into the 4 engine bays, and pull the "
            "hinged Main Propulsion Breaker lever ON. Stay behind the armored turbine baffle to avoid the sweeping "
            "electrical arc hazard patrolling the central catwalk."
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


class CyclopsAgentInterface:
    """High-level tool-calling wrapper around `CyclopsEngineEnv` for VLM / embodied agents."""

    def __init__(self, seed: int = 100, rules_off: tuple[str, ...] = (), render_images: bool = True):
        from env.sim import CyclopsEngineEnv

        self.seed = int(seed)
        self.render_images = bool(render_images)
        self.layout = make_layout(self.seed)
        self.game = Game(off=rules_off)
        self.env = CyclopsEngineEnv(self.layout, self.game)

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
                avoid_arc_hazard=bool(kwargs.get("avoid_arc_hazard", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "grasp_item":
            ok = self.env.grasp_item(
                str(kwargs["item_name"]),
                avoid_arc_hazard=bool(kwargs.get("avoid_arc_hazard", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "seat_hull_patch":
            ok = self.env.seat_hull_patch(
                avoid_arc_hazard=bool(kwargs.get("avoid_arc_hazard", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "deposit_depleted_cell":
            ok = self.env.deposit_depleted_cell(
                slot_index=int(kwargs.get("slot_index", 0)),
                avoid_arc_hazard=bool(kwargs.get("avoid_arc_hazard", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "seat_charged_cell":
            ok = self.env.seat_charged_cell(
                bay_index=int(kwargs.get("bay_index", 0)),
                avoid_arc_hazard=bool(kwargs.get("avoid_arc_hazard", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "flip_propulsion_breaker":
            ok = self.env.flip_propulsion_breaker(
                avoid_arc_hazard=bool(kwargs.get("avoid_arc_hazard", True)),
            )
            return {"ok": bool(ok), "observation": self.observe()}
        if name == "wait_seconds":
            dur = max(0.1, min(15.0, float(kwargs.get("duration", 1.0))))
            ok = self.env.wait_seconds(dur)
            return {"ok": bool(ok), "observation": self.observe()}
        raise ValueError(f"unknown tool: {name}")


def serve_http(host: str = "127.0.0.1", port: int = 8765, seed: int = 100, render_images: bool = True) -> None:
    """Lightweight stdlib JSON HTTP server exposing /tools, /observe, and /tool."""
    iface = CyclopsAgentInterface(seed=seed, render_images=render_images)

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
    ap = argparse.ArgumentParser(description="Serve Subnautica Cyclops Engine Room JSON HTTP agent bridge.")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--seed", type=int, default=100)
    ap.add_argument("--no-images", action="store_true")
    ns = ap.parse_args()
    serve_http(host=ns.host, port=ns.port, seed=ns.seed, render_images=not ns.no_images)
