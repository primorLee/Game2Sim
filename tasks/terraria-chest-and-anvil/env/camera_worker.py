"""Keep the scene in memory between camera requests, using a private stdin pipe."""

import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render

folder, width, samples = sys.argv[sys.argv.index("--") + 1 :]
render.CACHE = Path(folder)
meta = json.loads((render.CACHE / "scene.json").read_text())
render.settings(int(samples))
scene = render.scene
if scene.cycles.device == "GPU":
    scene.cycles.denoiser = "OPTIX"
scene.render.resolution_x = int(width)
scene.render.resolution_y = int(width) * 9 // 16
scene.render.filepath = str(render.CACHE / "head.png")
objects, variants, cam = render.build(meta)
for line in sys.stdin:
    states = json.loads(line)
    frame = np.load(render.CACHE / "frame.npy")
    render.update(objects, variants, frame, states)
    render.setup_camera("04-head", cam, frame[-1], meta)
    bpy.ops.render.render(write_still=True)
    print("FRAME_COMPLETE", flush=True)
