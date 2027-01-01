# Assets

Everything in the scene that was not made by code in this folder, and every picture and video that you keep here. No files, textures, sounds, or models were taken from *Fall Guys*.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/panda/panda.xml` | Franka Emika Panda 7-DOF arm + parallel-jaw gripper MJCF | Franka Emika / Google DeepMind | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie) (`franka_emika_panda`, commit `75baad4273c9baa79bbafd158a96098831a96b3a`) | Apache-2.0 (`env/panda/LICENSE`) | Added `grip_site` between fingertips and `wrist_cam` camera mounted on `hand`; mounted `link0` onto procedural wheeled mobile rover base |
| `env/panda/panda_assets.zip` | Official Panda link & gripper STL/OBJ collision and visual meshes | Franka Emika / Google DeepMind | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie) (`franka_emika_panda/assets`, commit `75baad4273c9baa79bbafd158a96098831a96b3a`) | Apache-2.0 (`env/panda/LICENSE`) | Bundled into a single zip archive loaded in-memory by `env/scene.py` via MuJoCo virtual `assets=` map |
| `env/panda/LICENSE` | Apache License 2.0 text for the bundled Panda model | Google DeepMind | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/blob/main/LICENSE) | Apache-2.0 | None |
| `results/preview.png` | Mid-trial 1280x720 overview still from `main_cam` (seed 100) | Junhao Chen | Rendered directly from this MuJoCo 4.2.0 environment | Apache-2.0 | None |
| `results/wrist.png` | Mid-grasp 640x480 robot-view still from `wrist_cam` (seed 100) | Junhao Chen | Rendered directly from this MuJoCo 4.2.0 environment | Apache-2.0 | None |
| `win.mp4`, `lose.mp4`, `recordings.zip` (external release archive) | 720p H.264 showcase videos with `wrist_cam` PiP HUD (seed 100) + 20 Hz gzipped full-state recordings (`win` seeds 100–115, `lose` seed 100) | Junhao Chen | [GitHub Release `fall-guys-egg-scramble-v1`](https://github.com/yisuanwang/Game2Sim/releases/tag/fall-guys-egg-scramble-v1) | Apache-2.0 | Hosted externally outside git to keep repository size small |

All stadium floor checkerboard/sunburst textures, striped game-show wall textures, recessed Blue/Red terraced nests, scoreboard arches, score-lock buzzer podium, glossy White/Golden eggs, wheeled rover chassis, and Rival Red Raider geometry are generated procedurally in memory by `env/scene.py`.

**How to get them.** Nothing to download to run the environment, unit tests, layout scanner, or trials (`env/panda/` is bundled in this folder). To download the pre-rendered videos and 20 Hz state recordings:

```bash
curl -LO https://github.com/yisuanwang/Game2Sim/releases/download/fall-guys-egg-scramble-v1/win.mp4
curl -LO https://github.com/yisuanwang/Game2Sim/releases/download/fall-guys-egg-scramble-v1/lose.mp4
curl -LO https://github.com/yisuanwang/Game2Sim/releases/download/fall-guys-egg-scramble-v1/recordings.zip
```
