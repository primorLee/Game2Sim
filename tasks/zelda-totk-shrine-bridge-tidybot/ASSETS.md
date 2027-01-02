# Assets

Every external file included in this task folder, every rendered preview image kept here, and the public release archive hosting the v3 live MuJoCo EGL Robot 3 picture, 720p winning video, and full-state 20 Hz recordings. Zero files, models, textures, or audio from the commercial game are used.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/tidybot/` (`tidybot.xml`, `tidybot_assets.zip`, `LICENSE_TIDYBOT`) | Official Stanford TidyBot mobile manipulator MJCF model and visual/collision OBJ/STL meshes (holonomic mobile base + Kinova Gen3 7-DoF arm + Robotiq 2F-85 2-finger parallel gripper) | Jimmy Wu, Stanford University / Kinova Robotics / Robotiq / Google DeepMind MuJoCo Menagerie | [stanford_tidybot](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/stanford_tidybot) (`google-deepmind/mujoco_menagerie@75baad4273c9baa79bbafd158a96098831a96b3a`) | MIT License (`env/tidybot/LICENSE_TIDYBOT`) | Standalone `tidybot.xml` and bundled meshes (`tidybot_assets.zip`, 2.8 MB) loaded in memory; `env/scene_builder.py` mounts `tb_base_link` inside the gravity-loaded wheeled `mobile_base` (`base_x`, `base_y`, `base_z`, `base_yaw`), disables low skirt bumper/bottom-plate collision so omni-wheel spheres glide cleanly over bridge deck seams while keeping full collision on `tb_body`/`tb_top_plate`/`tb_arm_plate`, and orients `wrist_cam` right-side-up toward the grasp zone |
| `env/surfaces/rock_surface_diff_1k.jpg` | 1K weathered stone diffuse texture (shrine stonework, counterweights, columns) | Amal Kumar (Poly Haven) | [polyhaven.com/a/rock_surface](https://polyhaven.com/a/rock_surface) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/lichen_rock_diff_1k.jpg` | 1K mossy lichen rock diffuse texture (shrine walls, chasm cliffs, fulcrum pier) | Rico Cilliers (Poly Haven) | [polyhaven.com/a/lichen_rock](https://polyhaven.com/a/lichen_rock) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/brown_planks_03_diff_1k.jpg` | 1K timber planks diffuse texture (seesaw bridge deck slats) | Rob Tuytel (Poly Haven) | [polyhaven.com/a/brown_planks_03](https://polyhaven.com/a/brown_planks_03) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/concrete_wall_008_diff_1k.jpg` | 1K stone flagstone diffuse texture (near and far shrine terrace floors) | Dario Barresi, Charlotte Baglioni (Poly Haven) | [polyhaven.com/a/concrete_wall_008](https://polyhaven.com/a/concrete_wall_008) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/rough_wood_diff_1k.jpg` | 1K structural rough timber diffuse texture (bridge beams and counterweight tray) | Rob Tuytel (Poly Haven) | [polyhaven.com/a/rough_wood](https://polyhaven.com/a/rough_wood) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/metal_plate_02_diff_1k.jpg` | 1K weathered metal diffuse texture (ancient bronze fittings, lock bolt, robot hardware) | Rob Tuytel (Poly Haven) | [polyhaven.com/a/metal_plate_02](https://polyhaven.com/a/metal_plate_02) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/metadata.json` | Provenance manifest with URLs, authors, CC0 license links, and SHA-256 checksums for Poly Haven textures | Generated from Poly Haven API | [polyhaven.com](https://polyhaven.com) | CC0 | Unchanged |
| `results/preview.png` | `1280x720` elevated player-view (`main_cam`) render of seed 100 initial layout with Stanford TidyBot | Rendered by `env/sim.py` (`MUJOCO_GL=egl`) | Generated locally by this task | Apache-2.0 | None |
| `results/wrist.png` | `640x480` close-up `wrist_cam` render hovering over an energy orb handle on seed 100 | Rendered by `env/sim.py` (`MUJOCO_GL=egl`) | Generated locally by this task | Apache-2.0 | None |
| `recordings/win_tidybot.mp4`, `recordings/recordings_tidybot.zip`, and `robot3_work.png` (external release) | `1280x720` H.264 winning video with `wrist_cam` PiP and HUD, 20 Hz gzip-JSONL full-state recordings for all 16 evaluation seeds (`100..115` win + `100` lose), and live MuJoCo EGL Robot 3 showcase still | Rendered and recorded by `env/sim.py` (`MUJOCO_GL=egl`) | [GitHub Release `v3-zelda-totk-shrine-bridge`](https://github.com/yisuanwang/Game2Sim/releases/tag/v3-zelda-totk-shrine-bridge) | Apache-2.0 | Kept outside git (`recordings/` is ignored); checksums verified in `results/artifacts.sha256` |

**How to get them.** All simulation assets (`env/tidybot/` and `env/surfaces/`, 7.0 MB combined) are committed directly inside this task folder — nothing extra is needed to run or replay trials. To download and verify the external Robot 3 video and 20 Hz full-state recordings from the pinned release `v3-zelda-totk-shrine-bridge`:

```bash
mkdir -p tasks/zelda-totk-shrine-bridge-tidybot/recordings
for f in win_tidybot.mp4 recordings_tidybot.zip; do
  curl -fL "https://github.com/yisuanwang/Game2Sim/releases/download/v3-zelda-totk-shrine-bridge/$f" \
       -o "tasks/zelda-totk-shrine-bridge-tidybot/recordings/$f"
done
(cd tasks/zelda-totk-shrine-bridge-tidybot && sha256sum -c results/artifacts.sha256)
```
