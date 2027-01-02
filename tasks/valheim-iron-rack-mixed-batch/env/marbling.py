"""Generate albedo, tangent-space relief and roughness on the cut itself."""

import numpy as np
from mujoco import mjrf as rf

from .pipeline.mesh import unit
from .skin import BORDER, TILE, field


def mix(a, b, t):
    return a + (np.asarray(b) - a) * np.asarray(t)[..., None]


def gate(x, low, high):
    p = np.clip((x - low) / (high - low), 0, 1)
    return p * p * (3 - 2 * p)


def maps(name):
    """One shared, object-space grain across all six patches and cooking states."""
    axis = (np.arange(TILE, dtype=np.float32) - BORDER) / (TILE - 2 * BORDER - 1) * 2 - 1
    p = field(name, *np.meshgrid(axis, axis))
    x, y, z = np.moveaxis(p, -1, 0)
    boar = name[0] == "B"
    phi = int(name[1]) * 3.07 + (0.57 if boar else 2.13)
    rng = np.random.default_rng(int(phi * 579))

    def noise(scale):
        out = np.zeros_like(x)
        for _ in range(6):
            a, b, c = unit(rng.normal(size=3)) * rng.uniform(0.65, 1.62) * scale
            out += np.sin(x * a + y * b + z * c + rng.uniform(-3.14, 3.14))
        return out * 0.21

    broad = noise(5)
    muscle = noise(16)
    fine = noise(62)
    grain = noise(197)
    speck = rng.uniform(-1, 1, x.shape).astype(np.float32)
    # Rotate the internal grain independently of the direction of the grates.
    theta = {"B1": -0.54, "L1": 0.23, "B2": 1.15, "L2": -1.08, "L3": 0.89}[name]
    world_x = x
    x, y = np.cos(theta) * x + np.sin(theta) * y, -np.sin(theta) * x + np.cos(theta) * y
    x = x + 0.102 * np.cos(2.8 * y + phi) + 0.041 * broad
    side = x * 0.81 + y * 0.55 + 0.09 * np.sin(6 * y + phi) + 0.09 * muscle
    sinew = x * 0.82 - y * 0.47 + z * 0.17 + 0.135 * broad + 0.055 * muscle + 0.021 * fine
    stripe = 0.036 * muscle + 0.010 * fine + 0.005 * grain
    fibers = np.sin(196 * (0.38 * x + y + 0.24 * z + stripe) + phi)
    # The main line follows a curved muscle group, with several smaller branches.
    eye = np.sqrt((x - 0.19 * np.sin(phi)) ** 2 + 0.68 * (y - 0.22 * np.cos(phi)) ** 2)
    eye += 0.062 * broad + 0.028 * fine + 0.11 * z
    boundary = np.sin(3.66 * sinew + phi + 0.77 * np.sin(4.6 * y + phi))
    if name in ("L1", "B2", "L3"):
        boundary = 3.25 * (eye - (0.68 if boar else 0.79))
    veins = np.sin(14.25 * side + 0.8 * muscle + phi) * np.cos(10 * sinew - phi + 0.35 * grain)
    # A broad fat cap on the boar. Lox has finer seams and a deeper colored eye.
    cap = gate(
        y + (0.30 if boar else -0.33) * x + 0.083 * broad + 0.036 * muscle + 0.023 * fine,
        0.75 if boar else 0.91,
        0.82 if boar else 1.01,
    )
    broad_seam = 1 - gate(abs(boundary), 0.044 if boar else 0.063, 0.135 if boar else 0.161)
    hair = (1 - gate(abs(veins), 0.025, 0.147)) * gate(muscle + 0.34 * grain, -0.36, 0.55)
    broad_seam *= gate(0.41 * broad - 0.33 * y + 0.09 * grain + 0.26, -0.5, 0.42)
    cap *= 0.84 + 0.110 * fine + 0.035 * grain
    fat = np.clip(cap + broad_seam * (0.90 + 0.11 * fine) + (0.56 if boar else 0.74) * hair, 0, 1)
    texture = 1 + 0.105 * grain + 0.10 * fine + 0.064 * fibers + 0.073 * speck
    rind = gate(abs(z), 0.92, 1)
    raw_color = mix(
        [134, 23, 33] if boar else [84, 10, 25],
        [244, 125, 112] if boar else [194, 53, 47],
        np.clip(0.54 + 0.50 * broad + 0.28 * muscle + 0.061 * grain + 0.12 * rind, 0, 1),
    )
    raw = mix(raw_color, [255, 217, 180] if boar else [255, 208, 165], fat)
    # Only the underside touches a bar. The exposed side develops a freckled
    # crust. Larger islands of tallow, seams and cracks follow the initial cut.
    char_pos = np.sin(10.0 * (world_x + 0.018 * fine + 0.007 * grain))
    mark = (1 - gate(abs(char_pos), 0.15, 0.68)) * gate(-z + 0.09 * muscle, 0.48, 0.86)
    brown = np.clip(0.47 + 0.31 * broad + 0.20 * muscle + 0.16 * grain + 0.15 * fat, 0, 1)
    roast = 0.22 * np.cos(9 * x + 2.8 * y + phi + 1.3 * broad) + 0.34 * muscle + 0.23 * fine
    blisters = gate(roast + 0.18 * speck + 0.14 * grain - 0.24 * z, 0.16, 0.72)
    edges = gate(eye + 0.12 * muscle + 0.074 * broad, 0.84, 1.27)
    split = 1 - gate(abs(np.sin(5.96 * side + 0.41 * fine + phi)), 0.026, 0.16)
    split *= gate(0.48 * muscle + 0.22 * grain + 0.38, 0.09, 0.58)
    lacquer = np.clip(0.29 + 0.24 * fine + 0.34 * muscle + 0.75 * fat, 0, 1)
    grill = mix(
        [91, 30, 9] if boar else [56, 15, 6], [238, 140, 52] if boar else [204, 99, 32], brown
    )
    grill = mix(grill, [255, 158, 51], lacquer * 0.24)
    grill = mix(grill, [255, 199, 102], fat * (0.62 if boar else 0.48))
    crust = np.clip(0.71 * blisters + 0.37 * edges + 0.63 * split, 0, 0.94)
    grill = mix(grill, [41, 11, 5], crust)
    grill = mix(grill, [45, 13, 6], mark * (0.61 + 0.23 * muscle + 0.12 * grain))
    salt = gate(fine * 0.45 + muscle * 0.31 + grain * 0.78 + speck * 0.36, 0.87, 1.36)
    grill = mix(grill, [255, 205, 142], salt * 0.83)
    fissure = 1 - gate(abs(veins + 0.16 * muscle), 0.028, 0.111)
    ash = 0.65 + 0.34 * muscle + 0.32 * broad + 0.29 * fine
    coal = mix(np.array([18, 15, 19]), [113, 105, 100], np.clip(ash * 0.66, 0, 1))
    coal = mix(coal, [255, 98, 14], fissure * gate(broad + 0.6 * muscle, 0.18, 0.73))
    coal = mix(coal, [9, 6, 5], mark * 0.57)
    common = 0.45 * fine + 0.22 * grain + 0.15 * speck + 0.63 * muscle

    def atlas(a):
        u = np.concatenate([np.concatenate([a[i], a[i + 1]], axis=0) for i in (0, 2, 4)], axis=1)
        return np.clip(u, 0, 255).astype(np.uint8)

    def finish(color, height, rough):
        dx, dy = np.gradient(height, axis=(2, 1))
        n = unit(np.stack((-dx, -dy, np.ones_like(dx)), axis=-1))
        return (atlas(color * texture[..., None]), atlas(255 * rough), atlas(127.5 + 127.5 * n))

    return {
        "raw": finish(
            raw, 0.56 * common + 0.52 * fat + 0.117 * fibers, 0.42 - 0.118 * fat + 0.131 * fine
        ),
        "turning": finish(
            0.63 * raw + 0.37 * grill,
            0.59 * common + 0.32 * fat - 0.34 * mark,
            0.45 - 0.09 * fat + 0.09 * fine,
        ),
        "cooked": finish(
            grill,
            0.79 * common + 0.59 * fat - 0.94 * mark + 0.63 * blisters - 0.84 * split,
            0.49 - 0.19 * lacquer + 0.10 * fine + 0.14 * crust,
        ),
        "coal": finish(coal, 1.52 * common - 1.1 * fissure - 0.9 * mark, 0.85 + 0.14 * fine),
    }


def cut_material(camera, name, stage):
    cache = camera.workshop.patterns
    if name not in cache:
        cache[name] = maps(name)
    targets = {}
    for key, a in zip(
        ("color_texture", "roughness_texture", "normal_texture"), cache[name][stage]
    ):
        fmt = rf.PixelFormat.PIXEL_FORMAT_R8 if a.ndim == 2 else rf.PixelFormat.PIXEL_FORMAT_RGB8
        cs = (
            rf.ColorSpace.COLORSPACE_SRGB
            if key == "color_texture"
            else rf.ColorSpace.COLORSPACE_LINEAR
        )
        texture = camera.ctx.create_texture(
            rf.TextureConfig(width=a.shape[1], height=a.shape[0], format=fmt, color_space=cs)
        )
        data = rf.TextureData()
        data.set_image(a.tobytes())
        texture.upload(data)
        camera.textures[name, stage, key] = texture
        targets[key] = texture
    return rf.Material(color=[1.0, 1.0, 1.0, 1.0], metallic=0.0, roughness=1.0, **targets)
