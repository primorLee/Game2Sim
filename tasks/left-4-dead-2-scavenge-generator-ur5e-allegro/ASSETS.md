# Assets

Everything in the scene that was not made by code in this folder, and every picture and video kept or linked by this task. No files, textures, sounds, or models are taken from *Left 4 Dead 2*.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/ur5e_allegro/ur5e_allegro.xml`, `env/ur5e_allegro/ur5e_allegro_assets.zip`, `env/ur5e_allegro/LICENSE_UR5E`, `env/ur5e_allegro/LICENSE_ALLEGRO` | Universal Robots UR5e 6-DOF robot arm + Wonik Allegro Right Hand 16-DOF 4-finger dexterous hand MJCF and meshes | ROS Industrial Consortium / SimLab / Google DeepMind MuJoCo Menagerie | [google-deepmind/mujoco_menagerie (`universal_robots_ur5e` & `wonik_allegro`, commit `75baad42`)](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a) | BSD-3-Clause | Combined `ur5e.xml` and `right_hand.xml` with meshes packaged in `ur5e_allegro_assets.zip`; mounted `base` on the shared procedural wheeled mobile base in `env/scene.py`, oriented `wrist_cam` on `palm`, and tuned finger contact friction/damping for bilateral friction grasping |
| `env/surfaces/concrete_floor_worn_001_diff_1k.jpg` | Worn concrete garage floor & pier diffuse texture (1K) | Dimitrios Savva, Rico Cilliers | [Poly Haven: concrete_floor_worn_001](https://polyhaven.com/a/concrete_floor_worn_001) | CC0 | Converted in memory to 512×512 PNG in `env/scene.py` |
| `env/surfaces/painted_plaster_wall_diff_1k.jpg` | Atrium painted plaster wall diffuse texture (1K) | Amal Kumar | [Poly Haven: painted_plaster_wall](https://polyhaven.com/a/painted_plaster_wall) | CC0 | Converted in memory to 512×512 PNG in `env/scene.py` |
| `env/surfaces/corrugated_iron_diff_1k.jpg` | Corrugated steel rolling shutter diffuse texture (1K) | Jenelle van Heerden, Dimitrios Savva | [Poly Haven: corrugated_iron](https://polyhaven.com/a/corrugated_iron) | CC0 | Converted in memory to 512×512 PNG in `env/scene.py` |
| `env/surfaces/metal_plate_02_diff_1k.jpg` | Industrial steel plate diffuse texture for generator & robot base (1K) | Rob Tuytel | [Poly Haven: metal_plate_02](https://polyhaven.com/a/metal_plate_02) | CC0 | Converted in memory to 512×512 PNG in `env/scene.py` |
| `env/surfaces/rusty_metal_02_diff_1k.jpg` | Weathered exhaust & crate strap metal texture (1K) | Rob Tuytel | [Poly Haven: rusty_metal_02](https://polyhaven.com/a/rusty_metal_02) | CC0 | Converted in memory to 512×512 PNG in `env/scene.py` |
| `env/surfaces/wood_table_worn_diff_1k.jpg` | Worn timber crate & pallet diffuse texture (1K) | Dimitrios Savva, Rico Cilliers | [Poly Haven: wood_table_worn](https://polyhaven.com/a/wood_table_worn) | CC0 | Converted in memory to 512×512 PNG in `env/scene.py` |
| `env/surfaces/metadata.json` | Poly Haven provenance, author credits, license URLs, and SHA-256 digests for surface textures | Poly Haven API / `@yisuanwang` | [Poly Haven](https://polyhaven.com/textures) | CC0 | Bundled provenance manifest |
| `results/preview.png` | 1280×720 main-camera (`main_cam`) preview of the atrium scene with UR5e + Allegro | Rendered from `env/scene.py` in MuJoCo 4.2.0 | Built in this folder | CC0 | None |
| `results/wrist.png` | 640×480 wrist-camera (`wrist_cam`) close-up showing all four Allegro fingers approaching a jerrycan handle | Rendered from `env/scene.py` in MuJoCo 4.2.0 | Built in this folder | CC0 | None |
| `win_ur5e_allegro.mp4`, `recordings_ur5e_allegro.zip`, `scene.png`, `closeup.png`, `robot1_work.png`, `robot2_work.png`, `model_view.png` (external release artifacts) | 720p H.264 winning evaluation video (seed 100 with `wrist_cam` PiP + HUD), 20 Hz full-state `.jsonl.gz` recordings (seeds `100–115` win + seed `100` lose), and live MuJoCo still renders | Recorded and rendered by `@yisuanwang` | [GitHub Release `v2-left-4-dead-2-scavenge-generator`](https://github.com/yisuanwang/Game2Sim/releases/tag/v2-left-4-dead-2-scavenge-generator) | CC0 | Verified by `results/artifacts.sha256` |

**How to get them.** All robot meshes (`env/ur5e_allegro/`) and surface textures (`env/surfaces/`) are bundled directly in this folder, so **nothing needs to be downloaded** to run trials or unit tests. To download and verify the optional evaluation video and 20 Hz state recordings from the immutable GitHub Release:

```bash
mkdir -p tasks/left-4-dead-2-scavenge-generator-ur5e-allegro/recordings
for f in win_ur5e_allegro.mp4 recordings_ur5e_allegro.zip; do
  curl -fL "https://github.com/yisuanwang/Game2Sim/releases/download/v2-left-4-dead-2-scavenge-generator/$f" \
    -o "tasks/left-4-dead-2-scavenge-generator-ur5e-allegro/recordings/$f"
done
(cd tasks/left-4-dead-2-scavenge-generator-ur5e-allegro/recordings && sha256sum -c ../results/artifacts.sha256)
```
