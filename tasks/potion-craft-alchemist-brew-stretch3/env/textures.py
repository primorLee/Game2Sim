"""Deterministic procedural 2D RGB textures for the medieval apothecary workshop.

Every surface in the room uses a multi-tone procedural texture (wood planks with grain and seams,
cobblestone mortar grid, aged lime plaster, speckled granite, hammered cast iron, brushed brass,
tooled chestnut leather, glowing hearth embers, vellum alchemy parchment with compass rings, and an
outdoor herb-garden landscape behind the arched window) so no large surface has a single flat color.
"""

import numpy as np


def _clip_u8(arr):
    return np.clip(arr, 0.0, 255.0).astype(np.uint8)


def _fbm(rng, h, w, scales=(4, 8, 16, 32)):
    """Smooth multi-octave value noise in [0, 1] using bilinear upsampling."""
    acc = np.zeros((h, w), dtype=np.float32)
    weight = 1.0
    total_w = 0.0
    yy = np.linspace(0.0, 1.0, h, endpoint=False, dtype=np.float32)
    xx = np.linspace(0.0, 1.0, w, endpoint=False, dtype=np.float32)
    for sc in scales:
        grid = rng.uniform(0.0, 1.0, size=(sc + 1, sc + 1)).astype(np.float32)
        grid[-1, :] = grid[0, :]
        grid[:, -1] = grid[:, 0]
        gy = yy * sc
        gx = xx * sc
        yi = np.floor(gy).astype(np.int32)
        xi = np.floor(gx).astype(np.int32)
        yf = (gy - yi)[:, None]
        xf = (gx - xi)[None, :]
        c00 = grid[yi[:, None], xi[None, :]]
        c10 = grid[yi[:, None] + 1, xi[None, :]]
        c01 = grid[yi[:, None], xi[None, :] + 1]
        c11 = grid[yi[:, None] + 1, xi[None, :] + 1]
        layer = (1 - yf) * ((1 - xf) * c00 + xf * c01) + yf * ((1 - xf) * c10 + xf * c11)
        acc += weight * layer
        total_w += weight
        weight *= 0.5
    return acc / max(1e-6, total_w)


def make_oak_planks(seed=11, size=256, dark=False):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    noise = _fbm(rng, size, size, (6, 12, 24, 48))
    fine = _fbm(rng, size, size, (24, 64))
    plank_h = size // 4
    plank_id = (y // plank_h).astype(np.int32)
    plank_tint = np.array([0.92, 1.04, 0.96, 1.08], dtype=np.float32)[plank_id % 4]
    wave = np.sin(0.28 * y + 7.5 * noise + 0.04 * x) * 0.5 + 0.5
    grain = 0.65 * wave + 0.35 * fine
    base = np.array([82.0, 52.0, 30.0]) if dark else np.array([138.0, 92.0, 52.0])
    span = np.array([34.0, 24.0, 14.0]) if dark else np.array([48.0, 34.0, 20.0])
    rgb = (base[None, None, :] + (grain[:, :, None] - 0.5) * span[None, None, :]) * plank_tint[:, :, None]
    # Plank horizontal seams and staggered vertical joints
    seam_y = (y % plank_h)
    seam_mask = np.minimum(seam_y, plank_h - seam_y) < 1.8
    joint_x = ((x + plank_id * (size // 3)) % (size // 2))
    joint_mask = np.minimum(joint_x, (size // 2) - joint_x) < 1.4
    rgb[seam_mask | joint_mask] *= 0.52
    return _clip_u8(rgb)


def make_cobblestone(seed=23, size=256):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    noise = _fbm(rng, size, size, (8, 16, 32, 64))
    rows, cols = 8, 8
    rh, cw = size / rows, size / cols
    row_idx = np.floor(y / rh).astype(np.int32)
    x_shift = x + (row_idx % 2) * (cw * 0.5) + (noise - 0.5) * 7.0
    y_shift = y + (noise - 0.5) * 5.0
    col_idx = np.floor(x_shift / cw).astype(np.int32) % cols
    fx = (x_shift % cw) / cw
    fy = (y_shift % rh) / rh
    edge = np.minimum(np.minimum(fx, 1.0 - fx), np.minimum(fy, 1.0 - fy))
    stone_tones = rng.uniform(0.84, 1.16, size=(rows + 2, cols + 2, 3)).astype(np.float32)
    tint = stone_tones[row_idx % rows, col_idx % cols]
    bevel = np.clip(edge * 5.5, 0.35, 1.05)[:, :, None]
    base = np.array([96.0, 92.0, 86.0], dtype=np.float32)[None, None, :]
    rgb = base * tint * bevel + (noise[:, :, None] - 0.5) * 26.0
    grout = edge < 0.075
    rgb[grout] = np.array([48.0, 44.0, 40.0]) + (noise[grout, None] - 0.5) * 14.0
    return _clip_u8(rgb)


def make_lime_plaster(seed=31, size=256):
    rng = np.random.default_rng(seed)
    mottle = _fbm(rng, size, size, (3, 7, 15, 31))
    fine = _fbm(rng, size, size, (20, 48))
    y = np.linspace(0.0, 1.0, size, dtype=np.float32)[:, None]
    patina = 1.0 - 0.18 * (y ** 1.4)
    base = np.array([174.0, 154.0, 126.0], dtype=np.float32)[None, None, :]
    rgb = base * patina[:, :, None] + (mottle[:, :, None] - 0.5) * 38.0 + (fine[:, :, None] - 0.5) * 18.0
    return _clip_u8(rgb)


def make_granite_stone(seed=41, size=128):
    rng = np.random.default_rng(seed)
    n1 = _fbm(rng, size, size, (6, 14, 28))
    speck = rng.normal(0.0, 14.0, size=(size, size, 1)).astype(np.float32)
    base = np.array([134.0, 128.0, 118.0], dtype=np.float32)[None, None, :]
    rgb = base + (n1[:, :, None] - 0.5) * 38.0 + speck
    return _clip_u8(rgb)


def make_cast_iron(seed=53, size=128):
    rng = np.random.default_rng(seed)
    hammer = _fbm(rng, size, size, (8, 18, 36))
    fine = rng.normal(0.0, 5.0, size=(size, size, 1)).astype(np.float32)
    base = np.array([50.0, 53.0, 58.0], dtype=np.float32)[None, None, :]
    rgb = base + (hammer[:, :, None] - 0.5) * 24.0 + fine
    return _clip_u8(rgb)


def make_aged_brass(seed=61, size=128):
    rng = np.random.default_rng(seed)
    y, _ = np.mgrid[0:size, 0:size].astype(np.float32)
    brush = np.sin(0.9 * y) * 5.0
    patina = _fbm(rng, size, size, (5, 12, 24))
    base = np.array([196.0, 152.0, 74.0], dtype=np.float32)[None, None, :]
    rgb = base + (patina[:, :, None] - 0.5) * 36.0 + brush[:, :, None]
    return _clip_u8(rgb)


def make_tooled_leather(seed=71, size=128):
    rng = np.random.default_rng(seed)
    pebble = _fbm(rng, size, size, (12, 24, 48))
    creases = _fbm(rng, size, size, (4, 8))
    base = np.array([116.0, 62.0, 36.0], dtype=np.float32)[None, None, :]
    rgb = base + (pebble[:, :, None] - 0.5) * 28.0 + (creases[:, :, None] - 0.5) * 22.0
    return _clip_u8(rgb)


def make_glowing_coals(seed=83, size=128):
    rng = np.random.default_rng(seed)
    cracks = _fbm(rng, size, size, (5, 10, 20))
    ember = np.clip((cracks - 0.42) * 3.2, 0.0, 1.0)
    ash = np.array([38.0, 28.0, 26.0], dtype=np.float32)
    hot = np.array([252.0, 118.0, 24.0], dtype=np.float32)
    core = np.array([255.0, 215.0, 85.0], dtype=np.float32)
    rgb = ash[None, None, :] * (1.0 - ember[:, :, None]) + hot[None, None, :] * ember[:, :, None]
    hot_core = np.clip((cracks - 0.66) * 4.0, 0.0, 1.0)
    rgb = rgb * (1.0 - hot_core[:, :, None]) + core[None, None, :] * hot_core[:, :, None]
    return _clip_u8(rgb)


def make_potion_liquid(seed=89, size=128):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    cy, cx = size * 0.5, size * 0.5
    r = np.hypot(x - cx, y - cy) / (size * 0.5)
    swirl = _fbm(rng, size, size, (5, 10, 20))
    rings = 0.5 + 0.5 * np.sin(16.0 * r + 5.0 * swirl)
    deep = np.array([24.0, 138.0, 126.0], dtype=np.float32)
    bright = np.array([98.0, 232.0, 196.0], dtype=np.float32)
    rgb = deep[None, None, :] * (1.0 - rings[:, :, None]) + bright[None, None, :] * rings[:, :, None]
    return _clip_u8(rgb)


def make_alchemy_parchment(seed=97, size=512):
    """Aged vellum parchment with concentric alchemical compass circles and radial spokes (zero text)."""
    rng = np.random.default_rng(seed)
    fiber = _fbm(rng, size, size, (4, 10, 22, 46))
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    cy, cx = size * 0.5, size * 0.5
    r = np.hypot(x - cx, y - cy) / (size * 0.46)
    vignette = np.clip(1.04 - 0.22 * (r ** 2.1), 0.72, 1.04)
    base = np.array([232.0, 210.0, 168.0], dtype=np.float32)[None, None, :]
    rgb = base * vignette[:, :, None] + (fiber[:, :, None] - 0.5) * 24.0

    ink = np.array([108.0, 78.0, 52.0], dtype=np.float32)
    faint_ink = np.array([158.0, 128.0, 94.0], dtype=np.float32)
    # Concentric alchemy rings
    for rad in (0.20, 0.40, 0.60, 0.80, 0.96):
        ring = np.abs(r - rad) < 0.0045
        rgb[ring] = rgb[ring] * 0.45 + ink * 0.55
    # Cardinal and diagonal compass lines
    dx, dy = x - cx, y - cy
    axis_mask = ((np.abs(dx) < 1.3) | (np.abs(dy) < 1.3)) & (r < 0.96)
    diag_mask = ((np.abs(np.abs(dx) - np.abs(dy)) < 1.3)) & (r < 0.96)
    rgb[diag_mask] = rgb[diag_mask] * 0.65 + faint_ink * 0.35
    rgb[axis_mask] = rgb[axis_mask] * 0.40 + ink * 0.60
    # Decorative double border frame
    border = (x < 14) | (x > size - 15) | (y < 14) | (y > size - 15)
    rgb[border] *= 0.74
    return _clip_u8(rgb)


def make_garden_window_backdrop(seed=107, size=512):
    """Painted outdoor apothecary herb garden hills, cypress trees, and golden-blue sky behind the window."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    yn = y / size
    xn = x / size
    clouds = _fbm(rng, size, size, (6, 12, 24, 48))
    foliage = _fbm(rng, size, size, (12, 28, 56, 96))

    sky_top = np.array([76.0, 132.0, 194.0], dtype=np.float32)
    sky_hor = np.array([224.0, 198.0, 154.0], dtype=np.float32)
    t_sky = np.clip(yn / 0.56, 0.0, 1.0)[:, :, None]
    rgb = sky_top[None, None, :] * (1.0 - t_sky) + sky_hor[None, None, :] * t_sky
    cloud_w = (np.clip((clouds - 0.48) * 1.9, 0.0, 0.55) * (1.0 - t_sky[:, :, 0]) ** 0.7)
    rgb = rgb * (1.0 - cloud_w[:, :, None]) + np.array([244.0, 236.0, 224.0])[None, None, :] * cloud_w[:, :, None]

    # Distant rolling green hills
    hill1 = 0.52 + 0.055 * np.sin(5.5 * xn + 0.5) + 0.025 * np.sin(13.0 * xn)
    mask_h1 = yn > hill1
    hill_col1 = np.array([78.0, 118.0, 76.0]) + (foliage[:, :, None] - 0.5) * 24.0
    rgb[mask_h1] = hill_col1[mask_h1]

    # Foreground herb garden rows & blossoms
    hill2 = 0.66 + 0.045 * np.cos(8.5 * xn - 0.4) + 0.02 * foliage
    mask_h2 = yn > hill2
    furrows = 0.5 + 0.5 * np.sin(38.0 * (xn - 0.5) / np.maximum(0.22, yn - 0.42))
    hill_col2 = np.array([50.0, 96.0, 48.0]) + (foliage[:, :, None] - 0.5) * 28.0 + (furrows[:, :, None] - 0.5) * 14.0
    rgb[mask_h2] = hill_col2[mask_h2]
    blossom_blue = (foliage > 0.70) & mask_h2 & (furrows > 0.55)
    blossom_red = (foliage < 0.28) & mask_h2 & (furrows < 0.45)
    rgb[blossom_blue] = np.array([78.0, 152.0, 226.0])
    rgb[blossom_red] = np.array([214.0, 82.0, 58.0])

    # Soft cypress silhouettes framing the garden
    for tx, tw, th in ((0.23, 0.052, 0.28), (0.77, 0.060, 0.32)):
        profile = tw * np.sin(np.clip((yn - th) / (0.78 - th), 0.0, 1.0) * 2.75) + 0.008 * (foliage - 0.5)
        tree = (yn > th) & (yn < 0.78) & (np.abs(xn - tx) < profile)
        shade = 0.85 + 0.30 * ((xn - tx) / max(1e-4, tw))
        tree_col = np.array([34.0, 68.0, 38.0])[None, None, :] * shade[:, :, None] + (foliage[:, :, None] - 0.5) * 18.0
        rgb[tree] = tree_col[tree]
    return _clip_u8(rgb)


def make_tinted_botanical(rgb_primary, rgb_secondary, seed=131, size=64):
    rng = np.random.default_rng(seed)
    veins = _fbm(rng, size, size, (6, 12, 24))
    p = np.asarray(rgb_primary, dtype=np.float32)[None, None, :]
    s = np.asarray(rgb_secondary, dtype=np.float32)[None, None, :]
    rgb = p * (1.0 - veins[:, :, None]) + s * veins[:, :, None]
    return _clip_u8(rgb)


def register_apothecary_materials(spec, mujoco):
    """Attach all procedural 2D textures and materials directly into an MjSpec."""
    catalog = {
        "oak_planks": (make_oak_planks(11, 256, dark=False), (1, 1), 0.22, 0.28),
        "dark_oak": (make_oak_planks(17, 256, dark=True), (1, 1), 0.18, 0.22),
        "cobblestone": (make_cobblestone(23, 256), (5, 5), 0.15, 0.20),
        "lime_plaster": (make_lime_plaster(31, 256), (3, 2), 0.08, 0.12),
        "granite_stone": (make_granite_stone(41, 128), (2, 2), 0.18, 0.24),
        "cast_iron": (make_cast_iron(53, 128), (2, 2), 0.45, 0.40),
        "aged_brass": (make_aged_brass(61, 128), (1, 1), 0.78, 0.65),
        "tooled_leather": (make_tooled_leather(71, 128), (1, 1), 0.22, 0.25),
        "glowing_coals": (make_glowing_coals(83, 128), (1, 1), 0.15, 0.15),
        "potion_liquid": (make_potion_liquid(89, 128), (1, 1), 0.65, 0.70),
        "alchemy_parchment": (make_alchemy_parchment(97, 512), (1, 1), 0.08, 0.10),
        "garden_window": (make_garden_window_backdrop(107, 256), (1, 1), 0.05, 0.10),
        "cork_grip": (make_tinted_botanical((156, 116, 74), (118, 84, 50), 121, 64), (1, 1), 0.12, 0.15),
        "herb_waterbloom": (make_tinted_botanical((54, 134, 224), (128, 198, 252), 131, 64), (1, 1), 0.25, 0.30),
        "herb_firebell": (make_tinted_botanical((208, 48, 36), (250, 136, 44), 137, 64), (1, 1), 0.25, 0.30),
        "herb_terraria": (make_tinted_botanical((142, 92, 46), (196, 146, 78), 149, 64), (1, 1), 0.20, 0.24),
        "herb_windbloom": (make_tinted_botanical((86, 198, 152), (212, 248, 226), 157, 64), (1, 1), 0.28, 0.32),
        "bone_ivory": (make_tinted_botanical((224, 212, 186), (176, 160, 132), 163, 64), (1, 1), 0.20, 0.25),
    }
    role_rgb = mujoco.mjtTextureRole.mjTEXROLE_RGB
    for name, (arr, texrepeat, specular, shininess) in catalog.items():
        h, w, c = arr.shape
        tex = spec.add_texture(
            name=f"tex_{name}",
            type=mujoco.mjtTexture.mjTEXTURE_2D,
            width=w,
            height=h,
            nchannel=c,
        )
        tex.data = np.ascontiguousarray(arr).tobytes()
        mat = spec.add_material(name=f"mat_{name}")
        mat.textures[role_rgb] = f"tex_{name}"
        mat.texrepeat = list(texrepeat)
        mat.specular = specular
        mat.shininess = shininess
    # Emission on glowing coals and lantern globes
    spec.material("mat_glowing_coals").emission = 0.72
    spec.material("mat_garden_window").emission = 0.32
    spec.material("mat_potion_liquid").emission = 0.35
