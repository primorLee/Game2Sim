"""Environment mapping and deterministic area sampling in the MuJoCo renderer."""

import numpy as np


def skybox(model, path):
    """Project the farm panorama onto the six OpenGL cube faces."""
    from PIL import Image

    with Image.open(path) as im:
        im.draft("RGB", (4096, 2048))
        panorama = np.asarray(im)
    i = model.texture("outdoors").id
    n = model.tex_width[i]
    offset = model.tex_adr[i]
    v, u = np.mgrid[:n, :n]
    u, v = 2 * (u + 0.5) / n - 1, 2 * (v + 0.5) / n - 1
    one = np.ones_like(u)
    h, w = panorama.shape[:2]
    for x, y, z in (
        (one, -v, -u),
        (-one, -v, u),
        (u, one, v),
        (u, -one, -v),
        (u, -v, one),
        (-u, -v, -one),
    ):
        col = ((np.arctan2(z, x) / (2 * np.pi) + 0.68) * w).astype(int) % w
        row = ((0.5 - np.arctan2(y, np.hypot(x, z)) / np.pi) * h).astype(int)
        model.tex_data[offset : offset + 3 * n * n] = panorama[row, col].ravel()
        offset += 3 * n * n


def render(renderer, samples=4):
    """Average lighting samples over a diffusing greenhouse roof. Poses stay fixed."""
    if samples < 1:
        raise ValueError("Expected at least one light sample")
    sun, sky = renderer.scene.lights[:2]
    sky_direction = sky.dir.copy()
    sky_shadow = sky.castshadow
    original = sun.dir.copy()
    frame = None
    try:
        for i in range(samples):
            phi = i * 2.39996323
            radius = 0.078 * np.sqrt((i + 0.5) / samples) if samples > 1 else 0
            direction = original + radius * np.array([np.cos(phi), np.sin(phi), 0])
            sun.dir[:] = direction / np.linalg.norm(direction)
            if samples > 1:
                sky.castshadow = 1
                sky_direction_sample = np.array(
                    [0.72 * np.cos(phi), 0.72 * np.sin(phi), -1]
                )
                sky.dir[:] = sky_direction_sample / np.linalg.norm(sky_direction_sample)
            image = renderer.render()
            if frame is None:
                frame = image.astype(np.float32)
            else:
                frame += image
        return np.rint(frame / samples).astype("uint8")
    finally:
        sun.dir[:] = original
        sky.dir[:] = sky_direction
        sky.castshadow = sky_shadow
