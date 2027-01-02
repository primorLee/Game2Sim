"""Recreate noise maps for conveyor rubber and brushed metal. Optional."""
from pathlib import Path
import numpy as np
from PIL import Image

rng = np.random.default_rng(377)
folder = Path(__file__).resolve().parent
for name, rgb in [("steel", [152, 161, 166]), ("rubber", [39, 49, 56])]:
    noise = rng.normal(0, 6, (256, 256, 1))
    if name == "steel":
        noise += rng.normal(0, 13, (256, 1, 1))
    else:
        noise[:, ::4] -= 6
    Image.fromarray(np.clip(noise + rgb, 0, 255).astype("uint8")).save(folder / f"{name}.png")
