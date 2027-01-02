"""Aperture Science Test Chamber MuJoCo 4.2.0 MJCF scene builder for Portal.

Loads the real Franka Emika Panda from `env/panda/{panda.xml,panda_assets.zip}`
and synthesizes clean, original Aperture Science procedural textures in memory
with Pillow (zero game assets, zero external downloads). Imported lazily inside
`env/sim.py` so pure-Python CI tests need no simulator.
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
    BUTTON_BASE_RADIUS,
    BUTTON_PAD_RADIUS,
    CHAMBER_HALF_X,
    CHAMBER_HALF_Y,
    CUBE_HALF_XY,
    CUBE_HANDLE_Z,
    CUBE_HEIGHT,
    DROPPER_RAIL_STROKE_Y,
    DROPPER_RAIL_Z,
    DROPPER_TRAY_HALF,
    DROPPER_TRAY_Z,
    EXIT_DOOR_STROKE_X,
    GATE_HALF_OPENING_Y,
    GATE_STROKE_Y,
    HAZARD_BAR_HALF_X,
    HAZARD_BAR_HALF_Y,
    HAZARD_BAR_STROKE_Y,
    LEVER_BASE_Z,
    LEVER_CONSOLE_HALF,
    LEVER_LEN,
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
                base = pathlib.Path(info.filename).name
                assets[base] = zf.read(info.filename)
    _PANDA_ASSETS = assets
    return assets


def _make_storage_cube_face_png() -> bytes:
    """512x512 Aperture Weighted Storage Cube face (cool charcoal frame + cyan ring emblem)."""
    S = 512
    im = Image.new("RGB", (S, S), (118, 126, 136))
    draw = ImageDraw.Draw(im)
    # Recessed metallic panel bevels
    draw.rectangle([28, 28, S - 28, S - 28], fill=(154, 164, 174), outline=(72, 80, 90), width=10)
    # Corner armor brackets
    c = 96
    for x0, y0, x1, y1 in [
        (0, 0, c, c),
        (S - c, 0, S, c),
        (0, S - c, c, S),
        (S - c, S - c, S, S),
    ]:
        draw.rectangle([x0, y0, x1, y1], fill=(86, 94, 104), outline=(54, 60, 68), width=6)
    # Cross seams
    draw.line([(S // 2, 28), (S // 2, S - 28)], fill=(88, 96, 106), width=8)
    draw.line([(28, S // 2), (S - 28, S // 2)], fill=(88, 96, 106), width=8)
    # Center Aperture cyan ring badge
    cx = cy = S // 2
    draw.ellipse([cx - 108, cy - 108, cx + 108, cy + 108], fill=(64, 72, 82), outline=(44, 50, 58), width=8)
    draw.ellipse([cx - 84, cy - 84, cx + 84, cy + 84], fill=(42, 188, 232), outline=(182, 240, 255), width=6)
    draw.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=(74, 82, 92))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_companion_cube_face_png() -> bytes:
    """512x512 Aperture Weighted Companion Cube face (clean white frame + iconic pink heart emblem)."""
    S = 512
    im = Image.new("RGB", (S, S), (206, 212, 218))
    draw = ImageDraw.Draw(im)
    # Recessed inner light-gray plate with pink accent stripes
    draw.rectangle([30, 30, S - 30, S - 30], fill=(176, 182, 190), outline=(112, 118, 128), width=8)
    # Pink channel strips along midlines
    draw.rectangle([S // 2 - 14, 24, S // 2 + 14, S - 24], fill=(238, 124, 172))
    draw.rectangle([24, S // 2 - 14, S - 24, S // 2 + 14], fill=(238, 124, 172))
    # Clean off-white corner bumpers
    c = 98
    for x0, y0, x1, y1 in [
        (0, 0, c, c),
        (S - c, 0, S, c),
        (0, S - c, c, S),
        (S - c, S - c, S, S),
    ]:
        draw.rectangle([x0, y0, x1, y1], fill=(232, 236, 240), outline=(130, 138, 148), width=6)
    # Central white medallion + vivid pink heart
    cx = cy = S // 2
    draw.ellipse([cx - 110, cy - 110, cx + 110, cy + 110], fill=(236, 238, 242), outline=(118, 124, 134), width=8)
    # Parametric heart polygon
    pts = []
    for k in range(72):
        t = 2.0 * math.pi * k / 72.0
        hx = 16.0 * (math.sin(t) ** 3)
        hy = -(13.0 * math.cos(t) - 5.0 * math.cos(2.0 * t) - 2.0 * math.cos(3.0 * t) - math.cos(4.0 * t))
        pts.append((cx + hx * 4.2, cy + hy * 4.2 + 4.0))
    draw.polygon(pts, fill=(238, 88, 152), outline=(196, 48, 114))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_aperture_wall_png() -> bytes:
    """512x512 crisp Aperture Test Chamber modular concrete/composite wall panels."""
    S = 512
    im = Image.new("RGB", (S, S), (194, 200, 206))
    draw = ImageDraw.Draw(im)
    # 4x4 modular chamber tiles with subtle tone variation (mid-bright so white Panda pops!)
    step = S // 4
    tones = [
        (196, 202, 208),
        (188, 195, 202),
        (192, 198, 204),
        (184, 191, 198),
    ]
    for r in range(4):
        for c in range(4):
            x0, y0 = c * step, r * step
            col = tones[(r * 3 + c) % len(tones)]
            draw.rectangle([x0 + 3, y0 + 3, x0 + step - 3, y0 + step - 3], fill=col, outline=(138, 146, 156), width=3)
            # Subtle fastener dots in panel corners
            for fx, fy in ((x0 + 14, y0 + 14), (x0 + step - 14, y0 + 14), (x0 + 14, y0 + step - 14), (x0 + step - 14, y0 + step - 14)):
                draw.ellipse([fx - 3, fy - 3, fx + 3, fy + 3], fill=(116, 124, 134))
    # Lower dark architectural baseboard band
    draw.rectangle([0, int(S * 0.84), S, S], fill=(92, 100, 110))
    draw.rectangle([0, int(S * 0.81), S, int(S * 0.84)], fill=(58, 162, 212))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_hazard_stripe_png() -> bytes:
    """512x512 industrial orange-yellow & charcoal caution chevron texture for the Crusher Bar."""
    S = 512
    im = Image.new("RGB", (S, S), (236, 146, 28))
    draw = ImageDraw.Draw(im)
    w = 48
    for x in range(-S, 2 * S, w * 2):
        draw.polygon([(x, 0), (x + w, 0), (x + w - S, S), (x - S, S)], fill=(38, 42, 48))
    draw.rectangle([0, 0, S, 24], fill=(224, 72, 28))
    draw.rectangle([0, S - 24, S, S], fill=(224, 72, 28))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_signboard_png() -> bytes:
    """512x256 clean Aperture Test Chamber 04 wall pictogram signboard (original geometric PIL art)."""
    W, H = 512, 256
    im = Image.new("RGB", (W, H), (222, 228, 234))
    draw = ImageDraw.Draw(im)
    draw.rectangle([8, 8, W - 8, H - 8], outline=(52, 60, 70), width=8)
    # Left dark header bar with crisp stylized "04" geometric digits
    draw.rectangle([18, 18, 196, H - 18], fill=(44, 52, 62))
    # Digit "0"
    draw.rectangle([42, 54, 102, 200], outline=(232, 238, 244), width=16)
    # Digit "4"
    draw.line([(162, 54), (162, 200)], fill=(48, 192, 238), width=16)
    draw.line([(122, 54), (122, 134)], fill=(48, 192, 238), width=16)
    draw.line([(114, 134), (178, 134)], fill=(48, 192, 238), width=16)
    # Right side: 3 minimalist chamber mechanism pictograms (Cube->Button, Lever, Dual Lock)
    for idx, (bx, col) in enumerate([(220, (44, 178, 228)), (312, (238, 132, 34)), (404, (234, 86, 148))]):
        draw.rectangle([bx, 42, bx + 78, 146], fill=(240, 244, 248), outline=(74, 82, 92), width=4)
        if idx == 0:
            draw.rectangle([bx + 20, 62, bx + 58, 100], fill=col, outline=(46, 54, 64), width=3)
            draw.rectangle([bx + 12, 110, bx + 66, 128], fill=(214, 48, 48))
        elif idx == 1:
            draw.line([(bx + 39, 122), (bx + 58, 64)], fill=col, width=10)
            draw.ellipse([bx + 26, 114, bx + 52, 136], fill=(54, 62, 72))
        else:
            draw.ellipse([bx + 18, 60, bx + 60, 102], fill=col, outline=(52, 60, 70), width=3)
            draw.rectangle([bx + 14, 114, bx + 64, 130], fill=(44, 178, 228))
    # Bottom progress dots bar
    for k in range(6):
        dx = 226 + k * 44
        draw.rectangle([dx, 172, dx + 30, 214], fill=(44, 178, 228) if k % 2 == 0 else (238, 132, 34))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_chamber_floor_png(layout: dict) -> bytes:
    """2048x1360 Aperture Science test chamber floor with circuit indicator conduits & hazard lane.

    Baked into ONE single high-resolution floor texture -> zero coplanar floor decals,
    zero Z-fighting, crystal-clear visual affordances for every mechanism!
    """
    W, H = 2048, 1360
    im = Image.new("RGB", (W, H), (166, 174, 182))
    draw = ImageDraw.Draw(im)

    def wx(x: float) -> int:
        return int(round((x + CHAMBER_HALF_X) / (2.0 * CHAMBER_HALF_X) * W))

    def wy(y: float) -> int:
        return int(round((CHAMBER_HALF_Y - y) / (2.0 * CHAMBER_HALF_Y) * H))

    # 1. Clean Aperture modular concrete floor tiles (mid-cool gray so white Panda & pink/cyan cubes pop!)
    cols, rows = 24, 16
    tw, th = W / cols, H / rows
    for r in range(rows):
        for c in range(cols):
            x0, y0 = int(round(c * tw)), int(round(r * th))
            x1, y1 = int(round((c + 1) * tw)), int(round((r + 1) * th))
            # Slightly darker sleek slate tiles in East Containment Vault
            gx_px = wx(layout["gate"]["x"])
            in_east = (x0 + x1) // 2 > gx_px
            if in_east:
                col = (144, 154, 166) if (r + c) % 2 == 0 else (134, 144, 156)
            else:
                col = (170, 178, 186) if (r + c) % 2 == 0 else (158, 166, 174)
            draw.rectangle([x0, y0, x1, y1], fill=col, outline=(120, 128, 138), width=2)

    # 2. Central Hazard Sweep Corridor warning zone (high-contrast industrial amber/charcoal stripes)
    hx = float(layout["hazard"]["x"])
    hy = float(layout["hazard"]["y_center"])
    hz_x0, hz_x1 = wx(hx - 0.36), wx(hx + 0.36)
    hz_y0, hz_y1 = wy(min(CHAMBER_HALF_Y - 0.14, hy + 2.38)), wy(max(-CHAMBER_HALF_Y + 0.14, hy - 2.38))
    draw.rectangle([hz_x0, hz_y0, hz_x1, hz_y1], fill=(74, 64, 58))
    for sy in range(hz_y0 - 160, hz_y1 + 160, 48):
        pts = [(hz_x0, sy), (hz_x1, sy + 56), (hz_x1, sy + 80), (hz_x0, sy + 24)]
        draw.polygon(pts, fill=(196, 118, 34))
    # Clip stripe overhang cleanly by repainting border rails
    draw.rectangle([hz_x0 - 8, 0, hz_x1 + 8, hz_y0], fill=(164, 172, 180))
    draw.rectangle([hz_x0 - 8, hz_y1, hz_x1 + 8, H], fill=(164, 172, 180))
    draw.rectangle([hz_x0, hz_y0, hz_x1, hz_y1], outline=(232, 92, 32), width=8)
    # Safe corridor center transit arrows across doorway axis
    gy_px = wy(hy)
    draw.rectangle([wx(hx - 0.85), gy_px - 22, wx(layout["gate"]["x"] + 0.55), gy_px + 22], outline=(52, 186, 232), width=4)

    # 3. Aperture Circuit Floor Indicator Conduits (distinct dotted/dashed paths linking mechanisms!)
    def draw_conduit(pts_world: list[tuple[float, float]], color: tuple[int, int, int]) -> None:
        pts_px = [(wx(px), wy(py)) for px, py in pts_world]
        # Dark recessed conduit groove
        for a, b in zip(pts_px, pts_px[1:]):
            draw.line([a, b], fill=(64, 72, 82), width=18)
            # Crisp dashed aperture indicator dashes inside groove
            dist = math.hypot(b[0] - a[0], b[1] - a[1])
            n_dash = max(2, int(dist // 26))
            for k in range(n_dash):
                u0 = k / n_dash
                u1 = min(1.0, (k + 0.58) / n_dash)
                p0 = (a[0] + u0 * (b[0] - a[0]), a[1] + u0 * (b[1] - a[1]))
                p1 = (a[0] + u1 * (b[0] - a[0]), a[1] + u1 * (b[1] - a[1]))
                draw.line([p0, p1], fill=color, width=8)

    b1 = layout["button_1"]["pos"]
    b2 = layout["button_2"]["pos"]
    gx, gy = float(layout["gate"]["x"]), float(layout["gate"]["y"])
    ex, ey = layout["exit_door"]["pos"]
    lv = layout["lever"]["pos"]
    dr = layout["dropper"]["pos"]

    # Conduit A: Button 1 -> Sliding Glass Security Gate (cyan Aperture circuit)
    draw_conduit([(b1[0], b1[1]), (b1[0] + 0.95, b1[1]), (b1[0] + 0.95, gy), (gx, gy)], (46, 194, 238))
    # Conduit B: Button 1 -> Chamberlock Exit Door (cyan-blue circuit)
    draw_conduit([(b1[0], b1[1]), (ex - 0.18, b1[1]), (ex - 0.18, ey - 0.12)], (46, 194, 238))
    # Conduit C: Button 2 -> Chamberlock Exit Door (warm Aperture orange circuit)
    draw_conduit([(b2[0], b2[1]), (b2[0] - 0.72, b2[1]), (b2[0] - 0.72, ey - 0.35), (ex + 0.18, ey - 0.35), (ex + 0.18, ey - 0.12)], (242, 134, 34))
    # Conduit D: Release Lever -> Pedestal Dropper (pink-magenta Companion circuit)
    draw_conduit([(lv[0], lv[1]), (dr[0], lv[1]), (dr[0], dr[1])], (238, 102, 162))

    # 4. Cube A Spawn Pad & Robot Start Apron markings
    ca = layout["cubes"][0]["pos"]
    cpx, cpy = wx(ca[0]), wy(ca[1])
    draw.rectangle([cpx - 44, cpy - 44, cpx + 44, cpy + 44], fill=(122, 140, 156), outline=(46, 194, 238), width=6)

    rx, ry = layout["robot_start"]["pos"]
    rpx, rpy = wx(rx), wy(ry)
    draw.ellipse([rpx - 62, rpy - 62, rpx + 62, rpy + 62], outline=(242, 138, 38), width=6)

    # Outer Aperture perimeter trim
    draw.rectangle([10, 10, W - 10, H - 10], outline=(62, 72, 84), width=12)

    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _get_static_textures() -> dict[str, bytes]:
    global _STATIC_TEXTURES
    if _STATIC_TEXTURES is not None:
        return _STATIC_TEXTURES
    _STATIC_TEXTURES = {
        "tex_storage_cube.png": _make_storage_cube_face_png(),
        "tex_companion_cube.png": _make_companion_cube_face_png(),
        "tex_aperture_wall.png": _make_aperture_wall_png(),
        "tex_hazard_stripe.png": _make_hazard_stripe_png(),
        "tex_signboard.png": _make_signboard_png(),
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

    # Real Franka Emika Hand split-tendon actuator: +-100 N total (50 N/finger)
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
    # Mounted slightly forward on rover deck (+0.06 m) for generous button/dropper reach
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


def _build_weighted_cube_xml(cube: dict) -> str:
    """Weighted Storage Cube A (gray/cyan) or Weighted Companion Cube B (white/pink heart), 2.2 kg."""
    name = cube["name"]
    kind = cube["kind"]
    mass = float(cube["mass"])
    px, py, pz = cube["pos"]
    yaw = float(cube["yaw"])
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)

    h = CUBE_HALF_XY
    hz = 0.5 * CUBE_HEIGHT
    face_mat = "mat_storage_cube" if kind == "storage" else "mat_companion_cube"
    bumper_mat = "ap_dark_steel" if kind == "storage" else "ap_clean_white"
    grip_mat = "ap_cyan_grip" if kind == "storage" else "ap_pink_grip"
    accent_mat = "ap_cyan_glow" if kind == "storage" else "ap_pink_glow"

    # 8 visual beveled corner bumpers for unmistakable Portal cube silhouette
    corners = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (0.024, CUBE_HEIGHT - 0.024):
                corners.append(
                    f'<geom name="{name}_v_c_{sx}_{sy}_{int(sz*100)}" type="box" size="0.026 0.026 0.024" '
                    f'pos="{sx*(h-0.018):.3f} {sy*(h-0.018):.3f} {sz:.3f}" material="{bumper_mat}" contype="0" conaffinity="0"/>'
                )
    corners_xml = "\n      ".join(corners)

    return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 {hz:.3f}" mass="{mass:.2f}" diaginertia="0.022 0.022 0.022"/>
      <!-- Clean convex collision primitives (group 3 hidden from visual cameras) -->
      <geom name="{name}_body_c" type="box" size="{h:.3f} {h:.3f} {hz:.3f}" pos="0 0 {hz:.3f}"
            group="3" friction="1.05 0.02 0.002" solref="0.008 1.2"/>
      <geom name="{name}_post_l_c" type="box" size="0.014 0.016 0.016" pos="-0.068 0 {CUBE_HEIGHT + 0.016:.3f}" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.014 0.016 0.016" pos=" 0.068 0 {CUBE_HEIGHT + 0.016:.3f}" group="3"/>
      <!-- High-friction 34 mm wide rubberized top grip band directly over CoM for pure Panda friction lift -->
      <geom name="{name}_handle_c" type="box" size="0.068 0.017 0.020" pos="0 0 {CUBE_HANDLE_Z:.3f}"
            group="3" friction="2.2 0.02 0.002" condim="4" solref="0.004 1"/>
      <!-- Visual Aperture Cube shell with textured side panels & chamfered corner bumpers -->
      <geom name="{name}_v_core" type="box" size="{h - 0.004:.3f} {h - 0.004:.3f} {hz - 0.002:.3f}"
            pos="0 0 {hz:.3f}" material="{face_mat}" contype="0" conaffinity="0"/>
      {corners_xml}
      <geom name="{name}_v_post_l" type="box" size="0.014 0.016 0.018" pos="-0.068 0 {CUBE_HEIGHT + 0.018:.3f}"
            material="{bumper_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.014 0.016 0.018" pos=" 0.068 0 {CUBE_HEIGHT + 0.018:.3f}"
            material="{bumper_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.078 0.017 0.018" pos="0 0 {CUBE_HANDLE_Z:.3f}"
            material="{grip_mat}" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 {CUBE_HANDLE_Z:.3f}" size="0.008" rgba="0.1 0.9 1 0"/>
    </body>"""


def _build_super_button_xml(name: str, pos: list[float]) -> str:
    """1500 MW Heavy-Duty Super-Colliding Super Button with real 860 N/m vertical spring slide joint.

    Physics calibration (mass_plate = 0.40 kg, springref = -0.0050 m, stiffness = 860 N/m, damping = 55):
      - Unloaded (0.0 kg): preload 4.30 N > 3.92 N plate weight -> sits at 0.000 m (0.0 mm).
      - Light load (0.8 kg): settles at 8.7 mm (< 18 mm -> DOES NOT trigger).
      - Sub-threshold (1.5 kg): settles at 16.7 mm (< 18 mm -> DOES NOT trigger).
      - Threshold (1.8 kg): settles at 20.1 mm (>= 18 mm -> triggers).
      - Weighted Cube (2.2 kg): settles at 24.7 mm (>= 18 mm -> reliably depressed with 6.7 mm margin).
    """
    bx, by = float(pos[0]), float(pos[1])
    return f"""
    <!-- 1500 MW Heavy-Duty Super-Colliding Super Button: {name} -->
    <body name="{name}_base" pos="{bx:.3f} {by:.3f} 0">
      <!-- Outer heavy beveled Aperture steel collar (lower than depressed red pad top) -->
      <geom name="{name}_collar_c" type="cylinder" size="{BUTTON_BASE_RADIUS:.3f} 0.022" pos="0 0 0.022"
            group="3" friction="0.9 0.01 0.001"/>
      <geom name="{name}_collar_v" type="cylinder" size="{BUTTON_BASE_RADIUS:.3f} 0.022" pos="0 0 0.022"
            material="ap_dark_steel" contype="0" conaffinity="0"/>
      <geom name="{name}_bevel_v" type="cylinder" size="{BUTTON_PAD_RADIUS + 0.036:.3f} 0.012" pos="0 0 0.044"
            material="ap_mid_steel" contype="0" conaffinity="0"/>
      <!-- Glowing status ring around collar (flips Orange -> Bright Cyan when depressed >= 18 mm) -->
      <geom name="{name}_status_ring" type="cylinder" size="{BUTTON_BASE_RADIUS + 0.008:.3f} 0.008" pos="0 0 0.034"
            material="led_orange" contype="0" conaffinity="0"/>

      <!-- Real spring-loaded red circular pressure plate (top surface at z = 0.084 m unpressed, 0.059 m pressed) -->
      <body name="{name}_plate" pos="0 0 0.068">
        <joint name="{name}_slide" type="slide" axis="0 0 -1" range="0.0 0.032"
               stiffness="860" damping="55" springref="-0.0050" armature="0.05"/>
        <inertial pos="0 0 0" mass="0.40" diaginertia="0.004 0.004 0.007"/>
        <geom name="{name}_pad_c" type="cylinder" size="{BUTTON_PAD_RADIUS:.3f} 0.016" pos="0 0 0"
              group="3" friction="1.15 0.02 0.002" solref="0.006 1.2"/>
        <geom name="{name}_pad_v" type="cylinder" size="{BUTTON_PAD_RADIUS:.3f} 0.016" pos="0 0 0"
              material="ap_button_red" contype="0" conaffinity="0"/>
        <geom name="{name}_pad_cap_v" type="cylinder" size="{BUTTON_PAD_RADIUS - 0.032:.3f} 0.003" pos="0 0 0.015"
              material="ap_button_red_hi" contype="0" conaffinity="0"/>
        <site name="{name}_pad_top" pos="0 0 0.016" size="0.008" rgba="1 0.2 0.2 0"/>
      </body>
    </body>"""


def _build_partition_and_gate_xml(layout: dict) -> str:
    """North-South Aperture Glass Partition Wall + mechanically linked Split Sliding Glass Security Gate."""
    gx = float(layout["gate"]["x"])
    gy = float(layout["gate"]["y"])
    ghy = GATE_HALF_OPENING_Y
    hy = CHAMBER_HALF_Y
    wall_h = WALL_HEIGHT

    n_y0, n_y1 = gy + ghy, hy
    s_y0, s_y1 = -hy, gy - ghy
    n_yc, n_hy = 0.5 * (n_y0 + n_y1), 0.5 * (n_y1 - n_y0)
    s_yc, s_hy = 0.5 * (s_y0 + s_y1), 0.5 * (s_y1 - s_y0)

    leaf_hy = 0.5 * ghy - 0.005
    n_leaf_y = gy + 0.5 * ghy
    s_leaf_y = gy - 0.5 * ghy

    return f"""
    <!-- Partition Glass Wall with Steel Frame (West Chamber | East Containment Vault) -->
    <body name="partition_wall" pos="{gx:.3f} 0 0">
      <!-- North partition lower solid concrete plinth + upper observation glass -->
      <geom name="part_n_c" type="box" size="0.09 {n_hy:.3f} {wall_h*0.5:.3f}" pos="0 {n_yc:.3f} {wall_h*0.5:.3f}" group="3"/>
      <geom name="part_n_low_v" type="box" size="0.09 {n_hy:.3f} 0.34" pos="0 {n_yc:.3f} 0.34" material="ap_wall_mat" contype="0" conaffinity="0"/>
      <geom name="part_n_glass_v" type="box" size="0.025 {max(0.05, n_hy - 0.06):.3f} 0.72" pos="0 {n_yc:.3f} 1.40" material="ap_glass" contype="0" conaffinity="0"/>
      <geom name="part_n_top_v" type="box" size="0.09 {n_hy:.3f} 0.14" pos="0 {n_yc:.3f} 2.21" material="ap_dark_steel" contype="0" conaffinity="0"/>

      <!-- South partition lower solid concrete plinth + upper observation glass -->
      <geom name="part_s_c" type="box" size="0.09 {s_hy:.3f} {wall_h*0.5:.3f}" pos="0 {s_yc:.3f} {wall_h*0.5:.3f}" group="3"/>
      <geom name="part_s_low_v" type="box" size="0.09 {s_hy:.3f} 0.34" pos="0 {s_yc:.3f} 0.34" material="ap_wall_mat" contype="0" conaffinity="0"/>
      <geom name="part_s_glass_v" type="box" size="0.025 {max(0.05, s_hy - 0.06):.3f} 0.72" pos="0 {s_yc:.3f} 1.40" material="ap_glass" contype="0" conaffinity="0"/>
      <geom name="part_s_top_v" type="box" size="0.09 {s_hy:.3f} 0.14" pos="0 {s_yc:.3f} 2.21" material="ap_dark_steel" contype="0" conaffinity="0"/>

      <!-- Doorway Steel Archway Header & Illuminated Status Strip -->
      <geom name="gate_header_v" type="box" size="0.11 {ghy + 0.12:.3f} 0.22" pos="0 {gy:.3f} 1.82" material="ap_dark_steel" contype="0" conaffinity="0"/>
      <geom name="gate_post_n_v" type="box" size="0.11 0.06 0.90" pos="0 {gy + ghy + 0.04:.3f} 0.90" material="ap_dark_steel" contype="0" conaffinity="0"/>
      <geom name="gate_post_s_v" type="box" size="0.11 0.06 0.90" pos="0 {gy - ghy - 0.04:.3f} 0.90" material="ap_dark_steel" contype="0" conaffinity="0"/>
      <geom name="gate_status_bar" type="box" size="0.12 {ghy - 0.08:.3f} 0.045" pos="0 {gy:.3f} 1.66" material="led_orange" contype="0" conaffinity="0"/>

      <!-- Mechanically Linked Sliding Glass Security Gate (North Leaf, slides +Y) -->
      <body name="gate_north_leaf" pos="0 {n_leaf_y:.3f} 0.80">
        <joint name="gate_north_slide" type="slide" axis="0 1 0" range="0.0 {GATE_STROKE_Y + 0.04:.3f}" damping="22"/>
        <inertial pos="0 0 0" mass="8.0" diaginertia="0.6 0.6 0.6"/>
        <geom name="gate_n_c" type="box" size="0.045 {leaf_hy:.3f} 0.78" group="3"/>
        <geom name="gate_n_glass_v" type="box" size="0.022 {leaf_hy - 0.03:.3f} 0.72" material="ap_security_glass" contype="0" conaffinity="0"/>
        <geom name="gate_n_edge_v" type="box" size="0.046 0.036 0.78" pos="0 {-leaf_hy + 0.036:.3f} 0" material="ap_dark_steel" contype="0" conaffinity="0"/>
        <geom name="gate_n_led" type="box" size="0.050 0.016 0.72" pos="0 {-leaf_hy + 0.018:.3f} 0" material="led_orange" contype="0" conaffinity="0"/>
      </body>

      <!-- Mechanically Linked Sliding Glass Security Gate (South Leaf, slides -Y) -->
      <body name="gate_south_leaf" pos="0 {s_leaf_y:.3f} 0.80">
        <joint name="gate_south_slide" type="slide" axis="0 -1 0" range="0.0 {GATE_STROKE_Y + 0.04:.3f}" damping="22"/>
        <inertial pos="0 0 0" mass="8.0" diaginertia="0.6 0.6 0.6"/>
        <geom name="gate_s_c" type="box" size="0.045 {leaf_hy:.3f} 0.78" group="3"/>
        <geom name="gate_s_glass_v" type="box" size="0.022 {leaf_hy - 0.03:.3f} 0.72" material="ap_security_glass" contype="0" conaffinity="0"/>
        <geom name="gate_s_edge_v" type="box" size="0.046 0.036 0.78" pos="0 {leaf_hy - 0.036:.3f} 0" material="ap_dark_steel" contype="0" conaffinity="0"/>
        <geom name="gate_s_led" type="box" size="0.050 0.016 0.72" pos="0 {leaf_hy - 0.018:.3f} 0" material="led_orange" contype="0" conaffinity="0"/>
      </body>
    </body>"""


def _build_hazard_bar_xml(layout: dict) -> str:
    """Twin Opposing Moving Emancipation / Crusher Hazard Bars suspended from an overhead Aperture gantry."""
    hx = float(layout["hazard"]["x"])
    hy = float(layout["hazard"]["y_center"])
    bhx = HAZARD_BAR_HALF_X
    bhy = HAZARD_BAR_HALF_Y
    stroke = HAZARD_BAR_STROKE_Y
    n_y0 = hy + 0.02 + bhy
    s_y0 = hy - 0.02 - bhy

    return f"""
    <!-- Overhead Emancipation / Crusher Hazard Gantry -->
    <body name="hazard_gantry" pos="{hx:.3f} 0 0">
      <geom name="hazard_rail_v" type="box" size="0.14 {CHAMBER_HALF_Y - 0.08:.3f} 0.08" pos="0 0 1.48"
            material="ap_dark_steel" contype="0" conaffinity="0"/>
      <geom name="hazard_beacon_n" type="box" size="0.16 0.24 0.07" pos="0 {hy + 0.95:.3f} 1.60"
            material="led_red_alert" contype="0" conaffinity="0"/>
      <geom name="hazard_beacon_s" type="box" size="0.16 0.24 0.07" pos="0 {hy - 0.95:.3f} 1.60"
            material="led_red_alert" contype="0" conaffinity="0"/>

      <!-- North Sweeping Emancipation / Crusher Bar (slides +Y from closed to open) -->
      <body name="hazard_bar_north" pos="0 {n_y0:.3f} 0.56">
        <joint name="hazard_n_slide" type="slide" axis="0 1 0" range="0.0 {stroke + 0.15:.3f}" damping="28"/>
        <inertial pos="0 0 0" mass="14.0" diaginertia="1.2 1.2 1.2"/>
        <geom name="hazard_n_c" type="box" size="{bhx:.3f} {bhy:.3f} 0.50" group="3"/>
        <geom name="hazard_n_head_v" type="box" size="{bhx:.3f} 0.11 0.50" pos="0 {-bhy + 0.11:.3f} 0"
              material="mat_hazard_stripe" contype="0" conaffinity="0"/>
        <geom name="hazard_n_field_v" type="box" size="0.055 {bhy - 0.11:.3f} 0.44" pos="0 0.10 0"
              material="ap_emancipation_field" contype="0" conaffinity="0"/>
        <geom name="hazard_n_strut_v" type="box" size="0.07 0.07 0.46" pos="0 0 0.66"
              material="ap_dark_steel" contype="0" conaffinity="0"/>
      </body>

      <!-- South Sweeping Emancipation / Crusher Bar (slides -Y from closed to open) -->
      <body name="hazard_bar_south" pos="0 {s_y0:.3f} 0.56">
        <joint name="hazard_s_slide" type="slide" axis="0 -1 0" range="0.0 {stroke + 0.15:.3f}" damping="28"/>
        <inertial pos="0 0 0" mass="14.0" diaginertia="1.2 1.2 1.2"/>
        <geom name="hazard_s_c" type="box" size="{bhx:.3f} {bhy:.3f} 0.50" group="3"/>
        <geom name="hazard_s_head_v" type="box" size="{bhx:.3f} 0.11 0.50" pos="0 {bhy - 0.11:.3f} 0"
              material="mat_hazard_stripe" contype="0" conaffinity="0"/>
        <geom name="hazard_s_field_v" type="box" size="0.055 {bhy - 0.11:.3f} 0.44" pos="0 -0.10 0"
              material="ap_emancipation_field" contype="0" conaffinity="0"/>
        <geom name="hazard_s_strut_v" type="box" size="0.07 0.07 0.46" pos="0 0 0.66"
              material="ap_dark_steel" contype="0" conaffinity="0"/>
      </body>
    </body>"""


def _build_lever_xml(layout: dict) -> str:
    """Hinged Aperture Release Lever inside East Containment Vault."""
    lx, ly = layout["lever"]["pos"]
    sdir = float(layout["lever"]["swing_dir"])  # +1 swings toward +Y (axis -X), -1 toward -Y (axis +X)
    axis_x = -1.0 if sdir > 0 else 1.0
    return f"""
    <!-- Hinged Aperture Release Lever Console -->
    <body name="release_lever_console" pos="{lx:.3f} {ly:.3f} 0">
      <geom name="lever_base_c" type="box" size="{LEVER_CONSOLE_HALF:.3f} {LEVER_CONSOLE_HALF:.3f} {LEVER_BASE_Z*0.5:.3f}"
            pos="0 0 {LEVER_BASE_Z*0.5:.3f}" group="3"/>
      <geom name="lever_base_v" type="box" size="{LEVER_CONSOLE_HALF:.3f} {LEVER_CONSOLE_HALF:.3f} {LEVER_BASE_Z*0.5:.3f}"
            pos="0 0 {LEVER_BASE_Z*0.5:.3f}" material="ap_clean_white" contype="0" conaffinity="0"/>
      <geom name="lever_cap_v" type="box" size="{LEVER_CONSOLE_HALF + 0.015:.3f} {LEVER_CONSOLE_HALF + 0.015:.3f} 0.024"
            pos="0 0 {LEVER_BASE_Z - 0.012:.3f}" material="ap_dark_steel" contype="0" conaffinity="0"/>
      <geom name="lever_status_ring" type="box" size="{LEVER_CONSOLE_HALF + 0.018:.3f} {LEVER_CONSOLE_HALF + 0.018:.3f} 0.016"
            pos="0 0 {LEVER_BASE_Z - 0.055:.3f}" material="led_orange" contype="0" conaffinity="0"/>

      <!-- Real hinged lever arm: mechanical detent frictionloss holds it visibly past 45 deg once pulled -->
      <body name="release_lever_arm" pos="0 0 {LEVER_BASE_Z + 0.02:.3f}">
        <joint name="release_lever_hinge" type="hinge" axis="{axis_x:.1f} 0 0"
               range="-0.06 1.38" damping="0.52" frictionloss="0.78"/>
        <inertial pos="0 0 {LEVER_LEN*0.55:.3f}" mass="0.24" diaginertia="0.003 0.003 0.001"/>
        <geom name="lever_shaft_v" type="cylinder" size="0.016 {LEVER_LEN*0.5:.3f}" pos="0 0 {LEVER_LEN*0.5:.3f}"
              material="ap_mid_steel" contype="0" conaffinity="0"/>
        <!-- 32 mm thick orange handle lug pinched cleanly by Panda fingers opening along Y -->
        <geom name="lever_lug_c" type="box" size="0.048 0.016 0.022" pos="0 0 {LEVER_LEN:.3f}"
              group="3" friction="2.2 0.02 0.002" condim="4" solref="0.004 1"/>
        <geom name="lever_lug_v" type="box" size="0.054 0.016 0.022" pos="0 0 {LEVER_LEN:.3f}"
              material="ap_orange_accent" contype="0" conaffinity="0"/>
        <site name="release_lever_tip" pos="0 0 {LEVER_LEN:.3f}" size="0.008" rgba="1 0.5 0 0"/>
      </body>
    </body>"""


def _build_dropper_xml(layout: dict) -> str:
    """Elevated Aperture Pedestal Dropper (Vital Apparatus Vent) holding Companion Cube B."""
    dx, dy = layout["dropper"]["pos"]
    th = DROPPER_TRAY_HALF
    tz = DROPPER_TRAY_Z
    rz = DROPPER_RAIL_Z
    stroke = DROPPER_RAIL_STROKE_Y

    return f"""
    <!-- Elevated Aperture Pedestal Dropper (Vital Apparatus Vent) -->
    <body name="pedestal_dropper" pos="{dx:.3f} {dy:.3f} 0">
      <!-- Lower pickup tray pedestal (top surface at z = {tz:.2f} m, open West front) -->
      <geom name="dropper_ped_c" type="box" size="{th:.3f} {th:.3f} {tz*0.5:.3f}" pos="0 0 {tz*0.5:.3f}"
            group="3" friction="1.15 0.02 0.002" solref="0.012 1.3"/>
      <geom name="dropper_ped_v" type="box" size="{th:.3f} {th:.3f} {tz*0.5:.3f}" pos="0 0 {tz*0.5:.3f}"
            material="ap_dark_steel" contype="0" conaffinity="0"/>
      <geom name="dropper_pad_v" type="box" size="{th - 0.02:.3f} {th - 0.02:.3f} 0.006" pos="0 0 {tz - 0.002:.3f}"
            material="ap_mid_steel" contype="0" conaffinity="0"/>

      <!-- Low side & back containment alignment lips on pickup tray (completely clear on West front) -->
      <geom name="dropper_lip_e_c" type="box" size="0.020 {th:.3f} 0.028" pos="{th - 0.015:.3f} 0 {tz + 0.028:.3f}" group="3"/>
      <geom name="dropper_lip_n_c" type="box" size="{th:.3f} 0.020 0.028" pos="0 {th - 0.015:.3f} {tz + 0.028:.3f}" group="3"/>
      <geom name="dropper_lip_s_c" type="box" size="{th:.3f} 0.020 0.028" pos="0 {-th + 0.015:.3f} {tz + 0.028:.3f}" group="3"/>
      <geom name="dropper_lip_w_c" type="box" size="0.012 {th - 0.02:.3f} 0.008" pos="{-th + 0.012:.3f} 0 {tz + 0.008:.3f}" group="3"/>
      <geom name="dropper_lip_e_v" type="box" size="0.020 {th:.3f} 0.028" pos="{th - 0.015:.3f} 0 {tz + 0.028:.3f}" material="ap_clean_white" contype="0" conaffinity="0"/>
      <geom name="dropper_lip_n_v" type="box" size="{th:.3f} 0.020 0.028" pos="0 {th - 0.015:.3f} {tz + 0.028:.3f}" material="ap_clean_white" contype="0" conaffinity="0"/>
      <geom name="dropper_lip_s_v" type="box" size="{th:.3f} 0.020 0.028" pos="0 {-th + 0.015:.3f} {tz + 0.028:.3f}" material="ap_clean_white" contype="0" conaffinity="0"/>

      <!-- 3 slim vertical guide posts (NE, SE, and East spine) guiding gravity drop cleanly without blocking West grasp -->
      <geom name="dropper_post_ne_c" type="box" size="0.022 0.022 0.68" pos="{th + 0.01:.3f} {th + 0.01:.3f} 0.88" group="3"/>
      <geom name="dropper_post_se_c" type="box" size="0.022 0.022 0.68" pos="{th + 0.01:.3f} {-th - 0.01:.3f} 0.88" group="3"/>
      <geom name="dropper_post_ne_v" type="box" size="0.024 0.024 0.72" pos="{th + 0.01:.3f} {th + 0.01:.3f} 0.92" material="ap_dark_steel" contype="0" conaffinity="0"/>
      <geom name="dropper_post_se_v" type="box" size="0.024 0.024 0.72" pos="{th + 0.01:.3f} {-th - 0.01:.3f} 0.92" material="ap_dark_steel" contype="0" conaffinity="0"/>

      <!-- Upper translucent glass Vital Apparatus Vent shroud (z in [1.00, 1.70] m, generous headroom for Panda) -->
      <geom name="dropper_glass_e_v" type="box" size="0.012 {th:.3f} 0.35" pos="{th + 0.005:.3f} 0 1.35" material="ap_security_glass" contype="0" conaffinity="0"/>
      <geom name="dropper_glass_w_v" type="box" size="0.012 {th:.3f} 0.33" pos="{-th - 0.005:.3f} 0 1.37" material="ap_security_glass" contype="0" conaffinity="0"/>
      <geom name="dropper_glass_n_v" type="box" size="{th:.3f} 0.012 0.35" pos="0 {th + 0.005:.3f} 1.35" material="ap_security_glass" contype="0" conaffinity="0"/>
      <geom name="dropper_glass_s_v" type="box" size="{th:.3f} 0.012 0.35" pos="0 {-th - 0.005:.3f} 1.35" material="ap_security_glass" contype="0" conaffinity="0"/>
      <!-- Glowing overhead Aperture Dropper Ring -->
      <geom name="dropper_collar_v" type="cylinder" size="{th + 0.07:.3f} 0.055" pos="0 0 1.74" material="ap_dark_steel" contype="0" conaffinity="0"/>
      <geom name="dropper_status_ring" type="cylinder" size="{th + 0.078:.3f} 0.022" pos="0 0 1.68" material="led_orange" contype="0" conaffinity="0"/>

      <!-- Upper physical containment side guides around elevated Cube B (z in [1.00, 1.38] m) -->
      <geom name="dropper_guide_e_c" type="box" size="0.014 {th:.3f} 0.19" pos="{CUBE_HALF_XY + 0.028:.3f} 0 1.19" group="3"/>
      <geom name="dropper_guide_w_c" type="box" size="0.014 {th:.3f} 0.19" pos="{-CUBE_HALF_XY - 0.028:.3f} 0 1.19" group="3"/>

      <!-- Twin retracting steel Containment Drop-Rails holding Cube B aloft at z = {rz:.2f} m -->
      <body name="dropper_rail_n" pos="0 0.068 {rz:.3f}">
        <joint name="dropper_n_slide" type="slide" axis="0 1 0" range="0.0 {stroke + 0.02:.3f}" damping="12"/>
        <inertial pos="0 0 0" mass="2.0" diaginertia="0.04 0.04 0.04"/>
        <geom name="dropper_rail_n_c" type="box" size="0.16 0.062 0.018" group="3" friction="0.85 0.01 0.001"/>
        <geom name="dropper_rail_n_v" type="box" size="0.18 0.062 0.018" material="ap_orange_accent" contype="0" conaffinity="0"/>
      </body>

      <body name="dropper_rail_s" pos="0 -0.068 {rz:.3f}">
        <joint name="dropper_s_slide" type="slide" axis="0 -1 0" range="0.0 {stroke + 0.02:.3f}" damping="12"/>
        <inertial pos="0 0 0" mass="2.0" diaginertia="0.04 0.04 0.04"/>
        <geom name="dropper_rail_s_c" type="box" size="0.16 0.062 0.018" group="3" friction="0.85 0.01 0.001"/>
        <geom name="dropper_rail_s_v" type="box" size="0.18 0.062 0.018" material="ap_orange_accent" contype="0" conaffinity="0"/>
      </body>
    </body>"""


def _build_exit_door_xml(layout: dict) -> str:
    """Aperture Chamberlock Exit Door on North-West Wall with 3 live status indicator lamps."""
    ex, ey = layout["exit_door"]["pos"]
    stroke = EXIT_DOOR_STROKE_X
    return f"""
    <!-- Aperture Chamberlock Exit Door (North-West Wall) -->
    <body name="chamberlock_exit" pos="{ex:.3f} {ey:.3f} 0">
      <!-- Glowing cyan exit alcove backdrop (revealed as doors slide apart) -->
      <geom name="exit_alcove_v" type="box" size="0.68 0.02 0.78" pos="0 0.04 0.80" material="ap_exit_glow" contype="0" conaffinity="0"/>
      <!-- Heavy dark Aperture airlock bulkhead with recessed side door pockets -->
      <geom name="exit_frame_l_v" type="box" size="0.42 0.08 0.92" pos="-1.04 -0.05 0.92" material="ap_dark_steel" contype="0" conaffinity="0"/>
      <geom name="exit_frame_r_v" type="box" size="0.42 0.08 0.92" pos=" 1.04 -0.05 0.92" material="ap_dark_steel" contype="0" conaffinity="0"/>
      <geom name="exit_frame_t_v" type="box" size="1.46 0.10 0.24" pos="0 -0.05 1.74" material="ap_dark_steel" contype="0" conaffinity="0"/>
      <!-- 3 live status indicator lamps: BTN 1 (left), LEVER (center), BTN 2 (right) -->
      <geom name="exit_lamp_b1" type="box" size="0.16 0.05 0.06" pos="-0.40 -0.12 1.74" material="led_orange" contype="0" conaffinity="0"/>
      <geom name="exit_lamp_lv" type="box" size="0.16 0.05 0.06" pos=" 0.00 -0.12 1.74" material="led_orange" contype="0" conaffinity="0"/>
      <geom name="exit_lamp_b2" type="box" size="0.16 0.05 0.06" pos=" 0.40 -0.12 1.74" material="led_orange" contype="0" conaffinity="0"/>

      <!-- Left Sliding Airlock Leaf (slides -X neatly into left pocket behind bulkhead) -->
      <body name="exit_door_left" pos="-0.32 0.00 0.78">
        <joint name="exit_l_slide" type="slide" axis="-1 0 0" range="0.0 {stroke + 0.04:.3f}" damping="18"/>
        <inertial pos="0 0 0" mass="6.0" diaginertia="0.4 0.4 0.4"/>
        <geom name="exit_l_v" type="box" size="0.32 0.032 0.76" material="ap_clean_white" contype="0" conaffinity="0"/>
        <geom name="exit_l_stripe_v" type="box" size="0.05 0.036 0.74" pos="0.25 0 0" material="ap_dark_steel" contype="0" conaffinity="0"/>
      </body>

      <!-- Right Sliding Airlock Leaf (slides +X neatly into right pocket behind bulkhead) -->
      <body name="exit_door_right" pos="0.32 0.00 0.78">
        <joint name="exit_r_slide" type="slide" axis="1 0 0" range="0.0 {stroke + 0.04:.3f}" damping="18"/>
        <inertial pos="0 0 0" mass="6.0" diaginertia="0.4 0.4 0.4"/>
        <geom name="exit_r_v" type="box" size="0.32 0.032 0.76" material="ap_clean_white" contype="0" conaffinity="0"/>
        <geom name="exit_r_stripe_v" type="box" size="0.05 0.036 0.74" pos="-0.25 0 0" material="ap_dark_steel" contype="0" conaffinity="0"/>
      </body>
    </body>"""


def build_model(layout: dict) -> mujoco.MjModel:
    """Assemble and compile the complete MuJoCo 4.2.0 Aperture Science Test Chamber MjModel."""
    panda = _load_panda_sections()
    assets = dict(_load_panda_assets())
    assets.update(_get_static_textures())
    assets["tex_chamber_floor.png"] = _make_chamber_floor_png(layout)

    hx, hy = CHAMBER_HALF_X, CHAMBER_HALF_Y
    wt = WALL_THICKNESS
    wh = WALL_HEIGHT
    lx_off = 1.8 * math.sin(float(layout["light_azimuth"]))

    # Main observation-room elevated 3/4 view covering West Chamber, Hazard Lane, Gate, East Vault & Exit
    cam_pos = (0.05, -5.85, 4.70)
    cam_tgt = (0.05, 0.30, 0.42)
    cam_xyaxes = _camera_xyaxes(cam_pos, cam_tgt)

    cubes_xml = "\n".join(_build_weighted_cube_xml(c) for c in layout["cubes"])
    btn1_xml = _build_super_button_xml("button_1", layout["button_1"]["pos"])
    btn2_xml = _build_super_button_xml("button_2", layout["button_2"]["pos"])
    part_xml = _build_partition_and_gate_xml(layout)
    hazard_xml = _build_hazard_bar_xml(layout)
    lever_xml = _build_lever_xml(layout)
    dropper_xml = _build_dropper_xml(layout)
    exit_xml = _build_exit_door_xml(layout)

    # Aperture Observation Window on North-East Wall + Chamber 04 Signboard cleanly unobstructed on North-West
    obs_x = max(2.40, float(layout["gate"]["x"]) + 1.85)
    sign_x = -4.02

    xml = f"""<mujoco model="portal_weighted_cube_chamber">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.002" integrator="implicitfast" gravity="0 0 -9.81" cone="pyramidal" iterations="80" noslip_iterations="4"/>
  <size memory="64M"/>

  <visual>
    <global offwidth="1280" offheight="720"/>
    <quality shadowsize="2048"/>
    <headlight diffuse="0.34 0.36 0.40" ambient="0.22 0.24 0.26" specular="0.18 0.18 0.20"/>
    <map znear="0.004" zfar="50" fogstart="20" fogend="40"/>
  </visual>

  <default>
    {panda["default"]}
  </default>

  <asset>
    {panda["asset"]}
    <texture name="tex_sky" type="skybox" builtin="gradient" rgb1="0.16 0.20 0.25" rgb2="0.07 0.09 0.12" width="128" height="128"/>
    <texture name="tex_floor" type="2d" file="tex_chamber_floor.png"/>
    <texture name="tex_wall" type="2d" file="tex_aperture_wall.png"/>
    <texture name="tex_storage" type="2d" file="tex_storage_cube.png"/>
    <texture name="tex_companion" type="2d" file="tex_companion_cube.png"/>
    <texture name="tex_hazard" type="2d" file="tex_hazard_stripe.png"/>
    <texture name="tex_sign" type="2d" file="tex_signboard.png"/>

    <material name="mat_floor" texture="tex_floor" texrepeat="1 1" specular="0.10" shininess="0.14" reflectance="0.015"/>
    <material name="ap_wall_mat" texture="tex_wall" texrepeat="4 2" specular="0.10" shininess="0.12"/>
    <material name="mat_storage_cube" texture="tex_storage" texrepeat="1 1" specular="0.32" shininess="0.35"/>
    <material name="mat_companion_cube" texture="tex_companion" texrepeat="1 1" specular="0.30" shininess="0.35"/>
    <material name="mat_hazard_stripe" texture="tex_hazard" texrepeat="1 2" specular="0.22" shininess="0.25"/>
    <material name="mat_signboard" texture="tex_sign" texrepeat="1 1" specular="0.08" shininess="0.10"/>

    <!-- Core Aperture Laboratory Materials -->
    <material name="ap_clean_white" rgba="0.88 0.90 0.92 1" specular="0.22" shininess="0.25"/>
    <material name="ap_dark_steel" rgba="0.22 0.25 0.29 1" specular="0.35" shininess="0.40"/>
    <material name="ap_mid_steel" rgba="0.46 0.50 0.56 1" specular="0.30" shininess="0.32"/>
    <material name="ap_rubber" rgba="0.14 0.16 0.18 1" specular="0.06" shininess="0.08"/>
    <material name="ap_orange_accent" rgba="0.94 0.48 0.10 1" specular="0.28" shininess="0.32"/>
    <material name="ap_cyan_grip" rgba="0.12 0.72 0.90 1" specular="0.25" shininess="0.30"/>
    <material name="ap_pink_grip" rgba="0.92 0.36 0.62 1" specular="0.25" shininess="0.30"/>
    <material name="ap_cyan_glow" rgba="0.18 0.82 0.98 1" emission="0.38" specular="0.20"/>
    <material name="ap_pink_glow" rgba="0.96 0.42 0.68 1" emission="0.32" specular="0.20"/>
    <material name="ap_button_red" rgba="0.84 0.16 0.16 1" specular="0.30" shininess="0.38"/>
    <material name="ap_button_red_hi" rgba="0.95 0.26 0.24 1" emission="0.14" specular="0.35"/>
    <material name="ap_glass" rgba="0.42 0.72 0.86 0.30" specular="0.55" shininess="0.65"/>
    <material name="ap_security_glass" rgba="0.24 0.76 0.96 0.38" specular="0.60" shininess="0.70"/>
    <material name="ap_obs_glass" rgba="0.12 0.16 0.22 0.76" specular="0.50" shininess="0.60"/>
    <material name="ap_emancipation_field" rgba="0.98 0.42 0.12 0.56" emission="0.55" specular="0.30"/>
    <material name="ap_exit_glow" rgba="0.22 0.88 0.98 1" emission="0.85"/>

    <!-- Live Status Indicator Lamps -->
    <material name="led_orange" rgba="0.96 0.48 0.10 1" emission="0.55"/>
    <material name="led_cyan" rgba="0.14 0.88 0.98 1" emission="0.72"/>
    <material name="led_red_alert" rgba="0.96 0.20 0.14 1" emission="0.75"/>
    <material name="led_green_safe" rgba="0.16 0.92 0.52 1" emission="0.72"/>
  </asset>

  <worldbody>
    <!-- Crisp Aperture Science Laboratory Overhead Daylight Rig (balanced mid-key, zero blow-out) -->
    <light name="key_west" pos="{-2.4 + lx_off:.2f} -1.8 6.0" dir="0.15 0.20 -1.0" diffuse="0.56 0.58 0.62" specular="0.18 0.18 0.20" castshadow="true"/>
    <light name="key_east" pos="{2.6 + lx_off:.2f} 1.4 5.8" dir="-0.15 -0.15 -1.0" diffuse="0.50 0.53 0.58" specular="0.16 0.16 0.18" castshadow="false"/>
    <light name="fill_south" pos="0.0 -4.8 4.4" dir="0.0 0.62 -0.78" diffuse="0.24 0.26 0.30" specular="0.06 0.06 0.08" castshadow="false"/>

    <camera name="main_cam" pos="{cam_pos[0]:.3f} {cam_pos[1]:.3f} {cam_pos[2]:.3f}" xyaxes="{cam_xyaxes}" fovy="46"/>

    <!-- Aperture Chamber Floor Slab -->
    <geom name="floor_c" type="box" size="{hx:.3f} {hy:.3f} 0.05" pos="0 0 -0.05" group="3" friction="0.95 0.01 0.001"/>
    <geom name="floor_v" type="box" size="{hx:.3f} {hy:.3f} 0.05" pos="0 0 -0.05" material="mat_floor" contype="0" conaffinity="0"/>

    <!-- 4 Perimeter Chamber Walls (South wall cut lower visually so main_cam has unobstructed sightline) -->
    <geom name="wall_n_c" type="box" size="{hx + wt:.3f} {wt*0.5:.3f} {wh*0.5:.3f}" pos="0 {hy + wt*0.5:.3f} {wh*0.5:.3f}" group="3"/>
    <geom name="wall_n_v" type="box" size="{hx + wt:.3f} {wt*0.5:.3f} {wh*0.5:.3f}" pos="0 {hy + wt*0.5:.3f} {wh*0.5:.3f}" material="ap_wall_mat" contype="0" conaffinity="0"/>
    <geom name="wall_s_c" type="box" size="{hx + wt:.3f} {wt*0.5:.3f} {wh*0.5:.3f}" pos="0 {-hy - wt*0.5:.3f} {wh*0.5:.3f}" group="3"/>
    <geom name="wall_s_v" type="box" size="{hx + wt:.3f} {wt*0.5:.3f} 0.14" pos="0 {-hy - wt*0.5:.3f} 0.14" material="ap_dark_steel" contype="0" conaffinity="0"/>
    <geom name="wall_w_c" type="box" size="{wt*0.5:.3f} {hy + wt:.3f} {wh*0.5:.3f}" pos="{-hx - wt*0.5:.3f} 0 {wh*0.5:.3f}" group="3"/>
    <geom name="wall_w_v" type="box" size="{wt*0.5:.3f} {hy + wt:.3f} {wh*0.5:.3f}" pos="{-hx - wt*0.5:.3f} 0 {wh*0.5:.3f}" material="ap_wall_mat" contype="0" conaffinity="0"/>
    <geom name="wall_e_c" type="box" size="{wt*0.5:.3f} {hy + wt:.3f} {wh*0.5:.3f}" pos="{hx + wt*0.5:.3f} 0 {wh*0.5:.3f}" group="3"/>
    <geom name="wall_e_v" type="box" size="{wt*0.5:.3f} {hy + wt:.3f} {wh*0.5:.3f}" pos="{hx + wt*0.5:.3f} 0 {wh*0.5:.3f}" material="ap_wall_mat" contype="0" conaffinity="0"/>

    <!-- Aperture Observation Booth Window (North-East Wall) & Chamber 04 Signboard (North-West Wall) -->
    <geom name="obs_frame_v" type="box" size="1.06 0.06 0.50" pos="{obs_x:.3f} {hy - 0.02:.3f} 1.56" material="ap_dark_steel" contype="0" conaffinity="0"/>
    <geom name="obs_glass_v" type="box" size="0.96 0.07 0.40" pos="{obs_x:.3f} {hy - 0.03:.3f} 1.56" material="ap_obs_glass" contype="0" conaffinity="0"/>
    <geom name="obs_light_v" type="box" size="0.82 0.08 0.03" pos="{obs_x:.3f} {hy - 0.04:.3f} 1.88" material="led_cyan" contype="0" conaffinity="0"/>
    <geom name="obs_desk_v" type="box" size="0.84 0.08 0.04" pos="{obs_x:.3f} {hy - 0.04:.3f} 1.24" material="ap_mid_steel" contype="0" conaffinity="0"/>
    <geom name="signboard_v" type="box" size="0.54 0.02 0.27" pos="{sign_x:.3f} {hy - 0.015:.3f} 1.54" material="mat_signboard" contype="0" conaffinity="0"/>

    <!-- Mechanisms: Super Buttons 1 & 2, Partition & Sliding Glass Gate, Hazard Bar, Lever, Dropper, Exit Door -->
    {btn1_xml}
    {btn2_xml}
    {part_xml}
    {hazard_xml}
    {lever_xml}
    {dropper_xml}
    {exit_xml}

    <!-- Heavy Weighted Storage Cube A (2.2 kg) & Weighted Companion Cube B (2.2 kg) -->
    {cubes_xml}

    <!-- Mobile Franka Emika Panda on Aperture Science Test Rover -->
    <body name="robot_base" pos="0 0 0">
      <joint name="base_x" type="slide" axis="1 0 0" damping="18" range="-4.55 4.55"/>
      <joint name="base_y" type="slide" axis="0 1 0" damping="18" range="-3.00 3.00"/>
      <joint name="base_yaw" type="hinge" axis="0 0 1" damping="10"/>
      <inertial pos="0 0 0.14" mass="42.0" diaginertia="1.8 1.8 2.4"/>
      <geom name="rover_chassis_c" type="box" size="0.24 0.24 0.105" pos="0 0 0.135" group="3"/>
      <geom name="rover_body_v" type="box" size="0.24 0.24 0.095" pos="0 0 0.145" material="ap_clean_white" contype="0" conaffinity="0"/>
      <geom name="rover_trim_v" type="box" size="0.248 0.248 0.024" pos="0 0 0.195" material="ap_orange_accent" contype="0" conaffinity="0"/>
      <geom name="rover_front_led" type="box" size="0.014 0.14 0.022" pos="0.246 0 0.145" material="led_cyan" contype="0" conaffinity="0"/>
      <geom name="rover_deck_v" type="cylinder" size="0.16 0.012" pos="0.06 0 0.242" material="ap_dark_steel" contype="0" conaffinity="0"/>
      <!-- 4 Rover Wheels -->
      <geom name="wheel_fl_v" type="cylinder" size="0.055 0.026" pos=" 0.18  0.24 0.055" euler="1.5708 0 0" material="ap_rubber" contype="0" conaffinity="0"/>
      <geom name="wheel_fr_v" type="cylinder" size="0.055 0.026" pos=" 0.18 -0.24 0.055" euler="1.5708 0 0" material="ap_rubber" contype="0" conaffinity="0"/>
      <geom name="wheel_rl_v" type="cylinder" size="0.055 0.026" pos="-0.18  0.24 0.055" euler="1.5708 0 0" material="ap_rubber" contype="0" conaffinity="0"/>
      <geom name="wheel_rr_v" type="cylinder" size="0.055 0.026" pos="-0.18 -0.24 0.055" euler="1.5708 0 0" material="ap_rubber" contype="0" conaffinity="0"/>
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

    <!-- Mechanically Linked Split Sliding Glass Security Gate Actuators -->
    <position name="act_gate_n" joint="gate_north_slide" kp="420" kv="68" forcerange="-350 350" ctrlrange="0 {GATE_STROKE_Y + 0.04:.3f}"/>
    <position name="act_gate_s" joint="gate_south_slide" kp="420" kv="68" forcerange="-350 350" ctrlrange="0 {GATE_STROKE_Y + 0.04:.3f}"/>

    <!-- Sweeping Emancipation / Crusher Hazard Bar Actuators -->
    <position name="act_hazard_n" joint="hazard_n_slide" kp="650" kv="95" forcerange="-550 550" ctrlrange="0 {HAZARD_BAR_STROKE_Y + 0.15:.3f}"/>
    <position name="act_hazard_s" joint="hazard_s_slide" kp="650" kv="95" forcerange="-550 550" ctrlrange="0 {HAZARD_BAR_STROKE_Y + 0.15:.3f}"/>

    <!-- Pedestal Dropper Containment Rail Actuators (retract when Release Lever latches) -->
    <position name="act_dropper_n" joint="dropper_n_slide" kp="360" kv="44" forcerange="-220 220" ctrlrange="0 {DROPPER_RAIL_STROKE_Y + 0.02:.3f}"/>
    <position name="act_dropper_s" joint="dropper_s_slide" kp="360" kv="44" forcerange="-220 220" ctrlrange="0 {DROPPER_RAIL_STROKE_Y + 0.02:.3f}"/>

    <!-- Chamberlock Exit Door Actuators -->
    <position name="act_exit_l" joint="exit_l_slide" kp="320" kv="54" forcerange="-260 260" ctrlrange="0 {EXIT_DOOR_STROKE_X + 0.04:.3f}"/>
    <position name="act_exit_r" joint="exit_r_slide" kp="320" kv="54" forcerange="-260 260" ctrlrange="0 {EXIT_DOOR_STROKE_X + 0.04:.3f}"/>
  </actuator>

  <contact>
    {panda["contact"]}
    <exclude body1="robot_base" body2="link0"/>
    <exclude body1="robot_base" body2="link1"/>
    <exclude body1="button_1_base" body2="button_1_plate"/>
    <exclude body1="button_2_base" body2="button_2_plate"/>
    <exclude body1="release_lever_console" body2="release_lever_arm"/>
    <exclude body1="partition_wall" body2="gate_north_leaf"/>
    <exclude body1="partition_wall" body2="gate_south_leaf"/>
    <exclude body1="pedestal_dropper" body2="dropper_rail_n"/>
    <exclude body1="pedestal_dropper" body2="dropper_rail_s"/>
    <exclude body1="chamberlock_exit" body2="exit_door_left"/>
    <exclude body1="chamberlock_exit" body2="exit_door_right"/>
  </contact>
</mujoco>
"""
    return mujoco.MjModel.from_xml_string(xml, assets=assets)
