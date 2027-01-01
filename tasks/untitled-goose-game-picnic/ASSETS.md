# Assets

Every scene prop, texture, and robot link is generated procedurally by `env/world.py`. No files, textures, sounds, or models come from Untitled Goose Game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/world.py` | Procedural MuJoCo garden scene (grass checker, hedges, hinged gate, bench, blanket, faucet, sprinkler, shed, gardener, wheeled gripper robot, 5 picnic items) | Code in this folder | Original MJCF XML | Apache-2.0 | None |
| `results/media/win.mp4` | 1280x720 H.264 video of `lure_and_steal` on seed 0 with head-camera PiP and HUD (4x cruise, 1x gate/faucet/events) | `capture.py` | MuJoCo OSMesa + `ffmpeg` | Apache-2.0 | None |
| `results/media/lose.mp4` | 1280x720 H.264 video of `ignore_gardener` on seed 0 with head-camera PiP and HUD (1x real-time) | `capture.py` | MuJoCo OSMesa + `ffmpeg` | Apache-2.0 | None |
| `results/games/` | 19 gzipped 20 Hz simulation state logs (`win-0..15`, `lose-0`, `shortcut-0`, `shortcut-off-0`) | `capture.py` | MuJoCo physics rollout | Apache-2.0 | None |

**How to get them.** Nothing to download. Regenerate videos and recordings from this folder with `MUJOCO_GL=osmesa python capture.py <plan> <seed> --record <jsonl.gz> --video <mp4>`.
