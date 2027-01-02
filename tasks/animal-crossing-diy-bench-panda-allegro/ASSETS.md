# Assets

No files, textures, sounds, models, or code come from Animal Crossing: New Horizons. The arm and hand are published models from MuJoCo Menagerie; surface textures are CC0 scans from Poly Haven; all island clearing geometry and DIY props match [animal-crossing-diy-bench](../animal-crossing-diy-bench/ASSETS.md) verbatim.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/franka_emika_panda` | Franka Emika Panda `panda_nohand.xml` model and meshes (80 files, SHA-256 digest `588abd3915dc8cb1b2e919df27878ec2772c48dc654f8ee24bb3ea489b6e269f`) | Franka Robotics & MuJoCo Menagerie authors | [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda), commit `75baad4273c9baa79bbafd158a96098831a96b3a` | Apache-2.0 (`LICENSE` beside model) | Files unchanged. At load time `env/panda_allegro_rig.py` mounts the arm onto a simple wheeled cylindrical pedestal with bounded planar `(base_x, base_y, base_yaw)` joints, zero frictionloss, `armature="0.5"`, `kp=3200/kv=480/±700` X/Y and `kp=900/kv=140/±200` yaw, preserves native `gravcomp="1"`, and adds `head_camera` and `wrist_camera` |
| `downloads/wonik_allegro` | Wonik Allegro Hand `right_hand.xml` 16-DoF dexterous hand model and meshes (22 files, SHA-256 digest `7ed533e14855b1005cc8baa0b9ddd353fbbd6bae3dc1185d4c869b6988025f1a`) | SimLab & MuJoCo Menagerie authors | [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/wonik_allegro), commit `75baad4273c9baa79bbafd158a96098831a96b3a` | BSD-3-Clause (`LICENSE` beside model) | Files unchanged. Mounted to Panda `link7` in `env/panda_allegro_rig.py`; sets `armature="0.01"`, `damping="0.40"`, `kp=5.0`, `kv=0.40"`, `forcerange="-2.5 2.5"`, `condim="4"`, and `friction="1.6 0.02 0.005"` for stable contact grasping |
| `env/textures/island_grass.png` | Ground & meadow grass albedo | Charlotte Baglioni | [Poly Haven — `leafy_grass`](https://polyhaven.com/a/leafy_grass) | CC0 | Color-graded (`sunny_meadow`), resized PNG |
| `env/textures/cedar_fence.png` | Split-rail fence & workbench base albedo | Rob Tuytel | [Poly Haven — `brown_planks_09`](https://polyhaven.com/a/brown_planks_09) | CC0 | Color-graded (`warm_cedar`), resized PNG |
| `env/textures/workbench_wood.png` | Workbench & stump top albedo | Dimitrios Savva, Rico Cilliers | [Poly Haven — `wood_table_001`](https://polyhaven.com/a/wood_table_001) | CC0 | Resized PNG |
| `env/textures/tree_bark.png` | Tree trunk, branches, logs, and bed trim albedo | Rob Tuytel | [Poly Haven — `bark_brown_01`](https://polyhaven.com/a/bark_brown_01) | CC0 | Resized PNG |
| `env/textures/leaf_canopy.png` | Tree canopy & planter foliage albedo | Rob Tuytel | [Poly Haven — `forest_leaves_02`](https://polyhaven.com/a/forest_leaves_02) | CC0 | Color-graded (`bright_canopy`), resized PNG |
| `env/textures/flagstone.png` | Sandstone patio & stepping stones albedo | Rob Tuytel | [Poly Haven — `sandstone_blocks_04`](https://polyhaven.com/a/sandstone_blocks_04) | CC0 | Resized PNG |
| `env/textures/sand_beach.png` | Beach shoreline sand albedo | Rob Tuytel | [Poly Haven — `coast_sand_01`](https://polyhaven.com/a/coast_sand_01) | CC0 | Resized PNG |
| `env/world.py` | Island clearing, split-rail fence, cedar tree with strike pad, DIY workbench with craft plunger, forage table, wood rack, patio mat, and multi-part props | Code in this folder | Original MJCF XML | Apache-2.0 | Same scene fragment as `animal-crossing-diy-bench` |
| `results/media/preview/` | Five 1280×720 / 640×480 preview PNGs (`1_whole_scene.png`, `2_handled_items.png`, `3_robot_at_work.png`, `4_robot_camera.png`, `5_wrist_camera.png`) | Code in this folder | MuJoCo OSMesa render | Apache-2.0 | Rendered from `overview_cam`, `closeup_cam`, `work_cam`, `head_camera`, and `wrist_camera` |
| `results/media/scene.png` | 1280×720 overview image (copy of `preview/1_whole_scene.png`) | Code in this folder | MuJoCo OSMesa render | Apache-2.0 | None |
| `results/media/win.mp4` | 720p H.264 video of `craft_axe_then_chair` on seed 0 with Panda+Allegro `head_camera` PiP and HUD | `capture.py` | MuJoCo OSMesa + `ffmpeg` | Apache-2.0 | 6x cruise, 1x craft/chop/events |
| `results/games/` | 19 gzipped 20 Hz simulation state logs (`win-0..15`, `lose-0`, `shortcut-0`, `shortcut-off-0`) | `capture.py` | MuJoCo physics rollout | Apache-2.0 | None |

**How to get them.** Textures, previews, video, and recordings are committed in this folder. Download and verify both Menagerie models into `downloads/` before running MuJoCo:

```bash
python env/get_robot.py
```
