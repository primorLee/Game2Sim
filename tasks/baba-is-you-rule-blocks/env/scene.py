"""Baba Is You: Physical Word-Block Rule Manipulation Chamber MuJoCo 4.2.0 MJCF builder.

Loads the real Franka Emika Panda from `env/panda/{panda.xml,panda_assets.zip}`
and synthesizes all chamber stone/brick/vault/skull/word-block procedural textures
in memory with Pillow (zero game assets, zero system font dependencies, zero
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
    BABA_HALF_XY,
    BABA_HANDLE_Z,
    BABA_HEIGHT,
    BLOCK_HALF_XY,
    BLOCK_HANDLE_Z,
    BLOCK_HEIGHT,
    CHAMBER_HALF_X,
    CHAMBER_HALF_Y,
    DOOR_HALF_OPENING_Y,
    DOOR_STROKE_Y,
    FLAG_PAD_HALF,
    FLAG_PAD_Z,
    FLAG_POLE_STROKE_Z,
    PLINTH_HALF,
    PLINTH_HEIGHT,
    SKULL_ARCH_HALF_Y,
    SKULL_HALF_X,
    SKULL_HALF_Y,
    SKULL_HEIGHT,
    SKULL_RETRACT_Y,
    SLOT_BASE_HALF,
    SLOT_PAD_HALF,
    WALL_HEIGHT,
    WALL_THICKNESS,
)

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
PANDA_DIR = TASK_DIR / "env" / "panda"

_PANDA_ASSETS: dict[str, bytes] | None = None
_PANDA_SECTIONS: dict[str, str] | None = None
_STATIC_TEXTURES: dict[str, bytes] | None = None

# Clean 5x7 pixel-block glyphs (100% original geometric bitmap font, OS-independent)
_GLYPHS: dict[str, list[str]] = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def _draw_block_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    cx: int,
    cy: int,
    pixel_w: int,
    pixel_h: int,
    fg: tuple[int, int, int],
    shadow: tuple[int, int, int] | None = None,
    char_gap: int = 1,
) -> None:
    """Draw bold geometric block letters centered at `(cx, cy)`."""
    cols_total = len(text) * 5 + max(0, len(text) - 1) * char_gap
    total_w = cols_total * pixel_w
    total_h = 7 * pixel_h
    x_start = cx - total_w // 2
    y_start = cy - total_h // 2

    for idx, ch in enumerate(text.upper()):
        grid = _GLYPHS.get(ch, _GLYPHS[" "])
        gx0 = x_start + idx * (5 + char_gap) * pixel_w
        for r, row_str in enumerate(grid):
            for c, bit in enumerate(row_str):
                if bit == "1":
                    px0 = gx0 + c * pixel_w
                    py0 = y_start + r * pixel_h
                    px1 = px0 + pixel_w - 1
                    py1 = py0 + pixel_h - 1
                    if shadow is not None:
                        sh = max(2, pixel_w // 5)
                        draw.rectangle([px0 + sh, py0 + sh, px1 + sh, py1 + sh], fill=shadow)
                    draw.rectangle([px0, py0, px1, py1], fill=fg)


def _make_word_tile_png(
    word: str,
    bg: tuple[int, int, int],
    inner: tuple[int, int, int],
    border: tuple[int, int, int],
    fg: tuple[int, int, int],
    shadow: tuple[int, int, int],
) -> bytes:
    """512x512 crisp high-contrast Word Block or Floor Rule Plinth texture."""
    S = 512
    im = Image.new("RGB", (S, S), bg)
    draw = ImageDraw.Draw(im)
    # Chunky beveled tile frame
    draw.rectangle([14, 14, S - 14, S - 14], fill=inner, outline=border, width=16)
    draw.rectangle([38, 38, S - 38, S - 38], outline=bg, width=6)
    # Corner rivets for physical carved-block feel
    for rx, ry in ((56, 56), (S - 56, 56), (56, S - 56), (S - 56, S - 56)):
        draw.rectangle([rx - 10, ry - 10, rx + 10, ry + 10], fill=border)

    # Crisp single-line bold word rendering so STOP, OPEN, WIN, WALL, DOOR, FLAG read instantly!
    if len(word) == 4:
        _draw_block_text(draw, word, S // 2, S // 2, pixel_w=17, pixel_h=28, fg=fg, shadow=shadow, char_gap=1)
    elif len(word) == 3:
        _draw_block_text(draw, word, S // 2, S // 2, pixel_w=22, pixel_h=34, fg=fg, shadow=shadow, char_gap=1)
    else:
        _draw_block_text(draw, word, S // 2, S // 2, pixel_w=30, pixel_h=34, fg=fg, shadow=shadow, char_gap=2)

    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_word_top_png(
    word: str,
    bg: tuple[int, int, int],
    inner: tuple[int, int, int],
    border: tuple[int, int, int],
    fg: tuple[int, int, int],
    shadow: tuple[int, int, int],
) -> bytes:
    """512x512 top-face Word Block texture with center grip-bar channel and unobstructed twin word bands."""
    S = 512
    im = Image.new("RGB", (S, S), bg)
    draw = ImageDraw.Draw(im)
    draw.rectangle([14, 14, S - 14, S - 14], fill=inner, outline=border, width=16)
    draw.rectangle([38, 38, S - 38, S - 38], outline=bg, width=6)
    # Recessed dark mounting channel strictly under the centered lifting bar (never obscures letters!)
    draw.rectangle([42, 206, S - 42, 306], fill=border)
    draw.rectangle([50, 218, S - 50, 294], fill=bg)
    pw = 16 if len(word) == 4 else 20
    ph = 16
    # Unobstructed bold word on both front (+South) and back (+North) halves of top face
    _draw_block_text(draw, word, S // 2, 126, pixel_w=pw, pixel_h=ph, fg=fg, shadow=shadow, char_gap=1)
    _draw_block_text(draw, word, S // 2, 386, pixel_w=pw, pixel_h=ph, fg=fg, shadow=shadow, char_gap=1)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_baba_face_png() -> bytes:
    """512x512 original cute cream-white geometric Baba Token texture (eyes + rosy cheeks)."""
    S = 512
    im = Image.new("RGB", (S, S), (242, 238, 228))
    draw = ImageDraw.Draw(im)
    draw.rectangle([18, 18, S - 18, S - 18], fill=(250, 247, 240), outline=(206, 194, 180), width=14)
    # Soft coral accent trim along bottom edge
    draw.rectangle([32, S - 76, S - 32, S - 32], fill=(242, 138, 152))
    # Cute dark geometric dot eyes + subtle rosy cheeks
    draw.ellipse([136, 168, 206, 238], fill=(38, 34, 42))
    draw.ellipse([306, 168, 376, 238], fill=(38, 34, 42))
    draw.ellipse([156, 184, 174, 202], fill=(255, 255, 255))
    draw.ellipse([326, 184, 344, 202], fill=(255, 255, 255))
    draw.ellipse([92, 252, 160, 296], fill=(248, 166, 178))
    draw.ellipse([352, 252, 420, 296], fill=(248, 166, 178))
    # Friendly tiny smile curve
    draw.arc([212, 236, 300, 302], start=20, end=160, fill=(56, 48, 58), width=10)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()



def _make_skull_monolith_png() -> bytes:
    """512x512 dramatic crimson-violet SKULL IS DEFEAT patrolling hazard texture (original vector art)."""
    S = 512
    im = Image.new("RGB", (S, S), (62, 20, 38))
    draw = ImageDraw.Draw(im)
    # Hazard border bars
    draw.rectangle([0, 0, S, 36], fill=(224, 52, 68))
    draw.rectangle([0, S - 36, S, S], fill=(224, 52, 68))
    draw.rectangle([20, 48, S - 20, S - 48], fill=(92, 24, 54), outline=(236, 68, 92), width=10)

    # Stylized bold geometric skull silhouette centered
    cx, cy = S // 2, 224
    # Cranium
    draw.ellipse([cx - 118, cy - 112, cx + 118, cy + 82], fill=(238, 224, 228), outline=(42, 14, 28), width=8)
    # Jaw box
    draw.rectangle([cx - 72, cy + 44, cx + 72, cy + 126], fill=(238, 224, 228), outline=(42, 14, 28), width=8)
    # Glowing crimson eye sockets
    draw.ellipse([cx - 76, cy - 38, cx - 18, cy + 20], fill=(214, 34, 58), outline=(42, 14, 28), width=6)
    draw.ellipse([cx + 18, cy - 38, cx + 76, cy + 20], fill=(214, 34, 58), outline=(42, 14, 28), width=6)
    # Nose triangle
    draw.polygon([(cx, cy + 18), (cx - 18, cy + 52), (cx + 18, cy + 52)], fill=(42, 14, 28))
    # Teeth dividers
    for tx in (cx - 36, cx, cx + 36):
        draw.line([(tx, cy + 78), (tx, cy + 124)], fill=(42, 14, 28), width=9)

    # Bold "DEFEAT" caption underneath
    _draw_block_text(draw, "DEFEAT", S // 2, 412, pixel_w=10, pixel_h=10, fg=(255, 210, 218), shadow=(42, 10, 22))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()



def _make_brick_wall_png() -> bytes:
    """512x512 crisp terracotta masonry brick texture for the retractable Brick Barrier Wall."""
    S = 512
    im = Image.new("RGB", (S, S), (96, 62, 54))
    draw = ImageDraw.Draw(im)
    rows = 8
    bh = S // rows
    bw = S // 4
    tones = [(178, 78, 56), (164, 68, 48), (188, 86, 62), (154, 62, 44)]
    for r in range(rows):
        offset = (bw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 5):
            x0 = c * bw + offset
            y0 = r * bh
            col = tones[(r * 3 + c) % len(tones)]
            draw.rectangle([x0 + 5, y0 + 5, x0 + bw - 5, y0 + bh - 5], fill=col, outline=(120, 46, 34), width=3)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()



def _make_vault_door_png() -> bytes:
    """512x512 ornate bronze-and-slate Locked Vault Door texture."""
    S = 512
    im = Image.new("RGB", (S, S), (72, 66, 78))
    draw = ImageDraw.Draw(im)
    draw.rectangle([16, 16, S - 16, S - 16], fill=(92, 82, 98), outline=(218, 174, 68), width=14)
    draw.rectangle([52, 52, S - 52, S - 52], fill=(64, 58, 72), outline=(168, 134, 54), width=8)
    # Embossed golden keyhole / diamond lock motif
    cx, cy = S // 2, S // 2
    draw.polygon([(cx, cy - 110), (cx + 96, cy), (cx, cy + 110), (cx - 96, cy)], fill=(218, 174, 68), outline=(48, 42, 52))
    draw.ellipse([cx - 32, cy - 42, cx + 32, cy + 22], fill=(44, 38, 48))
    draw.polygon([(cx - 18, cy + 8), (cx + 18, cy + 8), (cx + 28, cy + 68), (cx - 28, cy + 68)], fill=(44, 38, 48))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()



def _make_stone_wall_png() -> bytes:
    """512x512 warm slate-charcoal puzzle chamber stone wall panels (high contrast for white Panda!)."""
    S = 512
    im = Image.new("RGB", (S, S), (108, 114, 128))
    draw = ImageDraw.Draw(im)
    step = S // 4
    tones = [(116, 122, 138), (106, 112, 128), (112, 118, 134), (100, 106, 122)]
    for r in range(4):
        for c in range(4):
            x0, y0 = c * step, r * step
            draw.rectangle(
                [x0 + 3, y0 + 3, x0 + step - 3, y0 + step - 3],
                fill=tones[(r * 3 + c) % len(tones)],
                outline=(72, 78, 92),
                width=4,
            )
    # Warm gold architectural trim stripe near baseboard
    draw.rectangle([0, int(S * 0.85), S, S], fill=(64, 68, 82))
    draw.rectangle([0, int(S * 0.82), S, int(S * 0.85)], fill=(218, 168, 62))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()



def _make_wall_banner_png(left_word: str, mid_word: str, right_word: str, accent: tuple[int, int, int]) -> bytes:
    """768x256 North-Wall rule banner plaque (e.g. SKULL IS DEFEAT or RULE CHAMBER 01)."""
    W, H = 768, 256
    im = Image.new("RGB", (W, H), (40, 34, 48))
    draw = ImageDraw.Draw(im)
    draw.rectangle([8, 8, W - 8, H - 8], fill=(54, 44, 66), outline=accent, width=10)
    # 3 crisp tile frames across banner
    tiles = [(30, 248, left_word, accent), (266, 502, mid_word, (186, 194, 212)), (520, 738, right_word, accent)]
    for x0, x1, txt, col in tiles:
        draw.rectangle([x0, 36, x1, H - 36], fill=(32, 26, 40), outline=col, width=7)
        pw = 6 if len(txt) >= 6 else (7 if len(txt) == 5 else (10 if len(txt) >= 3 else 14))
        ph = 14 if len(txt) >= 5 else 18
        _draw_block_text(draw, txt, (x0 + x1) // 2, H // 2, pixel_w=pw, pixel_h=ph, fg=col, shadow=(18, 12, 24))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()



def _make_chamber_floor_png(layout: dict) -> bytes:
    """2048x1280 single-texture Baba Is You stone puzzle floor with conduits, zones, and skull lane.

    Baked into ONE high-resolution floor texture -> zero coplanar decals, zero Z-fighting!
    """
    W, H = 2048, 1280
    im = Image.new("RGB", (W, H), (84, 90, 106))
    draw = ImageDraw.Draw(im)

    def wx(x: float) -> int:
        return int(round((x + CHAMBER_HALF_X) / (2.0 * CHAMBER_HALF_X) * W))

    def wy(y: float) -> int:
        return int(round((CHAMBER_HALF_Y - y) / (2.0 * CHAMBER_HALF_Y) * H))

    bx_px = wx(layout["barrier_wall"]["x"])
    vx_px = wx(layout["vault_door"]["x"])

    # 1. Carved stone checkerboard grid with distinct zone tints
    cols, rows = 26, 16
    tw, th = W / cols, H / rows
    for r in range(rows):
        for c in range(cols):
            x0, y0 = int(round(c * tw)), int(round(r * th))
            x1, y1 = int(round((c + 1) * tw)), int(round((r + 1) * th))
            mx = (x0 + x1) // 2
            if mx < bx_px:
                # West Corridor (warm terracotta-slate stone)
                col = (108, 92, 92) if (r + c) % 2 == 0 else (98, 84, 86)
            elif mx > vx_px:
                # East Locked Vault (rich royal indigo-slate stone)
                col = (84, 92, 118) if (r + c) % 2 == 0 else (76, 84, 108)
            else:
                # Central Rule Chamber (balanced mid-slate so white Panda & colorful word blocks pop!)
                col = (100, 106, 122) if (r + c) % 2 == 0 else (92, 98, 114)
            draw.rectangle([x0, y0, x1, y1], fill=col, outline=(66, 72, 86), width=2)

    # 2. Patrolling SKULL IS DEFEAT Crimson Hazard Track
    sk_x = float(layout["skull"]["track_x"])
    sk_y = float(layout["skull"]["y_center"])
    sx0, sx1 = wx(sk_x - 0.30), wx(sk_x + 0.30)
    sy_top = wy(min(CHAMBER_HALF_Y - 0.20, sk_y + 2.40))
    sy_bot = wy(max(-CHAMBER_HALF_Y + 0.20, sk_y - 2.40))
    draw.rectangle([sx0, sy_top, sx1, sy_bot], fill=(64, 24, 40))
    for cy in range(sy_top - 120, sy_bot + 120, 44):
        draw.polygon([(sx0, cy), (sx1, cy + 44), (sx1, cy + 64), (sx0, cy + 20)], fill=(176, 42, 68))
    draw.rectangle([sx0 - 6, 0, sx1 + 6, sy_top], fill=(96, 102, 118))
    draw.rectangle([sx0 - 6, sy_bot, sx1 + 6, H], fill=(96, 102, 118))
    draw.rectangle([sx0, sy_top, sx1, sy_bot], outline=(232, 64, 92), width=7)

    # 3. Glowing Rule-Logic Floor Conduits linking each Rule Slot to the mechanism it governs!
    def draw_conduit(pts_world: list[tuple[float, float]], color: tuple[int, int, int]) -> None:
        pts_px = [(wx(px), wy(py)) for px, py in pts_world]
        for a, b in zip(pts_px, pts_px[1:]):
            draw.line([a, b], fill=(42, 46, 58), width=18)
            dist = math.hypot(b[0] - a[0], b[1] - a[1])
            n_dash = max(2, int(dist // 26))
            for k in range(n_dash):
                u0 = k / n_dash
                u1 = min(1.0, (k + 0.58) / n_dash)
                p0 = (a[0] + u0 * (b[0] - a[0]), a[1] + u0 * (b[1] - a[1]))
                p1 = (a[0] + u1 * (b[0] - a[0]), a[1] + u1 * (b[1] - a[1]))
                draw.line([p0, p1], fill=color, width=8)

    sw = layout["slots"]["slot_wall"]["pos"]
    sd = layout["slots"]["slot_door"]["pos"]
    sf = layout["slots"]["slot_flag"]["pos"]
    fp = layout["flag_pad"]["pos"]
    bw_x, bw_y = float(layout["barrier_wall"]["x"]), float(layout["barrier_wall"]["y"])
    vd_x, vd_y = float(layout["vault_door"]["x"]), float(layout["vault_door"]["y"])

    # Conduit 1: WALL IS [slot_wall] -> West Brick Barrier Wall (crimson-terracotta)
    draw_conduit([(sw[0], sw[1]), (bw_x + 0.42, sw[1]), (bw_x + 0.42, bw_y), (bw_x, bw_y)], (232, 92, 74))
    # Conduit 2: DOOR IS [slot_door] -> East Locked Vault Door (cyan-teal)
    draw_conduit([(sd[0], sd[1]), (sd[0] + 0.45, sd[1]), (sd[0] + 0.45, vd_y), (vd_x, vd_y)], (46, 212, 224))
    # Conduit 3: FLAG IS [slot_flag] -> Golden Victory Flag Pad (radiant gold)
    draw_conduit([(sf[0], sf[1]), (fp[0], fp[1])], (246, 204, 58))

    # 4. Crisp floor placement & spawn markers
    # STOP Parking Pad
    sp = layout["stop_park"]["pos"]
    spx, spy = wx(sp[0]), wy(sp[1])
    draw.rectangle([spx - 38, spy - 38, spx + 38, spy + 38], fill=(74, 78, 92), outline=(182, 188, 206), width=5)
    draw.line([(spx - 22, spy - 22), (spx + 22, spy + 22)], fill=(156, 164, 182), width=4)
    draw.line([(spx + 22, spy - 22), (spx - 22, spy + 22)], fill=(156, 164, 182), width=4)

    # OPEN, WIN, and BABA spawn pads
    objs = {o["name"]: o for o in layout["objects"]}
    for oname, col in [("block_open", (46, 206, 218)), ("block_win", (246, 204, 58)), ("baba_token", (246, 146, 166))]:
        ox, oy = objs[oname]["pos"][0], objs[oname]["pos"][1]
        px, py = wx(ox), wy(oy)
        if oname == "baba_token":
            draw.ellipse([px - 40, py - 40, px + 40, py + 40], fill=(92, 82, 98), outline=col, width=6)
        else:
            draw.rectangle([px - 38, py - 38, px + 38, py + 38], fill=(72, 76, 94), outline=col, width=6)

    # Robot start apron
    rx, ry = layout["robot_start"]["pos"]
    rpx, rpy = wx(rx), wy(ry)
    draw.ellipse([rpx - 54, rpy - 54, rpx + 54, rpy + 54], outline=(238, 178, 64), width=5)

    # Perimeter trim
    draw.rectangle([10, 10, W - 10, H - 10], outline=(52, 56, 68), width=12)

    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()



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


def _get_static_textures() -> dict[str, bytes]:
    global _STATIC_TEXTURES
    if _STATIC_TEXTURES is not None:
        return _STATIC_TEXTURES
    _STATIC_TEXTURES = {
        # Movable heavy Word Blocks (side faces + unobstructed top faces clear of grip bar)
        "tex_word_stop.png": _make_word_tile_png(
            "STOP", bg=(148, 34, 34), inner=(208, 52, 48), border=(92, 20, 22), fg=(255, 246, 234), shadow=(96, 20, 22)
        ),
        "tex_word_stop_top.png": _make_word_top_png(
            "STOP", bg=(148, 34, 34), inner=(208, 52, 48), border=(92, 20, 22), fg=(255, 246, 234), shadow=(96, 20, 22)
        ),
        "tex_word_open.png": _make_word_tile_png(
            "OPEN", bg=(24, 128, 138), inner=(38, 186, 198), border=(16, 82, 92), fg=(248, 254, 255), shadow=(18, 88, 96)
        ),
        "tex_word_open_top.png": _make_word_top_png(
            "OPEN", bg=(24, 128, 138), inner=(38, 186, 198), border=(16, 82, 92), fg=(248, 254, 255), shadow=(18, 88, 96)
        ),
        "tex_word_win.png": _make_word_tile_png(
            "WIN", bg=(192, 138, 18), inner=(248, 204, 52), border=(136, 92, 10), fg=(44, 28, 12), shadow=(218, 166, 26)
        ),
        "tex_word_win_top.png": _make_word_top_png(
            "WIN", bg=(192, 138, 18), inner=(248, 204, 52), border=(136, 92, 10), fg=(44, 28, 12), shadow=(218, 166, 26)
        ),
        # Fixed Floor Rule Plinths
        "tex_plinth_wall.png": _make_word_tile_png(
            "WALL", bg=(112, 62, 52), inner=(162, 86, 68), border=(74, 38, 32), fg=(252, 238, 228), shadow=(78, 38, 32)
        ),
        "tex_plinth_door.png": _make_word_tile_png(
            "DOOR", bg=(52, 74, 118), inner=(76, 112, 174), border=(34, 48, 78), fg=(242, 248, 255), shadow=(36, 52, 84)
        ),
        "tex_plinth_flag.png": _make_word_tile_png(
            "FLAG", bg=(144, 104, 24), inner=(204, 152, 40), border=(96, 66, 14), fg=(255, 248, 222), shadow=(102, 70, 16)
        ),
        "tex_plinth_is.png": _make_word_tile_png(
            "IS", bg=(72, 76, 96), inner=(112, 118, 146), border=(46, 50, 66), fg=(252, 252, 255), shadow=(48, 52, 68)
        ),
        # Baba Token, Skull Monolith, Architecture & Banners
        "tex_baba_face.png": _make_baba_face_png(),
        "tex_skull_monolith.png": _make_skull_monolith_png(),
        "tex_brick_wall.png": _make_brick_wall_png(),
        "tex_vault_door.png": _make_vault_door_png(),
        "tex_stone_wall.png": _make_stone_wall_png(),
        "tex_banner_skull.png": _make_wall_banner_png("SKULL", "IS", "DEFEAT", (244, 76, 106)),
        "tex_banner_baba.png": _make_wall_banner_png("BABA", "IS", "YOU", (248, 206, 72)),
    }
    return _STATIC_TEXTURES


def _load_panda_sections() -> dict[str, str]:
    """Parse official Franka Emika Panda MJCF and configure high-friction fingertip pads."""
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


def _build_movable_object_xml(obj: dict) -> str:
    """Heavy Word Block (STOP/OPEN/WIN, 2.00 kg) or lighter Baba Token (1.20 kg) with tactile grip rail."""
    name = obj["name"]
    kind = obj["kind"]
    mass = float(obj["mass"])
    px, py, pz = obj["pos"]
    yaw = float(obj["yaw"])
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)

    if kind == "baba_token":
        h = BABA_HALF_XY
        ht = BABA_HEIGHT
        hz = 0.5 * ht
        handle_z = BABA_HANDLE_Z
        return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 {hz:.3f}" mass="{mass:.2f}" diaginertia="0.012 0.012 0.012"/>
      <!-- Clean convex collision primitives -->
      <geom name="{name}_body_c" type="box" size="{h:.3f} {h:.3f} {hz:.3f}" pos="0 0 {hz:.3f}"
            group="3" friction="1.05 0.02 0.002" solref="0.008 1.2"/>
      <geom name="{name}_post_l_c" type="box" size="0.013 0.015 0.015" pos="-0.064 0 {ht + 0.015:.3f}" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.013 0.015 0.015" pos=" 0.064 0 {ht + 0.015:.3f}" group="3"/>
      <geom name="{name}_handle_c" type="box" size="0.064 0.017 0.019" pos="0 0 {handle_z:.3f}"
            group="3" friction="2.2 0.02 0.002" condim="4" solref="0.004 1"/>
      <!-- Cute original cream-white Baba figurine visuals + sculpted ears + coral lifting rail -->
      <geom name="{name}_v_core" type="box" size="{h - 0.003:.3f} {h - 0.003:.3f} {hz - 0.002:.3f}"
            pos="0 0 {hz:.3f}" material="mat_baba_face" contype="0" conaffinity="0"/>
      <geom name="{name}_v_ear_l" type="capsule" size="0.026 0.036" pos="-0.056 0.058 {ht + 0.022:.3f}"
            euler="-0.20 0.15 0" material="mat_baba_cream" contype="0" conaffinity="0"/>
      <geom name="{name}_v_ear_r" type="capsule" size="0.026 0.036" pos=" 0.056 0.058 {ht + 0.022:.3f}"
            euler="-0.20 -0.15 0" material="mat_baba_cream" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_l" type="box" size="0.013 0.015 0.017" pos="-0.064 0 {ht + 0.017:.3f}"
            material="mat_baba_cream" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.013 0.015 0.017" pos=" 0.064 0 {ht + 0.017:.3f}"
            material="mat_baba_cream" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.072 0.017 0.017" pos="0 0 {handle_z:.3f}"
            material="mat_coral_grip" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 {handle_z:.3f}" size="0.008" rgba="1 0.5 0.6 0"/>
    </body>"""

    h = BLOCK_HALF_XY
    ht = BLOCK_HEIGHT
    hz = 0.5 * ht
    handle_z = BLOCK_HANDLE_Z
    word = obj["word"].lower()
    face_mat = f"mat_word_{word}"
    trim_mat = {"stop": "mat_trim_stop", "open": "mat_trim_open", "win": "mat_trim_win"}[word]
    grip_mat = {"stop": "mat_grip_stop", "open": "mat_grip_open", "win": "mat_grip_win"}[word]

    return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 {hz:.3f}" mass="{mass:.2f}" diaginertia="0.020 0.020 0.020"/>
      <!-- Clean convex collision primitives (group 3 hidden from cameras) -->
      <geom name="{name}_body_c" type="box" size="{h:.3f} {h:.3f} {hz:.3f}" pos="0 0 {hz:.3f}"
            group="3" friction="1.05 0.02 0.002" solref="0.008 1.2"/>
      <geom name="{name}_post_l_c" type="box" size="0.013 0.015 0.015" pos="-0.068 0 {ht + 0.015:.3f}" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.013 0.015 0.015" pos=" 0.068 0 {ht + 0.015:.3f}" group="3"/>
      <geom name="{name}_handle_c" type="box" size="0.068 0.017 0.019" pos="0 0 {handle_z:.3f}"
            group="3" friction="2.2 0.02 0.002" condim="4" solref="0.004 1"/>
      <!-- Crisp textured Word Block shell + unobstructed top word plate + tactile grip rail -->
      <geom name="{name}_v_core" type="box" size="{h - 0.002:.3f} {h - 0.002:.3f} {hz - 0.002:.3f}"
            pos="0 0 {hz:.3f}" material="{face_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_top" type="box" size="{h - 0.003:.3f} {h - 0.003:.3f} 0.0015"
            pos="0 0 {ht - 0.001:.3f}" material="{face_mat}_top" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_l" type="box" size="0.013 0.015 0.017" pos="-0.068 0 {ht + 0.017:.3f}"
            material="{trim_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.013 0.015 0.017" pos=" 0.068 0 {ht + 0.017:.3f}"
            material="{trim_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.076 0.017 0.017" pos="0 0 {handle_z:.3f}"
            material="{grip_mat}" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 {handle_z:.3f}" size="0.008" rgba="0.9 0.9 0.2 0"/>
    </body>"""


def _build_rule_sentence_xml(slot_name: str, spec: dict, initial_lit_mat: str) -> str:
    """One complete floor rule sentence: static [NOUN] plinth + [IS] plinth + spring-loaded [SLOT].

    Spring calibration (mass_plate = 0.40 kg, springref = -0.0052 m, stiffness = 780 N/m, damping = 52):
      - Unloaded (0.0 kg): preload 4.06 N > 3.92 N -> sits at 0.0 mm.
      - Baba Token (1.20 kg): settles at 14.9 mm (< 18 mm -> DOES NOT trigger).
      - Threshold (1.60 kg): settles at 20.0 mm (>= 18 mm -> triggers).
      - Word Block (2.00 kg): settles at 25.0 mm (>= 18 mm -> reliably depressed with 7.0 mm margin).
    """
    sx, sy = spec["pos"]
    nx, ny = spec["noun_pos"]
    ix, iy = spec["is_pos"]
    noun_mat = f"mat_plinth_{spec['noun'].lower()}"
    sh = SLOT_BASE_HALF
    ph = SLOT_PAD_HALF
    plh = PLINTH_HALF
    plz = PLINTH_HEIGHT

    return f"""
    <!-- Physical Rule Sentence: {spec['noun']} IS [{slot_name}] -->
    <body name="{slot_name}_noun_plinth" pos="{nx:.3f} {ny:.3f} 0">
      <geom name="{slot_name}_noun_c" type="box" size="{plh:.3f} {plh:.3f} {plz*0.5:.3f}" pos="0 0 {plz*0.5:.3f}" group="3"/>
      <geom name="{slot_name}_noun_v" type="box" size="{plh:.3f} {plh:.3f} {plz*0.5:.3f}" pos="0 0 {plz*0.5:.3f}"
            material="{noun_mat}" contype="0" conaffinity="0"/>
    </body>
    <body name="{slot_name}_is_plinth" pos="{ix:.3f} {iy:.3f} 0">
      <geom name="{slot_name}_is_c" type="box" size="{plh:.3f} {plh:.3f} {plz*0.5:.3f}" pos="0 0 {plz*0.5:.3f}" group="3"/>
      <geom name="{slot_name}_is_v" type="box" size="{plh:.3f} {plh:.3f} {plz*0.5:.3f}" pos="0 0 {plz*0.5:.3f}"
            material="mat_plinth_is" contype="0" conaffinity="0"/>
    </body>
    <body name="{slot_name}_base" pos="{sx:.3f} {sy:.3f} 0">
      <geom name="{slot_name}_collar_c" type="box" size="{sh:.3f} {sh:.3f} 0.020" pos="0 0 0.020" group="3" friction="0.9 0.01 0.001"/>
      <geom name="{slot_name}_collar_v" type="box" size="{sh:.3f} {sh:.3f} 0.020" pos="0 0 0.020" material="mat_dark_iron" contype="0" conaffinity="0"/>
      <geom name="{slot_name}_bevel_v" type="box" size="{ph + 0.035:.3f} {ph + 0.035:.3f} 0.012" pos="0 0 0.040" material="mat_mid_iron" contype="0" conaffinity="0"/>
      <geom name="{slot_name}_status_ring" type="box" size="{sh + 0.010:.3f} {sh + 0.010:.3f} 0.009" pos="0 0 0.030"
            material="{initial_lit_mat}" contype="0" conaffinity="0"/>

      <!-- Real spring-loaded square Rule-Slot plate (top z = 0.080 m unpressed, 0.055 m depressed) -->
      <body name="{slot_name}_plate" pos="0 0 0.064">
        <joint name="{slot_name}_slide" type="slide" axis="0 0 -1" range="0.0 0.032"
               stiffness="780" damping="52" springref="-0.0052" armature="0.05"/>
        <inertial pos="0 0 0" mass="0.40" diaginertia="0.004 0.004 0.007"/>
        <geom name="{slot_name}_pad_c" type="box" size="{ph:.3f} {ph:.3f} 0.016" pos="0 0 0"
              group="3" friction="1.15 0.02 0.002" solref="0.006 1.2"/>
        <geom name="{slot_name}_pad_v" type="box" size="{ph:.3f} {ph:.3f} 0.016" pos="0 0 0"
              material="mat_slot_plate" contype="0" conaffinity="0"/>
        <geom name="{slot_name}_pad_inlay" type="box" size="{ph - 0.026:.3f} {ph - 0.026:.3f} 0.003" pos="0 0 0.015"
              material="{initial_lit_mat}" contype="0" conaffinity="0"/>
        <site name="{slot_name}_pad_top" pos="0 0 0.016" size="0.008" rgba="1 0.8 0.2 0"/>
      </body>
    </body>"""


def _build_split_door_xml(
    prefix: str,
    x: float,
    y: float,
    wall_mat: str,
    leaf_mat: str,
    led_init_mat: str,
) -> str:
    """Split sliding architectural barrier (Brick Barrier Wall or Locked Vault Door)."""
    ghy = DOOR_HALF_OPENING_Y
    stroke = DOOR_STROKE_Y
    hy = CHAMBER_HALF_Y
    wh = WALL_HEIGHT

    n_y0, n_y1 = y + ghy, hy
    s_y0, s_y1 = -hy, y - ghy
    n_yc, n_hy = 0.5 * (n_y0 + n_y1), 0.5 * (n_y1 - n_y0)
    s_yc, s_hy = 0.5 * (s_y0 + s_y1), 0.5 * (s_y1 - s_y0)

    leaf_hy = 0.5 * ghy - 0.005
    n_leaf_y = y + 0.5 * ghy
    s_leaf_y = y - 0.5 * ghy

    return f"""
    <!-- Partition & Split Sliding Mechanism: {prefix} -->
    <body name="{prefix}_partition" pos="{x:.3f} 0 0">
      <!-- North partition: solid lower masonry plinth + translucent observation glass + slim cap -->
      <geom name="{prefix}_part_n_c" type="box" size="0.095 {n_hy:.3f} {wh*0.5:.3f}" pos="0 {n_yc:.3f} {wh*0.5:.3f}" group="3"/>
      <geom name="{prefix}_part_n_low_v" type="box" size="0.095 {n_hy:.3f} 0.22" pos="0 {n_yc:.3f} 0.22" material="{wall_mat}" contype="0" conaffinity="0"/>
      <geom name="{prefix}_part_n_glass_v" type="box" size="0.022 {max(0.05, n_hy - 0.05):.3f} 0.62" pos="0 {n_yc:.3f} 1.06" material="mat_partition_glass" contype="0" conaffinity="0"/>
      <geom name="{prefix}_part_n_cap" type="box" size="0.06 {n_hy:.3f} 0.045" pos="0 {n_yc:.3f} 1.72" material="mat_dark_iron" contype="0" conaffinity="0"/>

      <!-- South partition: solid lower plinth + clear glass so West Corridor (OPEN) & East Vault (WIN) stay visible! -->
      <geom name="{prefix}_part_s_c" type="box" size="0.095 {s_hy:.3f} {wh*0.5:.3f}" pos="0 {s_yc:.3f} {wh*0.5:.3f}" group="3"/>
      <geom name="{prefix}_part_s_low_v" type="box" size="0.095 {s_hy:.3f} 0.20" pos="0 {s_yc:.3f} 0.20" material="{wall_mat}" contype="0" conaffinity="0"/>
      <geom name="{prefix}_part_s_glass_v" type="box" size="0.022 {max(0.05, s_hy - 0.05):.3f} 0.62" pos="0 {s_yc:.3f} 1.04" material="mat_partition_glass" contype="0" conaffinity="0"/>
      <geom name="{prefix}_part_s_cap" type="box" size="0.06 {s_hy:.3f} 0.045" pos="0 {s_yc:.3f} 1.70" material="mat_dark_iron" contype="0" conaffinity="0"/>

      <geom name="{prefix}_header_v" type="box" size="0.115 {ghy + 0.14:.3f} 0.18" pos="0 {y:.3f} 1.82" material="mat_dark_iron" contype="0" conaffinity="0"/>
      <geom name="{prefix}_post_n_v" type="box" size="0.115 0.06 0.90" pos="0 {y + ghy + 0.04:.3f} 0.90" material="mat_dark_iron" contype="0" conaffinity="0"/>
      <geom name="{prefix}_post_s_v" type="box" size="0.115 0.06 0.90" pos="0 {y - ghy - 0.04:.3f} 0.90" material="mat_dark_iron" contype="0" conaffinity="0"/>
      <geom name="{prefix}_status_bar" type="box" size="0.125 {ghy - 0.08:.3f} 0.048" pos="0 {y:.3f} 1.66" material="{led_init_mat}" contype="0" conaffinity="0"/>

      <body name="{prefix}_north_leaf" pos="0 {n_leaf_y:.3f} 0.78">
        <joint name="{prefix}_n_slide" type="slide" axis="0 1 0" range="0.0 {stroke + 0.04:.3f}" damping="22"/>
        <inertial pos="0 0 0" mass="8.0" diaginertia="0.6 0.6 0.6"/>
        <geom name="{prefix}_n_c" type="box" size="0.055 {leaf_hy:.3f} 0.76" group="3"/>
        <geom name="{prefix}_n_v" type="box" size="0.052 {leaf_hy - 0.02:.3f} 0.74" material="{leaf_mat}" contype="0" conaffinity="0"/>
        <geom name="{prefix}_n_led" type="box" size="0.060 0.020 0.70" pos="0 {-leaf_hy + 0.022:.3f} 0" material="{led_init_mat}" contype="0" conaffinity="0"/>
      </body>

      <body name="{prefix}_south_leaf" pos="0 {s_leaf_y:.3f} 0.78">
        <joint name="{prefix}_s_slide" type="slide" axis="0 -1 0" range="0.0 {stroke + 0.04:.3f}" damping="22"/>
        <inertial pos="0 0 0" mass="8.0" diaginertia="0.6 0.6 0.6"/>
        <geom name="{prefix}_s_c" type="box" size="0.055 {leaf_hy:.3f} 0.76" group="3"/>
        <geom name="{prefix}_s_v" type="box" size="0.052 {leaf_hy - 0.02:.3f} 0.74" material="{leaf_mat}" contype="0" conaffinity="0"/>
        <geom name="{prefix}_s_led" type="box" size="0.060 0.020 0.70" pos="0 {leaf_hy - 0.022:.3f} 0" material="{led_init_mat}" contype="0" conaffinity="0"/>
      </body>
    </body>"""


def _build_skull_aisle_xml(layout: dict) -> str:
    """Patrolling SKULL IS DEFEAT Hazard Monolith + offset archway divider stubs & status beacons."""
    sk = layout["skull"]
    tx = float(sk["track_x"])
    dx = float(sk["divider_x"])
    yc = float(sk["y_center"])
    hy = CHAMBER_HALF_Y
    ah = SKULL_ARCH_HALF_Y

    n_y0, n_y1 = yc + ah, hy
    s_y0, s_y1 = -hy, yc - ah
    n_yc, n_hy = 0.5 * (n_y0 + n_y1), 0.5 * (n_y1 - n_y0)
    s_yc, s_hy = 0.5 * (s_y0 + s_y1), 0.5 * (s_y1 - s_y0)

    return f"""
    <!-- Patrolling SKULL IS DEFEAT Aisle Divider Stubs & Overhead Beacons -->
    <body name="skull_aisle_frame" pos="{dx:.3f} 0 0">
      <geom name="skull_div_n_c" type="box" size="0.08 {n_hy:.3f} 0.72" pos="0 {n_yc:.3f} 0.72" group="3"/>
      <geom name="skull_div_n_low_v" type="box" size="0.08 {n_hy:.3f} 0.22" pos="0 {n_yc:.3f} 0.22" material="mat_skull_wall" contype="0" conaffinity="0"/>
      <geom name="skull_div_n_glass_v" type="box" size="0.025 {max(0.05, n_hy - 0.05):.3f} 0.42" pos="0 {n_yc:.3f} 0.86" material="mat_skull_glass" contype="0" conaffinity="0"/>
      <geom name="skull_div_s_c" type="box" size="0.08 {s_hy:.3f} 0.72" pos="0 {s_yc:.3f} 0.72" group="3"/>
      <geom name="skull_div_s_low_v" type="box" size="0.08 {s_hy:.3f} 0.22" pos="0 {s_yc:.3f} 0.22" material="mat_skull_wall" contype="0" conaffinity="0"/>
      <geom name="skull_div_s_glass_v" type="box" size="0.025 {max(0.05, s_hy - 0.05):.3f} 0.42" pos="0 {s_yc:.3f} 0.86" material="mat_skull_glass" contype="0" conaffinity="0"/>
      <!-- Archway pillars + live GREEN/RED safe-transit beacons -->
      <geom name="skull_post_n" type="box" size="0.11 0.08 0.74" pos="0 {yc + ah + 0.05:.3f} 0.74" material="mat_dark_iron" contype="0" conaffinity="0"/>
      <geom name="skull_post_s" type="box" size="0.11 0.08 0.74" pos="0 {yc - ah - 0.05:.3f} 0.74" material="mat_dark_iron" contype="0" conaffinity="0"/>
      <geom name="skull_beacon_n" type="box" size="0.14 0.14 0.09" pos="0 {yc + ah + 0.05:.3f} 1.54" material="led_red_alert" contype="0" conaffinity="0"/>
      <geom name="skull_beacon_s" type="box" size="0.14 0.14 0.09" pos="0 {yc - ah - 0.05:.3f} 1.54" material="led_red_alert" contype="0" conaffinity="0"/>
    </body>

    <!-- Moving SKULL IS DEFEAT Patrolling Hazard Monolith (slides freely along Y on crimson track) -->
    <body name="skull_hazard" pos="{tx:.3f} 0 0">
      <joint name="skull_y_slide" type="slide" axis="0 1 0" range="{-CHAMBER_HALF_Y + 0.60:.3f} {CHAMBER_HALF_Y - 0.60:.3f}" damping="30"/>
      <inertial pos="0 0 {SKULL_HEIGHT*0.5:.3f}" mass="18.0" diaginertia="1.5 1.5 1.5"/>
      <geom name="skull_c" type="box" size="{SKULL_HALF_X:.3f} {SKULL_HALF_Y:.3f} {SKULL_HEIGHT*0.5:.3f}"
            pos="0 0 {SKULL_HEIGHT*0.5 + 0.02:.3f}" group="3"/>
      <geom name="skull_v" type="box" size="{SKULL_HALF_X:.3f} {SKULL_HALF_Y:.3f} {SKULL_HEIGHT*0.5:.3f}"
            pos="0 0 {SKULL_HEIGHT*0.5 + 0.02:.3f}" material="mat_skull_monolith" contype="0" conaffinity="0"/>
      <geom name="skull_crown_v" type="box" size="{SKULL_HALF_X + 0.015:.3f} {SKULL_HALF_Y + 0.015:.3f} 0.036"
            pos="0 0 {SKULL_HEIGHT + 0.038:.3f}" material="led_red_alert" contype="0" conaffinity="0"/>
    </body>"""


def _build_flag_pad_xml(layout: dict) -> str:
    """Golden Victory Flag Sanctuary Pad + motorized rising Golden Flag Pole & Pennant."""
    fx, fy = layout["flag_pad"]["pos"]
    px_off = float(layout["flag_pad"]["pole_offset_x"])
    py_off = float(layout["flag_pad"]["pole_offset_y"])
    fh = FLAG_PAD_HALF
    fz = FLAG_PAD_Z
    stroke = FLAG_POLE_STROKE_Z

    return f"""
    <!-- Golden Victory Flag Sanctuary Pad -->
    <body name="flag_pad_base" pos="{fx:.3f} {fy:.3f} 0">
      <geom name="flag_pad_c" type="box" size="{fh:.3f} {fh:.3f} {fz*0.5:.3f}" pos="0 0 {fz*0.5:.3f}"
            group="3" friction="1.15 0.02 0.002" solref="0.008 1.2"/>
      <geom name="flag_pad_v" type="box" size="{fh:.3f} {fh:.3f} {fz*0.5:.3f}" pos="0 0 {fz*0.5:.3f}"
            material="mat_dark_iron" contype="0" conaffinity="0"/>
      <geom name="flag_pad_inlay" type="box" size="{fh - 0.025:.3f} {fh - 0.025:.3f} 0.006" pos="0 0 {fz - 0.002:.3f}"
            material="led_dim_gold" contype="0" conaffinity="0"/>
      <geom name="flag_status_ring" type="box" size="{fh + 0.020:.3f} {fh + 0.020:.3f} 0.010" pos="0 0 0.018"
            material="led_dim_gold" contype="0" conaffinity="0"/>
      <site name="flag_pad_top" pos="0 0 {fz:.3f}" size="0.008" rgba="1 0.9 0.2 0"/>

      <!-- Motorized Golden Flag Mast on East side (never occludes Baba Token from main_cam!) -->
      <body name="flag_pole_body" pos="{px_off:.3f} {py_off:.3f} 0.36">
        <joint name="flag_pole_slide" type="slide" axis="0 0 1" range="0.0 {stroke + 0.02:.3f}" damping="16"/>
        <inertial pos="0 0 0" mass="1.2" diaginertia="0.05 0.05 0.02"/>
        <geom name="flag_mast_v" type="cylinder" size="0.018 0.34" pos="0 0 0" material="mat_gold_metal" contype="0" conaffinity="0"/>
        <geom name="flag_finial_v" type="sphere" size="0.036" pos="0 0 0.36" material="led_dim_gold" contype="0" conaffinity="0"/>
        <geom name="flag_pennant_v" type="box" size="0.16 0.014 0.11" pos="0.16 0 0.22" material="led_dim_gold" contype="0" conaffinity="0"/>
      </body>
    </body>"""


def build_model(layout: dict) -> mujoco.MjModel:
    """Assemble and compile the complete MuJoCo 4.2.0 Baba Is You Rule-Block Chamber MjModel."""
    panda = _load_panda_sections()
    assets = dict(_load_panda_assets())
    assets.update(_get_static_textures())
    assets["tex_chamber_floor.png"] = _make_chamber_floor_png(layout)

    hx, hy = CHAMBER_HALF_X, CHAMBER_HALF_Y
    wt = WALL_THICKNESS
    wh = WALL_HEIGHT
    lx_off = 1.8 * math.sin(float(layout["light_azimuth"]))

    # Elevated 3/4 Baba puzzle-chamber view capturing all 3 zones, all 3 rule sentences, and flag pad
    cam_pos = (0.0, -6.70, 5.65)
    cam_tgt = (0.0, 0.18, 0.34)
    cam_xyaxes = _camera_xyaxes(cam_pos, cam_tgt)

    objs_xml = "\n".join(_build_movable_object_xml(o) for o in layout["objects"])
    slot_wall_xml = _build_rule_sentence_xml("slot_wall", layout["slots"]["slot_wall"], "led_crimson_stop")
    slot_door_xml = _build_rule_sentence_xml("slot_door", layout["slots"]["slot_door"], "led_dim_slate")
    slot_flag_xml = _build_rule_sentence_xml("slot_flag", layout["slots"]["slot_flag"], "led_dim_slate")

    barrier_xml = _build_split_door_xml(
        "barrier",
        float(layout["barrier_wall"]["x"]),
        float(layout["barrier_wall"]["y"]),
        wall_mat="mat_brick_wall",
        leaf_mat="mat_brick_wall",
        led_init_mat="led_crimson_stop",
    )
    vault_xml = _build_split_door_xml(
        "vault",
        float(layout["vault_door"]["x"]),
        float(layout["vault_door"]["y"]),
        wall_mat="mat_stone_wall",
        leaf_mat="mat_vault_door",
        led_init_mat="led_amber_locked",
    )
    skull_xml = _build_skull_aisle_xml(layout)
    flag_xml = _build_flag_pad_xml(layout)

    skull_banner_x = float(layout["skull"]["x"])
    baba_banner_x = -0.80

    xml = f"""<mujoco model="baba_is_you_rule_blocks">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.002" integrator="implicitfast" gravity="0 0 -9.81" cone="pyramidal" iterations="80" noslip_iterations="4"/>
  <size memory="64M"/>

  <visual>
    <global offwidth="1280" offheight="720"/>
    <quality shadowsize="2048"/>
    <headlight diffuse="0.34 0.36 0.40" ambient="0.24 0.25 0.28" specular="0.16 0.16 0.18"/>
    <map znear="0.004" zfar="50" fogstart="22" fogend="45"/>
  </visual>

  <default>
    {panda["default"]}
  </default>

  <asset>
    {panda["asset"]}
    <texture name="tex_sky" type="skybox" builtin="gradient" rgb1="0.12 0.14 0.20" rgb2="0.05 0.06 0.10" width="128" height="128"/>
    <texture name="tex_floor" type="2d" file="tex_chamber_floor.png"/>
    <texture name="tex_stone_wall" type="2d" file="tex_stone_wall.png"/>
    <texture name="tex_brick_wall" type="2d" file="tex_brick_wall.png"/>
    <texture name="tex_vault_door" type="2d" file="tex_vault_door.png"/>
    <texture name="tex_skull_monolith" type="2d" file="tex_skull_monolith.png"/>
    <texture name="tex_baba_face" type="2d" file="tex_baba_face.png"/>
    <texture name="tex_word_stop" type="2d" file="tex_word_stop.png"/>
    <texture name="tex_word_stop_top" type="2d" file="tex_word_stop_top.png"/>
    <texture name="tex_word_open" type="2d" file="tex_word_open.png"/>
    <texture name="tex_word_open_top" type="2d" file="tex_word_open_top.png"/>
    <texture name="tex_word_win" type="2d" file="tex_word_win.png"/>
    <texture name="tex_word_win_top" type="2d" file="tex_word_win_top.png"/>
    <texture name="tex_plinth_wall" type="2d" file="tex_plinth_wall.png"/>
    <texture name="tex_plinth_door" type="2d" file="tex_plinth_door.png"/>
    <texture name="tex_plinth_flag" type="2d" file="tex_plinth_flag.png"/>
    <texture name="tex_plinth_is" type="2d" file="tex_plinth_is.png"/>
    <texture name="tex_banner_skull" type="2d" file="tex_banner_skull.png"/>
    <texture name="tex_banner_baba" type="2d" file="tex_banner_baba.png"/>

    <material name="mat_floor" texture="tex_floor" texrepeat="1 1" specular="0.08" shininess="0.12" reflectance="0.01"/>
    <material name="mat_stone_wall" texture="tex_stone_wall" texrepeat="4 2" specular="0.10" shininess="0.12"/>
    <material name="mat_brick_wall" texture="tex_brick_wall" texrepeat="2 2" specular="0.08" shininess="0.10"/>
    <material name="mat_vault_door" texture="tex_vault_door" texrepeat="1 1" specular="0.32" shininess="0.38"/>
    <material name="mat_skull_monolith" texture="tex_skull_monolith" texrepeat="1 1" specular="0.22" shininess="0.25"/>
    <material name="mat_baba_face" texture="tex_baba_face" texrepeat="1 1" specular="0.16" shininess="0.20"/>
    <material name="mat_word_stop" texture="tex_word_stop" texrepeat="1 1" specular="0.22" shininess="0.25"/>
    <material name="mat_word_stop_top" texture="tex_word_stop_top" texrepeat="1 1" specular="0.22" shininess="0.25"/>
    <material name="mat_word_open" texture="tex_word_open" texrepeat="1 1" specular="0.22" shininess="0.25"/>
    <material name="mat_word_open_top" texture="tex_word_open_top" texrepeat="1 1" specular="0.22" shininess="0.25"/>
    <material name="mat_word_win" texture="tex_word_win" texrepeat="1 1" specular="0.30" shininess="0.34"/>
    <material name="mat_word_win_top" texture="tex_word_win_top" texrepeat="1 1" specular="0.30" shininess="0.34"/>
    <material name="mat_plinth_wall" texture="tex_plinth_wall" texrepeat="1 1" specular="0.14" shininess="0.18"/>
    <material name="mat_plinth_door" texture="tex_plinth_door" texrepeat="1 1" specular="0.14" shininess="0.18"/>
    <material name="mat_plinth_flag" texture="tex_plinth_flag" texrepeat="1 1" specular="0.18" shininess="0.22"/>
    <material name="mat_plinth_is" texture="tex_plinth_is" texrepeat="1 1" specular="0.14" shininess="0.18"/>
    <material name="mat_banner_skull" texture="tex_banner_skull" texrepeat="1 1" specular="0.08" shininess="0.10"/>
    <material name="mat_banner_baba" texture="tex_banner_baba" texrepeat="1 1" specular="0.08" shininess="0.10"/>

    <!-- Structural & Accent Materials -->
    <material name="mat_clean_white" rgba="0.90 0.91 0.93 1" specular="0.22" shininess="0.25"/>
    <material name="mat_baba_cream" rgba="0.96 0.94 0.90 1" specular="0.16" shininess="0.20"/>
    <material name="mat_dark_iron" rgba="0.20 0.22 0.28 1" specular="0.32" shininess="0.36"/>
    <material name="mat_mid_iron" rgba="0.40 0.43 0.50 1" specular="0.26" shininess="0.30"/>
    <material name="mat_slot_plate" rgba="0.28 0.30 0.38 1" specular="0.25" shininess="0.28"/>
    <material name="mat_skull_wall" rgba="0.26 0.14 0.24 1" specular="0.16" shininess="0.18"/>
    <material name="mat_partition_glass" rgba="0.46 0.62 0.78 0.22" specular="0.50" shininess="0.60"/>
    <material name="mat_skull_glass" rgba="0.72 0.18 0.32 0.26" specular="0.45" shininess="0.55"/>
    <material name="mat_rubber" rgba="0.14 0.15 0.18 1" specular="0.06" shininess="0.08"/>
    <material name="mat_gold_metal" rgba="0.88 0.70 0.22 1" specular="0.45" shininess="0.50"/>
    <material name="mat_rover_accent" rgba="0.92 0.68 0.18 1" specular="0.28" shininess="0.32"/>

    <material name="mat_trim_stop" rgba="0.62 0.16 0.16 1" specular="0.22"/>
    <material name="mat_trim_open" rgba="0.12 0.52 0.56 1" specular="0.22"/>
    <material name="mat_trim_win" rgba="0.72 0.52 0.10 1" specular="0.28"/>
    <material name="mat_grip_stop" rgba="0.94 0.32 0.28 1" specular="0.20"/>
    <material name="mat_grip_open" rgba="0.18 0.84 0.90 1" specular="0.20"/>
    <material name="mat_grip_win" rgba="0.98 0.82 0.20 1" specular="0.25"/>
    <material name="mat_coral_grip" rgba="0.94 0.48 0.58 1" specular="0.20"/>

    <!-- Live Status Indicator Lamps -->
    <material name="led_dim_slate" rgba="0.36 0.39 0.48 1" emission="0.10"/>
    <material name="led_crimson_stop" rgba="0.94 0.24 0.22 1" emission="0.68"/>
    <material name="led_amber_locked" rgba="0.94 0.50 0.14 1" emission="0.58"/>
    <material name="led_cyan_open" rgba="0.16 0.88 0.94 1" emission="0.75"/>
    <material name="led_gold_win" rgba="0.98 0.82 0.18 1" emission="0.82"/>
    <material name="led_dim_gold" rgba="0.52 0.42 0.20 1" emission="0.14"/>
    <material name="led_red_alert" rgba="0.96 0.18 0.24 1" emission="0.78"/>
    <material name="led_green_safe" rgba="0.18 0.92 0.52 1" emission="0.76"/>
  </asset>

  <worldbody>
    <!-- Balanced Overhead Puzzle Chamber Daylight Rig -->
    <light name="key_west" pos="{-2.8 + lx_off:.2f} -2.0 6.2" dir="0.16 0.20 -1.0" diffuse="0.56 0.56 0.60" specular="0.16 0.16 0.18" castshadow="true"/>
    <light name="key_east" pos="{2.8 + lx_off:.2f} 1.6 6.0" dir="-0.16 -0.15 -1.0" diffuse="0.50 0.52 0.58" specular="0.16 0.16 0.18" castshadow="false"/>
    <light name="fill_south" pos="0.0 -5.2 4.6" dir="0.0 0.60 -0.80" diffuse="0.24 0.25 0.30" specular="0.06 0.06 0.08" castshadow="false"/>

    <camera name="main_cam" pos="{cam_pos[0]:.3f} {cam_pos[1]:.3f} {cam_pos[2]:.3f}" xyaxes="{cam_xyaxes}" fovy="47"/>

    <!-- Chamber Stone Floor -->
    <geom name="floor_c" type="box" size="{hx:.3f} {hy:.3f} 0.05" pos="0 0 -0.05" group="3" friction="0.95 0.01 0.001"/>
    <geom name="floor_v" type="box" size="{hx:.3f} {hy:.3f} 0.05" pos="0 0 -0.05" material="mat_floor" contype="0" conaffinity="0"/>

    <!-- Perimeter Chamber Walls (South wall cut low visually for clean main_cam sightline) -->
    <geom name="wall_n_c" type="box" size="{hx + wt:.3f} {wt*0.5:.3f} {wh*0.5:.3f}" pos="0 {hy + wt*0.5:.3f} {wh*0.5:.3f}" group="3"/>
    <geom name="wall_n_v" type="box" size="{hx + wt:.3f} {wt*0.5:.3f} {wh*0.5:.3f}" pos="0 {hy + wt*0.5:.3f} {wh*0.5:.3f}" material="mat_stone_wall" contype="0" conaffinity="0"/>
    <geom name="wall_s_c" type="box" size="{hx + wt:.3f} {wt*0.5:.3f} {wh*0.5:.3f}" pos="0 {-hy - wt*0.5:.3f} {wh*0.5:.3f}" group="3"/>
    <geom name="wall_s_v" type="box" size="{hx + wt:.3f} {wt*0.5:.3f} 0.14" pos="0 {-hy - wt*0.5:.3f} 0.14" material="mat_dark_iron" contype="0" conaffinity="0"/>
    <geom name="wall_w_c" type="box" size="{wt*0.5:.3f} {hy + wt:.3f} {wh*0.5:.3f}" pos="{-hx - wt*0.5:.3f} 0 {wh*0.5:.3f}" group="3"/>
    <geom name="wall_w_v" type="box" size="{wt*0.5:.3f} {hy + wt:.3f} {wh*0.5:.3f}" pos="{-hx - wt*0.5:.3f} 0 {wh*0.5:.3f}" material="mat_stone_wall" contype="0" conaffinity="0"/>
    <geom name="wall_e_c" type="box" size="{wt*0.5:.3f} {hy + wt:.3f} {wh*0.5:.3f}" pos="{hx + wt*0.5:.3f} 0 {wh*0.5:.3f}" group="3"/>
    <geom name="wall_e_v" type="box" size="{wt*0.5:.3f} {hy + wt:.3f} {wh*0.5:.3f}" pos="{hx + wt*0.5:.3f} 0 {wh*0.5:.3f}" material="mat_stone_wall" contype="0" conaffinity="0"/>

    <!-- North Wall Rule Plaques (BABA IS YOU & SKULL IS DEFEAT) -->
    <geom name="banner_baba_v" type="box" size="0.96 0.025 0.32" pos="{baba_banner_x:.3f} {hy - 0.02:.3f} 1.62"
          material="mat_banner_baba" contype="0" conaffinity="0"/>
    <geom name="banner_skull_v" type="box" size="0.96 0.025 0.32" pos="{skull_banner_x:.3f} {hy - 0.02:.3f} 1.62"
          material="mat_banner_skull" contype="0" conaffinity="0"/>

    <!-- Three Spring-Loaded Floor Rule Sentences: WALL IS [slot], DOOR IS [slot], FLAG IS [slot] -->
    {slot_wall_xml}
    {slot_door_xml}
    {slot_flag_xml}

    <!-- Physical Mechanisms: Brick Barrier Wall, Patrolling SKULL Aisle, Locked Vault Door, Golden Flag Pad -->
    {barrier_xml}
    {skull_xml}
    {vault_xml}
    {flag_xml}

    <!-- Heavy Word Blocks (STOP, OPEN, WIN) & Baba Token -->
    {objs_xml}

    <!-- Wheeled Mobile Franka Emika Panda -->
    <body name="robot_base" pos="0 0 0">
      <joint name="base_x" type="slide" axis="1 0 0" damping="18" range="{-hx + 0.10:.2f} {hx - 0.10:.2f}"/>
      <joint name="base_y" type="slide" axis="0 1 0" damping="18" range="{-hy + 0.10:.2f} {hy - 0.10:.2f}"/>
      <joint name="base_yaw" type="hinge" axis="0 0 1" damping="10"/>
      <inertial pos="0 0 0.14" mass="42.0" diaginertia="1.8 1.8 2.4"/>
      <geom name="rover_chassis_c" type="box" size="0.24 0.24 0.105" pos="0 0 0.135" group="3"/>
      <geom name="rover_body_v" type="box" size="0.24 0.24 0.095" pos="0 0 0.145" material="mat_clean_white" contype="0" conaffinity="0"/>
      <geom name="rover_trim_v" type="box" size="0.248 0.248 0.024" pos="0 0 0.195" material="mat_rover_accent" contype="0" conaffinity="0"/>
      <geom name="rover_front_led" type="box" size="0.014 0.14 0.022" pos="0.246 0 0.145" material="led_cyan_open" contype="0" conaffinity="0"/>
      <geom name="rover_deck_v" type="cylinder" size="0.16 0.012" pos="0.06 0 0.242" material="mat_dark_iron" contype="0" conaffinity="0"/>
      <geom name="wheel_fl_v" type="cylinder" size="0.055 0.026" pos=" 0.18  0.24 0.055" euler="1.5708 0 0" material="mat_rubber" contype="0" conaffinity="0"/>
      <geom name="wheel_fr_v" type="cylinder" size="0.055 0.026" pos=" 0.18 -0.24 0.055" euler="1.5708 0 0" material="mat_rubber" contype="0" conaffinity="0"/>
      <geom name="wheel_rl_v" type="cylinder" size="0.055 0.026" pos="-0.18  0.24 0.055" euler="1.5708 0 0" material="mat_rubber" contype="0" conaffinity="0"/>
      <geom name="wheel_rr_v" type="cylinder" size="0.055 0.026" pos="-0.18 -0.24 0.055" euler="1.5708 0 0" material="mat_rubber" contype="0" conaffinity="0"/>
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
    <velocity name="act_base_x" joint="base_x" kv="240" forcerange="-450 450"/>
    <velocity name="act_base_y" joint="base_y" kv="240" forcerange="-450 450"/>
    <velocity name="act_base_yaw" joint="base_yaw" kv="110" forcerange="-180 180"/>

    <position name="act_barrier_n" joint="barrier_n_slide" kp="420" kv="68" forcerange="-350 350" ctrlrange="0 {DOOR_STROKE_Y + 0.04:.3f}"/>
    <position name="act_barrier_s" joint="barrier_s_slide" kp="420" kv="68" forcerange="-350 350" ctrlrange="0 {DOOR_STROKE_Y + 0.04:.3f}"/>

    <position name="act_vault_n" joint="vault_n_slide" kp="420" kv="68" forcerange="-350 350" ctrlrange="0 {DOOR_STROKE_Y + 0.04:.3f}"/>
    <position name="act_vault_s" joint="vault_s_slide" kp="420" kv="68" forcerange="-350 350" ctrlrange="0 {DOOR_STROKE_Y + 0.04:.3f}"/>

    <position name="act_skull_y" joint="skull_y_slide" kp="680" kv="95" forcerange="-600 600" ctrlrange="{-CHAMBER_HALF_Y + 0.60:.3f} {CHAMBER_HALF_Y - 0.60:.3f}"/>
    <position name="act_flag_pole" joint="flag_pole_slide" kp="220" kv="38" forcerange="-120 120" ctrlrange="0 {FLAG_POLE_STROKE_Z + 0.02:.3f}"/>
  </actuator>

  <contact>
    {panda["contact"]}
    <exclude body1="robot_base" body2="link0"/>
    <exclude body1="robot_base" body2="link1"/>
    <exclude body1="slot_wall_base" body2="slot_wall_plate"/>
    <exclude body1="slot_door_base" body2="slot_door_plate"/>
    <exclude body1="slot_flag_base" body2="slot_flag_plate"/>
    <exclude body1="barrier_partition" body2="barrier_north_leaf"/>
    <exclude body1="barrier_partition" body2="barrier_south_leaf"/>
    <exclude body1="vault_partition" body2="vault_north_leaf"/>
    <exclude body1="vault_partition" body2="vault_south_leaf"/>
    <exclude body1="flag_pad_base" body2="flag_pole_body"/>
  </contact>
</mujoco>
"""
    return mujoco.MjModel.from_xml_string(xml, assets=assets)
