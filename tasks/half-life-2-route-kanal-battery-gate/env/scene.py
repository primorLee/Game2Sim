"""Half-Life 2: Route Kanal MuJoCo 4.2.0 MJCF scene builder & procedural textures.

Loads the real Franka Emika Panda from `env/panda/{panda.xml,panda_assets.zip}`
and synthesizes original Route Kanal weathered concrete, timber plank, hollow-core
cinderblock, Lambda supply crate, rusted bulkhead, and Combine stencil textures in
memory with Pillow (zero game assets, zero external downloads). Imported lazily
inside `env/sim.py` so pure-Python CI tests need no simulator.
"""

from __future__ import annotations

import io
import math
import pathlib
import random
import xml.etree.ElementTree as ET
import zipfile

import mujoco
from PIL import Image, ImageDraw

from env.layout import (
    BARRIER_HALF_OPENING_Y,
    BARRIER_STROKE_Y,
    BAT_HALF_XY,
    BAT_HANDLE_Z,
    BAT_HEIGHT,
    BLOCK_HALF_X,
    BLOCK_HALF_Y,
    BLOCK_HANDLE_Z,
    BLOCK_HEIGHT,
    BULKHEAD_HALF_OPENING_Y,
    BULKHEAD_STROKE_Y,
    CHAMBER_HALF_X,
    CHAMBER_HALF_Y,
    CRATE_HALF_XY,
    CRATE_HANDLE_Z,
    CRATE_HEIGHT,
    DOCK_HALF_XY,
    DOCK_TOP_Z,
    LEVER_BASE_Z,
    LEVER_CONSOLE_HALF,
    LEVER_LEN,
    MANHACK_DOCK_OFFSET_Y,
    MANHACK_RADIUS,
    SEESAW_BAT_YS,
    SEESAW_BAY_YS,
    SEESAW_CRADLE_X,
    SEESAW_DECK_TOP_LOCAL_Z,
    SEESAW_FULCRUM_Z,
    SEESAW_TRAY_X,
    SEESAW_UP_ANGLE,
    SOCKET_FLOOR_Z,
    SOCKET_OUTER_HALF,
    SOCKET_RIM_Z,
    WALL_HEIGHT,
    WALL_THICKNESS,
)

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
PANDA_DIR = TASK_DIR / "env" / "panda"

_PANDA_ASSETS: dict[str, bytes] | None = None
_PANDA_SECTIONS: dict[str, str] | None = None
_STATIC_TEXTURES: dict[str, bytes] | None = None


def _load_panda_assets() -> dict[str, bytes]:
    global _PANDA_ASSETS
    if _PANDA_ASSETS is not None:
        return _PANDA_ASSETS
    assets: dict[str, bytes] = {}
    with zipfile.ZipFile(PANDA_DIR / "panda_assets.zip", "r") as zf:
        for info in zf.infolist():
            if not info.is_dir():
                assets[pathlib.Path(info.filename).name] = zf.read(info.filename)
    _PANDA_ASSETS = assets
    return assets


def _draw_lambda(draw: ImageDraw.ImageDraw, cx: float, cy: float, scale: float, color: tuple[int, int, int], width: int) -> None:
    """Draw a crisp geometric Lambda emblem centered at (cx, cy)."""
    # Top horizontal serif
    draw.line([(cx - 0.34 * scale, cy - 0.56 * scale), (cx - 0.06 * scale, cy - 0.56 * scale)], fill=color, width=width)
    # Main descending right leg
    draw.line([(cx - 0.08 * scale, cy - 0.56 * scale), (cx + 0.34 * scale, cy + 0.54 * scale)], fill=color, width=width)
    # Short right foot serif
    draw.line([(cx + 0.28 * scale, cy + 0.54 * scale), (cx + 0.48 * scale, cy + 0.48 * scale)], fill=color, width=max(2, width - 2))
    # Left diagonal strut from mid-stem down-left
    draw.line([(cx + 0.06 * scale, cy - 0.08 * scale), (cx - 0.36 * scale, cy + 0.54 * scale)], fill=color, width=width)


def _make_cinderblock_png() -> bytes:
    """512x512 weathered Route Kanal concrete cinderblock with twin hollow-core chambers."""
    S = 512
    rng = random.Random(7001)
    im = Image.new("RGB", (S, S), (132, 134, 130))
    draw = ImageDraw.Draw(im)
    # Subtle porous concrete aggregate speckles
    for _ in range(1800):
        x, y = rng.randrange(0, S), rng.randrange(0, S)
        r = rng.randint(1, 4)
        v = rng.randint(98, 162)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(v, v + 1, v - 2))
    # Outer recessed block bevel
    draw.rectangle([16, 16, S - 16, S - 16], outline=(82, 84, 82), width=10)
    # Twin dark hollow-core cutouts characteristic of concrete cinderblocks
    draw.rectangle([62, 108, 224, S - 108], fill=(56, 58, 60), outline=(92, 95, 92), width=8)
    draw.rectangle([288, 108, S - 62, S - 108], fill=(56, 58, 60), outline=(92, 95, 92), width=8)
    # Center concrete web highlight
    draw.line([(S // 2, 32), (S // 2, S - 32)], fill=(154, 156, 150), width=6)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_lambda_crate_png() -> bytes:
    """512x512 weathered olive/hazard-yellow Resistance HEV Supply Crate with crisp orange Lambda emblem."""
    S = 512
    im = Image.new("RGB", (S, S), (118, 110, 74))
    draw = ImageDraw.Draw(im)
    # Wooden/reinforced plank slats
    for y in range(48, S - 48, 52):
        draw.line([(36, y), (S - 36, y)], fill=(84, 78, 52), width=5)
    # Heavy dark steel corner frame & cross braces
    draw.rectangle([10, 10, S - 10, S - 10], outline=(48, 50, 46), width=22)
    draw.rectangle([38, 38, S - 38, S - 38], outline=(218, 156, 36), width=10)
    # Corner rivets
    for cx, cy in ((26, 26), (S - 26, 26), (26, S - 26), (S - 26, S - 26)):
        draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(168, 164, 148))
    # Central dark stencil circle + bright orange Lambda emblem
    c = S // 2
    draw.ellipse([c - 126, c - 126, c + 126, c + 126], fill=(42, 44, 42), outline=(238, 126, 24), width=14)
    _draw_lambda(draw, c, c, 152.0, (244, 134, 24), width=22)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_timber_plank_png() -> bytes:
    """512x256 weathered industrial Route Kanal wooden seesaw beam plank with steel strapping."""
    W, H = 512, 256
    rng = random.Random(7002)
    im = Image.new("RGB", (W, H), (124, 92, 62))
    draw = ImageDraw.Draw(im)
    for y in range(0, H, 12):
        tone = rng.randint(-14, 14)
        col = (max(60, 122 + tone), max(45, 90 + tone), max(30, 58 + tone))
        draw.rectangle([0, y, W, y + 12], fill=col)
    for _ in range(140):
        y = rng.randrange(0, H)
        draw.line([(0, y), (W, y)], fill=(86, 60, 38), width=2)
    # Steel reinforcement brackets & bolts along edges
    draw.rectangle([0, 0, W, 22], fill=(64, 70, 74))
    draw.rectangle([0, H - 22, W, H], fill=(64, 70, 74))
    for x in range(32, W, 64):
        draw.ellipse([x - 5, 6, x + 5, 16], fill=(154, 160, 164))
        draw.ellipse([x - 5, H - 16, x + 5, H - 6], fill=(154, 160, 164))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_canal_wall_png() -> bytes:
    """512x512 weathered City 17 storm-drain concrete canal wall with damp lower grime band."""
    S = 512
    rng = random.Random(7003)
    im = Image.new("RGB", (S, S), (146, 150, 146))
    draw = ImageDraw.Draw(im)
    # Modular poured-concrete canal panels
    step = S // 4
    tones = [(152, 156, 150), (144, 148, 144), (148, 152, 148), (138, 142, 138)]
    for r in range(4):
        for c in range(4):
            x0, y0 = c * step, r * step
            draw.rectangle([x0 + 2, y0 + 2, x0 + step - 2, y0 + step - 2], fill=tones[(r * 3 + c) % 4], outline=(104, 108, 104), width=3)
            # Formwork tie-rod holes
            for fx, fy in ((x0 + 24, y0 + 24), (x0 + step - 24, y0 + 24), (x0 + 24, y0 + step - 24), (x0 + step - 24, y0 + step - 24)):
                draw.ellipse([fx - 3, fy - 3, fx + 3, fy + 3], fill=(82, 86, 84))
    # Subtle vertical rain streaks
    for _ in range(90):
        sx = rng.randrange(0, S)
        sy = rng.randrange(40, S - 120)
        draw.line([(sx, sy), (sx, sy + rng.randint(40, 110))], fill=(116, 120, 116), width=2)
    # Damp algae/rust canal watermark band along bottom + hazard stripe
    draw.rectangle([0, int(S * 0.80), S, S], fill=(78, 84, 76))
    draw.rectangle([0, int(S * 0.76), S, int(S * 0.80)], fill=(196, 124, 34))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_rusted_bulkhead_png() -> bytes:
    """512x512 heavy weathered rusted-steel canal floodgate leaf with caution chevrons."""
    S = 512
    rng = random.Random(7004)
    im = Image.new("RGB", (S, S), (96, 62, 46))
    draw = ImageDraw.Draw(im)
    # Rust blotches and oxidized iron plates
    for _ in range(420):
        x, y = rng.randrange(0, S), rng.randrange(0, S)
        rx, ry = rng.randint(10, 44), rng.randint(8, 30)
        col = rng.choice([(114, 68, 44), (82, 54, 42), (128, 76, 46), (72, 68, 66)])
        draw.ellipse([x - rx, y - ry, x + rx, y + ry], fill=col)
    # Horizontal reinforcing steel ribs
    for y in (88, 256, 424):
        draw.rectangle([0, y - 16, S, y + 16], fill=(60, 58, 56), outline=(42, 40, 38), width=4)
        for x in range(28, S, 56):
            draw.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(138, 120, 102))
    # Bottom industrial yellow-charcoal floodgate warning stripe
    draw.rectangle([0, S - 74, S, S - 16], fill=(208, 146, 34))
    for x in range(-S, 2 * S, 64):
        draw.polygon([(x, S - 74), (x + 32, S - 74), (x, S - 16), (x - 32, S - 16)], fill=(44, 42, 40))
    draw.rectangle([6, 6, S - 6, S - 6], outline=(48, 46, 44), width=12)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_lambda_sign_png() -> bytes:
    """512x256 Route Kanal Resistance wall stencil signboard (original geometric PIL art)."""
    W, H = 512, 256
    im = Image.new("RGB", (W, H), (146, 150, 144))
    draw = ImageDraw.Draw(im)
    draw.rectangle([8, 8, W - 8, H - 8], outline=(62, 66, 64), width=8)
    # Left dark Resistance stencil badge with bright orange Lambda emblem
    draw.rectangle([20, 20, 210, H - 20], fill=(44, 48, 48))
    draw.ellipse([42, 44, 188, 190], outline=(238, 126, 24), width=10)
    _draw_lambda(draw, 115, 117, 94.0, (244, 134, 24), width=14)
    # Right side: 3 minimalist mechanism icons (3-Block Seesaw -> 2 Combine Batteries -> Sluice)
    for idx, (bx, col) in enumerate([(228, (214, 142, 34)), (318, (36, 198, 244)), (408, (224, 72, 46))]):
        draw.rectangle([bx, 34, bx + 76, 154], fill=(214, 218, 214), outline=(58, 62, 60), width=4)
        if idx == 0:
            # Seesaw beam + 3 cinderblocks icon
            draw.line([(bx + 10, 112), (bx + 66, 84)], fill=(58, 62, 64), width=8)
            draw.polygon([(bx + 30, 134), (bx + 46, 134), (bx + 38, 102)], fill=(76, 80, 82))
            for k in range(3):
                draw.rectangle([bx + 40 + k * 9, 64, bx + 47 + k * 9, 80], fill=col)
        elif idx == 1:
            # Twin glowing Combine batteries icon
            for ox in (14, 42):
                draw.rectangle([bx + ox, 54, bx + ox + 20, 124], fill=col, outline=(36, 52, 64), width=3)
                draw.rectangle([bx + ox + 4, 46, bx + ox + 16, 56], fill=(56, 62, 68))
        else:
            # Sluice valve lever icon
            draw.line([(bx + 38, 128), (bx + 58, 64)], fill=col, width=10)
            draw.ellipse([bx + 26, 118, bx + 50, 138], fill=(54, 58, 62))
    # Bottom sector chevron bar
    for k in range(6):
        dx = 232 + k * 42
        draw.rectangle([dx, 178, dx + 28, 218], fill=(240, 132, 26) if k < 3 else (36, 198, 244))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_combine_monitor_png() -> bytes:
    """512x256 Combine Overwatch Sector 17 canal security monitor screen (crisp dark-cyan HUD)."""
    im = Image.new("RGB", (512, 256), (16, 28, 38))
    draw = ImageDraw.Draw(im)
    # Subtle scanlines
    for y in range(0, 256, 4):
        draw.line([(0, y), (512, y)], fill=(20, 36, 48), width=1)
    draw.rectangle([10, 10, 502, 246], outline=(38, 196, 238), width=5)
    # Stylized Combine Claw / Citadel emblem on left
    cx, cy = 112, 128
    draw.ellipse([cx - 64, cy - 64, cx + 64, cy + 64], outline=(42, 214, 252), width=10)
    draw.polygon([(cx - 46, cy - 26), (cx + 10, cy - 42), (cx - 12, cy), (cx + 12, cy + 42), (cx - 46, cy + 26)], fill=(42, 214, 252))
    draw.ellipse([cx + 12, cy - 16, cx + 44, cy + 16], fill=(244, 140, 30))
    # Right side: Route Kanal telemetry waveform + lock status bars
    draw.rectangle([208, 34, 476, 62], fill=(28, 66, 86), outline=(42, 214, 252), width=3)
    for k in range(8):
        draw.rectangle([220 + k * 30, 42, 240 + k * 30, 54], fill=(42, 214, 252) if k < 5 else (238, 76, 44))
    # Forcefield & Manhack telemetry oscilloscope bars
    draw.rectangle([208, 82, 476, 168], fill=(12, 24, 34), outline=(36, 146, 184), width=3)
    bar_hs = [32, 54, 40, 68, 48, 28, 62, 72, 44, 58, 36]
    for i, bh in enumerate(bar_hs):
        bx = 222 + i * 22
        draw.rectangle([bx, 160 - bh, bx + 14, 160], fill=(38, 206, 248) if i % 3 != 2 else (240, 148, 36))
    # Bottom status bars (2 sockets + bulkhead lock)
    draw.rectangle([208, 186, 290, 224], fill=(22, 52, 68), outline=(42, 214, 252), width=3)
    draw.rectangle([302, 186, 384, 224], fill=(22, 52, 68), outline=(42, 214, 252), width=3)
    draw.rectangle([396, 186, 476, 224], fill=(58, 30, 24), outline=(240, 92, 46), width=3)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_canal_floor_png(layout: dict) -> bytes:
    """2048x1310 Route Kanal concrete storm-drain floor with drainage grates, conduits & Lambda markings.

    Baked into ONE single high-resolution floor texture -> zero coplanar floor decals,
    zero Z-fighting, crystal-clear visual affordances for every mechanism!
    """
    W, H = 2048, 1310
    im = Image.new("RGB", (W, H), (138, 142, 138))
    draw = ImageDraw.Draw(im)

    def wx(x: float) -> int:
        return int(round((x + CHAMBER_HALF_X) / (2.0 * CHAMBER_HALF_X) * W))

    def wy(y: float) -> int:
        return int(round((CHAMBER_HALF_Y - y) / (2.0 * CHAMBER_HALF_Y) * H))

    # 1. Weathered poured-concrete Route Kanal deck slabs (subtle tone shifts across 3 zones)
    bx_px = wx(layout["barrier"]["x"])
    kx_px = wx(layout["bulkhead"]["x"])
    cols, rows = 26, 16
    tw, th = W / cols, H / rows
    for r in range(rows):
        for c in range(cols):
            x0, y0 = int(round(c * tw)), int(round(r * th))
            x1, y1 = int(round((c + 1) * tw)), int(round((r + 1) * th))
            cx = (x0 + x1) // 2
            if cx > kx_px:
                # Extraction Lock Deck (cool concrete with industrial blue-slate tint)
                col = (128, 138, 144) if (r + c) % 2 == 0 else (120, 130, 136)
            elif cx > bx_px:
                # Central Combine Manhack & Sluice Channel (damp dark canal slab)
                col = (130, 134, 132) if (r + c) % 2 == 0 else (122, 126, 124)
            else:
                # West Route Kanal Yard (mid-tone weathered concrete so Panda & dark blocks pop!)
                col = (146, 148, 142) if (r + c) % 2 == 0 else (138, 140, 134)
            draw.rectangle([x0, y0, x1, y1], fill=col, outline=(100, 104, 100), width=2)

    # 2. Central storm-drain canal water grate channel running East-West along doorway axis
    gy_px = wy(layout["barrier"]["y"])
    draw.rectangle([wx(-4.75), gy_px - 34, wx(4.75), gy_px + 34], fill=(66, 74, 72), outline=(48, 52, 50), width=4)
    for gx in range(wx(-4.65), wx(4.65), 26):
        draw.line([(gx, gy_px - 30), (gx, gy_px + 30)], fill=(96, 104, 100), width=5)

    # 3. Patrolling Combine Manhack Hazard Lane warning stripes
    mx = float(layout["manhack"]["x"])
    my = float(layout["manhack"]["y_center"])
    mh_x0, mh_x1 = wx(mx - 0.34), wx(mx + 0.34)
    mh_y0, mh_y1 = wy(min(CHAMBER_HALF_Y - 0.16, my + 2.20)), wy(max(-CHAMBER_HALF_Y + 0.16, my - 2.20))
    draw.rectangle([mh_x0, mh_y0, mh_x1, mh_y1], fill=(66, 56, 52))
    for sy in range(mh_y0 - 160, mh_y1 + 160, 46):
        pts = [(mh_x0, sy), (mh_x1, sy + 50), (mh_x1, sy + 72), (mh_x0, sy + 22)]
        draw.polygon(pts, fill=(198, 118, 30))
    draw.rectangle([mh_x0 - 8, 0, mh_x1 + 8, mh_y0], fill=(130, 134, 132))
    draw.rectangle([mh_x0 - 8, mh_y1, mh_x1 + 8, H], fill=(130, 134, 132))
    draw.rectangle([mh_x0, mh_y0, mh_x1, mh_y1], outline=(224, 62, 36), width=7)

    # 4. Recessed Industrial Power & Hydraulic Conduits connecting mechanisms visually!
    def draw_conduit(pts_world: list[tuple[float, float]], color: tuple[int, int, int]) -> None:
        pts_px = [(wx(px), wy(py)) for px, py in pts_world]
        for a, b in zip(pts_px, pts_px[1:]):
            draw.line([a, b], fill=(52, 56, 60), width=18)
            dist = math.hypot(b[0] - a[0], b[1] - a[1])
            n_dash = max(2, int(dist // 24))
            for k in range(n_dash):
                u0 = k / n_dash
                u1 = min(1.0, (k + 0.56) / n_dash)
                p0 = (a[0] + u0 * (b[0] - a[0]), a[1] + u0 * (b[1] - a[1]))
                p1 = (a[0] + u1 * (b[0] - a[0]), a[1] + u1 * (b[1] - a[1]))
                draw.line([p0, p1], fill=color, width=8)

    s1 = layout["sockets"]["socket_1"]["pos"]
    s2 = layout["sockets"]["socket_2"]["pos"]
    bar_x, bar_y = float(layout["barrier"]["x"]), float(layout["barrier"]["y"])
    lv = layout["sluice_lever"]["pos"]
    bk_x, bk_y = float(layout["bulkhead"]["x"]), float(layout["bulkhead"]["y"])

    # Combine cyan power cables: socket_1 & socket_2 -> Combine Energy Barrier
    draw_conduit([(s1[0], s1[1]), (bar_x - 0.12, s1[1]), (bar_x - 0.12, bar_y)], (36, 206, 248))
    draw_conduit([(s2[0], s2[1]), (bar_x - 0.12, s2[1])], (36, 206, 248))
    # Hydraulic orange-red conduit: Sluice Valve Lever -> Rusted Canal Bulkhead Gate
    draw_conduit([(lv[0], lv[1]), (bk_x - 0.14, lv[1]), (bk_x - 0.14, bk_y)], (232, 96, 36))

    # 5. Seesaw Counterweight Pit Hazard Apron
    ssx, ssy, _ = layout["seesaw"]["fulcrum"]
    draw.rectangle(
        [wx(ssx - 1.02), wy(ssy + 0.48), wx(ssx + 1.36), wy(ssy - 0.48)],
        fill=(94, 96, 92),
        outline=(218, 154, 34),
        width=6,
    )

    # 6. Cinderblock Cache Pad, Lambda Supply Crate Pad & Robot Start Apron
    for blk in layout["blocks"]:
        px, py = wx(blk["pos"][0]), wy(blk["pos"][1])
        draw.rectangle([px - 28, py - 24, px + 28, py + 24], fill=(116, 118, 114), outline=(212, 162, 48), width=4)

    cr = layout["supply_crate"]["pos"]
    cpx, cpy = wx(cr[0]), wy(cr[1])
    draw.rectangle([cpx - 42, cpy - 42, cpx + 42, cpy + 42], fill=(92, 94, 86), outline=(242, 134, 24), width=6)

    rx, ry = layout["robot_start"]["pos"]
    rpx, rpy = wx(rx), wy(ry)
    draw.ellipse([rpx - 58, rpy - 58, rpx + 58, rpy + 58], outline=(238, 138, 34), width=6)

    # 7. East Extraction Dock Lambda Stencil Apron
    dx, dy = layout["extraction_dock"]["pos"]
    dpx, dpy = wx(dx), wy(dy)
    draw.rectangle([dpx - 74, dpy - 74, dpx + 74, dpy + 74], fill=(74, 80, 84), outline=(244, 136, 26), width=8)

    # Perimeter canal curbing
    draw.rectangle([10, 10, W - 10, H - 10], outline=(58, 62, 60), width=12)

    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _get_static_textures() -> dict[str, bytes]:
    global _STATIC_TEXTURES
    if _STATIC_TEXTURES is not None:
        return _STATIC_TEXTURES
    _STATIC_TEXTURES = {
        "tex_cinderblock.png": _make_cinderblock_png(),
        "tex_lambda_crate.png": _make_lambda_crate_png(),
        "tex_timber_plank.png": _make_timber_plank_png(),
        "tex_canal_wall.png": _make_canal_wall_png(),
        "tex_rusted_bulkhead.png": _make_rusted_bulkhead_png(),
        "tex_lambda_sign.png": _make_lambda_sign_png(),
        "tex_combine_monitor.png": _make_combine_monitor_png(),
    }
    return _STATIC_TEXTURES


def _load_panda_sections() -> dict[str, str]:
    """Parse official Franka Emika Panda MJCF and configure stiff high-friction fingertip pads."""
    global _PANDA_SECTIONS
    if _PANDA_SECTIONS is not None:
        return _PANDA_SECTIONS

    root = ET.fromstring((PANDA_DIR / "panda.xml").read_text(encoding="utf-8"))
    for default in root.iter("default"):
        cls = default.attrib.get("class", "")
        if cls.startswith("fingertip_pad_collision"):
            geom = default.find("geom")
            if geom is not None:
                geom.set("solref", "0.004 1")
                geom.set("solimp", "0.95 0.99 0.001")
                geom.set("priority", "1")
                geom.set("friction", "2.2 0.02 0.002")
                geom.set("condim", "4")

    # Stock Franka Emika Hand split-tendon actuator: +-100 N total (50 N/finger)
    for act in root.iter("general"):
        if act.attrib.get("name") == "actuator8":
            act.set("forcerange", "-100 100")
            act.set("ctrlrange", "0 0.04")
            act.set("gainprm", "6000 0 0")
            act.set("biasprm", "0 -6000 -100")

    default_xml = "".join(ET.tostring(c, encoding="unicode") for c in root.find("default"))
    asset_xml = "".join(ET.tostring(c, encoding="unicode") for c in root.find("asset"))
    link0 = root.find("worldbody").find("body")
    for body in link0.iter("body"):
        if body.attrib.get("name") == "hand":
            ET.SubElement(
                body,
                "site",
                {"name": "grip_site", "pos": "0 0 0.103", "size": "0.006", "rgba": "0.1 0.95 0.2 0"},
            )
            ET.SubElement(
                body,
                "camera",
                {
                    "name": "wrist_cam",
                    "pos": "0.0 -0.098 -0.018",
                    "xyaxes": "-1 0 0 0 0.885 -0.466",
                    "fovy": "72",
                },
            )
    link0.set("pos", "0.06 0 0.24")
    link0_xml = ET.tostring(link0, encoding="unicode")
    tendon_xml = "".join(ET.tostring(c, encoding="unicode") for c in root.find("tendon"))
    eq_xml = "".join(ET.tostring(c, encoding="unicode") for c in root.find("equality"))
    act_xml = "".join(ET.tostring(c, encoding="unicode") for c in root.find("actuator"))
    contact_xml = "".join(ET.tostring(c, encoding="unicode") for c in root.find("contact"))

    _PANDA_SECTIONS = {
        "default": default_xml,
        "asset": asset_xml,
        "link0": link0_xml,
        "tendon": tendon_xml,
        "equality": eq_xml,
        "actuator": act_xml,
        "contact": contact_xml,
    }
    return _PANDA_SECTIONS


def _camera_xyaxes(pos: tuple[float, float, float], target: tuple[float, float, float]) -> str:
    dx, dy, dz = target[0] - pos[0], target[1] - pos[1], target[2] - pos[2]
    fl = math.sqrt(dx * dx + dy * dy + dz * dz)
    fx, fy, fz = dx / fl, dy / fl, dz / fl
    rl = math.hypot(fy, -fx)
    rx, ry, rz = fy / rl, -fx / rl, 0.0
    ux = ry * fz - rz * fy
    uy = rz * fx - rx * fz
    uz = rx * fy - ry * fx
    return f"{rx:.5f} {ry:.5f} {rz:.5f} {ux:.5f} {uy:.5f} {uz:.5f}"


def _build_seesaw_xml(layout: dict) -> str:
    """Real Hinged Counterweight Basket Seesaw (pure gravity torque, zero actuators!).

    Torque balance about fulcrum (hinge axis="0 1 0", +angle tips East end DOWN):
      - Beam + West iron counterweight inertial: mass=8.53 kg at x_local=-0.52 m -> tau = -43.52 N*m (holds UP!)
      - Each Concrete Cinderblock (1.85 kg) in cradle (x_local in [0.855, 0.905] m): +15.52..+16.42 N*m
      - Two Combine Batteries (0.35 kg each) on tip tray (x_local=1.20 m): +8.24 N*m total (+4.12 N*m each)
      => 0, 1, or 2 blocks + 2 batteries <= -2.42 N*m (stays UP at -0.34 rad!)
      => 3 blocks + 2 batteries >= +11.27 N*m (smoothly tips DOWN to level 0.00 rad!)
      => 3 blocks + 0 batteries >= +3.04 N*m (stays firmly DOWN while both batteries are extracted!)
      => Removing 1 block (2 blocks + 0 batteries) <= -10.67 N*m (tips right back UP!)
    """
    sx, sy, sz = layout["seesaw"]["fulcrum"]
    cx = SEESAW_CRADLE_X
    tx = SEESAW_TRAY_X
    dz = SEESAW_DECK_TOP_LOCAL_Z

    bay_sites = "\n        ".join(
        f'<site name="seesaw_bay_{idx}" pos="{cx:.3f} {by_loc:.3f} {dz:.3f}" size="0.008" rgba="1 0.8 0 0"/>'
        for idx, by_loc in enumerate(SEESAW_BAY_YS)
    )
    bat_cups_xml = []
    for idx, by_loc in enumerate(SEESAW_BAT_YS, start=1):
        # Snug 4-wall cup pocket around each battery (interior 0.106 x 0.106 m, wall height 0.048 m)
        bat_cups_xml.append(
            f"""
        <!-- Battery Tray Cup {idx} -->
        <geom name="tray_cup{idx}_w_c" type="box" size="0.010 0.062 0.026" pos="{tx - 0.063:.3f} {by_loc:.3f} {dz + 0.026:.3f}" group="3"/>
        <geom name="tray_cup{idx}_e_c" type="box" size="0.010 0.062 0.026" pos="{tx + 0.063:.3f} {by_loc:.3f} {dz + 0.026:.3f}" group="3"/>
        <geom name="tray_cup{idx}_n_c" type="box" size="0.062 0.010 0.026" pos="{tx:.3f} {by_loc + 0.063:.3f} {dz + 0.026:.3f}" group="3"/>
        <geom name="tray_cup{idx}_s_c" type="box" size="0.062 0.010 0.026" pos="{tx:.3f} {by_loc - 0.063:.3f} {dz + 0.026:.3f}" group="3"/>
        <geom name="tray_cup{idx}_w_v" type="box" size="0.010 0.062 0.026" pos="{tx - 0.063:.3f} {by_loc:.3f} {dz + 0.026:.3f}" material="hl2_combine_steel" contype="0" conaffinity="0"/>
        <geom name="tray_cup{idx}_e_v" type="box" size="0.010 0.062 0.026" pos="{tx + 0.063:.3f} {by_loc:.3f} {dz + 0.026:.3f}" material="hl2_combine_steel" contype="0" conaffinity="0"/>
        <geom name="tray_cup{idx}_n_v" type="box" size="0.062 0.010 0.026" pos="{tx:.3f} {by_loc + 0.063:.3f} {dz + 0.026:.3f}" material="hl2_combine_steel" contype="0" conaffinity="0"/>
        <geom name="tray_cup{idx}_s_v" type="box" size="0.062 0.010 0.026" pos="{tx:.3f} {by_loc - 0.063:.3f} {dz + 0.026:.3f}" material="hl2_combine_steel" contype="0" conaffinity="0"/>"""
        )
    bat_cups_str = "\n".join(bat_cups_xml)

    return f"""
    <!-- Real Hinged Route Kanal Counterweight Basket Seesaw -->
    <body name="seesaw_stand" pos="{sx:.3f} {sy:.3f} 0">
      <!-- Twin heavy concrete-and-steel fulcrum A-frame piers -->
      <geom name="ss_pier_n_c" type="box" size="0.14 0.055 {sz*0.5 + 0.03:.3f}" pos="0  0.38 {sz*0.5 + 0.03:.3f}" group="3"/>
      <geom name="ss_pier_s_c" type="box" size="0.14 0.055 {sz*0.5 + 0.03:.3f}" pos="0 -0.38 {sz*0.5 + 0.03:.3f}" group="3"/>
      <geom name="ss_pier_n_v" type="box" size="0.15 0.055 {sz*0.5 + 0.04:.3f}" pos="0  0.38 {sz*0.5 + 0.04:.3f}" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="ss_pier_s_v" type="box" size="0.15 0.055 {sz*0.5 + 0.04:.3f}" pos="0 -0.38 {sz*0.5 + 0.04:.3f}" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="ss_axle_v" type="cylinder" size="0.026 0.44" pos="0 0 {sz:.3f}" euler="1.5708 0 0" material="hl2_mid_steel" contype="0" conaffinity="0"/>
      <!-- Rubber counterweight floor stops (West stop + East level stop) -->
      <geom name="ss_stop_w_v" type="box" size="0.12 0.26 0.020" pos="-0.78 0 0.020" material="hl2_rubber" contype="0" conaffinity="0"/>
      <geom name="ss_stop_e_v" type="box" size="0.12 0.28 0.13" pos=" 0.88 0 0.13" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="seesaw_status_led" type="box" size="0.13 0.29 0.022" pos=" 0.88 0 0.24" material="led_amber" contype="0" conaffinity="0"/>
      <!-- Overhead Steel Lockout Shroud over UP Battery Position (posts on West side so East wrist_cam is unobstructed!) -->
      <geom name="ss_shroud_post_n_v" type="box" size="0.022 0.022 0.49" pos="{tx - 0.07:.3f}  0.23 0.49" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="ss_shroud_post_s_v" type="box" size="0.022 0.022 0.49" pos="{tx - 0.07:.3f} -0.23 0.49" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="ss_shroud_top_c" type="box" size="0.095 0.22 0.022" pos="{tx + 0.02:.3f} 0 0.96" group="3"/>
      <geom name="ss_shroud_top_v" type="box" size="0.105 0.24 0.025" pos="{tx + 0.02:.3f} 0 0.96" material="hl2_hazard_amber" contype="0" conaffinity="0"/>

      <!-- Real Hinged Balance Beam Body (ZERO actuators — driven strictly by Newtonian gravity torque!) -->
      <body name="seesaw_beam" pos="0 0 {sz:.3f}">
        <joint name="seesaw_hinge" type="hinge" axis="0 1 0" range="{SEESAW_UP_ANGLE:.3f} 0.000"
               damping="14.5" armature="0.08"/>
        <!-- Calibrated CoM at x=-0.52 m, mass=8.53 kg => -43.52 N*m pure gravitational counterweight bias -->
        <inertial pos="-0.520 0 0" mass="8.53" diaginertia="1.10 3.20 3.20"/>

        <!-- Main weathered timber & steel balance plank -->
        <geom name="ss_beam_c" type="box" size="1.06 0.31 0.020" pos="0.22 0 0" group="3" friction="1.15 0.02 0.002" solref="0.008 1.2"/>
        <geom name="ss_beam_v" type="box" size="1.08 0.32 0.020" pos="0.22 0 0" material="mat_timber_plank" contype="0" conaffinity="0"/>

        <!-- Far West Heavy Cast-Iron Counterweight Mass Block -->
        <geom name="ss_cw_c" type="box" size="0.13 0.26 0.095" pos="-0.78 0 0.075" group="3"/>
        <geom name="ss_cw_v" type="box" size="0.13 0.26 0.095" pos="-0.78 0 0.075" material="hl2_dark_iron" contype="0" conaffinity="0"/>
        <geom name="ss_cw_band_v" type="box" size="0.134 0.264 0.026" pos="-0.78 0 0.115" material="hl2_hazard_amber" contype="0" conaffinity="0"/>

        <!-- 3-Bay Concrete Cinderblock Counterweight Cradle at x_local = {cx:.2f} m -->
        <!-- Tall outer retaining rim + low inner bay guide ribs (blocks seat cleanly at x_local ~ 0.88 m) -->
        <geom name="cradle_w_c" type="box" size="0.012 0.325 0.042" pos="{cx - 0.122:.3f} 0 {dz + 0.042:.3f}" group="3"/>
        <geom name="cradle_e_c" type="box" size="0.010 0.325 0.030" pos="{cx + 0.118:.3f} 0 {dz + 0.030:.3f}" group="3"/>
        <geom name="cradle_n_c" type="box" size="0.126 0.010 0.030" pos="{cx:.3f}  0.320 {dz + 0.030:.3f}" group="3"/>
        <geom name="cradle_s_c" type="box" size="0.126 0.010 0.030" pos="{cx:.3f} -0.320 {dz + 0.030:.3f}" group="3"/>
        <!-- Low inner bay guide ribs separating bays at y = -0.21, 0.00, +0.21 -->
        <geom name="cradle_d1_c" type="box" size="0.115 0.006 0.014" pos="{cx:.3f} -0.105 {dz + 0.014:.3f}" group="3"/>
        <geom name="cradle_d2_c" type="box" size="0.115 0.006 0.014" pos="{cx:.3f}  0.105 {dz + 0.014:.3f}" group="3"/>

        <geom name="cradle_w_v" type="box" size="0.012 0.325 0.042" pos="{cx - 0.122:.3f} 0 {dz + 0.042:.3f}" material="hl2_hazard_amber" contype="0" conaffinity="0"/>
        <geom name="cradle_e_v" type="box" size="0.010 0.325 0.030" pos="{cx + 0.118:.3f} 0 {dz + 0.030:.3f}" material="hl2_dark_iron" contype="0" conaffinity="0"/>
        <geom name="cradle_n_v" type="box" size="0.126 0.010 0.030" pos="{cx:.3f}  0.320 {dz + 0.030:.3f}" material="hl2_dark_iron" contype="0" conaffinity="0"/>
        <geom name="cradle_s_v" type="box" size="0.126 0.010 0.030" pos="{cx:.3f} -0.320 {dz + 0.030:.3f}" material="hl2_dark_iron" contype="0" conaffinity="0"/>
        <geom name="cradle_d1_v" type="box" size="0.115 0.006 0.014" pos="{cx:.3f} -0.105 {dz + 0.014:.3f}" material="hl2_mid_steel" contype="0" conaffinity="0"/>
        <geom name="cradle_d2_v" type="box" size="0.115 0.006 0.014" pos="{cx:.3f}  0.105 {dz + 0.014:.3f}" material="hl2_mid_steel" contype="0" conaffinity="0"/>
        {bay_sites}

        <!-- Combine Battery Dispenser Tray at East Tip (x_local = {tx:.2f} m) -->
        <geom name="tray_base_c" type="box" size="0.090 0.205 0.020" pos="{tx:.3f} 0 0" group="3" friction="1.15 0.02 0.002"/>
        <geom name="tray_base_v" type="box" size="0.095 0.210 0.022" pos="{tx:.3f} 0 0" material="hl2_combine_steel" contype="0" conaffinity="0"/>
        {bat_cups_str}
      </body>
    </body>"""


def _build_cinderblock_xml(blk: dict) -> str:
    """Weathered 1.85 kg Route Kanal Concrete Cinderblock with top rebar lifting bar."""
    name = blk["name"]
    mass = float(blk["mass"])
    px, py, pz = blk["pos"]
    yaw = float(blk["yaw"])
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)
    hx, hy, hz = BLOCK_HALF_X, BLOCK_HALF_Y, 0.5 * BLOCK_HEIGHT
    return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 {hz:.3f}" mass="{mass:.2f}" diaginertia="0.010 0.012 0.014"/>
      <geom name="{name}_body_c" type="box" size="{hx:.3f} {hy:.3f} {hz:.3f}" pos="0 0 {hz:.3f}"
            group="3" friction="1.15 0.02 0.002" solref="0.008 1.2"/>
      <!-- Solid raised industrial lifting lug (no undercut snag on vertical finger release) -->
      <geom name="{name}_handle_c" type="box" size="0.048 0.017 0.028" pos="0 0 {BLOCK_HEIGHT + 0.026:.3f}"
            group="3" friction="2.2 0.02 0.002" condim="4" solref="0.004 1"/>
      <geom name="{name}_v_core" type="box" size="{hx:.3f} {hy:.3f} {hz:.3f}" pos="0 0 {hz:.3f}"
            material="mat_cinderblock" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_l" type="box" size="0.010 0.012 0.016" pos="-0.048 0 {BLOCK_HEIGHT + 0.016:.3f}"
            material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.010 0.012 0.016" pos=" 0.048 0 {BLOCK_HEIGHT + 0.016:.3f}"
            material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.056 0.017 0.016" pos="0 0 {BLOCK_HANDLE_Z:.3f}"
            material="hl2_hazard_amber" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 {BLOCK_HANDLE_Z:.3f}" size="0.007" rgba="1 0.8 0 0"/>
    </body>"""


def _build_battery_xml(bat: dict) -> str:
    """Glowing Blue-Cyan Combine Energy Plug (0.35 kg) seated initially on the tilted seesaw tray."""
    name = bat["name"]
    mass = float(bat["mass"])
    px, py, pz = bat["pos"]
    pitch = float(bat["pitch"])
    # Rotation about +Y by `pitch` -> quat = (cos(p/2), 0, sin(p/2), 0)
    cq, sq = math.cos(0.5 * pitch), math.sin(0.5 * pitch)
    hxy = BAT_HALF_XY
    hz = 0.5 * BAT_HEIGHT
    return f"""
    <body name="{name}" pos="{px:.4f} {py:.4f} {pz:.4f}" quat="{cq:.6f} 0 {sq:.6f} 0">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 {hz:.3f}" mass="{mass:.2f}" diaginertia="0.0018 0.0018 0.0012"/>
      <!-- Flat square-prism collision hull prevents rolling while sliding cleanly into recessed sockets -->
      <geom name="{name}_body_c" type="box" size="{hxy:.3f} {hxy:.3f} {hz:.3f}" pos="0 0 {hz:.3f}"
            group="3" friction="1.15 0.02 0.002" solref="0.008 1.2"/>
      <geom name="{name}_handle_c" type="box" size="0.038 0.017 0.018" pos="0 0 {BAT_HANDLE_Z:.3f}"
            group="3" friction="2.2 0.02 0.002" condim="4" solref="0.004 1"/>
      <!-- Iconic Half-Life 2 glowing blue-cyan Combine Energy Plug visuals -->
      <geom name="{name}_v_botcap" type="cylinder" size="0.044 0.018" pos="0 0 0.018" material="hl2_combine_steel" contype="0" conaffinity="0"/>
      <geom name="{name}_v_core" type="cylinder" size="0.036 0.056" pos="0 0 0.078" material="hl2_combine_cyan_glow" contype="0" conaffinity="0"/>
      <geom name="{name}_v_rib1" type="box" size="0.043 0.010 0.056" pos="0 0 0.078" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_v_rib2" type="box" size="0.010 0.043 0.056" pos="0 0 0.078" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_v_topcap" type="cylinder" size="0.044 0.018" pos="0 0 0.136" material="hl2_combine_steel" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.044 0.017 0.016" pos="0 0 {BAT_HANDLE_Z:.3f}" material="hl2_combine_cyan_grip" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 {BAT_HANDLE_Z:.3f}" size="0.007" rgba="0.1 0.95 1 0"/>
    </body>"""


def _build_supply_crate_xml(crate: dict) -> str:
    """Weathered Olive/Hazard-Yellow Lambda HEV Supply Crate (1.50 kg)."""
    name = crate["name"]
    mass = float(crate["mass"])
    px, py, pz = crate["pos"]
    yaw = float(crate["yaw"])
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)
    h = CRATE_HALF_XY
    hz = 0.5 * CRATE_HEIGHT
    return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 {hz:.3f}" mass="{mass:.2f}" diaginertia="0.012 0.012 0.012"/>
      <geom name="{name}_body_c" type="box" size="{h:.3f} {h:.3f} {hz:.3f}" pos="0 0 {hz:.3f}"
            group="3" friction="1.10 0.02 0.002" solref="0.008 1.2"/>
      <!-- Solid raised lifting lug (prevents finger undercut snag on vertical release) -->
      <geom name="{name}_handle_c" type="box" size="0.056 0.017 0.028" pos="0 0 {CRATE_HEIGHT + 0.026:.3f}"
            group="3" friction="2.2 0.02 0.002" condim="4" solref="0.004 1"/>
      <geom name="{name}_v_core" type="box" size="{h:.3f} {h:.3f} {hz:.3f}" pos="0 0 {hz:.3f}"
            material="mat_lambda_crate" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_l" type="box" size="0.012 0.014 0.017" pos="-0.056 0 {CRATE_HEIGHT + 0.017:.3f}"
            material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.012 0.014 0.017" pos=" 0.056 0 {CRATE_HEIGHT + 0.017:.3f}"
            material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.064 0.017 0.016" pos="0 0 {CRATE_HANDLE_Z:.3f}"
            material="hl2_lambda_orange" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 {CRATE_HANDLE_Z:.3f}" size="0.007" rgba="1 0.55 0.1 0"/>
    </body>"""


def _build_socket_xml(name: str, spec: dict) -> str:
    """Physical Recessed Combine Forcefield Socket Pedestal (interior 0.128 x 0.128 x 0.060 m)."""
    sx, sy = float(spec["pos"][0]), float(spec["pos"][1])
    oh = SOCKET_OUTER_HALF
    fz = SOCKET_FLOOR_Z
    rz = SOCKET_RIM_Z
    wall_h = 0.5 * (rz - fz)
    wall_cz = 0.5 * (rz + fz)
    # 4 surrounding walls forming a real physical 0.128 m square recess (half_in = 0.064, wall_t = 0.025)
    wt = 0.5 * (oh - 0.064)
    w_off = 0.064 + wt
    return f"""
    <!-- Physical Recessed Combine Forcefield Socket: {name} -->
    <body name="{name}_pedestal" pos="{sx:.3f} {sy:.3f} 0">
      <!-- Solid lower pedestal base up to socket floor z = {fz:.3f} m -->
      <geom name="{name}_floor_c" type="box" size="{oh:.3f} {oh:.3f} {fz*0.5:.3f}" pos="0 0 {fz*0.5:.3f}"
            group="3" friction="1.15 0.02 0.002" solref="0.008 1.2"/>
      <geom name="{name}_base_v" type="box" size="{oh:.3f} {oh:.3f} {fz*0.5:.3f}" pos="0 0 {fz*0.5:.3f}"
            material="hl2_combine_steel" contype="0" conaffinity="0"/>
      <!-- Recessed glowing contact pad at cavity floor -->
      <geom name="{name}_pad_v" type="box" size="0.058 0.058 0.004" pos="0 0 {fz - 0.002:.3f}"
            material="led_amber" contype="0" conaffinity="0"/>
      <!-- 4 physical cavity recess walls -->
      <geom name="{name}_w_c" type="box" size="{wt:.3f} {oh:.3f} {wall_h:.3f}" pos="{-w_off:.3f} 0 {wall_cz:.3f}" group="3"/>
      <geom name="{name}_e_c" type="box" size="{wt:.3f} {oh:.3f} {wall_h:.3f}" pos="{ w_off:.3f} 0 {wall_cz:.3f}" group="3"/>
      <geom name="{name}_n_c" type="box" size="{oh:.3f} {wt:.3f} {wall_h:.3f}" pos="0 { w_off:.3f} {wall_cz:.3f}" group="3"/>
      <geom name="{name}_s_c" type="box" size="{oh:.3f} {wt:.3f} {wall_h:.3f}" pos="0 {-w_off:.3f} {wall_cz:.3f}" group="3"/>
      <geom name="{name}_w_v" type="box" size="{wt:.3f} {oh:.3f} {wall_h:.3f}" pos="{-w_off:.3f} 0 {wall_cz:.3f}" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_e_v" type="box" size="{wt:.3f} {oh:.3f} {wall_h:.3f}" pos="{ w_off:.3f} 0 {wall_cz:.3f}" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_n_v" type="box" size="{oh:.3f} {wt:.3f} {wall_h:.3f}" pos="0 { w_off:.3f} {wall_cz:.3f}" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_s_v" type="box" size="{oh:.3f} {wt:.3f} {wall_h:.3f}" pos="0 {-w_off:.3f} {wall_cz:.3f}" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <!-- Live status indicator collar -->
      <geom name="{name}_status_ring" type="box" size="{oh + 0.008:.3f} {oh + 0.008:.3f} 0.016" pos="0 0 {fz - 0.045:.3f}"
            material="led_amber" contype="0" conaffinity="0"/>
      <site name="{name}_floor_site" pos="0 0 {fz:.3f}" size="0.008" rgba="0.1 0.9 1 0"/>
    </body>"""


def _build_combine_barrier_xml(layout: dict) -> str:
    """Combine Checkpoint Partition Wall + Pulsing Blue-Cyan Sliding Combine Energy Barrier."""
    bx = float(layout["barrier"]["x"])
    by = float(layout["barrier"]["y"])
    bhy = BARRIER_HALF_OPENING_Y
    hy = CHAMBER_HALF_Y
    wh = WALL_HEIGHT

    n_y0, n_y1 = by + bhy, hy
    s_y0, s_y1 = -hy, by - bhy
    n_yc, n_hy = 0.5 * (n_y0 + n_y1), 0.5 * (n_y1 - n_y0)
    s_yc, s_hy = 0.5 * (s_y0 + s_y1), 0.5 * (s_y1 - s_y0)

    leaf_hy = 0.5 * bhy - 0.005
    n_leaf_y = by + 0.5 * bhy
    s_leaf_y = by - 0.5 * bhy

    return f"""
    <!-- Combine Checkpoint Wall & Pulsing Energy Barrier (cutaway South wing for unobstructed sightlines) -->
    <body name="combine_partition" pos="{bx:.3f} 0 0">
      <!-- North & South reinforced Combine dark-steel barricade walls (full collision, cutaway visual) -->
      <geom name="cbar_n_c" type="box" size="0.09 {n_hy:.3f} {wh*0.5:.3f}" pos="0 {n_yc:.3f} {wh*0.5:.3f}" group="3"/>
      <geom name="cbar_n_low_v" type="box" size="0.085 {n_hy:.3f} 0.42" pos="0 {n_yc:.3f} 0.42" material="hl2_combine_steel" contype="0" conaffinity="0"/>
      <geom name="cbar_n_up_v" type="box" size="0.04 {max(0.05, n_hy - 0.06):.3f} 0.34" pos="0 {n_yc:.3f} 1.18" material="hl2_combine_glass" contype="0" conaffinity="0"/>
      <geom name="cbar_n_top_v" type="box" size="0.085 {n_hy:.3f} 0.06" pos="0 {n_yc:.3f} 1.56" material="hl2_dark_iron" contype="0" conaffinity="0"/>

      <geom name="cbar_s_c" type="box" size="0.09 {s_hy:.3f} {wh*0.5:.3f}" pos="0 {s_yc:.3f} {wh*0.5:.3f}" group="3"/>
      <geom name="cbar_s_low_v" type="box" size="0.085 {s_hy:.3f} 0.32" pos="0 {s_yc:.3f} 0.32" material="hl2_combine_steel" contype="0" conaffinity="0"/>
      <geom name="cbar_s_up_v" type="box" size="0.035 {max(0.05, s_hy - 0.06):.3f} 0.24" pos="0 {s_yc:.3f} 0.88" material="hl2_combine_glass" contype="0" conaffinity="0"/>
      <geom name="cbar_s_top_v" type="box" size="0.085 {s_hy:.3f} 0.04" pos="0 {s_yc:.3f} 1.14" material="hl2_dark_iron" contype="0" conaffinity="0"/>

      <!-- Iconic Angled Combine Forcefield Emitter Pylons & Overhead Status Bar -->
      <geom name="barrier_post_n_v" type="box" size="0.11 0.075 0.68" pos="0 {by + bhy + 0.05:.3f} 0.68" material="hl2_combine_steel" contype="0" conaffinity="0"/>
      <geom name="barrier_post_s_v" type="box" size="0.11 0.075 0.68" pos="0 {by - bhy - 0.05:.3f} 0.68" material="hl2_combine_steel" contype="0" conaffinity="0"/>
      <geom name="barrier_header_v" type="box" size="0.11 {bhy + 0.13:.3f} 0.12" pos="0 {by:.3f} 1.38" material="hl2_combine_steel" contype="0" conaffinity="0"/>
      <geom name="barrier_status_bar" type="box" size="0.122 {bhy - 0.08:.3f} 0.038" pos="0 {by:.3f} 1.29" material="led_red_alert" contype="0" conaffinity="0"/>

      <!-- Pulsing Blue-Cyan Combine Energy Barrier (North Leaf, retracts +Y when both batteries seated) -->
      <body name="barrier_north_leaf" pos="0 {n_leaf_y:.3f} 0.62">
        <joint name="barrier_north_slide" type="slide" axis="0 1 0" range="0.0 {BARRIER_STROKE_Y + 0.04:.3f}" damping="22"/>
        <inertial pos="0 0 0" mass="8.0" diaginertia="0.6 0.6 0.6"/>
        <geom name="barrier_n_c" type="box" size="0.050 {leaf_hy:.3f} 0.60" group="3"/>
        <geom name="barrier_n_field_v" type="box" size="0.032 {leaf_hy - 0.01:.3f} 0.56" material="hl2_forcefield" contype="0" conaffinity="0"/>
        <geom name="barrier_n_rail1_v" type="box" size="0.052 {leaf_hy:.3f} 0.024" pos="0 0  0.38" material="hl2_combine_cyan_glow" contype="0" conaffinity="0"/>
        <geom name="barrier_n_rail2_v" type="box" size="0.052 {leaf_hy:.3f} 0.024" pos="0 0  0.12" material="hl2_combine_cyan_glow" contype="0" conaffinity="0"/>
        <geom name="barrier_n_rail3_v" type="box" size="0.052 {leaf_hy:.3f} 0.024" pos="0 0 -0.14" material="hl2_combine_cyan_glow" contype="0" conaffinity="0"/>
        <geom name="barrier_n_rail4_v" type="box" size="0.052 {leaf_hy:.3f} 0.024" pos="0 0 -0.38" material="hl2_combine_cyan_glow" contype="0" conaffinity="0"/>
      </body>

      <!-- Pulsing Blue-Cyan Combine Energy Barrier (South Leaf, retracts -Y) -->
      <body name="barrier_south_leaf" pos="0 {s_leaf_y:.3f} 0.62">
        <joint name="barrier_south_slide" type="slide" axis="0 -1 0" range="0.0 {BARRIER_STROKE_Y + 0.04:.3f}" damping="22"/>
        <inertial pos="0 0 0" mass="8.0" diaginertia="0.6 0.6 0.6"/>
        <geom name="barrier_s_c" type="box" size="0.050 {leaf_hy:.3f} 0.60" group="3"/>
        <geom name="barrier_s_field_v" type="box" size="0.032 {leaf_hy - 0.01:.3f} 0.56" material="hl2_forcefield" contype="0" conaffinity="0"/>
        <geom name="barrier_s_rail1_v" type="box" size="0.052 {leaf_hy:.3f} 0.024" pos="0 0  0.38" material="hl2_combine_cyan_glow" contype="0" conaffinity="0"/>
        <geom name="barrier_s_rail2_v" type="box" size="0.052 {leaf_hy:.3f} 0.024" pos="0 0  0.12" material="hl2_combine_cyan_glow" contype="0" conaffinity="0"/>
        <geom name="barrier_s_rail3_v" type="box" size="0.052 {leaf_hy:.3f} 0.024" pos="0 0 -0.14" material="hl2_combine_cyan_glow" contype="0" conaffinity="0"/>
        <geom name="barrier_s_rail4_v" type="box" size="0.052 {leaf_hy:.3f} 0.024" pos="0 0 -0.38" material="hl2_combine_cyan_glow" contype="0" conaffinity="0"/>
      </body>
    </body>"""


def _build_manhack_xml(layout: dict) -> str:
    """Patrolling Combine Manhack Drone with spinning twin saw-blade rings & overhead transit beacons."""
    mh = layout["manhack"]
    mx = float(mh["x"])
    my = float(mh["y_center"])
    rad = MANHACK_RADIUS
    slide_lim = MANHACK_DOCK_OFFSET_Y + 0.35

    return f"""
    <!-- Combine Manhack Overhead Patrol Gantry & Transit Beacons -->
    <body name="manhack_gantry" pos="{mx:.3f} 0 0">
      <geom name="mh_rail_v" type="box" size="0.042 {CHAMBER_HALF_Y - 0.14:.3f} 0.038" pos="0 0 1.48"
            material="hl2_combine_steel" contype="0" conaffinity="0"/>
      <geom name="mh_beacon_n" type="box" size="0.095 0.18 0.048" pos="0 {my + 0.96:.3f} 1.56"
            material="led_red_alert" contype="0" conaffinity="0"/>
      <geom name="mh_beacon_s" type="box" size="0.095 0.18 0.048" pos="0 {my - 0.96:.3f} 1.56"
            material="led_red_alert" contype="0" conaffinity="0"/>

      <!-- Real Sliding Hovering Combine Manhack Drone (y = {my:.3f} + slide) -->
      <body name="manhack_drone" pos="0 {my:.3f} 0.56">
        <joint name="manhack_y_slide" type="slide" axis="0 1 0" range="{-slide_lim:.3f} {slide_lim:.3f}" damping="18"/>
        <inertial pos="0 0 0" mass="4.5" diaginertia="0.25 0.25 0.25"/>
        <!-- Physical collision hull matching outer rotary saw-blade sweep -->
        <geom name="manhack_c" type="cylinder" size="{rad:.3f} 0.34" pos="0 0 -0.10" group="3"/>
        <!-- Sleek dark Combine spherical core & glowing crimson scanner eye -->
        <geom name="mh_body_v" type="sphere" size="0.115" material="hl2_combine_steel" contype="0" conaffinity="0"/>
        <geom name="mh_eye_w_v" type="sphere" size="0.044" pos="-0.102 0 0.01" material="led_red_alert" contype="0" conaffinity="0"/>
        <geom name="mh_eye_e_v" type="sphere" size="0.044" pos=" 0.102 0 0.01" material="led_red_alert" contype="0" conaffinity="0"/>
        <geom name="mh_strut_v" type="cylinder" size="0.016 0.46" pos="0 0 0.46" material="hl2_dark_iron" contype="0" conaffinity="0"/>

        <!-- Continuously spinning twin serrated rotary saw-blade assembly -->
        <body name="manhack_blades" pos="0 0 0">
          <joint name="manhack_blade_spin" type="hinge" axis="0 0 1" damping="0.15"/>
          <inertial pos="0 0 0" mass="0.30" diaginertia="0.01 0.01 0.02"/>
          <geom name="mh_blade_1_v" type="box" size="{rad:.3f} 0.026 0.012" pos="0 0  0.035" material="hl2_blade_steel" contype="0" conaffinity="0"/>
          <geom name="mh_blade_2_v" type="box" size="0.026 {rad:.3f} 0.012" pos="0 0 -0.035" material="hl2_blade_steel" contype="0" conaffinity="0"/>
          <geom name="mh_ring_v" type="cylinder" size="{rad:.3f} 0.014" pos="0 0 0" material="hl2_hazard_amber" contype="0" conaffinity="0"/>
          <geom name="mh_tip_a_v" type="box" size="0.034 0.034 0.018" pos="{rad - 0.02:.3f} 0 0.035" material="led_red_alert" contype="0" conaffinity="0"/>
          <geom name="mh_tip_b_v" type="box" size="0.034 0.034 0.018" pos="{-rad + 0.02:.3f} 0 0.035" material="led_red_alert" contype="0" conaffinity="0"/>
        </body>
      </body>
    </body>"""


def _build_sluice_lever_xml(layout: dict) -> str:
    """Hinged Canal Sluice Valve Lever (swings toward -X in profile to main_cam)."""
    lx, ly = layout["sluice_lever"]["pos"]
    return f"""
    <!-- Hinged Canal Sluice Valve Lever Console -->
    <body name="sluice_lever_console" pos="{lx:.3f} {ly:.3f} 0">
      <geom name="slev_base_c" type="box" size="{LEVER_CONSOLE_HALF:.3f} {LEVER_CONSOLE_HALF:.3f} {LEVER_BASE_Z*0.5:.3f}"
            pos="0 0 {LEVER_BASE_Z*0.5:.3f}" group="3"/>
      <geom name="slev_base_v" type="box" size="{LEVER_CONSOLE_HALF:.3f} {LEVER_CONSOLE_HALF:.3f} {LEVER_BASE_Z*0.5:.3f}"
            pos="0 0 {LEVER_BASE_Z*0.5:.3f}" material="hl2_rusted_iron" contype="0" conaffinity="0"/>
      <geom name="slev_cap_v" type="box" size="{LEVER_CONSOLE_HALF + 0.015:.3f} {LEVER_CONSOLE_HALF + 0.015:.3f} 0.024"
            pos="0 0 {LEVER_BASE_Z - 0.012:.3f}" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="sluice_lever_status_ring" type="box" size="{LEVER_CONSOLE_HALF + 0.018:.3f} {LEVER_CONSOLE_HALF + 0.018:.3f} 0.018"
            pos="0 0 {LEVER_BASE_Z - 0.056:.3f}" material="led_amber" contype="0" conaffinity="0"/>

      <!-- Real hinged sluice lever: axis="0 -1 0" so +angle swings tip in -X, staying visibly tilted via frictionloss -->
      <body name="sluice_lever_arm" pos="0 0 {LEVER_BASE_Z + 0.02:.3f}">
        <joint name="sluice_lever_hinge" type="hinge" axis="0 -1 0"
               range="-0.06 1.38" damping="0.52" frictionloss="0.78"/>
        <inertial pos="0 0 {LEVER_LEN*0.55:.3f}" mass="0.24" diaginertia="0.003 0.003 0.001"/>
        <geom name="slev_shaft_v" type="cylinder" size="0.016 {LEVER_LEN*0.5:.3f}" pos="0 0 {LEVER_LEN*0.5:.3f}"
              material="hl2_mid_steel" contype="0" conaffinity="0"/>
        <!-- 32 mm thick red valve T-handle lug along X -> Panda fingers open along X when robot faces +/-Y -->
        <geom name="slev_lug_c" type="box" size="0.016 0.048 0.022" pos="0 0 {LEVER_LEN:.3f}"
              group="3" friction="2.2 0.02 0.002" condim="4" solref="0.004 1"/>
        <geom name="slev_lug_v" type="box" size="0.016 0.056 0.022" pos="0 0 {LEVER_LEN:.3f}"
              material="hl2_valve_red" contype="0" conaffinity="0"/>
        <site name="sluice_lever_tip" pos="0 0 {LEVER_LEN:.3f}" size="0.008" rgba="1 0.2 0.1 0"/>
      </body>
    </body>"""


def _build_bulkhead_and_dock_xml(layout: dict) -> str:
    """Heavy Rusted Canal Bulkhead Gate + East Resistance Lambda Extraction Dock."""
    kx = float(layout["bulkhead"]["x"])
    ky = float(layout["bulkhead"]["y"])
    khy = BULKHEAD_HALF_OPENING_Y
    hy = CHAMBER_HALF_Y
    wh = WALL_HEIGHT

    n_y0, n_y1 = ky + khy, hy
    s_y0, s_y1 = -hy, ky - khy
    n_yc, n_hy = 0.5 * (n_y0 + n_y1), 0.5 * (n_y1 - n_y0)
    s_yc, s_hy = 0.5 * (s_y0 + s_y1), 0.5 * (s_y1 - s_y0)

    leaf_hy = 0.5 * khy - 0.005
    n_leaf_y = ky + 0.5 * khy
    s_leaf_y = ky - 0.5 * khy

    dx, dy = layout["extraction_dock"]["pos"]

    return f"""
    <!-- Heavy Rusted Canal Bulkhead Wall & Sliding Floodgate (cutaway South parapet reveals East Extraction Dock!) -->
    <body name="bulkhead_partition" pos="{kx:.3f} 0 0">
      <geom name="bk_n_c" type="box" size="0.10 {n_hy:.3f} {wh*0.5:.3f}" pos="0 {n_yc:.3f} {wh*0.5:.3f}" group="3"/>
      <geom name="bk_n_v" type="box" size="0.10 {n_hy:.3f} 0.72" pos="0 {n_yc:.3f} 0.72" material="hl2_wall_mat" contype="0" conaffinity="0"/>
      <geom name="bk_n_cap_v" type="box" size="0.115 {n_hy:.3f} 0.04" pos="0 {n_yc:.3f} 1.44" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="bk_s_c" type="box" size="0.10 {s_hy:.3f} {wh*0.5:.3f}" pos="0 {s_yc:.3f} {wh*0.5:.3f}" group="3"/>
      <geom name="bk_s_v" type="box" size="0.10 {s_hy:.3f} 0.36" pos="0 {s_yc:.3f} 0.36" material="hl2_wall_mat" contype="0" conaffinity="0"/>
      <geom name="bk_s_cap_v" type="box" size="0.115 {s_hy:.3f} 0.04" pos="0 {s_yc:.3f} 0.74" material="hl2_hazard_amber" contype="0" conaffinity="0"/>
      <!-- Riveted Steel Bulkhead Archway & Overhead Lamp -->
      <geom name="bk_post_n_v" type="box" size="0.12 0.07 0.68" pos="0 {ky + khy + 0.05:.3f} 0.68" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="bk_post_s_v" type="box" size="0.12 0.07 0.68" pos="0 {ky - khy - 0.05:.3f} 0.68" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="bk_head_v" type="box" size="0.12 {khy + 0.14:.3f} 0.13" pos="0 {ky:.3f} 1.38" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="bulkhead_status_bar" type="box" size="0.132 {khy - 0.08:.3f} 0.042" pos="0 {ky:.3f} 1.28" material="led_amber" contype="0" conaffinity="0"/>

      <!-- North Rusted Floodgate Leaf (slides +Y into pocket) -->
      <body name="bulkhead_north_leaf" pos="0 {n_leaf_y:.3f} 0.62">
        <joint name="bulkhead_north_slide" type="slide" axis="0 1 0" range="0.0 {BULKHEAD_STROKE_Y + 0.04:.3f}" damping="26"/>
        <inertial pos="0 0 0" mass="14.0" diaginertia="1.1 1.1 1.1"/>
        <geom name="bk_leaf_n_c" type="box" size="0.055 {leaf_hy:.3f} 0.60" group="3"/>
        <geom name="bk_leaf_n_v" type="box" size="0.052 {leaf_hy:.3f} 0.58" material="mat_rusted_bulkhead" contype="0" conaffinity="0"/>
      </body>

      <!-- South Rusted Floodgate Leaf (slides -Y into pocket) -->
      <body name="bulkhead_south_leaf" pos="0 {s_leaf_y:.3f} 0.62">
        <joint name="bulkhead_south_slide" type="slide" axis="0 -1 0" range="0.0 {BULKHEAD_STROKE_Y + 0.04:.3f}" damping="26"/>
        <inertial pos="0 0 0" mass="14.0" diaginertia="1.1 1.1 1.1"/>
        <geom name="bk_leaf_s_c" type="box" size="0.055 {leaf_hy:.3f} 0.60" group="3"/>
        <geom name="bk_leaf_s_v" type="box" size="0.052 {leaf_hy:.3f} 0.58" material="mat_rusted_bulkhead" contype="0" conaffinity="0"/>
      </body>
    </body>

    <!-- East Resistance Lambda Extraction Dock -->
    <body name="extraction_dock" pos="{dx:.3f} {dy:.3f} 0">
      <geom name="dock_pad_c" type="box" size="{DOCK_HALF_XY:.3f} {DOCK_HALF_XY:.3f} {DOCK_TOP_Z*0.5:.3f}" pos="0 0 {DOCK_TOP_Z*0.5:.3f}"
            group="3" friction="1.15 0.02 0.002" solref="0.008 1.2"/>
      <geom name="dock_pad_v" type="box" size="{DOCK_HALF_XY:.3f} {DOCK_HALF_XY:.3f} {DOCK_TOP_Z*0.5:.3f}" pos="0 0 {DOCK_TOP_Z*0.5:.3f}"
            material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="dock_top_v" type="box" size="{DOCK_HALF_XY - 0.03:.3f} {DOCK_HALF_XY - 0.03:.3f} 0.004" pos="0 0 {DOCK_TOP_Z - 0.002:.3f}"
            material="hl2_lambda_orange" contype="0" conaffinity="0"/>
      <geom name="dock_status_ring" type="box" size="{DOCK_HALF_XY + 0.012:.3f} {DOCK_HALF_XY + 0.012:.3f} 0.016" pos="0 0 0.028"
            material="led_amber" contype="0" conaffinity="0"/>
      <site name="dock_top_site" pos="0 0 {DOCK_TOP_Z:.3f}" size="0.008" rgba="1 0.6 0.1 0"/>
    </body>"""


def build_model(layout: dict) -> mujoco.MjModel:
    """Assemble and compile the complete MuJoCo 4.2.0 Half-Life 2 Route Kanal MjModel."""
    panda = _load_panda_sections()
    assets = dict(_load_panda_assets())
    assets.update(_get_static_textures())
    assets["tex_canal_floor.png"] = _make_canal_floor_png(layout)

    hx, hy = CHAMBER_HALF_X, CHAMBER_HALF_Y
    wt = WALL_THICKNESS
    wh = WALL_HEIGHT
    lx_off = 1.8 * math.sin(float(layout["light_azimuth"]))

    # Elevated 3/4 view framing the entire West-to-East Route Kanal progression including East Extraction Dock
    cam_pos = (0.45, -6.50, 5.55)
    cam_tgt = (0.18, 0.22, 0.34)
    cam_xyaxes = _camera_xyaxes(cam_pos, cam_tgt)

    seesaw_xml = _build_seesaw_xml(layout)
    blocks_xml = "\n".join(_build_cinderblock_xml(b) for b in layout["blocks"])
    bats_xml = "\n".join(_build_battery_xml(b) for b in layout["batteries"])
    crate_xml = _build_supply_crate_xml(layout["supply_crate"])
    sockets_xml = "\n".join(_build_socket_xml(name, spec) for name, spec in layout["sockets"].items())
    barrier_xml = _build_combine_barrier_xml(layout)
    manhack_xml = _build_manhack_xml(layout)
    lever_xml = _build_sluice_lever_xml(layout)
    bulkhead_xml = _build_bulkhead_and_dock_xml(layout)

    xml = f"""<mujoco model="half_life_2_route_kanal_battery_gate">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.002" integrator="implicitfast" gravity="0 0 -9.81" cone="pyramidal" iterations="80" noslip_iterations="4"/>
  <size memory="64M"/>

  <visual>
    <global offwidth="1280" offheight="720"/>
    <quality shadowsize="2048"/>
    <headlight diffuse="0.34 0.35 0.36" ambient="0.23 0.24 0.24" specular="0.16 0.16 0.18"/>
    <map znear="0.004" zfar="55" fogstart="22" fogend="46"/>
  </visual>

  <default>
    {panda["default"]}
  </default>

  <asset>
    {panda["asset"]}
    <texture name="tex_sky" type="skybox" builtin="gradient" rgb1="0.22 0.25 0.28" rgb2="0.08 0.10 0.12" width="128" height="128"/>
    <texture name="tex_floor" type="2d" file="tex_canal_floor.png"/>
    <texture name="tex_wall" type="2d" file="tex_canal_wall.png"/>
    <texture name="tex_cinderblock" type="2d" file="tex_cinderblock.png"/>
    <texture name="tex_lambda_crate" type="2d" file="tex_lambda_crate.png"/>
    <texture name="tex_timber_plank" type="2d" file="tex_timber_plank.png"/>
    <texture name="tex_rusted_bulkhead" type="2d" file="tex_rusted_bulkhead.png"/>
    <texture name="tex_lambda_sign" type="2d" file="tex_lambda_sign.png"/>
    <texture name="tex_combine_monitor" type="2d" file="tex_combine_monitor.png"/>

    <material name="mat_floor" texture="tex_floor" texrepeat="1 1" specular="0.06" shininess="0.10" reflectance="0.0"/>
    <material name="hl2_wall_mat" texture="tex_wall" texrepeat="4 2" specular="0.08" shininess="0.10"/>
    <material name="mat_cinderblock" texture="tex_cinderblock" texrepeat="1 1" specular="0.06" shininess="0.08"/>
    <material name="mat_lambda_crate" texture="tex_lambda_crate" texrepeat="1 1" specular="0.16" shininess="0.18"/>
    <material name="mat_timber_plank" texture="tex_timber_plank" texrepeat="3 1" specular="0.12" shininess="0.14"/>
    <material name="mat_rusted_bulkhead" texture="tex_rusted_bulkhead" texrepeat="1 1" specular="0.20" shininess="0.22"/>
    <material name="mat_lambda_sign" texture="tex_lambda_sign" texrepeat="1 1" specular="0.08" shininess="0.10"/>
    <material name="mat_combine_monitor" texture="tex_combine_monitor" texrepeat="1 1" emission="0.35" specular="0.18" shininess="0.20"/>

    <!-- Core Half-Life 2 Industrial & Combine Materials -->
    <material name="hl2_dark_iron" rgba="0.20 0.22 0.23 1" specular="0.32" shininess="0.36"/>
    <material name="hl2_mid_steel" rgba="0.46 0.49 0.52 1" specular="0.34" shininess="0.38"/>
    <material name="hl2_blade_steel" rgba="0.78 0.82 0.86 1" specular="0.58" shininess="0.65"/>
    <material name="hl2_combine_steel" rgba="0.18 0.23 0.29 1" specular="0.38" shininess="0.45"/>
    <material name="hl2_rusted_iron" rgba="0.38 0.26 0.20 1" specular="0.20" shininess="0.24"/>
    <material name="hl2_rubber" rgba="0.13 0.14 0.15 1" specular="0.05" shininess="0.08"/>
    <material name="hl2_hazard_amber" rgba="0.88 0.58 0.12 1" specular="0.24" shininess="0.28"/>
    <material name="hl2_lambda_orange" rgba="0.95 0.48 0.08 1" specular="0.26" shininess="0.30"/>
    <material name="hl2_valve_red" rgba="0.86 0.18 0.14 1" specular="0.30" shininess="0.35"/>
    <material name="hl2_combine_cyan_grip" rgba="0.14 0.78 0.96 1" specular="0.30" shininess="0.35"/>
    <material name="hl2_combine_cyan_glow" rgba="0.16 0.84 1.00 1" emission="0.62" specular="0.25"/>
    <material name="hl2_combine_glass" rgba="0.20 0.48 0.64 0.30" specular="0.55" shininess="0.65"/>
    <material name="hl2_forcefield" rgba="0.10 0.80 1.00 0.54" emission="0.78" specular="0.35"/>

    <!-- Live Status Indicator Lamps -->
    <material name="led_amber" rgba="0.96 0.54 0.10 1" emission="0.55"/>
    <material name="led_cyan" rgba="0.14 0.88 1.00 1" emission="0.74"/>
    <material name="led_red_alert" rgba="0.96 0.18 0.12 1" emission="0.78"/>
    <material name="led_green_safe" rgba="0.14 0.92 0.46 1" emission="0.72"/>
  </asset>

  <worldbody>
    <!-- Overcast City 17 Canal Daylight Rig + Warm Industrial Fill -->
    <light name="key_west" pos="{-2.8 + lx_off:.2f} -2.0 6.4" dir="0.16 0.20 -1.0" diffuse="0.58 0.59 0.58" specular="0.18 0.18 0.18" castshadow="true"/>
    <light name="key_east" pos="{2.8 + lx_off:.2f} 1.6 6.2" dir="-0.16 -0.14 -1.0" diffuse="0.52 0.54 0.56" specular="0.16 0.16 0.18" castshadow="false"/>
    <light name="fill_south" pos="0.0 -5.2 4.6" dir="0.0 0.62 -0.78" diffuse="0.26 0.26 0.27" specular="0.06 0.06 0.06" castshadow="false"/>

    <camera name="main_cam" pos="{cam_pos[0]:.3f} {cam_pos[1]:.3f} {cam_pos[2]:.3f}" xyaxes="{cam_xyaxes}" fovy="47"/>

    <!-- Route Kanal Concrete Floor Deck -->
    <geom name="floor_c" type="box" size="{hx:.3f} {hy:.3f} 0.05" pos="0 0 -0.05" group="3" friction="0.95 0.01 0.001"/>
    <geom name="floor_v" type="box" size="{hx:.3f} {hy:.3f} 0.05" pos="0 0 -0.05" material="mat_floor" contype="0" conaffinity="0"/>

    <!-- 4 Perimeter Canal Embankment Walls (South wall cut low visually for clear main_cam sightline) -->
    <geom name="wall_n_c" type="box" size="{hx + wt:.3f} {wt*0.5:.3f} {wh*0.5:.3f}" pos="0 {hy + wt*0.5:.3f} {wh*0.5:.3f}" group="3"/>
    <geom name="wall_n_v" type="box" size="{hx + wt:.3f} {wt*0.5:.3f} {wh*0.5:.3f}" pos="0 {hy + wt*0.5:.3f} {wh*0.5:.3f}" material="hl2_wall_mat" contype="0" conaffinity="0"/>
    <geom name="wall_s_c" type="box" size="{hx + wt:.3f} {wt*0.5:.3f} {wh*0.5:.3f}" pos="0 {-hy - wt*0.5:.3f} {wh*0.5:.3f}" group="3"/>
    <geom name="wall_s_v" type="box" size="{hx + wt:.3f} {wt*0.5:.3f} 0.14" pos="0 {-hy - wt*0.5:.3f} 0.14" material="hl2_dark_iron" contype="0" conaffinity="0"/>
    <geom name="wall_w_c" type="box" size="{wt*0.5:.3f} {hy + wt:.3f} {wh*0.5:.3f}" pos="{-hx - wt*0.5:.3f} 0 {wh*0.5:.3f}" group="3"/>
    <geom name="wall_w_v" type="box" size="{wt*0.5:.3f} {hy + wt:.3f} {wh*0.5:.3f}" pos="{-hx - wt*0.5:.3f} 0 {wh*0.5:.3f}" material="hl2_wall_mat" contype="0" conaffinity="0"/>
    <geom name="wall_e_c" type="box" size="{wt*0.5:.3f} {hy + wt:.3f} {wh*0.5:.3f}" pos="{hx + wt*0.5:.3f} 0 {wh*0.5:.3f}" group="3"/>
    <geom name="wall_e_v" type="box" size="{wt*0.5:.3f} {hy + wt:.3f} {wh*0.5:.3f}" pos="{hx + wt*0.5:.3f} 0 {wh*0.5:.3f}" material="hl2_wall_mat" contype="0" conaffinity="0"/>

    <!-- Route Kanal Resistance Stencil Signboard on North-West Embankment + Combine Overwatch Monitor (clear of gantry!) -->
    <geom name="lambda_sign_v" type="box" size="0.68 0.02 0.34" pos="-2.80 {hy - 0.015:.3f} 1.62" material="mat_lambda_sign" contype="0" conaffinity="0"/>
    <geom name="combine_monitor_frame_v" type="box" size="0.72 0.05 0.38" pos="2.18 {hy - 0.03:.3f} 1.72" material="hl2_combine_steel" contype="0" conaffinity="0"/>
    <geom name="combine_monitor_scr_v" type="box" size="0.66 0.06 0.33" pos="2.18 {hy - 0.04:.3f} 1.72" material="mat_combine_monitor" contype="0" conaffinity="0"/>

    <!-- Mechanisms: Seesaw, Sockets, Combine Energy Barrier, Manhack Drone, Sluice Lever, Bulkhead & Dock -->
    {seesaw_xml}
    {sockets_xml}
    {barrier_xml}
    {manhack_xml}
    {lever_xml}
    {bulkhead_xml}

    <!-- Rigid Task Objects: 3 Cinderblocks (1.85 kg), 2 Combine Batteries (0.35 kg), Lambda Supply Crate (1.50 kg) -->
    {blocks_xml}
    {bats_xml}
    {crate_xml}

    <!-- Wheeled Mobile Franka Emika Panda on Resistance Industrial Canal Rover -->
    <body name="robot_base" pos="0 0 0">
      <joint name="base_x" type="slide" axis="1 0 0" damping="18" range="-4.85 4.85"/>
      <joint name="base_y" type="slide" axis="0 1 0" damping="18" range="-3.05 3.05"/>
      <joint name="base_yaw" type="hinge" axis="0 0 1" damping="10"/>
      <inertial pos="0 0 0.14" mass="42.0" diaginertia="1.8 1.8 2.4"/>
      <geom name="rover_chassis_c" type="box" size="0.24 0.24 0.105" pos="0 0 0.135" group="3"/>
      <geom name="rover_body_v" type="box" size="0.24 0.24 0.095" pos="0 0 0.145" material="hl2_mid_steel" contype="0" conaffinity="0"/>
      <geom name="rover_trim_v" type="box" size="0.248 0.248 0.024" pos="0 0 0.195" material="hl2_lambda_orange" contype="0" conaffinity="0"/>
      <geom name="rover_front_led" type="box" size="0.014 0.14 0.022" pos="0.246 0 0.145" material="led_cyan" contype="0" conaffinity="0"/>
      <geom name="rover_deck_v" type="cylinder" size="0.16 0.012" pos="0.06 0 0.242" material="hl2_dark_iron" contype="0" conaffinity="0"/>
      <geom name="wheel_fl_v" type="cylinder" size="0.055 0.026" pos=" 0.18  0.24 0.055" euler="1.5708 0 0" material="hl2_rubber" contype="0" conaffinity="0"/>
      <geom name="wheel_fr_v" type="cylinder" size="0.055 0.026" pos=" 0.18 -0.24 0.055" euler="1.5708 0 0" material="hl2_rubber" contype="0" conaffinity="0"/>
      <geom name="wheel_rl_v" type="cylinder" size="0.055 0.026" pos="-0.18  0.24 0.055" euler="1.5708 0 0" material="hl2_rubber" contype="0" conaffinity="0"/>
      <geom name="wheel_rr_v" type="cylinder" size="0.055 0.026" pos="-0.18 -0.24 0.055" euler="1.5708 0 0" material="hl2_rubber" contype="0" conaffinity="0"/>
      {panda["link0"]}
    </body>
  </worldbody>

  <tendon>
    {panda["tendon"]}
  </tendon>

  <equality>
    {panda["equality"]}
  </equality>

  <actuator>
    {panda["actuator"]}
    <!-- Wheeled Mobile Base Velocity Actuators -->
    <velocity name="act_base_x" joint="base_x" kv="240" forcerange="-450 450"/>
    <velocity name="act_base_y" joint="base_y" kv="240" forcerange="-450 450"/>
    <velocity name="act_base_yaw" joint="base_yaw" kv="110" forcerange="-180 180"/>

    <!-- Pulsing Combine Energy Barrier Retraction Actuators -->
    <position name="act_barrier_n" joint="barrier_north_slide" kp="420" kv="68" forcerange="-350 350" ctrlrange="0 {BARRIER_STROKE_Y + 0.04:.3f}"/>
    <position name="act_barrier_s" joint="barrier_south_slide" kp="420" kv="68" forcerange="-350 350" ctrlrange="0 {BARRIER_STROKE_Y + 0.04:.3f}"/>

    <!-- Patrolling Combine Manhack Drone Position + Blade Spin Actuators -->
    <position name="act_manhack_y" joint="manhack_y_slide" kp="520" kv="65" forcerange="-420 420" ctrlrange="{-(MANHACK_DOCK_OFFSET_Y + 0.35):.3f} {MANHACK_DOCK_OFFSET_Y + 0.35:.3f}"/>
    <velocity name="act_manhack_spin" joint="manhack_blade_spin" kv="4.0" forcerange="-20 20"/>

    <!-- Rusted Canal Bulkhead Gate Actuators -->
    <position name="act_bulkhead_n" joint="bulkhead_north_slide" kp="440" kv="78" forcerange="-420 420" ctrlrange="0 {BULKHEAD_STROKE_Y + 0.04:.3f}"/>
    <position name="act_bulkhead_s" joint="bulkhead_south_slide" kp="440" kv="78" forcerange="-420 420" ctrlrange="0 {BULKHEAD_STROKE_Y + 0.04:.3f}"/>
  </actuator>

  <contact>
    {panda["contact"]}
    <exclude body1="robot_base" body2="link0"/>
    <exclude body1="robot_base" body2="link1"/>
    <exclude body1="seesaw_stand" body2="seesaw_beam"/>
    <exclude body1="combine_partition" body2="barrier_north_leaf"/>
    <exclude body1="combine_partition" body2="barrier_south_leaf"/>
    <exclude body1="manhack_gantry" body2="manhack_drone"/>
    <exclude body1="manhack_drone" body2="manhack_blades"/>
    <exclude body1="sluice_lever_console" body2="sluice_lever_arm"/>
    <exclude body1="bulkhead_partition" body2="bulkhead_north_leaf"/>
    <exclude body1="bulkhead_partition" body2="bulkhead_south_leaf"/>
  </contact>
</mujoco>
"""
    return mujoco.MjModel.from_xml_string(xml, assets=assets)
