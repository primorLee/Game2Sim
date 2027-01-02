# Assets

Everything in the scene that was not made by code in this folder, plus rendered previews and external media archives. Nothing was taken from *DayZ*.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/ur5e_allegro/ur5e_allegro.xml`, `env/ur5e_allegro/ur5e_allegro_assets.zip`, `env/ur5e_allegro/LICENSE_UR5E`, `env/ur5e_allegro/LICENSE_ALLEGRO` | Combined Universal Robots UR5e 6-DOF arm (`universal_robots_ur5e`) + Wonik Allegro Right Hand 16-DOF 4-finger dexterous hand (`wonik_allegro`) MJCF + OBJ/STL meshes (`sha256` zip: `ed46e0d047af...`) | Google DeepMind, Universal Robots, and Wonik Robotics | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a) (`universal_robots_ur5e` & `wonik_allegro`, commit `75baad4273c9baa79bbafd158a96098831a96b3a`) | BSD-3-Clause (`env/ur5e_allegro/LICENSE_UR5E`, `env/ur5e_allegro/LICENSE_ALLEGRO`) | Namespaced classes/materials/meshes (`ur5e_*`, `allegro_*`), packaged OBJ/STL meshes into `ur5e_allegro_assets.zip`, mounted `ur5e_base` on a wheeled mobile rover pedestal, attached `palm` to `wrist_3_link`, added `grip_site` and `wrist_cam`, and tuned Allegro joint torque/friction within datasheet limits |
| `env/textures/painted_plaster_wall_diff_1k.jpg` | Weathered Eastern-European cottage plaster walls 1K diffuse texture (`sha256`: `440310f05af0...`) | Amal Kumar | [Poly Haven: painted_plaster_wall](https://polyhaven.com/a/painted_plaster_wall) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None (decoded to in-memory PNG in `env/scene.py`) |
| `env/textures/brown_planks_03_diff_1k.jpg` | Weathered timber fences, cottage doors, supply shelves, porch decks, and Extraction Stash Crate 1K diffuse texture (`sha256`: `8dfae22286fa...`) | Rob Tuytel | [Poly Haven: brown_planks_03](https://polyhaven.com/a/brown_planks_03) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/rough_wood_diff_1k.jpg` | Cottage framing posts, door jambs, fence rails, pine tree trunks, and firewood logs 1K diffuse texture (`sha256`: `abc46d8e3163...`) | Rob Tuytel | [Poly Haven: rough_wood](https://polyhaven.com/a/rough_wood) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/corrugated_iron_diff_1k.jpg` | Slanted cottage corrugated-iron roof eaves and well roof 1K diffuse texture (`sha256`: `7f3649dd0d05...`) | Jenelle van Heerden, Dimitrios Savva | [Poly Haven: corrugated_iron](https://polyhaven.com/a/corrugated_iron) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/concrete_floor_worn_001_diff_1k.jpg` | Stone village well base and worn concrete trim 1K diffuse texture (`sha256`: `6e40c0fc908f...`) | Dimitrios Savva, Rico Cilliers | [Poly Haven: concrete_floor_worn_001](https://polyhaven.com/a/concrete_floor_worn_001) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/rusty_metal_02_diff_1k.jpg` | Cottage door iron hinge straps, roadside barrels, and weathered hardware 1K diffuse texture (`sha256`: `adaf09439151...`) | Rob Tuytel | [Poly Haven: rusty_metal_02](https://polyhaven.com/a/rusty_metal_02) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `results/preview.png` | 1280×720 mid-trial overview render from `main_cam` (seed 100, wheeled UR5e + Allegro dexterous hand scavenging Chernarus village cottages while Infected patrols gravel road) | Rendered by `env/scene.py` in MuJoCo 4.2.0 | Generated in this task | Apache-2.0 | None |
| `results/wrist.png` | 640×480 robot eye-in-hand render from `wrist_cam` on the Allegro palm approaching a supply on a cottage shelf (seed 100) | Rendered by `env/scene.py` in MuJoCo 4.2.0 | Generated in this task | Apache-2.0 | None |
| External release media (`win_ur5e_allegro.mp4`, `recordings_ur5e_allegro.zip`, `robot2_work.png`) | 720p H.264 winning trial video with `wrist_cam` PiP + HUD, work close-up still, and 20 Hz state recordings for all 16 declared seeds (`100..115`) | Rendered from live MuJoCo 4.2.0 trials of this task | [GitHub Release `v2-dayz-quiet-scavenge`](https://github.com/yisuanwang/Game2Sim/releases/tag/v2-dayz-quiet-scavenge) | Apache-2.0 | Kept outside git to keep the task folder well under 50 MB |

In addition to the committed textures above, `env/scene.py` synthesizes two original in-memory procedural textures at model build time (`chernarus_ground.png` for the central village gravel road, wheel ruts, meadow grass, and pine forest floor; and `pine_foliage.png` for the dark spruce canopies and fence hedges; Apache-2.0).

**How to get them.** Nothing to download to run simulations or replay trials: the Universal Robots UR5e + Wonik Allegro MJCF/meshes (`env/ur5e_allegro/`, ~4.7 MB) and all 6 Poly Haven CC0 1K textures (`env/textures/`, ~5.8 MB) are committed directly inside the task folder (total folder size `< 12 MB`, well below the 50 MB limit). To download the external video and 20 Hz state recordings for review:

```bash
mkdir -p tasks/dayz-quiet-scavenge-ur5e-allegro/downloads
curl -fsSL -o tasks/dayz-quiet-scavenge-ur5e-allegro/downloads/win_ur5e_allegro.mp4 \
  https://github.com/yisuanwang/Game2Sim/releases/download/v2-dayz-quiet-scavenge/win_ur5e_allegro.mp4
curl -fsSL -o tasks/dayz-quiet-scavenge-ur5e-allegro/downloads/recordings_ur5e_allegro.zip \
  https://github.com/yisuanwang/Game2Sim/releases/download/v2-dayz-quiet-scavenge/recordings_ur5e_allegro.zip
```
