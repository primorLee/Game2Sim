# Assets

Robot model comes from MuJoCo Menagerie (pinned commit, fetched by `env/get_robot.py`). All environment textures come from Poly Haven (CC0). No files, textures, sounds, or models come from Animal Crossing: New Horizons.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/google_robot/` | Google Robot MJCF + 51 mesh/texture assets (52 XML-referenced files, gitignored) | Google DeepMind | `google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a` (`google_robot/`) | Apache-2.0 | Loaded via `env/google_robot_rig.py` with `base_link pos="0 0 0.0655"`, planar base joints (`act_x/y` `kp=3600/kv=550/±900`, `act_yaw` `kp=900/kv=140/±200`), sharpened arm PD gains preserving native `gravcomp="1"`, raised fingertip friction (`1.4`), `head_camera`/`wrist_camera`, and `offheight="1280"` |
| `env/textures/` | 6 Poly Haven CC0 textures shared verbatim with `animal-crossing-diy-bench` (`grass`, `bark`, `leaf`, `wood`, `fence`, `stone`) | Poly Haven authors (see `../animal-crossing-diy-bench/ASSETS.md`) | Poly Haven | CC0 | Copied verbatim from `animal-crossing-diy-bench/env/textures/` |
| `results/media/preview/` | 5 live preview PNGs (`1_whole_scene.png` .. `5_wrist_camera.png`) | Code in this folder | MuJoCo OSMesa render | Apache-2.0 | None |
| `results/media/scene.png` | 1280x720 overview preview of seed 0 mid-chop (`craft_axe_then_chair`) | Code in this folder | MuJoCo OSMesa render | Apache-2.0 | None |
| `results/media/win.mp4` | 1280x720 H.264 video of `craft_axe_then_chair` on seed 0 with `head_camera` PiP and HUD | `capture.py` | MuJoCo OSMesa + `ffmpeg` | Apache-2.0 | None |
| `results/games/` | 19 gzipped 20 Hz simulation state logs (`win-0..15`, `lose-0`, `shortcut-0`, `shortcut-off-0`) | `capture.py` | MuJoCo physics rollout | Apache-2.0 | None |

**How to get them.** Run `python env/get_robot.py` from the task folder (pure stdlib, no account needed; verifies SHA-256 digest `46f6989a5bf7da067b8ffae8b6bdb60e3f92c97f3061d9ee28f5ac9adc9403f7`). Regenerate videos and recordings with `MUJOCO_GL=osmesa python capture.py <plan> <seed> --record <jsonl.gz> --video <mp4>`.
