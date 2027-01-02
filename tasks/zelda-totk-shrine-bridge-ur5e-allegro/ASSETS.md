# Assets

Every external file included in this task folder, every rendered preview image kept here, and the public release archive hosting the v2 live MuJoCo EGL pictures, Robot 2 720p video, and full-state 20 Hz recordings. Zero files, models, textures, or audio from the commercial game are used.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/ur5e_allegro/` (`ur5e_allegro.xml`, `ur5e_allegro_assets.zip`, `LICENSE_UR5E`, `LICENSE_ALLEGRO`) | Official Universal Robots UR5e 6-DoF arm and Wonik Allegro Right 16-DoF 4-finger dexterous hand MJCF model and visual/collision OBJ/STL meshes | Universal Robots / Wonik Robotics / Google DeepMind MuJoCo Menagerie | [universal_robots_ur5e](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/universal_robots_ur5e) & [wonik_allegro](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/wonik_allegro) (`google-deepmind/mujoco_menagerie@75baad4273c9baa79bbafd158a96098831a96b3a`) | BSD-3-Clause (`env/ur5e_allegro/LICENSE_UR5E`, `env/ur5e_allegro/LICENSE_ALLEGRO`) | Combined UR5e+Allegro MJCF and bundled meshes (`ur5e_allegro_assets.zip`, 4.8 MB) loaded in memory; `env/scene_builder.py` mounts `base` on the wheeled mobile chassis, tunes Menagerie UR5e PD damping (`400/100 -> 100/25`) while preserving real `150/28 N*m` torque limits, and orients `wrist_cam` right-side-up toward the grasp zone |
| `env/surfaces/rock_surface_diff_1k.jpg` | 1K weathered stone diffuse texture (shrine stonework, counterweights, columns) | Amal Kumar (Poly Haven) | [polyhaven.com/a/rock_surface](https://polyhaven.com/a/rock_surface) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/lichen_rock_diff_1k.jpg` | 1K mossy lichen rock diffuse texture (shrine walls, chasm cliffs, fulcrum pier) | Rico Cilliers (Poly Haven) | [polyhaven.com/a/lichen_rock](https://polyhaven.com/a/lichen_rock) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/brown_planks_03_diff_1k.jpg` | 1K timber planks diffuse texture (seesaw bridge deck slats) | Rob Tuytel (Poly Haven) | [polyhaven.com/a/brown_planks_03](https://polyhaven.com/a/brown_planks_03) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/concrete_wall_008_diff_1k.jpg` | 1K stone flagstone diffuse texture (near and far shrine terrace floors) | Dario Barresi, Charlotte Baglioni (Poly Haven) | [polyhaven.com/a/concrete_wall_008](https://polyhaven.com/a/concrete_wall_008) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/rough_wood_diff_1k.jpg` | 1K structural rough timber diffuse texture (bridge beams and counterweight tray) | Rob Tuytel (Poly Haven) | [polyhaven.com/a/rough_wood](https://polyhaven.com/a/rough_wood) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/metal_plate_02_diff_1k.jpg` | 1K weathered metal diffuse texture (ancient bronze fittings, lock bolt, robot chassis) | Rob Tuytel (Poly Haven) | [polyhaven.com/a/metal_plate_02](https://polyhaven.com/a/metal_plate_02) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/metadata.json` | Provenance manifest with URLs, authors, CC0 license links, and SHA-256 checksums for Poly Haven textures | Generated from Poly Haven API | [polyhaven.com](https://polyhaven.com) | CC0 | Unchanged |
| `results/preview.png` | `1280x720` elevated player-view (`main_cam`) render of seed 100 initial layout with UR5e + Allegro | Rendered by `env/sim.py` (`MUJOCO_GL=egl`) | Generated locally by this task | Apache-2.0 | None |
| `results/wrist.png` | `640x480` close-up `wrist_cam` render hovering over an energy orb handle on seed 100 | Rendered by `env/sim.py` (`MUJOCO_GL=egl`) | Generated locally by this task | Apache-2.0 | None |
| `recordings/win_ur5e_allegro.mp4`, `recordings/recordings_ur5e_allegro.zip`, and v2 PNGs (`scene.png`, `closeup.png`, `robot1_work.png`, `robot2_work.png`, `model_view.png`) (external release) | `1280x720` H.264 winning video with `wrist_cam` PiP and HUD, 20 Hz gzip-JSONL full-state recordings for all 16 evaluation seeds (`100..115` win + `100` lose), and live MuJoCo EGL showcase stills | Rendered and recorded by `env/sim.py` (`MUJOCO_GL=egl`) | [GitHub Release `v2-zelda-totk-shrine-bridge`](https://github.com/yisuanwang/Game2Sim/releases/tag/v2-zelda-totk-shrine-bridge) | Apache-2.0 | Kept outside git (`recordings/` is ignored); checksums verified in `results/artifacts.sha256` |

**How to get them.** All simulation assets (`env/ur5e_allegro/` and `env/surfaces/`, 9.0 MB combined) are committed directly inside this task folder — nothing extra is needed to run or replay trials. To download and verify the external Robot 2 video and 20 Hz full-state recordings from the pinned release `v2-zelda-totk-shrine-bridge`:

```bash
mkdir -p tasks/zelda-totk-shrine-bridge-ur5e-allegro/recordings
for f in win_ur5e_allegro.mp4 recordings_ur5e_allegro.zip; do
  curl -fL "https://github.com/yisuanwang/Game2Sim/releases/download/v2-zelda-totk-shrine-bridge/$f" \
       -o "tasks/zelda-totk-shrine-bridge-ur5e-allegro/recordings/$f"
done
(cd tasks/zelda-totk-shrine-bridge-ur5e-allegro && sha256sum -c results/artifacts.sha256)
```
