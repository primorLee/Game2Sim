# Assets

Every external file included in this task folder, every rendered preview image kept here, and the public release archive hosting the 720p videos and full-state 20 Hz recordings. Zero files, models, textures, or audio from the commercial game are used.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/panda/` (`panda.xml`, `panda_assets.zip`, `LICENSE`) | Official Franka Emika Panda 7-DoF arm and two-finger hand MJCF model and visual/collision STL/OBJ meshes | Franka Emika / Google DeepMind MuJoCo Menagerie | [google-deepmind/mujoco_menagerie@75baad4](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) | Apache-2.0 (`env/panda/LICENSE`) | Meshes bundled in `panda_assets.zip` (4.8 MB) and loaded in memory; `env/scene_builder.py` mounts `link0` on a wheeled mobile base, attaches `grip_site` and `wrist_cam`, and sets finger pad friction `2.0`, `solref="0.004 1"`, `priority="1"`, `actuator8` force `40 N/finger` |
| `env/surfaces/rock_surface_diff_1k.jpg` | 1K weathered stone diffuse texture (shrine stonework, counterweights, columns) | Amal Kumar (Poly Haven) | [polyhaven.com/a/rock_surface](https://polyhaven.com/a/rock_surface) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/lichen_rock_diff_1k.jpg` | 1K mossy lichen rock diffuse texture (shrine walls, chasm cliffs, fulcrum pier) | Rico Cilliers (Poly Haven) | [polyhaven.com/a/lichen_rock](https://polyhaven.com/a/lichen_rock) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/brown_planks_03_diff_1k.jpg` | 1K timber planks diffuse texture (seesaw bridge deck slats) | Rob Tuytel (Poly Haven) | [polyhaven.com/a/brown_planks_03](https://polyhaven.com/a/brown_planks_03) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/concrete_wall_008_diff_1k.jpg` | 1K stone flagstone diffuse texture (near and far shrine terrace floors) | Dario Barresi, Charlotte Baglioni (Poly Haven) | [polyhaven.com/a/concrete_wall_008](https://polyhaven.com/a/concrete_wall_008) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/rough_wood_diff_1k.jpg` | 1K structural rough timber diffuse texture (bridge beams and counterweight tray) | Rob Tuytel (Poly Haven) | [polyhaven.com/a/rough_wood](https://polyhaven.com/a/rough_wood) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/metal_plate_02_diff_1k.jpg` | 1K weathered metal diffuse texture (ancient bronze fittings, lock bolt, robot chassis) | Rob Tuytel (Poly Haven) | [polyhaven.com/a/metal_plate_02](https://polyhaven.com/a/metal_plate_02) | CC0 | Loaded in memory as PNG at runtime; disk JPG unchanged |
| `env/surfaces/metadata.json` | Provenance manifest with URLs, authors, CC0 license links, and SHA-256 checksums for Poly Haven textures | Generated at scaffold time from Poly Haven API | [polyhaven.com](https://polyhaven.com) | CC0 | Unchanged |
| `results/preview.png` | `1280x720` elevated player-view (`main_cam`) render of seed 100 initial layout | Rendered by `env/sim.py` (`MUJOCO_GL=egl`) | Generated locally by this task | Apache-2.0 | None |
| `results/wrist.png` | `640x480` close-up `wrist_cam` render hovering over an energy orb handle on seed 100 | Rendered by `env/sim.py` (`MUJOCO_GL=egl`) | Generated locally by this task | Apache-2.0 | None |
| `recordings/win.mp4`, `recordings/lose.mp4`, `recordings/recordings.zip` (external release) | `1280x720` H.264 winning/losing videos with `wrist_cam` PiP and HUD, plus 20 Hz gzip-JSONL full-state recordings for all 16 evaluation seeds (`100..115` win + `100` lose) | Rendered and recorded by `env/sim.py` | [GitHub Release `zelda-totk-shrine-bridge-v1`](https://github.com/yisuanwang/Game2Sim/releases/tag/zelda-totk-shrine-bridge-v1) | Apache-2.0 | Kept outside git (`recordings/` is ignored); checksums verified in `results/artifacts.sha256` |

**How to get them.** All simulation assets (`env/panda/` and `env/surfaces/`, 9.0 MB combined) are committed directly inside this task folder — nothing extra is needed to run or replay trials. To download and verify the external videos and 20 Hz full-state recordings from the pinned release `zelda-totk-shrine-bridge-v1`:

```bash
mkdir -p tasks/zelda-totk-shrine-bridge/recordings
for f in win.mp4 lose.mp4 recordings.zip; do
  curl -fL "https://github.com/yisuanwang/Game2Sim/releases/download/zelda-totk-shrine-bridge-v1/$f" \
       -o "tasks/zelda-totk-shrine-bridge/recordings/$f"
done
(cd tasks/zelda-totk-shrine-bridge && sha256sum -c results/artifacts.sha256)
```
