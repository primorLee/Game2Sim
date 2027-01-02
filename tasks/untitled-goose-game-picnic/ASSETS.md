# Assets

Robot model comes from MuJoCo Menagerie (pinned commit, fetched by `env/get_robot.py`). All 7 environment textures come from Poly Haven (CC0). No files, textures, sounds, or models come from Untitled Goose Game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/hello_robot_stretch_3/` | Hello Robot Stretch 3 MJCF + 96 mesh/texture assets (98 files, gitignored) | Hello Robot / Google DeepMind | `google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a` (`hello_robot_stretch_3/`) | Apache-2.0 | Loaded via `env/world.py` with planar base joints, unit-gain lift/arm PD keeping published force limits, and `offheight="1280"` |
| `env/textures/lawn_grass.png` | Ground lawn diffuse texture (`512x512`) | Charlotte Baglioni | Poly Haven [`leafy_grass`](https://polyhaven.com/a/leafy_grass) | CC0 | Resized and tinted lush garden green |
| `env/textures/hedge_leaf.png` | Hedge foliage diffuse texture (`512x512`) | Dimitrios Savva, Rob Tuytel | Poly Haven [`forest_leaves_03`](https://polyhaven.com/a/forest_leaves_03) | CC0 | Resized and tinted boxwood green |
| `env/textures/timber_wood.png` | Shed, bench, gate, deck, and bed plank texture (`512x512`) | Rob Tuytel | Poly Haven [`brown_planks_03`](https://polyhaven.com/a/brown_planks_03) | CC0 | Resized |
| `env/textures/stone_wall.png` | East garden brick wall texture (`512x512`) | Dimitrios Savva, Rob Tuytel | Poly Haven [`brick_wall_001`](https://polyhaven.com/a/brick_wall_001) | CC0 | Resized |
| `env/textures/soil_bed.png` | Raised garden bed soil texture (`512x512`) | Rob Tuytel | Poly Haven [`brown_mud`](https://polyhaven.com/a/brown_mud) | CC0 | Resized |
| `env/textures/cobble.png` | Stepping-stone path texture (`512x512`) | Amal Kumar | Poly Haven [`cobblestone_02`](https://polyhaven.com/a/cobblestone_02) | CC0 | Resized |
| `env/textures/gingham.png` | Picnic blanket & jam jar cloth texture (`512x512`) | Rico Cilliers, colormass | Poly Haven [`rough_linen`](https://polyhaven.com/a/rough_linen) | CC0 | Resized with red-and-cream gingham weave overlay |
| `results/media/preview/` | 5 live preview PNGs (`1_whole_scene.png`, `2_handled_items.png`, `3_robot_at_work.png`, `4_robot_camera.png`, `5_wrist_camera.png`) | Code in this folder | MuJoCo OSMesa render | Apache-2.0 | None |
| `results/media/scene.png` | 1280x720 overview preview of seed 0 mid-heist (`lure_and_steal`) | Code in this folder | MuJoCo OSMesa render | Apache-2.0 | None |
| `results/media/win.mp4` | 1280x720 H.264 video of `lure_and_steal` on seed 0 with upright D435i PiP and HUD (10x cruise, 1x gate/faucet/events) | `capture.py` | MuJoCo OSMesa + `ffmpeg` | Apache-2.0 | None |
| `results/media/lose.mp4` | 1280x720 H.264 video of `ignore_gardener` on seed 0 with upright D435i PiP and HUD (1x real-time) | `capture.py` | MuJoCo OSMesa + `ffmpeg` | Apache-2.0 | None |
| `results/games/` | 19 gzipped 20 Hz simulation state logs (`win-0..15`, `lose-0`, `shortcut-0`, `shortcut-off-0`) | `capture.py` | MuJoCo physics rollout | Apache-2.0 | None |

**How to get them.** Run `python env/get_robot.py` from the task folder (pure stdlib, no account needed; verifies SHA-256 digest `215e3d33742727d17c4a5838bb4555155bcd2b61e37a0e02103836bf9fbdec15`). Regenerate videos and recordings with `MUJOCO_GL=osmesa python capture.py <plan> <seed> --record <jsonl.gz> --video <mp4>`.
