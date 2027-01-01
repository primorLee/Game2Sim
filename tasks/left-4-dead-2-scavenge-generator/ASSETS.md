# Assets

Everything in the scene that was not made by code in this folder, and every picture and video kept or linked by this task. No files, textures, sounds, or models are taken from *Left 4 Dead 2*.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/panda/panda.xml`, `env/panda/panda_assets.zip`, `env/panda/LICENSE` | Franka Emika Panda 7-DOF robot arm + two-finger parallel gripper MJCF and meshes | Franka Emika / Google DeepMind MuJoCo Menagerie | [google-deepmind/mujoco_menagerie (`franka_emika_panda`, commit `75baad42`)](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) | Apache-2.0 | Packaged mesh `.obj`/`.stl` files into `panda_assets.zip`; added fingertip pad friction/stiffness and Franka Hand 60 N/finger grasp actuator limits in `env/scene.py`; mounted `link0` on a procedural mobile base with `wrist_cam` |
| `env/surfaces/concrete_floor_worn_001_diff_1k.jpg` | Worn concrete garage floor & pier diffuse texture (1K) | Dimitrios Savva, Rico Cilliers | [Poly Haven: concrete_floor_worn_001](https://polyhaven.com/a/concrete_floor_worn_001) | CC0 | Converted in memory to 512×512 PNG in `env/scene.py` |
| `env/surfaces/painted_plaster_wall_diff_1k.jpg` | Atrium painted plaster wall diffuse texture (1K) | Amal Kumar | [Poly Haven: painted_plaster_wall](https://polyhaven.com/a/painted_plaster_wall) | CC0 | Converted in memory to 512×512 PNG in `env/scene.py` |
| `env/surfaces/corrugated_iron_diff_1k.jpg` | Corrugated steel rolling shutter diffuse texture (1K) | Jenelle van Heerden, Dimitrios Savva | [Poly Haven: corrugated_iron](https://polyhaven.com/a/corrugated_iron) | CC0 | Converted in memory to 512×512 PNG in `env/scene.py` |
| `env/surfaces/metal_plate_02_diff_1k.jpg` | Industrial steel plate diffuse texture for generator & robot base (1K) | Rob Tuytel | [Poly Haven: metal_plate_02](https://polyhaven.com/a/metal_plate_02) | CC0 | Converted in memory to 512×512 PNG in `env/scene.py` |
| `env/surfaces/rusty_metal_02_diff_1k.jpg` | Weathered exhaust & crate strap metal texture (1K) | Rob Tuytel | [Poly Haven: rusty_metal_02](https://polyhaven.com/a/rusty_metal_02) | CC0 | Converted in memory to 512×512 PNG in `env/scene.py` |
| `env/surfaces/wood_table_worn_diff_1k.jpg` | Worn timber crate & pallet diffuse texture (1K) | Dimitrios Savva, Rico Cilliers | [Poly Haven: wood_table_worn](https://polyhaven.com/a/wood_table_worn) | CC0 | Converted in memory to 512×512 PNG in `env/scene.py` |
| `env/surfaces/metadata.json` | Poly Haven provenance, author credits, license URLs, and SHA-256 digests for surface textures | Poly Haven API / `@yisuanwang` | [Poly Haven](https://polyhaven.com/textures) | CC0 | Bundled provenance manifest |
| `results/preview.png` | 1280×720 main-camera (`main_cam`) preview of the atrium scene | Rendered from `env/scene.py` in MuJoCo 4.2.0 | Built in this folder | CC0 | None |
| `results/wrist.png` | 640×480 wrist-camera (`wrist_cam`) close-up during jerrycan approach/grasp | Rendered from `env/scene.py` in MuJoCo 4.2.0 | Built in this folder | CC0 | None |
| `win.mp4`, `lose.mp4`, `recordings.zip` (external release artifacts) | 720p H.264 evaluation videos (seed 100 win & lose with `wrist_cam` PiP + HUD) and 20 Hz full-state `.jsonl.gz` recordings for seeds `100–115` | Recorded and rendered by `@yisuanwang` | [GitHub Release `left-4-dead-2-scavenge-generator-v1`](https://github.com/yisuanwang/Game2Sim/releases/tag/left-4-dead-2-scavenge-generator-v1) | CC0 | Verified by `results/artifacts.sha256` |

**How to get them.** All robot meshes (`env/panda/`) and surface textures (`env/surfaces/`) are bundled directly in this folder, so **nothing needs to be downloaded** to run trials or unit tests. To download and verify the optional evaluation videos and 20 Hz state recordings from the immutable GitHub Release:

```bash
mkdir -p tasks/left-4-dead-2-scavenge-generator/recordings
for f in win.mp4 lose.mp4 recordings.zip; do
  curl -fL "https://github.com/yisuanwang/Game2Sim/releases/download/left-4-dead-2-scavenge-generator-v1/$f" \
    -o "tasks/left-4-dead-2-scavenge-generator/recordings/$f"
done
(cd tasks/left-4-dead-2-scavenge-generator/recordings && sha256sum -c ../results/artifacts.sha256)
```
