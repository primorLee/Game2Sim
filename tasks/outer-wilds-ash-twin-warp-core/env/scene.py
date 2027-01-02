"""Ash Twin Project & Vessel Bridge MuJoCo 4.2.0 MJCF scene builder for Outer Wilds.

Loads the real Franka Emika Panda from `env/panda/{panda.xml,panda_assets.zip}`
and synthesizes original Nomai sandstone, obsidian, glyph, solar-pulse, and
star-gate textures procedurally in memory with Pillow (zero game assets, zero
external downloads). Imported lazily inside `env/sim.py` so pure-Python CI tests
need no simulator.
"""

from __future__ import annotations

import io
import math
import pathlib
import xml.etree.ElementTree as ET
import zipfile

import mujoco
from PIL import Image, ImageDraw

from env.layout import (
    ARCH_HALF_OPENING_Y,
    CHAMBER_CRADLE_Z,
    CHAMBER_HALF_X,
    CHAMBER_HALF_Y,
    CHAMBER_PEDESTAL_HALF,
    LEVER_BASE_Z,
    LEVER_CONSOLE_HALF,
    LEVER_LEN,
    PULSE_BAR_HALF_X,
    PULSE_BAR_HALF_Y,
    PULSE_BAR_STROKE_Y,
    SHUTTER_STROKE_Y,
    SOCKET_BASE_RADIUS,
    SOCKET_PAD_RADIUS,
    STONE_HALF_XY,
    STONE_HANDLE_Z,
    STONE_HEIGHT,
    VESSEL_PEDESTAL_HALF,
    VESSEL_SOCKET_FLOOR_Z,
    VESSEL_SOCKET_INNER_HALF,
    VESSEL_SOCKET_RIM_Z,
    WALL_HEIGHT,
    WALL_THICKNESS,
    WARP_CORE_HANDLE_Z,
    WARP_CORE_HEIGHT,
    WARP_CORE_RADIUS,
    WARP_IRIS_STROKE_Y,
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
                base = pathlib.Path(info.filename).name
                assets[base] = zf.read(info.filename)
    _PANDA_ASSETS = assets
    return assets


def _draw_nomai_spiral(draw: ImageDraw.ImageDraw, cx: float, cy: float, r_max: float, color: tuple[int, int, int], width: int = 8) -> None:
    """Draw a clean original geometric concentric swirl motif."""
    pts = []
    steps = 72
    for k in range(steps):
        u = k / (steps - 1)
        ang = u * 3.4 * math.pi
        rad = (0.12 + 0.88 * u) * r_max
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    draw.line(pts, fill=color, width=width)


def _make_projection_stone_png(variant: str) -> bytes:
    """512x512 carved Nomai Projection Stone face (sandstone+cyan or obsidian+gold-cyan)."""
    S = 512
    if variant == "sandstone_cyan":
        base = (162, 134, 98)
        inner = (132, 108, 78)
        border = (86, 68, 48)
        glyph = (56, 224, 242)
        accent = (224, 182, 86)
    else:
        base = (88, 84, 96)
        inner = (62, 58, 72)
        border = (42, 38, 50)
        glyph = (242, 194, 72)
        accent = (72, 226, 242)

    im = Image.new("RGB", (S, S), base)
    draw = ImageDraw.Draw(im)
    draw.rectangle([22, 22, S - 22, S - 22], fill=inner, outline=border, width=12)
    # Carved bronze corner triangles
    c = 92
    draw.polygon([(0, 0), (c, 0), (0, c)], fill=accent, outline=border)
    draw.polygon([(S, 0), (S - c, 0), (S, c)], fill=accent, outline=border)
    draw.polygon([(0, S), (c, S), (0, S - c)], fill=accent, outline=border)
    draw.polygon([(S, S), (S - c, S), (S, S - c)], fill=accent, outline=border)

    # Central hexagonal recessed glyph medallion
    cx = cy = S // 2
    hex_pts = [
        (cx + 154 * math.cos(math.pi / 3 * k + math.pi / 6), cy + 154 * math.sin(math.pi / 3 * k + math.pi / 6))
        for k in range(6)
    ]
    draw.polygon(hex_pts, fill=(44, 48, 58), outline=accent, width=8)
    _draw_nomai_spiral(draw, cx, cy, 112, glyph, width=12)
    draw.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=glyph)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_nomai_wall_png() -> bytes:
    """512x512 ancient Ash Twin sandstone masonry with inlaid bronze geometric strips."""
    S = 512
    im = Image.new("RGB", (S, S), (156, 128, 94))
    draw = ImageDraw.Draw(im)
    step = S // 4
    tones = [
        (162, 134, 98),
        (150, 122, 88),
        (158, 130, 95),
        (144, 116, 84),
    ]
    for r in range(4):
        for c in range(4):
            x0, y0 = c * step, r * step
            col = tones[(r * 3 + c) % len(tones)]
            draw.rectangle([x0 + 3, y0 + 3, x0 + step - 3, y0 + step - 3], fill=col, outline=(104, 82, 58), width=3)
            # Subtle geometric Nomai diamond relief in alternating blocks
            if (r + c) % 2 == 0 and r < 3:
                mx, my = x0 + step // 2, y0 + step // 2
                draw.polygon([(mx, my - 26), (mx + 26, my), (mx, my + 26), (mx - 26, my)], outline=(188, 152, 84), width=3)
    # Architectural obsidian & gold lower frieze band
    draw.rectangle([0, int(S * 0.84), S, S], fill=(54, 48, 56))
    draw.rectangle([0, int(S * 0.80), S, int(S * 0.84)], fill=(208, 162, 68))
    draw.rectangle([0, int(S * 0.78), S, int(S * 0.80)], fill=(52, 184, 212))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_solar_pulse_png() -> bytes:
    """512x512 swirling amber sand-column & solar-flare thermal hazard chevron pattern."""
    S = 512
    im = Image.new("RGB", (S, S), (228, 122, 26))
    draw = ImageDraw.Draw(im)
    w = 44
    for x in range(-S, 2 * S, w * 2):
        draw.polygon([(x, 0), (x + w, 0), (x + w - S, S), (x - S, S)], fill=(72, 34, 22))
    for y in range(24, S, 64):
        draw.rectangle([0, y, S, y + 10], fill=(252, 198, 68))
    draw.rectangle([0, 0, S, 22], fill=(214, 52, 24))
    draw.rectangle([0, S - 22, S, S], fill=(214, 52, 24))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_supernova_mural_png() -> bytes:
    """512x256 original Nomai Ash Twin schematic mural (Supernova sun + 3 interlock pictograms)."""
    W, H = 512, 256
    im = Image.new("RGB", (W, H), (54, 48, 58))
    draw = ImageDraw.Draw(im)
    draw.rectangle([8, 8, W - 8, H - 8], outline=(218, 174, 78), width=8)

    # Left panel: swelling Red Giant Supernova sun with concentric orbital rings
    sx, sy = 104, 128
    for r, col in [(74, (132, 48, 36)), (58, (206, 86, 36)), (42, (244, 152, 44)), (24, (255, 226, 138))]:
        draw.ellipse([sx - r, sy - r, sx + r, sy + r], fill=col)
    # Orbiting Hourglass Twins dots
    draw.ellipse([sx + 58, sy - 46, sx + 74, sy - 30], fill=(216, 178, 112))
    draw.ellipse([sx + 46, sy - 54, sx + 60, sy - 40], fill=(176, 98, 62))

    # Right panels: 3 iconic Ash Twin steps (2 Stones -> Lever+Core -> Vessel Socket)
    for idx, (bx, accent) in enumerate([(212, (58, 222, 240)), (306, (186, 98, 248)), (400, (242, 192, 74))]):
        draw.rectangle([bx, 38, bx + 82, 152], fill=(72, 64, 78), outline=(194, 158, 82), width=4)
        if idx == 0:
            draw.rectangle([bx + 14, 58, bx + 38, 96], fill=(184, 152, 108), outline=accent, width=3)
            draw.rectangle([bx + 44, 58, bx + 68, 96], fill=(102, 94, 114), outline=(242, 192, 74), width=3)
            draw.rectangle([bx + 12, 114, bx + 70, 132], fill=accent)
        elif idx == 1:
            draw.ellipse([bx + 20, 56, bx + 62, 98], fill=accent, outline=(242, 192, 74), width=4)
            draw.ellipse([bx + 20, 92, bx + 62, 134], fill=(242, 192, 74), outline=accent, width=4)
        else:
            draw.polygon([(bx + 41, 52), (bx + 68, 95), (bx + 41, 138), (bx + 14, 95)], outline=accent, width=5)
            draw.ellipse([bx + 29, 83, bx + 53, 107], fill=(166, 94, 246))

    # Bottom 6-milestone progress bar
    for k in range(6):
        dx = 216 + k * 46
        col = (58, 222, 240) if k < 2 else ((242, 192, 74) if k < 4 else (186, 98, 248))
        draw.rectangle([dx, 178, dx + 32, 214], fill=col, outline=(228, 212, 172), width=2)

    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_eye_emblem_png() -> bytes:
    """512x512 original radial cosmic Eye-of-the-Universe geometric star-gate pattern."""
    S = 512
    im = Image.new("RGB", (S, S), (28, 22, 48))
    draw = ImageDraw.Draw(im)
    cx = cy = S // 2
    for r, col in [(224, (74, 46, 138)), (178, (112, 72, 194)), (130, (164, 114, 242)), (76, (242, 206, 114))]:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=8)
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        x1 = cx + 218 * math.cos(ang)
        y1 = cy + 218 * math.sin(ang)
        x0 = cx + 48 * math.cos(ang)
        y0 = cy + 48 * math.sin(ang)
        draw.line([(x0, y0), (x1, y1)], fill=(120, 228, 248) if k % 2 == 0 else (242, 196, 86), width=6)
    draw.ellipse([cx - 38, cy - 38, cx + 38, cy + 38], fill=(248, 232, 186), outline=(144, 92, 248), width=8)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_starfield_viewport_png() -> bytes:
    """512x256 original cosmic starfield viewport with glowing swelling Red-Giant Supernova Sun."""
    W, H = 512, 256
    im = Image.new("RGB", (W, H), (14, 12, 28))
    draw = ImageDraw.Draw(im)
    # Subtle deep-space violet nebula band
    for k in range(18):
        y0 = int(H * (0.28 + 0.02 * k))
        col = (24 + k, 18 + k // 2, 46 + k * 2)
        draw.line([(0, y0), (W, y0 - 34)], fill=col, width=5)
    # Deterministic crisp starfield
    seed = 4219
    for _ in range(110):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        sx = seed % (W - 12) + 6
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        sy = seed % (H - 12) + 6
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        rad = 1 if (seed % 5) else 2
        c = (232, 236, 252) if (seed % 3) else (196, 226, 255)
        draw.ellipse([sx - rad, sy - rad, sx + rad, sy + rad], fill=c)
    # Glowing Red-Giant Supernova Sun + concentric solar corona rings
    cx, cy = 356, 124
    for r, col in [
        (78, (88, 30, 32)),
        (60, (158, 52, 28)),
        (45, (226, 98, 34)),
        (31, (252, 168, 56)),
        (18, (255, 236, 164)),
    ]:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    # Distant Hourglass Twins silhouette orbiting left of Sun
    draw.ellipse([128, 120, 164, 156], fill=(194, 154, 96), outline=(232, 198, 132), width=2)
    draw.ellipse([176, 102, 206, 132], fill=(156, 86, 56), outline=(214, 138, 92), width=2)
    draw.line([(158, 132), (180, 122)], fill=(238, 196, 118), width=4)
    # Crisp Nomai viewport reticle bezel
    draw.rectangle([4, 4, W - 5, H - 5], outline=(196, 154, 72), width=6)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_chamber_floor_png(layout: dict) -> bytes:
    """2048x1360 Ash Twin Vault + Vessel Docking Platform single baked floor texture (zero Z-fighting)."""
    W, H = 2048, 1360
    im = Image.new("RGB", (W, H), (146, 122, 92))
    draw = ImageDraw.Draw(im)

    def wx(x: float) -> int:
        return int(round((x + CHAMBER_HALF_X) / (2.0 * CHAMBER_HALF_X) * W))

    def wy(y: float) -> int:
        return int(round((CHAMBER_HALF_Y - y) / (2.0 * CHAMBER_HALF_Y) * H))

    px_split = wx(float(layout["thermal_pulse"]["x"]))

    # 1. Modular tiles: Warm Ash Twin carved sandstone (West) | Deep Nomai Vessel obsidian-slate (East)
    cols, rows = 24, 16
    tw, th = W / cols, H / rows
    for r in range(rows):
        for c in range(cols):
            x0, y0 = int(round(c * tw)), int(round(r * th))
            x1, y1 = int(round((c + 1) * tw)), int(round((r + 1) * th))
            in_east = (x0 + x1) // 2 > px_split
            if in_east:
                col = (78, 76, 98) if (r + c) % 2 == 0 else (70, 68, 88)
                out = (112, 102, 132)
            else:
                col = (158, 132, 100) if (r + c) % 2 == 0 else (146, 122, 90)
                out = (116, 94, 68)
            draw.rectangle([x0, y0, x1, y1], fill=col, outline=out, width=2)

    # 2. Central Sand-Column / Solar-Flare Thermal Pulse Warning Track
    px = float(layout["thermal_pulse"]["x"])
    py = float(layout["thermal_pulse"]["y_center"])
    hz_x0, hz_x1 = wx(px - 0.36), wx(px + 0.36)
    hz_y0 = wy(min(CHAMBER_HALF_Y - 0.14, py + 2.38))
    hz_y1 = wy(max(-CHAMBER_HALF_Y + 0.14, py - 2.38))
    draw.rectangle([hz_x0, hz_y0, hz_x1, hz_y1], fill=(66, 36, 26))
    for sy in range(hz_y0 - 160, hz_y1 + 160, 48):
        pts = [(hz_x0, sy), (hz_x1, sy + 54), (hz_x1, sy + 78), (hz_x0, sy + 24)]
        draw.polygon(pts, fill=(214, 118, 30))
    # Cleanly repaint outside stripe bounds
    draw.rectangle([hz_x0 - 8, 0, hz_x1 + 8, hz_y0], fill=(142, 118, 90))
    draw.rectangle([hz_x0 - 8, hz_y1, hz_x1 + 8, H], fill=(142, 118, 90))
    draw.rectangle([hz_x0, hz_y0, hz_x1, hz_y1], outline=(238, 90, 28), width=8)
    # Central archway safe transit alignment lane
    cy_px = wy(py)
    draw.rectangle([wx(px - 0.92), cy_px - 24, wx(px + 0.92), cy_px + 24], outline=(62, 218, 236), width=4)

    # 3. Nomai Illuminated Floor Conduits connecting coupled physical mechanisms
    def draw_conduit(pts_world: list[tuple[float, float]], color: tuple[int, int, int]) -> None:
        pts_px = [(wx(ax), wy(ay)) for ax, ay in pts_world]
        for a, b in zip(pts_px, pts_px[1:]):
            draw.line([a, b], fill=(48, 42, 52), width=18)
            dist = math.hypot(b[0] - a[0], b[1] - a[1])
            n_dash = max(2, int(dist // 26))
            for k in range(n_dash):
                u0 = k / n_dash
                u1 = min(1.0, (k + 0.58) / n_dash)
                p0 = (a[0] + u0 * (b[0] - a[0]), a[1] + u0 * (b[1] - a[1]))
                p1 = (a[0] + u1 * (b[0] - a[0]), a[1] + u1 * (b[1] - a[1]))
                draw.line([p0, p1], fill=color, width=8)

    s1 = layout["socket_1"]["pos"]
    s2 = layout["socket_2"]["pos"]
    lv = layout["orb_lever"]["pos"]
    ch = layout["core_chamber"]["pos"]
    vs = layout["vessel_socket"]["pos"]
    vg = layout["vessel_gate"]["pos"]

    # Socket 1 -> Core Chamber (Nomai cyan interlock)
    draw_conduit([(s1[0], s1[1]), (ch[0], s1[1]), (ch[0], ch[1])], (56, 224, 242))
    # Socket 2 -> Orb Lever -> Core Chamber (Nomai cyan + gold interlock)
    draw_conduit([(s2[0], s2[1]), (lv[0], s2[1]), (lv[0], lv[1])], (56, 224, 242))
    draw_conduit([(lv[0], lv[1]), (ch[0], lv[1]), (ch[0], ch[1])], (242, 192, 74))
    # Core Chamber -> Central Corridor -> Vessel Warp Socket -> East Wall Star-Gate (violet warp circuit)
    draw_conduit([(ch[0], ch[1]), (px - 0.85, ch[1]), (px - 0.85, py), (px + 0.85, py), (vs[0], py), (vs[0], vs[1]), (vg[0], vg[1])], (182, 108, 248))

    # 4. Concentric Nomai Vessel Bridge Star-Chart Ring around Vessel Warp Socket
    vx_px, vy_px = wx(vs[0]), wy(vs[1])
    for rad_px, col in [(148, (186, 146, 68)), (112, (158, 96, 232))]:
        draw.ellipse([vx_px - rad_px, vy_px - rad_px, vx_px + rad_px, vy_px + rad_px], outline=col, width=5)

    # 5. Projection Stone Spawn Pads & Robot Start Medallion
    for st, col in zip(layout["stones"], [(56, 224, 242), (242, 192, 74)]):
        spx, spy = wx(st["pos"][0]), wy(st["pos"][1])
        draw.rectangle([spx - 42, spy - 42, spx + 42, spy + 42], fill=(92, 78, 66), outline=col, width=6)

    rx, ry = layout["robot_start"]["pos"]
    rpx, rpy = wx(rx), wy(ry)
    draw.ellipse([rpx - 62, rpy - 62, rpx + 62, rpy + 62], outline=(238, 184, 72), width=6)

    # Perimeter inlaid bronze border
    draw.rectangle([10, 10, W - 10, H - 10], outline=(194, 152, 72), width=12)

    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _get_static_textures() -> dict[str, bytes]:
    global _STATIC_TEXTURES
    if _STATIC_TEXTURES is not None:
        return _STATIC_TEXTURES
    _STATIC_TEXTURES = {
        "tex_stone_cyan.png": _make_projection_stone_png("sandstone_cyan"),
        "tex_stone_gold.png": _make_projection_stone_png("obsidian_gold"),
        "tex_nomai_wall.png": _make_nomai_wall_png(),
        "tex_solar_pulse.png": _make_solar_pulse_png(),
        "tex_supernova_mural.png": _make_supernova_mural_png(),
        "tex_eye_emblem.png": _make_eye_emblem_png(),
        "tex_starfield.png": _make_starfield_viewport_png(),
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
                    "pos": "0.095 0.0 0.042",
                    "xyaxes": "0 -1 0 -0.735 0 -0.678",
                    "fovy": "68",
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


def _build_projection_stone_xml(stone: dict) -> str:
    """Carved Nomai Projection Stone (1.90 kg) with glowing cyan/gold glyphs & top 34 mm grip crown."""
    name = stone["name"]
    variant = stone["variant"]
    mass = float(stone["mass"])
    px, py, pz = stone["pos"]
    yaw = float(stone["yaw"])
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)

    h = STONE_HALF_XY
    hz = 0.5 * STONE_HEIGHT
    face_mat = "mat_stone_cyan" if variant == "sandstone_cyan" else "mat_stone_gold"
    trim_mat = "nomai_gold" if variant == "sandstone_cyan" else "nomai_obsidian"
    grip_mat = "nomai_cyan_grip" if variant == "sandstone_cyan" else "nomai_gold_grip"

    # Stepped chamfered prism corner ribs for unmistakable Nomai carved-stone silhouette
    ribs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            ribs.append(
                f'<geom name="{name}_v_rib_{sx}_{sy}" type="box" size="0.018 0.018 {hz - 0.01:.3f}" '
                f'pos="{sx*(h-0.010):.3f} {sy*(h-0.010):.3f} {hz:.3f}" euler="0 0 0.7854" material="{trim_mat}" contype="0" conaffinity="0"/>'
            )
    ribs_xml = "\n      ".join(ribs)

    return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 {hz:.3f}" mass="{mass:.2f}" diaginertia="0.016 0.016 0.016"/>
      <!-- Clean convex collision primitives (group 3 hidden from cameras) -->
      <geom name="{name}_body_c" type="box" size="{h:.3f} {h:.3f} {hz:.3f}" pos="0 0 {hz:.3f}"
            group="3" friction="1.05 0.02 0.002" solref="0.008 1.2"/>
      <geom name="{name}_post_l_c" type="box" size="0.013 0.015 0.016" pos="-0.058 0 {STONE_HEIGHT + 0.016:.3f}" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.013 0.015 0.016" pos=" 0.058 0 {STONE_HEIGHT + 0.016:.3f}" group="3"/>
      <!-- High-friction 34 mm top grip crown directly over CoM for pure Panda friction carry -->
      <geom name="{name}_handle_c" type="box" size="0.060 0.017 0.020" pos="0 0 {STONE_HANDLE_Z:.3f}"
            group="3" friction="2.2 0.02 0.002" condim="4" solref="0.004 1"/>

      <!-- Visual Carved Nomai Projection Stone -->
      <geom name="{name}_v_core" type="box" size="{h - 0.003:.3f} {h - 0.003:.3f} {hz - 0.002:.3f}"
            pos="0 0 {hz:.3f}" material="{face_mat}" contype="0" conaffinity="0"/>
      {ribs_xml}
      <geom name="{name}_v_post_l" type="box" size="0.013 0.015 0.018" pos="-0.058 0 {STONE_HEIGHT + 0.018:.3f}"
            material="nomai_gold" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.013 0.015 0.018" pos=" 0.058 0 {STONE_HEIGHT + 0.018:.3f}"
            material="nomai_gold" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.068 0.017 0.018" pos="0 0 {STONE_HANDLE_Z:.3f}"
            material="{grip_mat}" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 {STONE_HANDLE_Z:.3f}" size="0.008" rgba="0.1 0.9 1 0"/>
    </body>"""


def _build_warp_core_xml(wc: dict) -> str:
    """Fragile Advanced Warp Core (1.45 kg): twin-helix glowing purple/gold cylinder + top grip collar."""
    name = wc["name"]
    mass = float(wc["mass"])
    px, py, pz = wc["pos"]
    r = WARP_CORE_RADIUS
    hz = 0.5 * WARP_CORE_HEIGHT

    # Twin-helix visual glowing ribs spiraling around the black-hole / white-hole twin core
    helix_geoms = []
    for k in range(6):
        ang = k * math.pi / 3.0
        zc = 0.048 + k * 0.030
        hx = (r - 0.006) * math.cos(ang)
        hy = (r - 0.006) * math.sin(ang)
        helix_geoms.append(
            f'<geom name="{name}_v_hlx_a_{k}" type="sphere" size="0.015" pos="{hx:.3f} {hy:.3f} {zc:.3f}" '
            f'material="nomai_gold_glow" contype="0" conaffinity="0"/>'
        )
        helix_geoms.append(
            f'<geom name="{name}_v_hlx_b_{k}" type="sphere" size="0.015" pos="{-hx:.3f} {-hy:.3f} {zc:.3f}" '
            f'material="warp_violet_glow" contype="0" conaffinity="0"/>'
        )
    helix_xml = "\n      ".join(helix_geoms)

    return f"""
    <!-- Fragile Advanced Warp Core (1.45 kg, twin-helix violet/gold cylinder) -->
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 {hz:.3f}" mass="{mass:.2f}" diaginertia="0.011 0.011 0.008"/>
      <!-- Clean flat-bottom cylinder collision core + top high-friction 34 mm gold grip collar -->
      <geom name="{name}_body_c" type="cylinder" size="{r:.3f} {hz:.3f}" pos="0 0 {hz:.3f}"
            group="3" friction="1.10 0.02 0.002" solref="0.008 1.2"/>
      <geom name="{name}_post_l_c" type="box" size="0.011 0.014 0.012" pos="-0.048 0 {WARP_CORE_HEIGHT + 0.006:.3f}" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.011 0.014 0.012" pos=" 0.048 0 {WARP_CORE_HEIGHT + 0.006:.3f}" group="3"/>
      <geom name="{name}_handle_c" type="box" size="0.056 0.017 0.020" pos="0 0 {WARP_CORE_HANDLE_Z:.3f}"
            group="3" friction="2.2 0.02 0.002" condim="4" solref="0.004 1"/>

      <!-- Visual Iconic Outer Wilds Advanced Warp Core (gold end-caps, dual violet/white core, twin helix) -->
      <geom name="{name}_v_bot_cap" type="cylinder" size="{r:.3f} 0.022" pos="0 0 0.022"
            material="nomai_gold" contype="0" conaffinity="0"/>
      <geom name="{name}_v_top_cap" type="cylinder" size="{r:.3f} 0.020" pos="0 0 {WARP_CORE_HEIGHT - 0.020:.3f}"
            material="nomai_gold" contype="0" conaffinity="0"/>
      <geom name="{name}_v_glass" type="cylinder" size="{r - 0.008:.3f} {hz - 0.036:.3f}" pos="0 0 {hz:.3f}"
            material="warp_glass" contype="0" conaffinity="0"/>
      <!-- Twin singularities inside glass cylinder: deep black-violet (lower) & radiant gold-white (upper) -->
      <geom name="{name}_v_sing_lo" type="sphere" size="0.038" pos="0 0 0.086"
            material="warp_violet_glow" contype="0" conaffinity="0"/>
      <geom name="{name}_v_sing_hi" type="sphere" size="0.036" pos="0 0 0.166"
            material="warp_white_glow" contype="0" conaffinity="0"/>
      <!-- 3 vertical bronze cage struts -->
      <geom name="{name}_v_strut_0" type="cylinder" size="0.007 {hz - 0.018:.3f}" pos="{r - 0.003:.3f} 0 {hz:.3f}"
            material="nomai_bronze" contype="0" conaffinity="0"/>
      <geom name="{name}_v_strut_1" type="cylinder" size="0.007 {hz - 0.018:.3f}" pos="{-(r - 0.003)*0.5:.3f} {(r - 0.003)*0.866:.3f} {hz:.3f}"
            material="nomai_bronze" contype="0" conaffinity="0"/>
      <geom name="{name}_v_strut_2" type="cylinder" size="0.007 {hz - 0.018:.3f}" pos="{-(r - 0.003)*0.5:.3f} {-(r - 0.003)*0.866:.3f} {hz:.3f}"
            material="nomai_bronze" contype="0" conaffinity="0"/>
      {helix_xml}
      <!-- Top high-friction gold grip collar bar -->
      <geom name="{name}_v_handle" type="box" size="0.062 0.017 0.018" pos="0 0 {WARP_CORE_HANDLE_Z:.3f}"
            material="nomai_gold_grip" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 {WARP_CORE_HANDLE_Z:.3f}" size="0.008" rgba="0.8 0.3 1 0"/>
    </body>"""


def _build_pedestal_socket_xml(name: str, pos: list[float]) -> str:
    """Spring-Loaded Nomai Pedestal Socket with real 760 N/m vertical spring slide joint.

    Physics calibration (mass_plate = 0.36 kg, springref = -0.0052 m, stiffness = 760 N/m, damping = 50):
      - Unloaded (0.0 kg): preload 3.95 N > 3.53 N plate weight -> sits at 0.000 m (0.0 mm).
      - Light load (0.7 kg): settles at 8.5 mm (< 18 mm -> DOES NOT trigger).
      - Threshold (1.50 kg): settles at 18.8 mm (>= 18 mm -> triggers).
      - Projection Stone (1.90 kg): settles at 24.0 mm (>= 18 mm -> latches cleanly with 6.0 mm margin).
    """
    sx, sy = float(pos[0]), float(pos[1])
    return f"""
    <!-- Spring-Loaded Nomai Pedestal Socket: {name} -->
    <body name="{name}_base" pos="{sx:.3f} {sy:.3f} 0">
      <geom name="{name}_collar_c" type="cylinder" size="{SOCKET_BASE_RADIUS:.3f} 0.022" pos="0 0 0.022"
            group="3" friction="0.9 0.01 0.001"/>
      <geom name="{name}_collar_v" type="cylinder" size="{SOCKET_BASE_RADIUS:.3f} 0.022" pos="0 0 0.022"
            material="nomai_obsidian" contype="0" conaffinity="0"/>
      <geom name="{name}_bevel_v" type="cylinder" size="{SOCKET_PAD_RADIUS + 0.036:.3f} 0.012" pos="0 0 0.044"
            material="nomai_bronze" contype="0" conaffinity="0"/>
      <!-- Live glowing crystal status halo (Amber -> Nomai Cyan when compressed >= 18 mm) -->
      <geom name="{name}_status_ring" type="cylinder" size="{SOCKET_BASE_RADIUS + 0.008:.3f} 0.009" pos="0 0 0.034"
            material="led_amber" contype="0" conaffinity="0"/>

      <!-- Real spring-loaded Nomai socket plate (top surface z = 0.084 m unloaded, 0.060 m seated) -->
      <body name="{name}_plate" pos="0 0 0.068">
        <joint name="{name}_slide" type="slide" axis="0 0 -1" range="0.0 0.032"
               stiffness="760" damping="50" springref="-0.0052" armature="0.05"/>
        <inertial pos="0 0 0" mass="0.36" diaginertia="0.004 0.004 0.006"/>
        <geom name="{name}_pad_c" type="cylinder" size="{SOCKET_PAD_RADIUS:.3f} 0.016" pos="0 0 0"
              group="3" friction="1.15 0.02 0.002" solref="0.006 1.2"/>
        <geom name="{name}_pad_v" type="cylinder" size="{SOCKET_PAD_RADIUS:.3f} 0.016" pos="0 0 0"
              material="nomai_sandstone_hi" contype="0" conaffinity="0"/>
        <geom name="{name}_pad_inlay_v" type="cylinder" size="{SOCKET_PAD_RADIUS - 0.036:.3f} 0.003" pos="0 0 0.015"
              material="nomai_gold" contype="0" conaffinity="0"/>
        <site name="{name}_pad_top" pos="0 0 0.016" size="0.008" rgba="0.1 0.9 1 0"/>
      </body>
    </body>"""


def _build_orb_lever_xml(layout: dict) -> str:
    """Hinged Nomai Orb-Track Lever with friction detent and glowing Nomai gravity orb."""
    lx, ly = layout["orb_lever"]["pos"]
    sdir = float(layout["orb_lever"]["swing_dir"])
    axis_x = -1.0 if sdir > 0 else 1.0
    return f"""
    <!-- Hinged Nomai Orb-Track Lever Console -->
    <body name="orb_lever_console" pos="{lx:.3f} {ly:.3f} 0">
      <geom name="lever_base_c" type="box" size="{LEVER_CONSOLE_HALF:.3f} {LEVER_CONSOLE_HALF:.3f} {LEVER_BASE_Z*0.5:.3f}"
            pos="0 0 {LEVER_BASE_Z*0.5:.3f}" group="3"/>
      <geom name="lever_base_v" type="box" size="{LEVER_CONSOLE_HALF:.3f} {LEVER_CONSOLE_HALF:.3f} {LEVER_BASE_Z*0.5:.3f}"
            pos="0 0 {LEVER_BASE_Z*0.5:.3f}" material="nomai_sandstone_hi" contype="0" conaffinity="0"/>
      <geom name="lever_cap_v" type="box" size="{LEVER_CONSOLE_HALF + 0.016:.3f} {LEVER_CONSOLE_HALF + 0.016:.3f} 0.024"
            pos="0 0 {LEVER_BASE_Z - 0.012:.3f}" material="nomai_obsidian" contype="0" conaffinity="0"/>
      <geom name="lever_status_ring" type="box" size="{LEVER_CONSOLE_HALF + 0.020:.3f} {LEVER_CONSOLE_HALF + 0.020:.3f} 0.018"
            pos="0 0 {LEVER_BASE_Z - 0.056:.3f}" material="led_amber" contype="0" conaffinity="0"/>

      <!-- Real hinged Nomai Orb-Track lever arm: frictionloss=0.80 holds it visibly tilted past 45 deg -->
      <body name="orb_lever_arm" pos="0 0 {LEVER_BASE_Z + 0.02:.3f}">
        <joint name="orb_lever_hinge" type="hinge" axis="{axis_x:.1f} 0 0"
               range="-0.06 1.38" damping="0.52" frictionloss="0.80"/>
        <inertial pos="0 0 {LEVER_LEN*0.55:.3f}" mass="0.24" diaginertia="0.003 0.003 0.001"/>
        <geom name="lever_shaft_v" type="cylinder" size="0.016 {LEVER_LEN*0.5:.3f}" pos="0 0 {LEVER_LEN*0.5:.3f}"
              material="nomai_gold" contype="0" conaffinity="0"/>
        <!-- Glowing Nomai Orb crystal + 32 mm gold pinch lug -->
        <geom name="lever_lug_c" type="box" size="0.048 0.016 0.022" pos="0 0 {LEVER_LEN:.3f}"
              group="3" friction="2.2 0.02 0.002" condim="4" solref="0.004 1"/>
        <geom name="lever_lug_v" type="box" size="0.052 0.016 0.020" pos="0 0 {LEVER_LEN:.3f}"
              material="nomai_gold" contype="0" conaffinity="0"/>
        <geom name="lever_orb_v" type="sphere" size="0.030" pos="0 0 {LEVER_LEN + 0.034:.3f}"
              material="led_cyan" contype="0" conaffinity="0"/>
        <site name="orb_lever_tip" pos="0 0 {LEVER_LEN:.3f}" size="0.008" rgba="0.2 0.9 1 0"/>
      </body>
    </body>"""


def _build_core_containment_chamber_xml(layout: dict) -> str:
    """Armored Ash Twin Core Containment Chamber with Split Sliding Shutter Leaves (West-facing)."""
    cx, cy = layout["core_chamber"]["pos"]
    ph = CHAMBER_PEDESTAL_HALF
    cz = CHAMBER_CRADLE_Z
    stroke = SHUTTER_STROKE_Y
    leaf_hy = 0.115
    return f"""
    <!-- Ash Twin Armored Core Containment Chamber (houses Fragile Advanced Warp Core) -->
    <body name="core_containment_chamber" pos="{cx:.3f} {cy:.3f} 0">
      <!-- Golden-obsidian base pedestal cradle (top surface z = {cz:.2f} m) -->
      <geom name="chamber_ped_c" type="box" size="{ph:.3f} {ph:.3f} {cz*0.5:.3f}" pos="0 0 {cz*0.5:.3f}"
            group="3" friction="1.10 0.02 0.002" solref="0.008 1.2"/>
      <geom name="chamber_ped_v" type="box" size="{ph:.3f} {ph:.3f} {cz*0.5:.3f}" pos="0 0 {cz*0.5:.3f}"
            material="nomai_obsidian" contype="0" conaffinity="0"/>
      <geom name="chamber_cradle_ring_v" type="cylinder" size="0.11 0.008" pos="0 0 {cz - 0.002:.3f}"
            material="nomai_gold" contype="0" conaffinity="0"/>

      <!-- Rear East bronze armor backing & side guide pillars (open West front when shutters retract) -->
      <geom name="chamber_back_c" type="box" size="0.024 {ph:.3f} 0.44" pos="{ph + 0.02:.3f} 0 0.62" group="3"/>
      <geom name="chamber_back_v" type="box" size="0.026 {ph + 0.02:.3f} 0.48" pos="{ph + 0.02:.3f} 0 0.64"
            material="nomai_obsidian" contype="0" conaffinity="0"/>
      <geom name="chamber_pillar_ne_v" type="box" size="0.030 0.030 0.56" pos="{ph + 0.01:.3f} {ph + 0.01:.3f} 0.56"
            material="nomai_gold" contype="0" conaffinity="0"/>
      <geom name="chamber_pillar_se_v" type="box" size="0.030 0.030 0.56" pos="{ph + 0.01:.3f} {-ph - 0.01:.3f} 0.56"
            material="nomai_gold" contype="0" conaffinity="0"/>

      <!-- Overhead Nomai Containment Halo Ring at z = 1.12 m (ample headroom above Panda elbow!) -->
      <geom name="chamber_crown_v" type="cylinder" size="{ph + 0.05:.3f} 0.042" pos="0 0 1.14"
            material="nomai_obsidian" contype="0" conaffinity="0"/>
      <geom name="chamber_status_ring" type="cylinder" size="{ph + 0.058:.3f} 0.022" pos="0 0 1.09"
            material="led_amber" contype="0" conaffinity="0"/>

      <!-- Split Armored Core Containment Shutter — North Leaf (slides +Y along real MuJoCo slide joint) -->
      <body name="shutter_north_leaf" pos="{-ph + 0.02:.3f} {leaf_hy + 0.004:.3f} 0.54">
        <joint name="shutter_n_slide" type="slide" axis="0 1 0" range="0.0 {stroke + 0.03:.3f}" damping="18"/>
        <inertial pos="0 0 0" mass="4.0" diaginertia="0.18 0.18 0.18"/>
        <geom name="shutter_n_c" type="box" size="0.022 {leaf_hy:.3f} 0.36" group="3"/>
        <geom name="shutter_n_armor_v" type="box" size="0.025 0.036 0.36" pos="0 {-leaf_hy + 0.038:.3f} 0"
              material="nomai_bronze" contype="0" conaffinity="0"/>
        <geom name="shutter_n_glass_v" type="box" size="0.015 {leaf_hy - 0.040:.3f} 0.32" pos="0 0.038 0"
              material="shutter_amethyst_glass" contype="0" conaffinity="0"/>
        <geom name="shutter_n_led" type="box" size="0.026 0.006 0.32" pos="0 {-leaf_hy - 0.003:.3f} 0"
              material="led_amber" contype="0" conaffinity="0"/>
      </body>

      <!-- Split Armored Core Containment Shutter — South Leaf (slides -Y along real MuJoCo slide joint) -->
      <body name="shutter_south_leaf" pos="{-ph + 0.02:.3f} {-leaf_hy - 0.004:.3f} 0.54">
        <joint name="shutter_s_slide" type="slide" axis="0 -1 0" range="0.0 {stroke + 0.03:.3f}" damping="18"/>
        <inertial pos="0 0 0" mass="4.0" diaginertia="0.18 0.18 0.18"/>
        <geom name="shutter_s_c" type="box" size="0.022 {leaf_hy:.3f} 0.36" group="3"/>
        <geom name="shutter_s_armor_v" type="box" size="0.025 0.036 0.36" pos="0 {leaf_hy - 0.038:.3f} 0"
              material="nomai_bronze" contype="0" conaffinity="0"/>
        <geom name="shutter_s_glass_v" type="box" size="0.015 {leaf_hy - 0.040:.3f} 0.32" pos="0 -0.038 0"
              material="shutter_amethyst_glass" contype="0" conaffinity="0"/>
        <geom name="shutter_s_led" type="box" size="0.026 0.006 0.32" pos="0 {leaf_hy + 0.003:.3f} 0"
              material="led_amber" contype="0" conaffinity="0"/>
      </body>
    </body>"""


def _build_thermal_pulse_corridor_xml(layout: dict) -> str:
    """Central Ash Twin Bulkhead Archway + Sweeping Sand-Column / Solar-Flare Thermal Pulse."""
    px = float(layout["thermal_pulse"]["x"])
    py = float(layout["thermal_pulse"]["y_center"])
    ahy = ARCH_HALF_OPENING_Y
    hy = CHAMBER_HALF_Y
    wh = WALL_HEIGHT

    n_y0, n_y1 = py + ahy, hy
    s_y0, s_y1 = -hy, py - ahy
    n_yc, n_hy = 0.5 * (n_y0 + n_y1), 0.5 * (n_y1 - n_y0)
    s_yc, s_hy = 0.5 * (s_y0 + s_y1), 0.5 * (s_y1 - s_y0)

    bhx = PULSE_BAR_HALF_X
    bhy = PULSE_BAR_HALF_Y
    stroke = PULSE_BAR_STROKE_Y
    n_p0 = py + 0.02 + bhy
    s_p0 = py - 0.02 - bhy

    return f"""
    <!-- Central Ash Twin Sandstone Archway & Sweeping Sand-Column / Solar-Flare Thermal Pulse -->
    <body name="thermal_corridor" pos="{px:.3f} 0 0">
      <!-- North & South Ash Twin Bulkhead Walls (force transit through the central archway) -->
      <geom name="bulk_n_c" type="box" size="0.14 {n_hy:.3f} {wh*0.5:.3f}" pos="0 {n_yc:.3f} {wh*0.5:.3f}" group="3"/>
      <geom name="bulk_n_v" type="box" size="0.14 {n_hy:.3f} {wh*0.5:.3f}" pos="0 {n_yc:.3f} {wh*0.5:.3f}"
            material="mat_nomai_wall" contype="0" conaffinity="0"/>
      <geom name="bulk_s_c" type="box" size="0.14 {s_hy:.3f} {wh*0.5:.3f}" pos="0 {s_yc:.3f} {wh*0.5:.3f}" group="3"/>
      <geom name="bulk_s_v" type="box" size="0.14 {s_hy:.3f} 0.48" pos="0 {s_yc:.3f} 0.48"
            material="mat_nomai_wall" contype="0" conaffinity="0"/>
      <geom name="bulk_s_cap_v" type="box" size="0.16 {s_hy:.3f} 0.06" pos="0 {s_yc:.3f} 0.99"
            material="nomai_gold" contype="0" conaffinity="0"/>

      <!-- Overhead Nomai Solar-Conduit Arch Header & Twin Live Transit Crystal Beacons -->
      <geom name="pulse_arch_v" type="box" size="0.16 {ahy + 0.14:.3f} 0.14" pos="0 {py:.3f} 1.62"
            material="nomai_obsidian" contype="0" conaffinity="0"/>
      <geom name="pulse_arch_trim_v" type="box" size="0.17 {ahy + 0.10:.3f} 0.03" pos="0 {py:.3f} 1.49"
            material="nomai_gold" contype="0" conaffinity="0"/>
      <geom name="pulse_beacon_n" type="box" size="0.18 0.24 0.08" pos="0 {py + 0.78:.3f} 1.78"
            material="led_red_alert" contype="0" conaffinity="0"/>
      <geom name="pulse_beacon_s" type="box" size="0.18 0.24 0.08" pos="0 {py - 0.78:.3f} 1.78"
            material="led_red_alert" contype="0" conaffinity="0"/>

      <!-- North Sweeping Sand-Column / Solar-Flare Thermal Pulse Curtain (slides +Y) -->
      <body name="pulse_bar_north" pos="0 {n_p0:.3f} 0.58">
        <joint name="pulse_n_slide" type="slide" axis="0 1 0" range="0.0 {stroke + 0.15:.3f}" damping="28"/>
        <inertial pos="0 0 0" mass="14.0" diaginertia="1.2 1.2 1.2"/>
        <geom name="pulse_n_c" type="box" size="{bhx:.3f} {bhy:.3f} 0.52" group="3"/>
        <geom name="pulse_n_head_v" type="box" size="{bhx:.3f} 0.11 0.52" pos="0 {-bhy + 0.11:.3f} 0"
              material="mat_solar_pulse" contype="0" conaffinity="0"/>
        <geom name="pulse_n_curtain_v" type="box" size="0.065 {bhy - 0.10:.3f} 0.48" pos="0 0.09 0"
              material="solar_flare_plasma" contype="0" conaffinity="0"/>
        <geom name="pulse_n_cap_v" type="box" size="{bhx + 0.01:.3f} {bhy:.3f} 0.04" pos="0 0 0.54"
              material="nomai_bronze" contype="0" conaffinity="0"/>
      </body>

      <!-- South Sweeping Sand-Column / Solar-Flare Thermal Pulse Curtain (slides -Y) -->
      <body name="pulse_bar_south" pos="0 {s_p0:.3f} 0.58">
        <joint name="pulse_s_slide" type="slide" axis="0 -1 0" range="0.0 {stroke + 0.15:.3f}" damping="28"/>
        <inertial pos="0 0 0" mass="14.0" diaginertia="1.2 1.2 1.2"/>
        <geom name="pulse_s_c" type="box" size="{bhx:.3f} {bhy:.3f} 0.52" group="3"/>
        <geom name="pulse_s_head_v" type="box" size="{bhx:.3f} 0.11 0.52" pos="0 {bhy - 0.11:.3f} 0"
              material="mat_solar_pulse" contype="0" conaffinity="0"/>
        <geom name="pulse_s_curtain_v" type="box" size="0.065 {bhy - 0.10:.3f} 0.48" pos="0 -0.09 0"
              material="solar_flare_plasma" contype="0" conaffinity="0"/>
        <geom name="pulse_s_cap_v" type="box" size="{bhx + 0.01:.3f} {bhy:.3f} 0.04" pos="0 0 0.54"
              material="nomai_bronze" contype="0" conaffinity="0"/>
      </body>
    </body>"""


def _build_vessel_socket_and_gate_xml(layout: dict) -> str:
    """East Vessel Docking Platform: physical recessed Vessel Warp Socket + Star-Gate Warp Iris."""
    vx, vy = layout["vessel_socket"]["pos"]
    ph = VESSEL_PEDESTAL_HALF
    fz = VESSEL_SOCKET_FLOOR_Z
    rz = VESSEL_SOCKET_RIM_Z
    ih = VESSEL_SOCKET_INNER_HALF
    rim_h = 0.5 * (rz - fz)
    rim_z = fz + rim_h
    rim_t = 0.5 * (ph - ih)
    rim_off = ih + rim_t

    gx, gy = layout["vessel_gate"]["pos"]
    stroke = WARP_IRIS_STROKE_Y

    return f"""
    <!-- Physical Recessed Vessel Warp Socket Console (East Vessel Platform) -->
    <body name="vessel_warp_socket" pos="{vx:.3f} {vy:.3f} 0">
      <!-- Solid pedestal floor slab (socket well floor top at z = {fz:.3f} m) -->
      <geom name="vessel_floor_c" type="box" size="{ph:.3f} {ph:.3f} {fz*0.5:.3f}" pos="0 0 {fz*0.5:.3f}"
            group="3" friction="1.15 0.02 0.002" solref="0.010 1.2"/>
      <geom name="vessel_floor_v" type="box" size="{ph:.3f} {ph:.3f} {fz*0.5:.3f}" pos="0 0 {fz*0.5:.3f}"
            material="nomai_obsidian" contype="0" conaffinity="0"/>
      <!-- Glowing violet inner target well disc -->
      <geom name="vessel_well_pad_v" type="cylinder" size="{ih - 0.006:.3f} 0.003" pos="0 0 {fz + 0.001:.3f}"
            material="warp_violet_glow" contype="0" conaffinity="0"/>

      <!-- 4 physical beveled containment rim walls forming the recessed {ih*2000:.0f} mm x {ih*2000:.0f} mm socket well -->
      <geom name="vessel_rim_n_c" type="box" size="{ph:.3f} {rim_t:.3f} {rim_h:.3f}" pos="0 {rim_off:.3f} {rim_z:.3f}" group="3"/>
      <geom name="vessel_rim_s_c" type="box" size="{ph:.3f} {rim_t:.3f} {rim_h:.3f}" pos="0 {-rim_off:.3f} {rim_z:.3f}" group="3"/>
      <geom name="vessel_rim_e_c" type="box" size="{rim_t:.3f} {ih:.3f} {rim_h:.3f}" pos="{rim_off:.3f} 0 {rim_z:.3f}" group="3"/>
      <geom name="vessel_rim_w_c" type="box" size="{rim_t:.3f} {ih:.3f} {rim_h:.3f}" pos="{-rim_off:.3f} 0 {rim_z:.3f}" group="3"/>

      <geom name="vessel_rim_n_v" type="box" size="{ph:.3f} {rim_t:.3f} {rim_h:.3f}" pos="0 {rim_off:.3f} {rim_z:.3f}" material="nomai_gold" contype="0" conaffinity="0"/>
      <geom name="vessel_rim_s_v" type="box" size="{ph:.3f} {rim_t:.3f} {rim_h:.3f}" pos="0 {-rim_off:.3f} {rim_z:.3f}" material="nomai_gold" contype="0" conaffinity="0"/>
      <geom name="vessel_rim_e_v" type="box" size="{rim_t:.3f} {ih:.3f} {rim_h:.3f}" pos="{rim_off:.3f} 0 {rim_z:.3f}" material="nomai_gold" contype="0" conaffinity="0"/>
      <geom name="vessel_rim_w_v" type="box" size="{rim_t:.3f} {ih:.3f} {rim_h:.3f}" pos="{-rim_off:.3f} 0 {rim_z:.3f}" material="nomai_gold" contype="0" conaffinity="0"/>

      <!-- Live Vessel Socket Crystal Halo (flips Amber -> Radiant Violet-Cyan when Warp Core seats) -->
      <geom name="vessel_status_ring" type="box" size="{ph + 0.012:.3f} {ph + 0.012:.3f} 0.016" pos="0 0 {fz - 0.025:.3f}"
            material="led_amber" contype="0" conaffinity="0"/>
      <site name="vessel_socket_floor" pos="0 0 {fz:.3f}" size="0.008" rgba="0.7 0.2 1 0"/>
    </body>

    <!-- East Wall Nomai Vessel Star-Gate / Eye Warp Aperture -->
    <body name="vessel_star_gate" pos="{gx:.3f} {gy:.3f} 0">
      <geom name="stargate_backdrop_v" type="box" size="0.02 0.72 0.72" pos="0.02 0 1.12"
            material="mat_eye_emblem" contype="0" conaffinity="0"/>
      <geom name="stargate_frame_n_v" type="box" size="0.08 0.36 0.92" pos="-0.04 1.04 1.12"
            material="nomai_obsidian" contype="0" conaffinity="0"/>
      <geom name="stargate_frame_s_v" type="box" size="0.08 0.36 0.92" pos="-0.04 -1.04 1.12"
            material="nomai_obsidian" contype="0" conaffinity="0"/>
      <geom name="stargate_frame_t_v" type="box" size="0.10 1.40 0.20" pos="-0.04 0 1.96"
            material="nomai_obsidian" contype="0" conaffinity="0"/>
      <!-- 3 live header status crystals left-to-right from main_cam: STONES | LEVER | WARP CORE -->
      <geom name="vessel_lamp_stones" type="box" size="0.05 0.16 0.06" pos="-0.11  0.42 1.96" material="led_amber" contype="0" conaffinity="0"/>
      <geom name="vessel_lamp_lever" type="box" size="0.05 0.16 0.06" pos="-0.11  0.00 1.96" material="led_amber" contype="0" conaffinity="0"/>
      <geom name="vessel_lamp_core" type="box" size="0.05 0.16 0.06" pos="-0.11 -0.42 1.96" material="led_amber" contype="0" conaffinity="0"/>

      <!-- Twin sliding Vessel Iris Plates (open dramatically when Warp Core seats upright!) -->
      <body name="warp_iris_north" pos="-0.01 0.34 1.12">
        <joint name="warp_iris_n_slide" type="slide" axis="0 1 0" range="0.0 {stroke + 0.04:.3f}" damping="16"/>
        <inertial pos="0 0 0" mass="5.0" diaginertia="0.3 0.3 0.3"/>
        <geom name="iris_n_v" type="box" size="0.026 0.34 0.70" material="nomai_bronze" contype="0" conaffinity="0"/>
        <geom name="iris_n_trim_v" type="box" size="0.032 0.04 0.68" pos="0 -0.29 0" material="nomai_gold" contype="0" conaffinity="0"/>
      </body>
      <body name="warp_iris_south" pos="-0.01 -0.34 1.12">
        <joint name="warp_iris_s_slide" type="slide" axis="0 -1 0" range="0.0 {stroke + 0.04:.3f}" damping="16"/>
        <inertial pos="0 0 0" mass="5.0" diaginertia="0.3 0.3 0.3"/>
        <geom name="iris_s_v" type="box" size="0.026 0.34 0.70" material="nomai_bronze" contype="0" conaffinity="0"/>
        <geom name="iris_s_trim_v" type="box" size="0.032 0.04 0.68" pos="0 0.29 0" material="nomai_gold" contype="0" conaffinity="0"/>
      </body>
    </body>"""


def build_model(layout: dict) -> mujoco.MjModel:
    """Assemble and compile the complete MuJoCo 4.2.0 Outer Wilds Ash Twin Project MjModel."""
    panda = _load_panda_sections()
    assets = dict(_load_panda_assets())
    assets.update(_get_static_textures())
    assets["tex_chamber_floor.png"] = _make_chamber_floor_png(layout)

    hx, hy = CHAMBER_HALF_X, CHAMBER_HALF_Y
    wt = WALL_THICKNESS
    wh = WALL_HEIGHT
    lx_off = 1.6 * math.sin(float(layout["light_azimuth"]))

    # Elevated 3/4 view covering West Ash Twin Vault, Central Thermal Pulse Arch, & East Vessel Platform
    cam_pos = (0.05, -5.92, 4.78)
    cam_tgt = (0.05, 0.26, 0.44)
    cam_xyaxes = _camera_xyaxes(cam_pos, cam_tgt)

    stones_xml = "\n".join(_build_projection_stone_xml(s) for s in layout["stones"])
    warp_core_xml = _build_warp_core_xml(layout["warp_core"])
    sock1_xml = _build_pedestal_socket_xml("socket_1", layout["socket_1"]["pos"])
    sock2_xml = _build_pedestal_socket_xml("socket_2", layout["socket_2"]["pos"])
    lever_xml = _build_orb_lever_xml(layout)
    chamber_xml = _build_core_containment_chamber_xml(layout)
    pulse_xml = _build_thermal_pulse_corridor_xml(layout)
    vessel_xml = _build_vessel_socket_and_gate_xml(layout)

    # North wall Supernova & Ash Twin Schematic Mural (West) + Cosmic Window (East)
    mural_x = -2.45
    obs_x = 2.75

    xml = f"""<mujoco model="outer_wilds_ash_twin_warp_core">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.002" integrator="implicitfast" gravity="0 0 -9.81" cone="pyramidal" iterations="80" noslip_iterations="4"/>
  <size memory="64M"/>

  <visual>
    <global offwidth="1280" offheight="720"/>
    <quality shadowsize="2048"/>
    <headlight diffuse="0.34 0.34 0.38" ambient="0.22 0.21 0.24" specular="0.18 0.18 0.20"/>
    <map znear="0.004" zfar="50" fogstart="20" fogend="40"/>
  </visual>

  <default>
    {panda["default"]}
  </default>

  <asset>
    {panda["asset"]}
    <texture name="tex_sky" type="skybox" builtin="gradient" rgb1="0.18 0.12 0.20" rgb2="0.05 0.04 0.09" width="128" height="128"/>
    <texture name="tex_floor" type="2d" file="tex_chamber_floor.png"/>
    <texture name="tex_wall" type="2d" file="tex_nomai_wall.png"/>
    <texture name="tex_stone_cyan" type="2d" file="tex_stone_cyan.png"/>
    <texture name="tex_stone_gold" type="2d" file="tex_stone_gold.png"/>
    <texture name="tex_solar_pulse" type="2d" file="tex_solar_pulse.png"/>
    <texture name="tex_mural" type="2d" file="tex_supernova_mural.png"/>
    <texture name="tex_eye" type="2d" file="tex_eye_emblem.png"/>
    <texture name="tex_starfield" type="2d" file="tex_starfield.png"/>

    <material name="mat_floor" texture="tex_floor" texrepeat="1 1" specular="0.12" shininess="0.16" reflectance="0.015"/>
    <material name="mat_nomai_wall" texture="tex_wall" texrepeat="4 2" specular="0.12" shininess="0.14"/>
    <material name="mat_stone_cyan" texture="tex_stone_cyan" texrepeat="1 1" specular="0.26" shininess="0.30"/>
    <material name="mat_stone_gold" texture="tex_stone_gold" texrepeat="1 1" specular="0.26" shininess="0.30"/>
    <material name="mat_solar_pulse" texture="tex_solar_pulse" texrepeat="1 2" specular="0.24" shininess="0.28"/>
    <material name="mat_supernova_mural" texture="tex_mural" texrepeat="1 1" specular="0.10" shininess="0.12"/>
    <material name="mat_eye_emblem" texture="tex_eye" texrepeat="1 1" emission="0.45" specular="0.20"/>
    <material name="mat_starfield" texture="tex_starfield" texrepeat="1 1" emission="0.35" specular="0.15"/>

    <!-- Core Nomai & Expedition Rover Materials -->
    <material name="nomai_sandstone_hi" rgba="0.76 0.64 0.48 1" specular="0.18" shininess="0.20"/>
    <material name="nomai_obsidian" rgba="0.18 0.17 0.23 1" specular="0.36" shininess="0.42"/>
    <material name="nomai_bronze" rgba="0.54 0.40 0.24 1" specular="0.42" shininess="0.48"/>
    <material name="nomai_gold" rgba="0.86 0.68 0.28 1" specular="0.48" shininess="0.55"/>
    <material name="nomai_gold_glow" rgba="0.96 0.80 0.34 1" emission="0.52" specular="0.40"/>
    <material name="nomai_gold_grip" rgba="0.90 0.72 0.26 1" specular="0.30" shininess="0.35"/>
    <material name="nomai_cyan_grip" rgba="0.16 0.80 0.92 1" specular="0.28" shininess="0.34"/>
    <material name="rover_white" rgba="0.90 0.91 0.93 1" specular="0.22" shininess="0.26"/>
    <material name="rover_rubber" rgba="0.14 0.15 0.18 1" specular="0.06" shininess="0.08"/>

    <!-- Warp Core, Glass & Solar Plasma Materials -->
    <material name="warp_glass" rgba="0.58 0.36 0.92 0.36" specular="0.65" shininess="0.75"/>
    <material name="warp_violet_glow" rgba="0.66 0.24 0.98 1" emission="0.78" specular="0.35"/>
    <material name="warp_white_glow" rgba="0.98 0.94 0.82 1" emission="0.92" specular="0.30"/>
    <material name="shutter_amethyst_glass" rgba="0.52 0.34 0.86 0.40" specular="0.60" shininess="0.70"/>
    <material name="solar_flare_plasma" rgba="0.98 0.44 0.10 0.58" emission="0.64" specular="0.28"/>
    <material name="obs_window_glass" rgba="0.14 0.10 0.22 0.78" specular="0.55" shininess="0.65"/>

    <!-- Live Status Crystal Materials -->
    <material name="led_amber" rgba="0.94 0.54 0.14 1" emission="0.55"/>
    <material name="led_cyan" rgba="0.16 0.90 0.98 1" emission="0.75"/>
    <material name="led_violet" rgba="0.74 0.34 1.00 1" emission="0.82"/>
    <material name="led_red_alert" rgba="0.96 0.22 0.14 1" emission="0.78"/>
    <material name="led_green_safe" rgba="0.16 0.94 0.58 1" emission="0.75"/>
  </asset>

  <worldbody>
    <!-- Warm Ash Twin Golden Key + Cool Vessel Violet-Blue Fill (crisp depth, zero washout) -->
    <light name="key_ash_twin" pos="{-2.4 + lx_off:.2f} -1.8 6.2" dir="0.15 0.20 -1.0" diffuse="0.62 0.56 0.48" specular="0.20 0.18 0.16" castshadow="true"/>
    <light name="key_vessel" pos="{2.6 + lx_off:.2f} 1.4 5.8" dir="-0.15 -0.15 -1.0" diffuse="0.46 0.48 0.62" specular="0.18 0.18 0.22" castshadow="false"/>
    <light name="fill_south" pos="0.0 -4.8 4.4" dir="0.0 0.62 -0.78" diffuse="0.24 0.24 0.28" specular="0.06 0.06 0.08" castshadow="false"/>

    <camera name="main_cam" pos="{cam_pos[0]:.3f} {cam_pos[1]:.3f} {cam_pos[2]:.3f}" xyaxes="{cam_xyaxes}" fovy="46"/>

    <!-- Ash Twin & Vessel Floor Slab -->
    <geom name="floor_c" type="box" size="{hx:.3f} {hy:.3f} 0.05" pos="0 0 -0.05" group="3" friction="0.95 0.01 0.001"/>
    <geom name="floor_v" type="box" size="{hx:.3f} {hy:.3f} 0.05" pos="0 0 -0.05" material="mat_floor" contype="0" conaffinity="0"/>

    <!-- 4 Perimeter Walls (South visual cut low for unobstructed elevated main_cam view) -->
    <geom name="wall_n_c" type="box" size="{hx + wt:.3f} {wt*0.5:.3f} {wh*0.5:.3f}" pos="0 {hy + wt*0.5:.3f} {wh*0.5:.3f}" group="3"/>
    <geom name="wall_n_v" type="box" size="{hx + wt:.3f} {wt*0.5:.3f} {wh*0.5:.3f}" pos="0 {hy + wt*0.5:.3f} {wh*0.5:.3f}" material="mat_nomai_wall" contype="0" conaffinity="0"/>
    <geom name="wall_s_c" type="box" size="{hx + wt:.3f} {wt*0.5:.3f} {wh*0.5:.3f}" pos="0 {-hy - wt*0.5:.3f} {wh*0.5:.3f}" group="3"/>
    <geom name="wall_s_v" type="box" size="{hx + wt:.3f} {wt*0.5:.3f} 0.14" pos="0 {-hy - wt*0.5:.3f} 0.14" material="nomai_obsidian" contype="0" conaffinity="0"/>
    <geom name="wall_w_c" type="box" size="{wt*0.5:.3f} {hy + wt:.3f} {wh*0.5:.3f}" pos="{-hx - wt*0.5:.3f} 0 {wh*0.5:.3f}" group="3"/>
    <geom name="wall_w_v" type="box" size="{wt*0.5:.3f} {hy + wt:.3f} {wh*0.5:.3f}" pos="{-hx - wt*0.5:.3f} 0 {wh*0.5:.3f}" material="mat_nomai_wall" contype="0" conaffinity="0"/>
    <geom name="wall_e_c" type="box" size="{wt*0.5:.3f} {hy + wt:.3f} {wh*0.5:.3f}" pos="{hx + wt*0.5:.3f} 0 {wh*0.5:.3f}" group="3"/>
    <geom name="wall_e_v" type="box" size="{wt*0.5:.3f} {hy + wt:.3f} {wh*0.5:.3f}" pos="{hx + wt*0.5:.3f} 0 {wh*0.5:.3f}" material="mat_nomai_wall" contype="0" conaffinity="0"/>

    <!-- North Wall Nomai Ash Twin Schematic Mural & East Vessel Cosmic Viewport -->
    <geom name="mural_frame_v" type="box" size="0.98 0.04 0.50" pos="{mural_x:.3f} {hy - 0.02:.3f} 1.56" material="nomai_gold" contype="0" conaffinity="0"/>
    <geom name="mural_art_v" type="box" size="0.92 0.05 0.44" pos="{mural_x:.3f} {hy - 0.03:.3f} 1.56" material="mat_supernova_mural" contype="0" conaffinity="0"/>
    <geom name="viewport_frame_v" type="box" size="1.06 0.05 0.50" pos="{obs_x:.3f} {hy - 0.02:.3f} 1.56" material="nomai_obsidian" contype="0" conaffinity="0"/>
    <geom name="viewport_starfield_v" type="box" size="0.98 0.06 0.44" pos="{obs_x:.3f} {hy - 0.03:.3f} 1.56" material="mat_starfield" contype="0" conaffinity="0"/>

    <!-- Physical Ash Twin & Vessel Mechanisms -->
    {sock1_xml}
    {sock2_xml}
    {lever_xml}
    {chamber_xml}
    {pulse_xml}
    {vessel_xml}

    <!-- Manipulable Objects: 2 Nomai Projection Stones (1.90 kg each) + Fragile Advanced Warp Core (1.45 kg) -->
    {stones_xml}
    {warp_core_xml}

    <!-- Mobile Franka Emika Panda on Wheeled Expedition Rover -->
    <body name="robot_base" pos="0 0 0">
      <joint name="base_x" type="slide" axis="1 0 0" damping="18" range="-4.55 4.55"/>
      <joint name="base_y" type="slide" axis="0 1 0" damping="18" range="-3.00 3.00"/>
      <joint name="base_yaw" type="hinge" axis="0 0 1" damping="10"/>
      <inertial pos="0 0 0.14" mass="42.0" diaginertia="1.8 1.8 2.4"/>
      <geom name="rover_chassis_c" type="box" size="0.24 0.24 0.105" pos="0 0 0.135" group="3"/>
      <geom name="rover_body_v" type="box" size="0.24 0.24 0.095" pos="0 0 0.145" material="rover_white" contype="0" conaffinity="0"/>
      <geom name="rover_trim_v" type="box" size="0.248 0.248 0.024" pos="0 0 0.195" material="nomai_gold" contype="0" conaffinity="0"/>
      <geom name="rover_front_led" type="box" size="0.014 0.14 0.022" pos="0.246 0 0.145" material="led_cyan" contype="0" conaffinity="0"/>
      <geom name="rover_deck_v" type="cylinder" size="0.16 0.012" pos="0.06 0 0.242" material="nomai_obsidian" contype="0" conaffinity="0"/>
      <!-- 4 Rover Wheels -->
      <geom name="wheel_fl_v" type="cylinder" size="0.055 0.026" pos=" 0.18  0.24 0.055" euler="1.5708 0 0" material="rover_rubber" contype="0" conaffinity="0"/>
      <geom name="wheel_fr_v" type="cylinder" size="0.055 0.026" pos=" 0.18 -0.24 0.055" euler="1.5708 0 0" material="rover_rubber" contype="0" conaffinity="0"/>
      <geom name="wheel_rl_v" type="cylinder" size="0.055 0.026" pos="-0.18  0.24 0.055" euler="1.5708 0 0" material="rover_rubber" contype="0" conaffinity="0"/>
      <geom name="wheel_rr_v" type="cylinder" size="0.055 0.026" pos="-0.18 -0.24 0.055" euler="1.5708 0 0" material="rover_rubber" contype="0" conaffinity="0"/>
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
    <!-- Planar Wheeled Mobile Base Velocity Actuators -->
    <velocity name="act_base_x" joint="base_x" kv="240" forcerange="-450 450"/>
    <velocity name="act_base_y" joint="base_y" kv="240" forcerange="-450 450"/>
    <velocity name="act_base_yaw" joint="base_yaw" kv="110" forcerange="-180 180"/>

    <!-- Split Armored Core Containment Shutter Actuators -->
    <position name="act_shutter_n" joint="shutter_n_slide" kp="360" kv="54" forcerange="-280 280" ctrlrange="0 {SHUTTER_STROKE_Y + 0.03:.3f}"/>
    <position name="act_shutter_s" joint="shutter_s_slide" kp="360" kv="54" forcerange="-280 280" ctrlrange="0 {SHUTTER_STROKE_Y + 0.03:.3f}"/>

    <!-- Sweeping Sand-Column / Solar-Flare Thermal Pulse Actuators -->
    <position name="act_pulse_n" joint="pulse_n_slide" kp="650" kv="95" forcerange="-550 550" ctrlrange="0 {PULSE_BAR_STROKE_Y + 0.15:.3f}"/>
    <position name="act_pulse_s" joint="pulse_s_slide" kp="650" kv="95" forcerange="-550 550" ctrlrange="0 {PULSE_BAR_STROKE_Y + 0.15:.3f}"/>

    <!-- East Wall Vessel Star-Gate Iris Actuators -->
    <position name="act_iris_n" joint="warp_iris_n_slide" kp="320" kv="50" forcerange="-240 240" ctrlrange="0 {WARP_IRIS_STROKE_Y + 0.04:.3f}"/>
    <position name="act_iris_s" joint="warp_iris_s_slide" kp="320" kv="50" forcerange="-240 240" ctrlrange="0 {WARP_IRIS_STROKE_Y + 0.04:.3f}"/>
  </actuator>

  <contact>
    {panda["contact"]}
    <exclude body1="robot_base" body2="link0"/>
    <exclude body1="robot_base" body2="link1"/>
    <exclude body1="socket_1_base" body2="socket_1_plate"/>
    <exclude body1="socket_2_base" body2="socket_2_plate"/>
    <exclude body1="orb_lever_console" body2="orb_lever_arm"/>
    <exclude body1="core_containment_chamber" body2="shutter_north_leaf"/>
    <exclude body1="core_containment_chamber" body2="shutter_south_leaf"/>
    <exclude body1="thermal_corridor" body2="pulse_bar_north"/>
    <exclude body1="thermal_corridor" body2="pulse_bar_south"/>
    <exclude body1="vessel_star_gate" body2="warp_iris_north"/>
    <exclude body1="vessel_star_gate" body2="warp_iris_south"/>
  </contact>
</mujoco>
"""
    return mujoco.MjModel.from_xml_string(xml, assets=assets)
