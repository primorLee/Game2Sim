# Assets

Robot models come from MuJoCo Menagerie (pinned commit, fetched by `env/get_robot.py`). All 7 environment textures come from Poly Haven (CC0). No files, textures, sounds, or models come from Untitled Goose Game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/franka_emika_panda/` | Franka Emika Panda MJCF + 79 mesh/asset files (80 files, gitignored) | Franka Emika / Google DeepMind | `google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a` (`franka_emika_panda/panda_nohand.xml`) | Apache-2.0 | Mounted on a wheeled cylindrical/box pedestal (`0.42 x 0.42 m`) via `env/panda_allegro_rig.py`, planar base joints (`act_x/y` `kp=3200/kv=480/±700`, `act_yaw` `kp=900/kv=140/±200`), onboard arm `gravcomp="1"`, `head_camera`/`wrist_camera`, `offheight="1280"` |
| `downloads/wonik_allegro/` | Wonik Allegro Right Hand MJCF + 21 mesh/asset files (22 files, gitignored) | Wonik Robotics / SimLab / Google DeepMind | `google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a` (`wonik_allegro/right_hand.xml`) | BSD-3-Clause (SimLab) | Attached to Panda `link7` (`palm_pitch=-1.28 rad`) with `armature="0.01"`, `damping="0.40"`, `kp=5.0`, `kv=0.40`, `forcerange="-2.5 2.5"`, fingertip `condim="4"`, `friction="1.6 0.02 0.005"` (no `noslip_iterations`) |
| `env/textures/lawn_grass.png` | Ground lawn diffuse texture (`512x512`) | Charlotte Baglioni | Poly Haven [`leafy_grass`](https://polyhaven.com/a/leafy_grass) | CC0 | Resized and tinted lush garden green |
| `env/textures/hedge_leaf.png` | Hedge foliage diffuse texture (`512x512`) | Dimitrios Savva, Rob Tuytel | Poly Haven [`forest_leaves_03`](https://polyhaven.com/a/forest_leaves_03) | CC0 | Resized and tinted boxwood green |
| `env/textures/timber_wood.png` | Shed, bench, gate, deck, and bed plank texture (`512x512`) | Rob Tuytel | Poly Haven [`brown_planks_03`](https://polyhaven.com/a/brown_planks_03) | CC0 | Resized |
| `env/textures/stone_wall.png` | East garden brick wall texture (`512x512`) | Dimitrios Savva, Rob Tuytel | Poly Haven [`brick_wall_001`](https://polyhaven.com/a/brick_wall_001) | CC0 | Resized |
| `env/textures/soil_bed.png` | Raised garden bed soil texture (`512x512`) | Rob Tuytel | Poly Haven [`brown_mud`](https://polyhaven.com/a/brown_mud) | CC0 | Resized |
| `env/textures/cobble.png` | Stepping-stone path texture (`512x512`) | Amal Kumar | Poly Haven [`cobblestone_02`](https://polyhaven.com/a/cobblestone_02) | CC0 | Resized |
| `env/textures/gingham.png` | Picnic blanket & jam jar cloth texture (`512x512`) | Rico Cilliers, colormass | Poly Haven [`rough_linen`](https://polyhaven.com/a/rough_linen) | CC0 | Resized with red-and-cream gingham weave overlay |
| `results/media/preview/` | 5 live preview PNGs (`1_whole_scene.png`, `2_handled_items.png`, `3_robot_at_work.png`, `4_robot_camera.png`, `5_wrist_camera.png`) | Code in this folder | MuJoCo OSMesa render | Apache-2.0 | None |
| `results/media/scene.png` | 1280x720 overview preview of seed 0 mid-heist (`lure_and_steal`) | Code in this folder | MuJoCo OSMesa render | Apache-2.0 | None |
| `results/media/win.mp4` | 1280x720 H.264 video of `lure_and_steal` on seed 0 with `head_camera` PiP and HUD | `capture.py` | MuJoCo OSMesa + `ffmpeg` | Apache-2.0 | None |
| `results/games/` | 19 gzipped 20 Hz simulation state logs (`win-0..15`, `lose-0`, `shortcut-0`, `shortcut-off-0`) | `capture.py` | MuJoCo physics rollout | Apache-2.0 | None |

**How to get them.** Run `python env/get_robot.py` from the task folder (pure stdlib, no account needed; verifies SHA-256 digests `588abd3915dc8cb1b2e919df27878ec2772c48dc654f8ee24bb3ea489b6e269f` for `franka_emika_panda` and `7ed533e14855b1005cc8baa0b9ddd353fbbd6bae3dc1185d4c869b6988025f1a` for `wonik_allegro`). Regenerate videos and recordings with `MUJOCO_GL=osmesa python capture.py <plan> <seed> --record <jsonl.gz> --video <mp4>`.
