"""Sunlit tropical island beach-clearing MuJoCo 4.2.0 MJCF scene builder for ARK: Survival Ascended.

Loads the real Franka Emika Panda from `env/panda/{panda.xml,panda_assets.zip}`
and synthesizes all original procedural tropical sand, driftwood timber, woven
thatch, volcanic basalt rock, turquoise ocean surf, and Territorial Raptor
textures in memory with Pillow, compiling via `MjModel.from_xml_string(xml, assets=...)`
using flat basenames. Zero ARK game assets are used. Imported lazily inside
`env/sim.py` so pure-Python CI tests need no simulator.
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
    ARENA_HALF_X,
    ARENA_HALF_Y,
    CAMPFIRE_RAIL_TRAVEL,
    CAMPFIRE_RAIL_X_START,
    CAMPFIRE_RAIL_Y_OFFSET,
    CAMPFIRE_STRIKER_Z,
    DINO_CORRIDOR_Y_HALF,
    LATCH_BAR_VIS_LEN,
    LATCH_GRIP_LEN,
    LATCH_OFFSET_X,
    LATCH_OFFSET_Y,
    LATCH_PIVOT_Z,
    SHELTER_HALF_X,
    SHELTER_Y,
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


def _png_bytes(im: Image.Image) -> bytes:
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_driftwood_plank_png(base_rgb: tuple[int, int, int] = (146, 114, 78)) -> bytes:
    """512x512 weathered coastal driftwood timber planks with wood grain & rope seams."""
    S = 512
    rng = random.Random(1001 + base_rgb[0] * 17 + base_rgb[1] * 31)
    im = Image.new("RGB", (S, S), base_rgb)
    draw = ImageDraw.Draw(im)
    r0, g0, b0 = base_rgb
    # Horizontal plank bands with subtle grain streaks
    plank_h = 64
    for p in range(S // plank_h):
        y0 = p * plank_h
        delta = rng.randint(-12, 12)
        pr = max(20, min(235, r0 + delta))
        pg = max(20, min(235, g0 + delta))
        pb = max(20, min(235, b0 + delta - 2))
        draw.rectangle([0, y0, S, y0 + plank_h], fill=(pr, pg, pb))
        for _ in range(28):
            gy = y0 + rng.randint(3, plank_h - 4)
            gd = rng.randint(-16, 10)
            draw.line(
                [(0, gy), (S, gy + rng.randint(-3, 3))],
                fill=(max(10, pr + gd), max(10, pg + gd), max(10, pb + gd)),
                width=rng.randint(1, 2),
            )
        # Plank bevel groove
        draw.line([(0, y0), (S, y0)], fill=(max(15, r0 - 46), max(15, g0 - 40), max(12, b0 - 30)), width=4)
        # Occasional wood knot
        kx = rng.randint(40, S - 40)
        ky = y0 + rng.randint(16, plank_h - 16)
        draw.ellipse([kx - 12, ky - 6, kx + 12, ky + 6], outline=(max(12, pr - 34), max(10, pg - 28), max(8, pb - 22)), width=2)
    return _png_bytes(im)


def _make_thatch_weave_png() -> bytes:
    """512x512 golden sun-dried woven palm-frond thatch texture."""
    S = 512
    rng = random.Random(2027)
    im = Image.new("RGB", (S, S), (186, 152, 84))
    draw = ImageDraw.Draw(im)
    # Cross-hatched dried palm straw reeds
    for x in range(-S, 2 * S, 14):
        d1 = rng.randint(-18, 16)
        draw.line([(x, 0), (x + S // 2, S)], fill=(182 + d1, 146 + d1, 78 + d1 // 2), width=6)
        d2 = rng.randint(-18, 16)
        draw.line([(x, S), (x + S // 2, 0)], fill=(168 + d2, 134 + d2, 68 + d2 // 2), width=5)
    # Horizontal bamboo binder lashing cords
    for y in (84, 256, 428):
        draw.rectangle([0, y - 9, S, y + 9], fill=(126, 94, 52), outline=(88, 64, 34), width=2)
        for x in range(0, S, 24):
            draw.line([(x, y - 8), (x + 12, y + 8)], fill=(154, 118, 68), width=3)
    return _png_bytes(im)


def _make_thatch_door_png() -> bytes:
    """512x512 herringbone woven thatch door with heavy cedar frame and diagonal Z-brace."""
    S = 512
    rng = random.Random(3031)
    im = Image.new("RGB", (S, S), (194, 156, 82))
    draw = ImageDraw.Draw(im)
    # Herringbone straw weave
    col_w = 64
    for col in range(S // col_w):
        x0 = col * col_w
        sign = 1 if col % 2 == 0 else -1
        for y in range(-col_w, S + col_w, 12):
            d = rng.randint(-16, 16)
            c = (188 + d, 148 + d, 76 + d // 2)
            if sign > 0:
                draw.line([(x0, y), (x0 + col_w, y + col_w // 2)], fill=c, width=5)
            else:
                draw.line([(x0, y + col_w // 2), (x0 + col_w, y)], fill=c, width=5)
        draw.line([(x0, 0), (x0, S)], fill=(124, 92, 46), width=3)
    # Heavy driftwood perimeter frame & Z-brace
    b = 42
    frame_c = (118, 84, 52)
    edge_c = (74, 50, 30)
    draw.rectangle([0, 0, S, b], fill=frame_c, outline=edge_c, width=4)
    draw.rectangle([0, S - b, S, S], fill=frame_c, outline=edge_c, width=4)
    draw.rectangle([0, 0, b, S], fill=frame_c, outline=edge_c, width=4)
    draw.rectangle([S - b, 0, S, S], fill=frame_c, outline=edge_c, width=4)
    draw.line([(b, S - b), (S - b, b)], fill=frame_c, width=32)
    draw.line([(b, S - b), (S - b, b)], fill=edge_c, width=4)
    # Center rope-bound ring medallion
    draw.ellipse([S // 2 - 42, S // 2 - 42, S // 2 + 42, S // 2 + 42], outline=(206, 152, 62), width=10)
    return _png_bytes(im)


def _make_basalt_rock_png() -> bytes:
    """512x512 dark volcanic stratified coastal basalt stone with moss highlights."""
    S = 512
    rng = random.Random(4049)
    im = Image.new("RGB", (S, S), (78, 80, 82))
    draw = ImageDraw.Draw(im)
    # Stratified dark volcanic bands
    for y in range(0, S, 18):
        d = rng.randint(-14, 14)
        draw.rectangle([0, y, S, y + 18], fill=(76 + d, 78 + d, 80 + d))
    # Angular faceted stone cracks & warm mineral speckles
    for _ in range(120):
        x0 = rng.randint(0, S)
        y0 = rng.randint(0, S)
        w = rng.randint(24, 90)
        h = rng.randint(14, 52)
        d = rng.randint(-24, 22)
        draw.polygon(
            [(x0, y0), (x0 + w, y0 + rng.randint(-8, 8)), (x0 + w - 10, y0 + h), (x0 - 8, y0 + h - 4)],
            fill=(74 + d, 76 + d, 78 + d),
            outline=(48, 50, 52),
        )
    # Subtle coastal sage-moss patches near upper crevices
    for _ in range(24):
        mx = rng.randint(10, S - 30)
        my = rng.randint(10, S // 2)
        draw.ellipse([mx, my, mx + rng.randint(16, 46), my + rng.randint(10, 24)], fill=(86, 108, 66))
    return _png_bytes(im)


def _make_ocean_surf_png() -> bytes:
    """512x512 tropical turquoise coastal water with white surf-edge wave ribbons."""
    S = 512
    im = Image.new("RGB", (S, S), (32, 136, 152))
    draw = ImageDraw.Draw(im)
    # Depth gradient from deeper cerulean-teal (top/far north) to sunlit turquoise shallows (bottom/shore)
    for y in range(S):
        t = y / float(S - 1)
        r = int(round(20 + 48 * t))
        g = int(round(108 + 72 * t))
        b = int(round(142 + 44 * t))
        draw.line([(0, y), (S, y)], fill=(r, g, b))
    # Gentle sunlit wave caustics & white surf foam lines near shoreline edge
    for wy, amp, wth, col in (
        (int(S * 0.88), 10, 18, (226, 238, 240)),
        (int(S * 0.72), 14, 11, (186, 224, 228)),
        (int(S * 0.50), 12, 8, (124, 198, 208)),
        (int(S * 0.28), 10, 6, (88, 174, 192)),
    ):
        pts = [(x, wy + int(round(amp * math.sin(2.0 * math.pi * x / 170.0)))) for x in range(0, S + 16, 16)]
        draw.line(pts, fill=col, width=wth)
    return _png_bytes(im)


def _make_raptor_skin_png() -> bytes:
    """512x512 forest-emerald & dark-jade striped Territorial Raptor skin."""
    S = 512
    im = Image.new("RGB", (S, S), (58, 108, 62))
    draw = ImageDraw.Draw(im)
    for x in range(-S, 2 * S, 48):
        draw.polygon([(x, 0), (x + 22, 0), (x + 8, S), (x - 14, S)], fill=(38, 72, 42))
    for y in range(0, S, 36):
        draw.line([(0, y), (S, y)], fill=(156, 128, 52), width=4)
    return _png_bytes(im)


def _make_palm_bark_png() -> bytes:
    """256x256 ringed tropical palm trunk bark texture."""
    S = 256
    im = Image.new("RGB", (S, S), (124, 96, 68))
    draw = ImageDraw.Draw(im)
    for y in range(0, S, 20):
        draw.rectangle([0, y, S, y + 10], fill=(108, 82, 56))
        draw.line([(0, y), (S, y)], fill=(78, 58, 38), width=3)
    return _png_bytes(im)


def _get_static_textures() -> dict[str, bytes]:
    global _STATIC_TEXTURES
    if _STATIC_TEXTURES is not None:
        return _STATIC_TEXTURES
    _STATIC_TEXTURES = {
        "tex_driftwood_oak.png": _make_driftwood_plank_png((150, 118, 82)),
        "tex_driftwood_cedar.png": _make_driftwood_plank_png((136, 98, 66)),
        "tex_driftwood_palm.png": _make_driftwood_plank_png((162, 130, 88)),
        "tex_driftwood_teak.png": _make_driftwood_plank_png((124, 92, 62)),
        "tex_thatch_weave.png": _make_thatch_weave_png(),
        "tex_thatch_door.png": _make_thatch_door_png(),
        "tex_basalt_rock.png": _make_basalt_rock_png(),
        "tex_ocean_surf.png": _make_ocean_surf_png(),
        "tex_raptor_skin.png": _make_raptor_skin_png(),
        "tex_palm_bark.png": _make_palm_bark_png(),
    }
    return _STATIC_TEXTURES


def _draw_raptor_footprint(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: int, col: tuple[int, int, int]) -> None:
    """Stylized 3-toed dinosaur footprint baked cleanly into the sandy hunting corridor."""
    # Heel pad
    draw.ellipse([cx - scale // 2, cy, cx + scale // 2, cy + scale], fill=col)
    # Three splayed claws
    draw.polygon([(cx, cy + 2), (cx - scale // 5, cy - scale), (cx + scale // 5, cy - scale)], fill=col)
    draw.polygon([(cx - scale // 4, cy + 4), (cx - scale, cy - int(scale * 0.72)), (cx - int(scale * 0.45), cy - int(scale * 0.25))], fill=col)
    draw.polygon([(cx + scale // 4, cy + 4), (cx + scale, cy - int(scale * 0.72)), (cx + int(scale * 0.45), cy - int(scale * 0.25))], fill=col)


def _make_beach_floor_png(layout: dict) -> bytes:
    """Render one master 2048x1664 sunlit tropical island beach floor texture (zero Z-fighting!)."""
    W, H = 2048, 1664
    rng = random.Random(int(layout["seed"]) * 7919 + 42)
    # Rich mid-tone warm golden-tan beach sand (keeps white Panda robot sharply legible!)
    im = Image.new("RGB", (W, H), (192, 166, 122))
    draw = ImageDraw.Draw(im)

    def wx_to_px(x: float) -> int:
        return int(round((x + ARENA_HALF_X) / (2.0 * ARENA_HALF_X) * W))

    def wy_to_py(y: float) -> int:
        return int(round((ARENA_HALF_Y - y) / (2.0 * ARENA_HALF_Y) * H))

    # 1. Subtle coastal sand wave ripples & organic mineral flecks
    for y in range(0, H, 16):
        shade = int(round(8.0 * math.sin(y / 38.0)))
        col = (192 + shade, 166 + shade, 122 + shade // 2)
        draw.rectangle([0, y, W, y + 16], fill=col)

    # Wet darker sand tidal margin along North shoreline (y > 3.15 m)
    wet_y1 = wy_to_py(3.15)
    for y in range(0, wet_y1):
        t = 1.0 - (y / float(max(wet_y1, 1)))
        r = int(round(192 - 48 * t))
        g = int(round(166 - 42 * t))
        b = int(round(122 - 30 * t))
        draw.line([(0, y), (W, y)], fill=(r, g, b))
    # Subtle lacy foam strand at very northern rim
    foam_pts = [(x, 18 + int(round(10 * math.sin(x / 68.0)))) for x in range(0, W + 32, 32)]
    draw.line(foam_pts, fill=(214, 226, 226), width=10)

    # Scatter small natural beach pebbles & darker sand patches
    for _ in range(900):
        px = rng.randint(12, W - 12)
        py = rng.randint(wet_y1 + 10, H - 12)
        rad = rng.randint(2, 6)
        d = rng.randint(-26, 16)
        draw.ellipse([px - rad, py - rad, px + rad, py + rad], fill=(182 + d, 158 + d, 118 + d))

    side = int(layout["bypass_side"])
    rg = layout["ridge"]
    rx, _ = rg["pos"]
    rhx, _ = rg["half"]

    # 2. Territorial Raptor Central Direct Sandy Corridor (warm terracotta-ochre warning track + raptor prints)
    if side > 0:
        dx0, dx1 = wx_to_px(-ARENA_HALF_X + 0.16), wx_to_px(rx - rhx - 0.06)
        bx0, bx1 = wx_to_px(rx + rhx + 0.10), wx_to_px(ARENA_HALF_X - 0.16)
    else:
        dx0, dx1 = wx_to_px(rx + rhx + 0.06), wx_to_px(ARENA_HALF_X - 0.16)
        bx0, bx1 = wx_to_px(-ARENA_HALF_X + 0.16), wx_to_px(rx - rhx - 0.10)

    cy0, cy1 = wy_to_py(DINO_CORRIDOR_Y_HALF), wy_to_py(-DINO_CORRIDOR_Y_HALF)
    draw.rectangle([dx0, cy0, dx1, cy1], fill=(186, 128, 102))
    # Subtle diagonal weathered hazard bands clipped cleanly inside box
    band_layer = Image.new("RGB", (max(2, dx1 - dx0), max(2, cy1 - cy0)), (186, 128, 102))
    bdraw = ImageDraw.Draw(band_layer)
    bw, bh = band_layer.size
    for sx in range(-bh, bw + bh, 96):
        bdraw.polygon([(sx, 0), (sx + 32, 0), (sx + 32 - bh, bh), (sx - bh, bh)], fill=(170, 104, 82))
    im.paste(band_layer, (dx0, cy0))
    # Crisp crimson-terracotta perimeter framing the Raptor hunting zone
    draw.rectangle([dx0, cy0, dx1, cy1], outline=(168, 44, 34), width=12)
    draw.rectangle([dx0 + 14, cy0 + 14, dx1 - 14, cy1 - 14], outline=(228, 184, 86), width=5)

    # Bake 3-toed raptor tracks down the hunting corridor
    for ty_w in (-0.82, -0.25, 0.32, 0.85):
        tx_px = wx_to_px(float(layout["dino_patrol"]["x"]))
        ty_px = wy_to_py(ty_w)
        _draw_raptor_footprint(draw, tx_px - 22, ty_px, 24, (132, 74, 56))
        _draw_raptor_footprint(draw, tx_px + 28, ty_px + 26, 24, (132, 74, 56))

    # 3. Screened Coastal Boulder Ridge Bypass Trail (sage-moss border + clean packed sand trail + subtle directional stones)
    draw.rectangle([bx0, cy0 - 36, bx1, cy1 + 36], fill=(144, 174, 134), outline=(56, 118, 72), width=10)
    trail_pad = 54
    if bx1 - bx0 > 2 * trail_pad + 40:
        draw.rectangle([bx0 + trail_pad, cy0 - 24, bx1 - trail_pad, cy1 + 24], fill=(198, 182, 146))
    bmid = (bx0 + bx1) // 2
    for cy_w in (-0.85, 0.0, 0.85):
        py = wy_to_py(cy_w)
        draw.polygon(
            [(bmid, py - 38), (bmid - 42, py + 8), (bmid - 18, py + 8), (bmid, py - 12), (bmid + 18, py + 8), (bmid + 42, py + 8)],
            fill=(56, 126, 76),
        )

    # 4. North Driftwood Material Rack Staging Mat
    nx, ny = layout["supply_rack"]["pos"]
    sx0, sx1 = wx_to_px(nx - 1.56), wx_to_px(nx + 1.56)
    sy0, sy1 = wy_to_py(ny + 0.56), wy_to_py(ny - 0.54)
    draw.rectangle([sx0, sy0, sx1, sy1], fill=(158, 128, 86), outline=(104, 74, 44), width=10)
    for px in range(sx0 + 28, sx1, 36):
        draw.line([(px, sy0 + 8), (px, sy1 - 8)], fill=(128, 98, 62), width=3)

    # 5. South Beach-Camp Shelter Foundation Timber Deck Apron
    shx, shy = layout["shelter"]["pos"]
    fx0, fx1 = wx_to_px(shx - SHELTER_HALF_X - 0.14), wx_to_px(shx + SHELTER_HALF_X + 0.14)
    fy0, fy1 = wy_to_py(shy + 0.72), wy_to_py(shy - 0.44)
    draw.rectangle([fx0, fy0, fx1, fy1], fill=(144, 112, 74), outline=(88, 62, 38), width=10)
    for py in range(fy0 + 20, fy1, 24):
        draw.line([(fx0 + 8, py), (fx1 - 8, py)], fill=(112, 84, 52), width=3)
    # Highlight each of the 5 shelter slot pads on the timber deck (amber wall slots, golden-green center doorway)
    for sl in layout["shelter"]["slots"]:
        slx, sly = sl["pos"]
        p0x, p1x = wx_to_px(slx - 0.19), wx_to_px(slx + 0.19)
        p0y, p1y = wy_to_py(sly + 0.12), wy_to_py(sly - 0.12)
        scol = (196, 152, 72) if sl["kind"] == "door_panel" else (172, 134, 82)
        ocol = (228, 188, 76) if sl["kind"] == "door_panel" else (112, 82, 48)
        draw.rectangle([p0x, p0y, p1x, p1y], fill=scol, outline=ocol, width=6)

    # 5b. South Beach Campfire Stone Hearth Clearing Pad
    cf = layout["campfire"]
    cfx, cfy = cf["pos"]
    cf_px, cf_py = wx_to_px(cfx), wy_to_py(cfy - 0.04)
    draw.ellipse([cf_px - 96, cf_py - 84, cf_px + 96, cf_py + 84], fill=(136, 118, 92), outline=(88, 76, 62), width=8)
    draw.ellipse([cf_px - 58, cf_py - 48, cf_px + 58, cf_py + 48], fill=(92, 82, 72))

    # Coastal beach clearing grass/dune outer trim border
    draw.rectangle([10, 10, W - 10, H - 10], outline=(112, 128, 84), width=10)
    return _png_bytes(im)


def _load_panda_sections() -> dict[str, str]:
    """Parse official Franka Emika Panda MJCF and configure high-friction stiff finger pads."""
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
                geom.set("friction", "2.0 0.01 0.001")
                geom.set("condim", "4")

    # Real Franka Emika Hand split-tendon actuator: +-100 N total (50 N/finger)
    for act in root.iter("general"):
        if act.attrib.get("name") == "actuator8":
            act.set("forcerange", "-100 100")
            act.set("ctrlrange", "0 0.04")
            act.set("gainprm", "5500 0 0")
            act.set("biasprm", "0 -5500 -90")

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
                    "pos": "0.0 -0.095 -0.020",
                    "xyaxes": "-1 0 0 0 0.8895 -0.4568",
                    "fovy": "72",
                },
            )
    link0.set("pos", "0 0 0.24")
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


def _build_material_xml(mat: dict) -> str:
    """Driftwood timber/thatch wall beam or woven thatch door panel with parallel friction grasp handle."""
    name = mat["name"]
    kind = mat["kind"]
    mass = float(mat["mass"])
    px, py, pz = mat["pos"]
    yaw = float(mat["yaw"])
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)

    if kind == "door_panel":
        return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 0.155" mass="{mass:.2f}" diaginertia="0.0110 0.0095 0.0085"/>
      <!-- Convex collision primitives (group 3, wide face along local X, 34 mm handle thin along local Y) -->
      <geom name="{name}_foot_c" type="box" size="0.162 0.084 0.014" pos="0 0 0.014" group="3" friction="0.95 0.01 0.001"/>
      <geom name="{name}_slab_c" type="box" size="0.160 0.022 0.160" pos="0 0 0.188" group="3" friction="0.88 0.01 0.001"/>
      <geom name="{name}_post_l_c" type="box" size="0.014 0.015 0.032" pos="-0.072 0 0.368" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.014 0.015 0.032" pos=" 0.072 0 0.368" group="3"/>
      <geom name="{name}_handle_c" type="box" size="0.068 0.017 0.022" pos="0 0 0.405" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
      <!-- Visual Woven Thatch Door Panel framed in coastal driftwood timber -->
      <geom name="{name}_v_foot" type="box" size="0.160 0.082 0.014" pos="0 0 0.014" material="driftwood_teak" contype="0" conaffinity="0"/>
      <geom name="{name}_v_slab" type="box" size="0.156 0.020 0.158" pos="0 0 0.186" material="thatch_door" contype="0" conaffinity="0"/>
      <geom name="{name}_v_stile_l" type="box" size="0.022 0.026 0.162" pos="-0.142 0 0.186" material="driftwood_teak" contype="0" conaffinity="0"/>
      <geom name="{name}_v_stile_r" type="box" size="0.022 0.026 0.162" pos=" 0.142 0 0.186" material="driftwood_teak" contype="0" conaffinity="0"/>
      <geom name="{name}_v_rail_t" type="box" size="0.160 0.027 0.022" pos="0 0 0.330" material="driftwood_teak" contype="0" conaffinity="0"/>
      <geom name="{name}_v_rail_b" type="box" size="0.160 0.027 0.022" pos="0 0 0.044" material="driftwood_teak" contype="0" conaffinity="0"/>
      <geom name="{name}_v_ring" type="cylinder" size="0.028 0.028" pos="0.06 0 0.190" euler="1.5708 0 0" material="brass_accent" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_l" type="box" size="0.014 0.015 0.032" pos="-0.072 0 0.368" material="rope_lashing" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.014 0.015 0.032" pos=" 0.072 0 0.368" material="rope_lashing" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.084 0.017 0.019" pos="0 0 0.405" material="amber_grip" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 0.405" size="0.008" rgba="1 0.82 0.1 0"/>
    </body>"""

    variant_mat = {
        "driftwood_oak": "driftwood_oak",
        "driftwood_cedar": "driftwood_cedar",
        "driftwood_palm": "driftwood_palm",
        "driftwood_teak": "driftwood_teak",
    }.get(mat.get("variant", "driftwood_oak"), "driftwood_oak")

    return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 0.145" mass="{mass:.2f}" diaginertia="0.0095 0.0080 0.0075"/>
      <!-- Convex collision primitives (group 3, wide wall face along local X, 34 mm handle thin along local Y) -->
      <geom name="{name}_foot_c" type="box" size="0.158 0.082 0.014" pos="0 0 0.014" group="3" friction="0.95 0.01 0.001"/>
      <geom name="{name}_slab_c" type="box" size="0.156 0.022 0.150" pos="0 0 0.178" group="3" friction="0.88 0.01 0.001"/>
      <geom name="{name}_post_l_c" type="box" size="0.014 0.015 0.034" pos="-0.068 0 0.355" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.014 0.015 0.034" pos=" 0.068 0 0.355" group="3"/>
      <geom name="{name}_handle_c" type="box" size="0.066 0.017 0.022" pos="0 0 0.390" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
      <!-- Visual Driftwood Timber & Lashed Thatch Wall Beam -->
      <geom name="{name}_v_foot" type="box" size="0.156 0.080 0.014" pos="0 0 0.014" material="{variant_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_thatch" type="box" size="0.148 0.019 0.144" pos="0 0 0.176" material="thatch_weave" contype="0" conaffinity="0"/>
      <geom name="{name}_v_log_b" type="box" size="0.156 0.025 0.024" pos="0 0 0.050" material="{variant_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_log_m" type="box" size="0.156 0.025 0.022" pos="0 0 0.176" material="{variant_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_log_t" type="box" size="0.156 0.025 0.024" pos="0 0 0.304" material="{variant_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_upright_l" type="box" size="0.022 0.027 0.150" pos="-0.138 0 0.178" material="{variant_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_upright_r" type="box" size="0.022 0.027 0.150" pos=" 0.138 0 0.178" material="{variant_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_rope_l" type="box" size="0.010 0.029 0.152" pos="-0.105 0 0.178" material="rope_lashing" contype="0" conaffinity="0"/>
      <geom name="{name}_v_rope_r" type="box" size="0.010 0.029 0.152" pos=" 0.105 0 0.178" material="rope_lashing" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_l" type="box" size="0.014 0.015 0.034" pos="-0.068 0 0.355" material="rope_lashing" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.014 0.015 0.034" pos=" 0.068 0 0.355" material="rope_lashing" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.080 0.017 0.019" pos="0 0 0.390" material="driftwood_palm" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 0.390" size="0.008" rgba="0.2 1 0.4 0"/>
    </body>"""


def _build_shelter_xml(layout: dict) -> str:
    """South Beach-Camp Shelter Foundation with 5 recessed slots + physical hinged wooden doorway security bar."""
    sh = layout["shelter"]
    shx, shy = sh["pos"]
    parts: list[str] = []

    # Outer driftwood foundation skirt logs framing the rear & side edges (flush floor inside slots at z=0)
    parts.append(
        f'<geom name="shelter_rear_curb_c" type="box" size="{SHELTER_HALF_X+0.06:.3f} 0.045 0.065" '
        f'pos="{shx:.3f} {shy-0.165:.3f} 0.065" group="3"/>'
    )
    parts.append(
        f'<geom name="shelter_rear_curb_v" type="box" size="{SHELTER_HALF_X+0.10:.3f} 0.055 0.075" '
        f'pos="{shx:.3f} {shy-0.165:.3f} 0.075" material="driftwood_teak" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="shelter_flank_w_v" type="box" size="0.075 0.24 0.09" '
        f'pos="{shx-SHELTER_HALF_X-0.06:.3f} {shy-0.04:.3f} 0.09" material="driftwood_teak" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="shelter_flank_e_v" type="box" size="0.075 0.24 0.09" '
        f'pos="{shx+SHELTER_HALF_X+0.06:.3f} {shy-0.04:.3f} 0.09" material="driftwood_teak" contype="0" conaffinity="0"/>'
    )

    # 6 sturdy vertical timber structural posts framing all 5 slots cleanly (offsets -1.55, -0.93, -0.31, +0.31, +0.93, +1.55)
    # Inner clearance per slot = 0.62 - 0.10 = 0.52 m (+/-0.26 m vs beam +/-0.16 m -> generous 100 mm margin!)
    post_xs = (-1.55, -0.93, -0.31, 0.31, 0.93, 1.55)
    for pi, pdx in enumerate(post_xs):
        is_door_post = abs(pdx) < 0.40
        h_half = 0.58 if is_door_post else 0.42
        px = shx + pdx
        parts.append(
            f'<geom name="shelter_post_{pi}_c" type="box" size="0.048 0.075 {h_half:.3f}" '
            f'pos="{px:.3f} {shy-0.01:.3f} {h_half:.3f}" group="3"/>'
        )
        parts.append(
            f'<geom name="shelter_post_{pi}_v" type="cylinder" size="0.052 {h_half+0.02:.3f}" '
            f'pos="{px:.3f} {shy-0.01:.3f} {h_half+0.02:.3f}" material="driftwood_cedar" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="shelter_post_{pi}_rope" type="cylinder" size="0.058 0.032" '
            f'pos="{px:.3f} {shy-0.01:.3f} {2.0*h_half-0.06:.3f}" material="rope_lashing" contype="0" conaffinity="0"/>'
        )

    # Recessed slot cheek guides & status markers for each of the 5 slots
    for sl in sh["slots"]:
        sname = sl["name"]
        slx, sly = sl["pos"]
        is_door = sl["kind"] == "door_panel"
        cheek_x = 0.222 if is_door else 0.215
        parts.append(
            f'<geom name="{sname}_cheek_l_c" type="box" size="0.016 0.088 0.085" '
            f'pos="{slx-cheek_x:.3f} {sly:.3f} 0.085" group="3"/>'
        )
        parts.append(
            f'<geom name="{sname}_cheek_r_c" type="box" size="0.016 0.088 0.085" '
            f'pos="{slx+cheek_x:.3f} {sly:.3f} 0.085" group="3"/>'
        )
        parts.append(
            f'<geom name="{sname}_cheek_l_v" type="box" size="0.018 0.090 0.105" '
            f'pos="{slx-cheek_x:.3f} {sly:.3f} 0.105" material="driftwood_teak" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{sname}_cheek_r_v" type="box" size="0.018 0.090 0.105" '
            f'pos="{slx+cheek_x:.3f} {sly:.3f} 0.105" material="driftwood_teak" contype="0" conaffinity="0"/>'
        )
        parts.append(f'<site name="{sname}_center" pos="{slx:.3f} {sly:.3f} 0.02" size="0.015" rgba="0.2 0.9 0.4 0"/>')

    # Overhead driftwood roof lintel & slender woven thatch doorway pergola (high & trim so latch stays clearly visible!)
    parts.append(
        f'<geom name="shelter_lintel_v" type="box" size="{SHELTER_HALF_X+0.12:.3f} 0.068 0.048" '
        f'pos="{shx:.3f} {shy-0.01:.3f} 0.90" material="driftwood_oak" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="shelter_door_lintel_v" type="box" size="0.44 0.075 0.052" '
        f'pos="{shx:.3f} {shy-0.01:.3f} 1.32" material="driftwood_teak" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="shelter_thatch_eave_l" type="box" size="0.28 0.13 0.024" '
        f'pos="{shx-0.20:.3f} {shy-0.02:.3f} 1.44" euler="0 -0.34 0" material="thatch_weave" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="shelter_thatch_eave_r" type="box" size="0.28 0.13 0.024" '
        f'pos="{shx+0.20:.3f} {shy-0.02:.3f} 1.44" euler="0 0.34 0" material="thatch_weave" contype="0" conaffinity="0"/>'
    )

    # Camp Security Lantern Beacon atop left doorway post (Red-Orange unlatched -> Emerald Green secured!)
    parts.append(
        f'<geom name="shelter_lantern_post" type="cylinder" size="0.024 0.14" '
        f'pos="{shx-0.31:.3f} {shy+0.02:.3f} 1.44" material="basalt_dark" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="shelter_lantern_cap" type="cylinder" size="0.092 0.022" '
        f'pos="{shx-0.31:.3f} {shy+0.02:.3f} 1.66" material="driftwood_teak" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="shelter_signal_lamp" type="sphere" size="0.092" '
        f'pos="{shx-0.31:.3f} {shy+0.02:.3f} 1.56" material="led_unlatched" contype="0" conaffinity="0"/>'
    )

    # Left doorway wooden catch bracket + Right doorway hinge mount & Physical Hinged Wooden Security Bar Latch
    lx = shx + LATCH_OFFSET_X
    ly = shy + LATCH_OFFSET_Y
    lz = LATCH_PIVOT_Z
    parts.append(
        f'<geom name="latch_catch_bracket_v" type="box" size="0.040 0.075 0.058" '
        f'pos="{shx-LATCH_OFFSET_X:.3f} {ly-0.02:.3f} {lz+0.08:.3f}" material="brass_accent" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="latch_hinge_plate_v" type="box" size="0.044 0.075 0.058" '
        f'pos="{lx:.3f} {ly-0.065:.3f} {lz:.3f}" material="brass_accent" contype="0" conaffinity="0"/>'
    )
    parts.append(f"""
    <body name="shelter_latch_bar" pos="{lx:.3f} {ly:.3f} {lz:.3f}">
      <!-- Positive hinge angle around (0, -1, 0) swings tip from (0,0,+L) to (-L*sin(a), 0, +L*cos(a)) right across doorway! -->
      <joint name="shelter_latch_hinge" type="hinge" axis="0 -1 0" range="0.0 1.40" damping="0.35" frictionloss="0.45"/>
      <inertial pos="0 0 {LATCH_GRIP_LEN*0.5:.3f}" mass="0.22" diaginertia="0.002 0.002 0.0005"/>
      <!-- Real contact collision bar + 32 mm parallel-sided grasp lug -->
      <geom name="latch_bar_c" type="capsule" fromto="0 0 0 0 0 {LATCH_GRIP_LEN:.3f}" size="0.011" group="3"/>
      <geom name="latch_lug_c" type="box" size="0.024 0.016 0.024" pos="0 0 {LATCH_GRIP_LEN:.3f}" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
      <!-- Visual weathered wooden security crossbar + bright amber grasp handle extending across full doorway -->
      <geom name="latch_pivot_v" type="cylinder" size="0.028 0.030" pos="0 0 0" euler="1.5708 0 0" material="brass_accent" contype="0" conaffinity="0"/>
      <geom name="latch_bar_v" type="box" size="0.026 0.022 {LATCH_BAR_VIS_LEN*0.50:.3f}" pos="0 0 {LATCH_BAR_VIS_LEN*0.48:.3f}" material="amber_grip" contype="0" conaffinity="0"/>
      <geom name="latch_lug_v" type="box" size="0.030 0.024 0.030" pos="0 0 {LATCH_GRIP_LEN:.3f}" material="brass_accent" contype="0" conaffinity="0"/>
      <geom name="latch_tip_v" type="box" size="0.032 0.024 0.030" pos="0 0 {LATCH_BAR_VIS_LEN:.3f}" material="brass_accent" contype="0" conaffinity="0"/>
      <site name="shelter_latch_tip" pos="0 0 {LATCH_GRIP_LEN:.3f}" size="0.009" rgba="1 0.55 0.1 0"/>
    </body>""")

    return "\n    ".join(parts)


def _build_campfire_xml(layout: dict) -> str:
    """South Beach Campfire stone hearth ring + physical sliding flint-striker carriage (non-prehensile push)."""
    cf = layout["campfire"]
    cx, cy = cf["pos"]
    rail_y = float(cf["rail_y"])
    sx0 = float(cf["striker_x0"])
    sz = float(cf["striker_z"])
    travel = float(cf["travel_m"])
    fy = cy - 0.10
    parts: list[str] = []

    # Solid hearth pedestal collision box kept strictly south of the slide rail (clear of robot arm)
    parts.append(
        f'<geom name="campfire_hearth_c" type="box" size="0.30 0.14 0.14" '
        f'pos="{cx:.3f} {fy:.3f} 0.14" group="3"/>'
    )
    # Stone fire-ring visual cobbles arranged around charred kindling pit
    parts.append(
        f'<geom name="campfire_ash_pit" type="cylinder" size="0.23 0.032" '
        f'pos="{cx:.3f} {fy:.3f} 0.032" material="basalt_dark" contype="0" conaffinity="0"/>'
    )
    for ci in range(8):
        ang = ci * (2.0 * math.pi / 8.0) + 0.22
        rx = cx + (0.238 + 0.014 * math.sin(ci * 2.1)) * math.cos(ang)
        ry = fy + (0.192 + 0.012 * math.cos(ci * 1.7)) * math.sin(ang)
        sx_s = 0.076 + 0.018 * ((ci * 3) % 4) / 3.0
        sy_s = 0.064 + 0.016 * ((ci * 5 + 1) % 4) / 3.0
        sz_s = 0.062 + 0.022 * ((ci * 7 + 2) % 4) / 3.0
        yaw_s = ang + 0.35 * math.sin(ci * 1.9)
        parts.append(
            f'<geom name="campfire_stone_{ci}" type="ellipsoid" size="{sx_s:.3f} {sy_s:.3f} {sz_s:.3f}" '
            f'pos="{rx:.3f} {ry:.3f} {sz_s*0.92:.3f}" euler="0.08 -0.06 {yaw_s:.2f}" material="basalt_rock" contype="0" conaffinity="0"/>'
        )
    # Leaning driftwood kindling logs forming an authentic ARK campfire teepee
    for li in range(5):
        ang = li * (2.0 * math.pi / 5.0) + 0.15
        x0 = cx + 0.17 * math.cos(ang)
        y0 = fy + 0.14 * math.sin(ang)
        x1 = cx - 0.03 * math.cos(ang)
        y1 = fy - 0.03 * math.sin(ang)
        parts.append(
            f'<geom name="campfire_log_{li}" type="capsule" '
            f'fromto="{x0:.3f} {y0:.3f} 0.055 {x1:.3f} {y1:.3f} 0.255" '
            f'size="0.026" material="driftwood_teak" contype="0" conaffinity="0"/>'
        )
    # Glowing embers & multi-tongue stylized flames (invisible when unlit -> roaring camp flames once ignited!)
    parts.append(
        f'<geom name="campfire_embers_v" type="ellipsoid" size="0.14 0.115 0.042" '
        f'pos="{cx:.3f} {fy:.3f} 0.072" material="embers_off" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="campfire_flame_outer" type="capsule" '
        f'fromto="{cx-0.025:.3f} {fy-0.015:.3f} 0.140 {cx-0.060:.3f} {fy-0.030:.3f} 0.375" '
        f'size="0.046" material="flame_off" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="campfire_flame_outer_b" type="capsule" '
        f'fromto="{cx+0.032:.3f} {fy+0.018:.3f} 0.135 {cx+0.068:.3f} {fy+0.024:.3f} 0.340" '
        f'size="0.042" material="flame_off" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="campfire_flame_mid" type="capsule" '
        f'fromto="{cx+0.008:.3f} {fy-0.008:.3f} 0.155 {cx+0.020:.3f} {fy-0.018:.3f} 0.435" '
        f'size="0.038" material="flame_off" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="campfire_flame_mid_b" type="capsule" '
        f'fromto="{cx-0.036:.3f} {fy+0.026:.3f} 0.130 {cx-0.018:.3f} {fy+0.044:.3f} 0.320" '
        f'size="0.034" material="flame_off" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="campfire_flame_core" type="capsule" '
        f'fromto="{cx:.3f} {fy:.3f} 0.125 {cx-0.006:.3f} {fy+0.006:.3f} 0.305" '
        f'size="0.032" material="flame_off" contype="0" conaffinity="0"/>'
    )

    # Guided flint-striker slide rail along the north rim of the hearth (visual stanchions + twin guide rods + spark anvil)
    for si, dx in enumerate((-0.21, 0.21)):
        parts.append(
            f'<geom name="campfire_rail_post_{si}" type="cylinder" size="0.026 0.165" '
            f'pos="{cx+dx:.3f} {rail_y:.3f} 0.165" material="driftwood_cedar" contype="0" conaffinity="0"/>'
        )
    parts.append(
        f'<geom name="campfire_rail_rod_a" type="capsule" '
        f'fromto="{cx-0.21:.3f} {rail_y-0.026:.3f} 0.330 {cx+0.21:.3f} {rail_y-0.026:.3f} 0.330" '
        f'size="0.011" material="basalt_dark" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="campfire_rail_rod_b" type="capsule" '
        f'fromto="{cx-0.21:.3f} {rail_y+0.026:.3f} 0.330 {cx+0.21:.3f} {rail_y+0.026:.3f} 0.330" '
        f'size="0.011" material="basalt_dark" contype="0" conaffinity="0"/>'
    )
    # Pyrite spark-strike anvil at the +X end of the slide rail
    parts.append(
        f'<geom name="campfire_spark_anvil" type="box" size="0.026 0.044 0.052" '
        f'pos="{cx+0.195:.3f} {rail_y:.3f} {sz:.3f}" material="brass_accent" contype="0" conaffinity="0"/>'
    )
    parts.append(f"""
    <body name="campfire_striker" pos="{sx0:.3f} {rail_y:.3f} {sz:.3f}">
      <joint name="campfire_striker_slide" type="slide" axis="1 0 0" range="0.0 {travel:.3f}" damping="4.5" frictionloss="1.2"/>
      <inertial pos="0 0 0" mass="1.15" diaginertia="0.004 0.004 0.004"/>
      <!-- Real contact collision striker sled (64 mm along X push axis, 84 mm wide along Y, 96 mm tall) -->
      <geom name="striker_block_c" type="box" size="0.032 0.042 0.048" pos="0 0 0" group="3" friction="1.4 0.01 0.001" solref="0.004 1"/>
      <!-- Visual flint-striker carriage with bright amber push face & volcanic flint striker nose -->
      <geom name="striker_sled_v" type="box" size="0.032 0.042 0.044" pos="0 0 0" material="driftwood_teak" contype="0" conaffinity="0"/>
      <geom name="striker_paddle_v" type="box" size="0.011 0.046 0.050" pos="-0.028 0 0.004" material="amber_grip" contype="0" conaffinity="0"/>
      <geom name="striker_flint_v" type="box" size="0.020 0.024 0.030" pos="0.030 0 -0.004" material="basalt_rock" contype="0" conaffinity="0"/>
      <geom name="striker_band_v" type="box" size="0.010 0.045 0.048" pos="0.002 0 0" material="brass_accent" contype="0" conaffinity="0"/>
      <site name="campfire_striker_site" pos="0 0 0" size="0.009" rgba="1 0.5 0.1 0"/>
    </body>""")

    return "\n    ".join(parts)


def _build_palm_tree_xml(idx: int, x: float, y: float, height: float, lean_x: float = 0.14) -> str:
    """Original procedural tropical coastal coconut palm tree (strictly visual-only outside playable bounds)."""
    top_x = x + lean_x * height
    parts = [
        f'<geom name="palm_trunk_{idx}_a" type="capsule" fromto="{x:.2f} {y:.2f} 0.0 {x+0.45*lean_x*height:.2f} {y:.2f} {0.52*height:.2f}" size="0.11" material="palm_bark" contype="0" conaffinity="0"/>',
        f'<geom name="palm_trunk_{idx}_b" type="capsule" fromto="{x+0.45*lean_x*height:.2f} {y:.2f} {0.52*height:.2f} {top_x:.2f} {y:.2f} {height:.2f}" size="0.085" material="palm_bark" contype="0" conaffinity="0"/>',
        f'<geom name="palm_crown_{idx}" type="sphere" size="0.13" pos="{top_x:.2f} {y:.2f} {height:.2f}" material="driftwood_teak" contype="0" conaffinity="0"/>',
    ]
    for fi in range(7):
        ang = fi * (2.0 * math.pi / 7.0) + 0.35 * idx
        ca, sa = math.cos(ang), math.sin(ang)
        # Two-segment arching frond: rises from crown then droops organically outward
        p1x, p1y, p1z = top_x + 0.42 * ca, y + 0.42 * sa, height + 0.14
        p2x, p2y, p2z = top_x + 0.94 * ca, y + 0.94 * sa, height - 0.10
        fmat = "palm_frond" if fi % 2 == 0 else "palm_frond_dark"
        parts.append(
            f'<geom name="palm_frond_{idx}_{fi}_a" type="capsule" fromto="{top_x:.2f} {y:.2f} {height+0.02:.2f} {p1x:.2f} {p1y:.2f} {p1z:.2f}" size="0.068" material="{fmat}" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="palm_frond_{idx}_{fi}_b" type="capsule" fromto="{p1x:.2f} {p1y:.2f} {p1z:.2f} {p2x:.2f} {p2y:.2f} {p2z:.2f}" size="0.052" material="{fmat}" contype="0" conaffinity="0"/>'
        )
    return "\n    ".join(parts)


def _build_island_terrain_xml(layout: dict) -> str:
    """North ocean surf backdrop, driftwood supply rack, Coastal Basalt Rock Ridge, outer boulders & palms."""
    hx, hy = ARENA_HALF_X, ARENA_HALF_Y
    parts: list[str] = []

    # Thick hidden outer containment collision walls (group 3)
    parts.append(f'<geom name="outer_n_c" type="box" size="{hx+0.6:.2f} 0.25 1.80" pos="0 {hy+0.25:.2f} 1.80" group="3"/>')
    parts.append(f'<geom name="outer_s_c" type="box" size="{hx+0.6:.2f} 0.25 1.80" pos="0 {-hy-0.25:.2f} 1.80" group="3"/>')
    parts.append(f'<geom name="outer_w_c" type="box" size="0.25 {hy+0.6:.2f} 1.80" pos="{-hx-0.25:.2f} 0 1.80" group="3"/>')
    parts.append(f'<geom name="outer_e_c" type="box" size="0.25 {hy+0.6:.2f} 1.80" pos="{hx+0.25:.2f} 0 1.80" group="3"/>')

    # Turquoise tropical surf-edge ocean stretching beyond North shoreline + wide coastal sandy shore surround (visual-only)
    parts.append(
        f'<geom name="ocean_surf_plane" type="box" size="22.0 6.2 0.04" '
        f'pos="0.0 {hy+6.18:.2f} -0.05" material="ocean_surf" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="coastal_sand_surround" type="box" size="22.0 7.5 0.04" '
        f'pos="0.0 {-hy-0.30:.2f} -0.075" material="coastal_dune" contype="0" conaffinity="0"/>'
    )
    # Distant volcanic island sea stacks rising out of the turquoise ocean (visual-only horizon cues)
    for si, (sx, sy, sr, sh) in enumerate([(-6.5, hy + 6.4, 1.35, 1.95), (5.8, hy + 7.2, 1.65, 2.35), (0.8, hy + 8.6, 1.15, 1.45)]):
        parts.append(
            f'<geom name="sea_stack_{si}" type="ellipsoid" size="{sr:.2f} {sr*0.75:.2f} {sh:.2f}" '
            f'pos="{sx:.2f} {sy:.2f} {sh*0.42:.2f}" material="basalt_rock" contype="0" conaffinity="0"/>'
        )

    # Low coastal volcanic cliff embankments framing West & East beach borders (keep South completely open for main_cam!)
    parts.append(
        f'<geom name="coastal_berm_w" type="box" size="0.26 {hy+0.2:.2f} 0.36" '
        f'pos="{-hx-0.26:.2f} 0 0.36" material="basalt_rock" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="coastal_berm_e" type="box" size="0.26 {hy+0.2:.2f} 0.36" '
        f'pos="{hx+0.26:.2f} 0 0.36" material="basalt_rock" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="driftwood_curb_s" type="cylinder" size="0.09 {hx:.2f}" '
        f'pos="0 {-hy-0.12:.2f} 0.09" euler="0 1.5708 0" material="driftwood_teak" contype="0" conaffinity="0"/>'
    )

    # Framing tropical coconut palm trees strictly outside the navigable beach clearing (visual-only)
    parts.append(_build_palm_tree_xml(0, -hx - 0.55, hy - 0.35, 2.45, lean_x=0.14))
    parts.append(_build_palm_tree_xml(1, hx + 0.55, hy - 0.25, 2.65, lean_x=-0.14))
    parts.append(_build_palm_tree_xml(2, -hx - 0.65, -0.45, 2.25, lean_x=0.12))
    parts.append(_build_palm_tree_xml(3, hx + 0.65, -0.35, 2.35, lean_x=-0.12))

    # North Driftwood & Timber Material Rack backing log rail (0.44 m behind panel handles for clean Panda clearance)
    nx, ny = layout["supply_rack"]["pos"]
    parts.append(f'<geom name="supply_rack_rail_c" type="box" size="1.52 0.11 0.24" pos="{nx:.3f} {ny+0.44:.3f} 0.24" group="3"/>')
    parts.append(f'<geom name="supply_rack_rail_v" type="box" size="1.56 0.12 0.24" pos="{nx:.3f} {ny+0.45:.3f} 0.24" material="driftwood_cedar" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="supply_rack_log_top" type="cylinder" size="0.065 1.62" pos="{nx:.3f} {ny+0.45:.3f} 0.50" euler="0 1.5708 0" material="driftwood_oak" contype="0" conaffinity="0"/>')
    for pi, pdx in enumerate((-1.42, 0.0, 1.42)):
        parts.append(
            f'<geom name="supply_rack_post_{pi}" type="cylinder" size="0.055 0.38" '
            f'pos="{nx+pdx:.3f} {ny+0.46:.3f} 0.38" material="driftwood_teak" contype="0" conaffinity="0"/>'
        )

    # Tall Volcanic Coastal Basalt Rock Ridge (solid physical & line-of-sight screen between Raptor corridor & bypass!)
    rg = layout["ridge"]
    rx, ry = rg["pos"]
    rhx, rhy = rg["half"]
    parts.append(f'<geom name="ridge_core_c" type="box" size="{rhx:.3f} {rhy:.3f} 0.90" pos="{rx:.3f} {ry:.3f} 0.90" group="3"/>')
    # Layered stepped volcanic basalt monolith spires + mossy ledges + coastal fern crown (visual-only)
    parts.append(
        f'<geom name="ridge_base_v" type="box" size="{rhx+0.04:.3f} {rhy+0.04:.3f} 0.26" '
        f'pos="{rx:.3f} {ry:.3f} 0.26" material="basalt_rock" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="ridge_wall_v" type="box" size="{rhx-0.02:.3f} {rhy-0.04:.3f} 0.56" '
        f'pos="{rx:.3f} {ry:.3f} 0.78" material="basalt_rock" contype="0" conaffinity="0"/>'
    )
    for si, (dy, rz, sr, sh) in enumerate([(-0.78, 1.12, 0.29, 0.42), (0.0, 1.24, 0.33, 0.56), (0.76, 1.10, 0.28, 0.44)]):
        parts.append(
            f'<geom name="ridge_spire_{si}" type="ellipsoid" size="{sr:.3f} {sr*1.15:.3f} {sh:.3f}" '
            f'pos="{rx:.3f} {ry+dy:.3f} {rz:.3f}" material="basalt_rock" contype="0" conaffinity="0"/>'
        )
        # Coastal tropical fern clusters perched along ridge crest
        for fi in range(3):
            ang = fi * 2.094 + si * 0.7
            parts.append(
                f'<geom name="ridge_fern_{si}_{fi}" type="box" size="0.22 0.065 0.015" '
                f'pos="{rx+0.12*math.cos(ang):.3f} {ry+dy+0.12*math.sin(ang):.3f} {rz+sh-0.05:.3f}" '
                f'euler="0.25 0.18 {ang:.2f}" material="palm_frond" contype="0" conaffinity="0"/>'
            )

    # Outer volcanic coastal boulders along the far dinosaur-side shoreline corners
    for bd in layout["boulders"]:
        name = bd["name"]
        bx, by = bd["pos"]
        bhx, bhy = bd["half"]
        yaw = float(bd["yaw"])
        cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)
        parts.append(f"""
    <body name="{name}" pos="{bx:.3f} {by:.3f} 0.0" quat="{cq:.6f} 0 0 {sq:.6f}">
      <geom name="{name}_c" type="box" size="{bhx:.3f} {bhy:.3f} 0.32" pos="0 0 0.32" group="3"/>
      <geom name="{name}_v1" type="ellipsoid" size="{bhx*1.02:.3f} {bhy*1.02:.3f} 0.36" pos="0 0 0.28" material="basalt_rock" contype="0" conaffinity="0"/>
      <geom name="{name}_v2" type="ellipsoid" size="{bhx*0.65:.3f} {bhy*0.65:.3f} 0.24" pos="{bhx*0.24:.3f} {-bhy*0.18:.3f} 0.48" material="basalt_rock" contype="0" conaffinity="0"/>
    </body>""")

    return "\n    ".join(parts)


def _build_raptor_xml() -> str:
    """Original procedural Territorial Raptor / Dinosaur on planar slide/hinge actuators (zero game meshes)."""
    return """
    <body name="raptor_dino" pos="0 0 0">
      <joint name="dino_x" type="slide" axis="1 0 0" damping="18"/>
      <joint name="dino_y" type="slide" axis="0 1 0" damping="18"/>
      <joint name="dino_yaw" type="hinge" axis="0 0 1" damping="5.0"/>
      <inertial pos="0 0 0.42" mass="52.0" diaginertia="2.2 2.2 2.2"/>
      <!-- Clean rigid body collision cylinder (pounce/attack contact) -->
      <geom name="dino_body_c" type="cylinder" size="0.30 0.44" pos="0 0 0.46" group="3" friction="0.6 0.01 0.001"/>
      <!-- Translucent ground-level territorial aggro/pounce ring (amber patrol -> bright red aggro) -->
      <geom name="dino_aggro_ring" type="cylinder" size="0.88 0.004" pos="0 0 0.007" material="dino_ring_patrol" contype="0" conaffinity="0"/>
      <!-- Original multi-part procedural Territorial Raptor visual assembly (facing +X) -->
      <!-- Muscular hind legs & clawed feet -->
      <geom name="dino_thigh_l" type="capsule" fromto="-0.06 0.14 0.48 -0.14 0.15 0.28" size="0.075" material="raptor_skin" contype="0" conaffinity="0"/>
      <geom name="dino_thigh_r" type="capsule" fromto="-0.06 -0.14 0.48 -0.14 -0.15 0.28" size="0.075" material="raptor_skin" contype="0" conaffinity="0"/>
      <geom name="dino_shin_l" type="capsule" fromto="-0.14 0.15 0.28 -0.02 0.15 0.06" size="0.048" material="raptor_skin" contype="0" conaffinity="0"/>
      <geom name="dino_shin_r" type="capsule" fromto="-0.14 -0.15 0.28 -0.02 -0.15 0.06" size="0.048" material="raptor_skin" contype="0" conaffinity="0"/>
      <geom name="dino_foot_l" type="box" size="0.11 0.055 0.024" pos="0.03 0.15 0.024" material="dino_claw" contype="0" conaffinity="0"/>
      <geom name="dino_foot_r" type="box" size="0.11 0.055 0.024" pos="0.03 -0.15 0.024" material="dino_claw" contype="0" conaffinity="0"/>
      <!-- Sleek horizontal predatory torso + lighter belly + long stiff counter-balance tail -->
      <geom name="dino_torso" type="capsule" fromto="-0.22 0 0.50 0.20 0 0.58" size="0.165" material="raptor_skin" contype="0" conaffinity="0"/>
      <geom name="dino_belly" type="ellipsoid" size="0.20 0.13 0.11" pos="0.0 0 0.46" material="dino_belly" contype="0" conaffinity="0"/>
      <geom name="dino_tail_a" type="capsule" fromto="-0.22 0 0.50 -0.58 0 0.54" size="0.085" material="raptor_skin" contype="0" conaffinity="0"/>
      <geom name="dino_tail_b" type="capsule" fromto="-0.58 0 0.54 -0.92 0 0.58" size="0.045" material="raptor_skin" contype="0" conaffinity="0"/>
      <!-- S-curved neck, angular raptor head, snapping snout, glowing amber eyes & dorsal crest plumes -->
      <geom name="dino_neck" type="capsule" fromto="0.18 0 0.58 0.36 0 0.80" size="0.082" material="raptor_skin" contype="0" conaffinity="0"/>
      <geom name="dino_skull" type="box" size="0.16 0.075 0.068" pos="0.48 0 0.84" material="raptor_skin" contype="0" conaffinity="0"/>
      <geom name="dino_jaw" type="box" size="0.13 0.060 0.032" pos="0.49 0 0.76" euler="0 0.12 0" material="dino_belly" contype="0" conaffinity="0"/>
      <geom name="dino_eye_l" type="sphere" size="0.022" pos="0.46 0.072 0.87" material="amber_grip" contype="0" conaffinity="0"/>
      <geom name="dino_eye_r" type="sphere" size="0.022" pos="0.46 -0.072 0.87" material="amber_grip" contype="0" conaffinity="0"/>
      <!-- Forelimbs -->
      <geom name="dino_arm_l" type="capsule" fromto="0.18 0.14 0.52 0.34 0.15 0.40" size="0.036" material="raptor_skin" contype="0" conaffinity="0"/>
      <geom name="dino_arm_r" type="capsule" fromto="0.18 -0.14 0.52 0.34 -0.15 0.40" size="0.036" material="raptor_skin" contype="0" conaffinity="0"/>
      <!-- Feathered dorsal/head crest & status beacon (warm orange patrol -> blazing crimson aggro!) -->
      <geom name="dino_crest_1" type="box" size="0.11 0.018 0.048" pos="0.34 0 0.92" euler="0 -0.28 0" material="dino_crest_patrol" contype="0" conaffinity="0"/>
      <geom name="dino_crest_2" type="box" size="0.09 0.018 0.042" pos="0.22 0 0.80" euler="0 -0.35 0" material="dino_crest_patrol" contype="0" conaffinity="0"/>
      <geom name="dino_beacon" type="sphere" size="0.068" pos="0.42 0 1.06" material="dino_beacon_patrol" contype="0" conaffinity="0"/>
      <site name="dino_eye" pos="0.54 0 0.86" size="0.01" rgba="1 0.2 0.1 0"/>
    </body>"""


def build_model(layout: dict) -> mujoco.MjModel:
    """Compile the full MuJoCo MjModel for `layout` using flat-basename in-memory assets."""
    panda = _load_panda_sections()
    assets: dict[str, bytes] = {}
    assets.update(_load_panda_assets())
    assets.update(_get_static_textures())
    assets["tex_beach_floor.png"] = _make_beach_floor_png(layout)

    main_cam_pos = (0.0, -7.85, 6.45)
    main_cam_tgt = (0.0, 0.10, 0.35)
    main_xyaxes = _camera_xyaxes(main_cam_pos, main_cam_tgt)

    hero_pos = (1.75 * int(layout["bypass_side"]), -3.20, 2.35)
    hero_tgt = (0.0, 0.35, 0.42)
    hero_xyaxes = _camera_xyaxes(hero_pos, hero_tgt)

    sun_az = math.radians(layout.get("lighting", {}).get("sun_azimuth_deg", 16.0))
    wt = float(layout.get("lighting", {}).get("warm_tint", 0.55))
    sun_dir = f"{math.sin(sun_az)*0.48:.3f} {math.cos(sun_az)*0.42:.3f} -0.76"
    sun_diff = f"{0.48 + 0.04*wt:.3f} {0.44 + 0.03*wt:.3f} {0.38 - 0.02*wt:.3f}"

    shelter_xml = _build_shelter_xml(layout)
    campfire_xml = _build_campfire_xml(layout)
    terrain_xml = _build_island_terrain_xml(layout)
    materials_xml = "\n".join(_build_material_xml(m) for m in layout["materials"])
    raptor_xml = _build_raptor_xml()
    cfx, cfy = layout["campfire"]["pos"]

    hx, hy = ARENA_HALF_X, ARENA_HALF_Y

    xml = f"""<mujoco model="ark_survival_ascended_beach_shelter">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.002" integrator="implicitfast" cone="elliptic" impratio="10"/>

  <statistic extent="8.0" center="0 0 0.7"/>

  <visual>
    <global offwidth="1280" offheight="720" azimuth="90" elevation="-38"/>
    <quality shadowsize="4096"/>
    <headlight ambient="0.16 0.16 0.15" diffuse="0.09 0.09 0.08" specular="0.02 0.02 0.02"/>
    <map fogstart="24" fogend="52" znear="0.03" zfar="60" shadowclip="1.2" shadowscale="0.7"/>
    <rgba haze="0.48 0.64 0.74 1"/>
  </visual>

  <default>
    {panda["default"]}
  </default>

  <asset>
    {panda["asset"]}
    <!-- Sunlit tropical island skybox -->
    <texture name="skybox" type="skybox" builtin="gradient" rgb1="0.26 0.50 0.72" rgb2="0.68 0.82 0.90" width="256" height="256"/>

    <!-- Original procedural beach-camp & dinosaur PNG textures (in memory, flat basenames) -->
    <texture name="tex_beach_floor" type="2d" file="tex_beach_floor.png"/>
    <texture name="tex_driftwood_oak" type="2d" file="tex_driftwood_oak.png"/>
    <texture name="tex_driftwood_cedar" type="2d" file="tex_driftwood_cedar.png"/>
    <texture name="tex_driftwood_palm" type="2d" file="tex_driftwood_palm.png"/>
    <texture name="tex_driftwood_teak" type="2d" file="tex_driftwood_teak.png"/>
    <texture name="tex_thatch_weave" type="2d" file="tex_thatch_weave.png"/>
    <texture name="tex_thatch_door" type="2d" file="tex_thatch_door.png"/>
    <texture name="tex_basalt_rock" type="2d" file="tex_basalt_rock.png"/>
    <texture name="tex_ocean_surf" type="2d" file="tex_ocean_surf.png"/>
    <texture name="tex_raptor_skin" type="2d" file="tex_raptor_skin.png"/>
    <texture name="tex_palm_bark" type="2d" file="tex_palm_bark.png"/>

    <material name="beach_floor" texture="tex_beach_floor" texrepeat="1 1" texuniform="false" specular="0.04" shininess="0.06"/>
    <material name="driftwood_oak" texture="tex_driftwood_oak" texrepeat="1 1" texuniform="false" specular="0.08" shininess="0.12"/>
    <material name="driftwood_cedar" texture="tex_driftwood_cedar" texrepeat="1 1" texuniform="false" specular="0.08" shininess="0.12"/>
    <material name="driftwood_palm" texture="tex_driftwood_palm" texrepeat="1 1" texuniform="false" specular="0.08" shininess="0.12"/>
    <material name="driftwood_teak" texture="tex_driftwood_teak" texrepeat="1 1" texuniform="false" specular="0.08" shininess="0.12"/>
    <material name="thatch_weave" texture="tex_thatch_weave" texrepeat="1 1" texuniform="false" specular="0.06" shininess="0.08"/>
    <material name="thatch_door" texture="tex_thatch_door" texrepeat="1 1" texuniform="false" specular="0.08" shininess="0.10"/>
    <material name="basalt_rock" texture="tex_basalt_rock" texrepeat="1.2 1.2" texuniform="true" specular="0.12" shininess="0.16"/>
    <material name="ocean_surf" texture="tex_ocean_surf" texrepeat="2 1" texuniform="false" specular="0.34" shininess="0.48"/>
    <material name="raptor_skin" texture="tex_raptor_skin" texrepeat="1.5 1.5" texuniform="true" specular="0.18" shininess="0.28"/>
    <material name="palm_bark" texture="tex_palm_bark" texrepeat="1 3" texuniform="false" specular="0.06" shininess="0.10"/>

    <!-- Natural survival-craft accents & status beacons -->
    <material name="rope_lashing" rgba="0.72 0.56 0.34 1" specular="0.08" shininess="0.10"/>
    <material name="amber_grip" rgba="0.92 0.60 0.16 1" specular="0.22" shininess="0.30"/>
    <material name="brass_accent" rgba="0.78 0.60 0.24 1" specular="0.38" shininess="0.50"/>
    <material name="basalt_dark" rgba="0.24 0.25 0.27 1" specular="0.16" shininess="0.22"/>
    <material name="palm_frond" rgba="0.24 0.52 0.22 1" specular="0.10" shininess="0.14"/>
    <material name="palm_frond_dark" rgba="0.16 0.40 0.16 1" specular="0.08" shininess="0.12"/>
    <material name="coastal_dune" rgba="0.78 0.67 0.48 1" specular="0.04" shininess="0.06"/>

    <material name="led_unlatched" rgba="0.98 0.28 0.14 1" emission="0.88"/>
    <material name="led_secured" rgba="0.12 0.94 0.42 1" emission="0.95"/>
    <material name="embers_off" rgba="0.18 0.16 0.15 1" specular="0.04" shininess="0.06"/>
    <material name="embers_lit" rgba="0.96 0.30 0.06 1" emission="0.92"/>
    <material name="flame_off" rgba="1.00 0.45 0.05 0.0" specular="0.0" shininess="0.0"/>
    <material name="flame_outer" rgba="1.00 0.34 0.05 0.88" emission="0.95"/>
    <material name="flame_mid" rgba="1.00 0.64 0.08 0.92" emission="1.00"/>
    <material name="flame_core" rgba="1.00 0.92 0.42 0.96" emission="1.00"/>

    <!-- Territorial Raptor accents -->
    <material name="dino_belly" rgba="0.76 0.72 0.52 1" specular="0.10" shininess="0.14"/>
    <material name="dino_claw" rgba="0.24 0.20 0.16 1" specular="0.18" shininess="0.26"/>
    <material name="dino_crest_patrol" rgba="0.88 0.42 0.14 1" specular="0.16" shininess="0.22"/>
    <material name="dino_crest_aggro" rgba="1.00 0.10 0.10 1" emission="0.75"/>
    <material name="dino_ring_patrol" rgba="0.92 0.44 0.16 0.24" specular="0.0" shininess="0.0"/>
    <material name="dino_ring_aggro" rgba="1.00 0.10 0.08 0.46" emission="0.38" specular="0.0" shininess="0.0"/>
    <material name="dino_beacon_patrol" rgba="0.98 0.66 0.14 1" emission="0.80"/>
    <material name="dino_beacon_aggro" rgba="1.00 0.08 0.08 1" emission="1.00"/>

    <!-- Survival expedition wheeled rover base materials -->
    <material name="rover_chassis" rgba="0.28 0.38 0.26 1" specular="0.22" shininess="0.30"/>
    <material name="rover_accent" rgba="0.88 0.64 0.18 1" specular="0.24" shininess="0.34"/>
    <material name="rubber_wheel" rgba="0.11 0.11 0.12 1" specular="0.05" shininess="0.08"/>
  </asset>

  <worldbody>
    <!-- Sunlit tropical afternoon key light + soft coastal sky fill -->
    <light name="tropical_sun" directional="true" pos="-2.5 -4.2 9.8" dir="{sun_dir}" diffuse="{sun_diff}" specular="0.14 0.13 0.11" castshadow="true"/>
    <light name="coastal_fill_n" directional="false" pos="0.0 2.8 4.4" dir="0 -0.15 -1" cutoff="125" exponent="0.8" diffuse="0.14 0.16 0.18" specular="0.03 0.04 0.04" attenuation="0.01 0.008 0.002" castshadow="false"/>
    <light name="camp_fill_s" directional="false" pos="0.0 -2.8 4.2" dir="0 0.15 -1" cutoff="125" exponent="0.8" diffuse="0.16 0.14 0.12" specular="0.04 0.03 0.03" attenuation="0.01 0.008 0.002" castshadow="false"/>
    <light name="campfire_glow" directional="false" pos="{cfx:.3f} {cfy-0.10:.3f} 0.42" dir="0 0 -1" cutoff="120" exponent="1.2" diffuse="0 0 0" specular="0 0 0" attenuation="0.02 0.28 0.42" castshadow="false"/>

    <!-- Cameras -->
    <camera name="main_cam" pos="{main_cam_pos[0]:.3f} {main_cam_pos[1]:.3f} {main_cam_pos[2]:.3f}" xyaxes="{main_xyaxes}" fovy="46"/>
    <camera name="hero_cam" pos="{hero_pos[0]:.3f} {hero_pos[1]:.3f} {hero_pos[2]:.3f}" xyaxes="{hero_xyaxes}" fovy="46"/>

    <!-- Flush sunlit sandy beach clearing floor (single slab -> zero Z-fighting) -->
    <geom name="beach_floor_c" type="box" size="{hx:.3f} {hy:.3f} 0.05" pos="0 0 -0.05" group="3" friction="0.90 0.01 0.001"/>
    <geom name="beach_floor_v" type="box" size="{hx:.3f} {hy:.3f} 0.05" pos="0 0 -0.05" material="beach_floor" contype="0" conaffinity="0"/>

    {shelter_xml}
    {campfire_xml}
    {terrain_xml}
    {materials_xml}
    {raptor_xml}

    <!-- Real Franka Emika Panda mounted on a 0.50 m x 0.50 m expedition wheeled beach rover -->
    <body name="robot_base" pos="0 0 0">
      <joint name="base_x" type="slide" axis="1 0 0" damping="14"/>
      <joint name="base_y" type="slide" axis="0 1 0" damping="14"/>
      <joint name="base_yaw" type="hinge" axis="0 0 1" damping="4.5"/>
      <inertial pos="0 0 0.12" mass="34.0" diaginertia="1.3 1.3 1.9"/>
      <geom name="base_chassis_c" type="box" size="0.25 0.25 0.105" pos="0 0 0.135" group="3" friction="0.5 0.01 0.001"/>
      <geom name="base_deck_v" type="box" size="0.25 0.25 0.085" pos="0 0 0.155" material="rover_chassis" contype="0" conaffinity="0"/>
      <geom name="base_bumper_f" type="box" size="0.025 0.24 0.050" pos="0.25 0 0.13" material="rover_accent" contype="0" conaffinity="0"/>
      <geom name="base_stripe_l" type="box" size="0.23 0.018 0.024" pos="0 0.252 0.185" material="rover_accent" contype="0" conaffinity="0"/>
      <geom name="base_stripe_r" type="box" size="0.23 0.018 0.024" pos="0 -0.252 0.185" material="rover_accent" contype="0" conaffinity="0"/>
      <geom name="base_wheel_fl" type="cylinder" size="0.078 0.036" pos="0.16 0.24 0.078" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="base_wheel_fr" type="cylinder" size="0.078 0.036" pos="0.16 -0.24 0.078" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="base_wheel_rl" type="cylinder" size="0.078 0.036" pos="-0.16 0.24 0.078" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="base_wheel_rr" type="cylinder" size="0.078 0.036" pos="-0.16 -0.24 0.078" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="base_pedestal" type="cylinder" size="0.115 0.025" pos="0 0 0.24" material="basalt_dark" contype="0" conaffinity="0"/>
      {panda["link0"]}
    </body>
  </worldbody>

  <tendon>
    {panda["tendon"]}
  </tendon>

  <equality>
    {panda["equality"]}
  </equality>

  <contact>
    {panda["contact"]}
    <exclude body1="robot_base" body2="link0"/>
    <exclude body1="robot_base" body2="link1"/>
  </contact>

  <actuator>
    {panda["actuator"]}
    <velocity name="act_base_x" joint="base_x" kv="95" forcerange="-260 260"/>
    <velocity name="act_base_y" joint="base_y" kv="95" forcerange="-260 260"/>
    <velocity name="act_base_yaw" joint="base_yaw" kv="45" forcerange="-110 110"/>
    <velocity name="act_dino_x" joint="dino_x" kv="115" forcerange="-340 340"/>
    <velocity name="act_dino_y" joint="dino_y" kv="115" forcerange="-340 340"/>
    <velocity name="act_dino_yaw" joint="dino_yaw" kv="42" forcerange="-95 95"/>
  </actuator>
</mujoco>
"""
    return mujoco.MjModel.from_xml_string(xml, assets=assets)
