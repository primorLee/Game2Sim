# Assets

Every scene prop, texture, and robot link is generated procedurally by `env/world.py`. No files, textures, sounds, or models come from Animal Crossing: New Horizons.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/world.py` | Procedural MuJoCo island clearing (checker grass, wooden fence, DIY workbench, recipe pads, spring craft button, hardwood tree with spring strike pad, stump wood rack, meadow patch, stone patio, wheeled gripper robot, 8 props) | Code in this folder | Original MJCF XML | Apache-2.0 | None |
| `results/media/win.mp4` | 1280x720 H.264 video of `craft_axe_then_chair` on seed 0 with head-camera PiP and HUD (4x cruise, 1x craft/chop/events) | `capture.py` | MuJoCo OSMesa + `ffmpeg` | Apache-2.0 | None |
| `results/media/lose.mp4` | 1280x720 H.264 video of `chop_without_axe` on seed 0 with head-camera PiP and HUD (2x cruise, 1x craft/chop/events) | `capture.py` | MuJoCo OSMesa + `ffmpeg` | Apache-2.0 | None |
| `results/games/` | 19 gzipped 20 Hz simulation state logs (`win-0..15`, `lose-0`, `shortcut-0`, `shortcut-off-0`) | `capture.py` | MuJoCo physics rollout | Apache-2.0 | None |

**How to get them.** Nothing to download. Regenerate videos and recordings from this folder with `MUJOCO_GL=osmesa python capture.py <plan> <seed> --record <jsonl.gz> --video <mp4>`.
