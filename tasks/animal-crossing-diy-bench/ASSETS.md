# Assets

No files, textures, sounds, or models come from Animal Crossing: New Horizons. The robot model comes from `google-deepmind/mujoco_menagerie` (Apache-2.0) and the seven scanned textures come from Poly Haven (CC0). Everything else is procedural MJCF XML in `env/world.py`.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/get_robot.py` | Downloads and SHA-256-verifies Hello Robot Stretch 3 into `downloads/hello_robot_stretch_3/` (not committed) | Code in this folder | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/hello_robot_stretch_3) @ `75baad4273c9baa79bbafd158a96098831a96b3a` | Apache-2.0 | Planar base joints (`base_x`, `base_y`, `base_yaw`), casters/wheel velocity actuators removed, unit-gain PD keeping `±70 N` lift and `±56 N` arm limits |
| `downloads/hello_robot_stretch_3/` | Hello Robot Stretch 3 MJCF, meshes, textures, and LICENSE (fetched locally by `env/get_robot.py`, gitignored) | Hello Robot / Google DeepMind (`mujoco_menagerie`) | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/hello_robot_stretch_3) @ `75baad4273c9baa79bbafd158a96098831a96b3a` | Apache-2.0 | Modified in memory by `env/world.py` |
| `env/world.py` | Procedural MuJoCo island clearing (split-rail cedar fence, beach/ocean backdrop, flush pegboard workbench with vise/tools/blueprint, oak-bark tree with flared roots and canopy, stump rack, 4-sided meadow planter, stepping stones, wildflowers, sandstone flagstone patio with planter/lantern, 8 multi-part props) | Code in this folder | Original MJCF XML | Apache-2.0 | Integrated Stretch 3, directional sunlight, `znear=0.0015`, Poly Haven textures |
| `env/textures/island_grass.png` | Ground & meadow grass albedo | Charlotte Baglioni | [Poly Haven — `leafy_grass`](https://polyhaven.com/a/leafy_grass) | CC0 | Color-graded (`sunny_meadow`), resized PNG |
| `env/textures/cedar_fence.png` | Split-rail fence & workbench base albedo | Rob Tuytel | [Poly Haven — `brown_planks_09`](https://polyhaven.com/a/brown_planks_09) | CC0 | Color-graded (`warm_cedar`), resized PNG |
| `env/textures/workbench_wood.png` | Workbench & stump top albedo | Dimitrios Savva, Rico Cilliers | [Poly Haven — `wood_table_001`](https://polyhaven.com/a/wood_table_001) | CC0 | Resized PNG |
| `env/textures/tree_bark.png` | Tree trunk, branches, logs, and bed trim albedo | Rob Tuytel | [Poly Haven — `bark_brown_01`](https://polyhaven.com/a/bark_brown_01) | CC0 | Resized PNG |
| `env/textures/leaf_canopy.png` | Tree canopy & planter foliage albedo | Rob Tuytel | [Poly Haven — `forest_leaves_02`](https://polyhaven.com/a/forest_leaves_02) | CC0 | Color-graded (`bright_canopy`), resized PNG |
| `env/textures/flagstone.png` | Sandstone patio & stepping stones albedo | Rob Tuytel | [Poly Haven — `sandstone_blocks_04`](https://polyhaven.com/a/sandstone_blocks_04) | CC0 | Resized PNG |
| `env/textures/sand_beach.png` | Beach shoreline sand albedo | Rob Tuytel | [Poly Haven — `coast_sand_01`](https://polyhaven.com/a/coast_sand_01) | CC0 | Resized PNG |
| `results/media/scene.png` | 1280x720 overview shot of seed 0 mid-chain (`craft_axe_then_chair` chopping the tree) | Code in this folder | MuJoCo OSMesa render | Apache-2.0 | None |
| `results/media/preview/1_whole_scene.png` | 1280x720 overview at seed 0 start | Code in this folder | MuJoCo OSMesa render | Apache-2.0 | None |
| `results/media/preview/2_handled_items.png` | 1280x720 workbench close-up showing all 8 multi-part items and craft button | Code in this folder | MuJoCo OSMesa render | Apache-2.0 | None |
| `results/media/preview/3_robot_at_work.png` | 1280x720 3/4 view of Stretch 3 striking the tree pad while holding the flimsy axe | Code in this folder | MuJoCo OSMesa render | Apache-2.0 | None |
| `results/media/preview/4_robot_camera.png` | 1280x720 upright head camera (`d435i_camera_rgb`) at the same strike moment | Code in this folder | MuJoCo OSMesa render | Apache-2.0 | Rotated 90° CCW upright |
| `results/media/preview/5_wrist_camera.png` | 1280x720 wrist camera (`d405_rgb`) at the same strike moment | Code in this folder | MuJoCo OSMesa render | Apache-2.0 | None |
| `results/media/win.mp4` | 1280x720 H.264 video of `craft_axe_then_chair` on seed 0 with upright head-camera PiP and HUD (`6x` cruise, `1x` craft/chop/events) | `capture.py` | MuJoCo OSMesa + `ffmpeg` | Apache-2.0 | None |
| `results/media/lose.mp4` | 1280x720 H.264 video of `chop_without_axe` on seed 0 with upright head-camera PiP and HUD (`3x` cruise, `1x` craft/chop/events) | `capture.py` | MuJoCo OSMesa + `ffmpeg` | Apache-2.0 | None |
| `results/games/` | 19 gzipped 20 Hz simulation state logs (`win-0..15`, `lose-0`, `shortcut-0`, `shortcut-off-0`) | `capture.py` | MuJoCo physics rollout | Apache-2.0 | None |

**How to get them.** Run `python env/get_robot.py` from this folder to fetch and verify Hello Robot Stretch 3 (SHA-256 tree digest `215e3d33742727d17c4a5838bb4555155bcd2b61e37a0e02103836bf9fbdec15`). The 7 Poly Haven textures are already committed in `env/textures/`. Regenerate videos and recordings with `MUJOCO_GL=osmesa python capture.py <plan> <seed> --record <jsonl.gz> --video <mp4>`.
