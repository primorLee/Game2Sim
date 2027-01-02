# Assets

Everything in the scene that was not made by code in this folder, and every picture and video that you keep here. No files, textures, sounds, or models were taken from *Fall Guys*.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/tidybot/tidybot.xml` | Stanford TidyBot MJCF (holonomic mobile base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger parallel gripper) | Jimmy Wu / Stanford University / Kinova Robotics / Robotiq / Google DeepMind | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie) (`stanford_tidybot`, commit `75baad4273c9baa79bbafd158a96098831a96b3a`) | MIT (`env/tidybot/LICENSE_TIDYBOT`) | Namespaced with `tb_` prefix, embedded `<body name="tb_base_link">` onto force-limited `base_x`/`base_y`/`base_yaw` planar joints, added `grip_site` between silicone pads, and widened `wrist_cam` `fovy` to `64°` |
| `env/tidybot/tidybot_assets.zip` | Official Stanford TidyBot base, Kinova Gen3 arm, and Robotiq 2F-85 gripper STL meshes (21 files) | Jimmy Wu / Stanford University / Kinova Robotics / Robotiq / Google DeepMind | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie) (`stanford_tidybot/assets`, commit `75baad4273c9baa79bbafd158a96098831a96b3a`) | MIT (`env/tidybot/LICENSE_TIDYBOT`) | Bundled into a single zip archive loaded in-memory by `env/scene.py` via MuJoCo virtual `assets=` map |
| `env/tidybot/LICENSE_TIDYBOT` | MIT License for `stanford_tidybot` | Stanford University / Google DeepMind | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/blob/main/stanford_tidybot/LICENSE) | MIT | None |
| `results/preview.png` | Mid-trial 1280x720 overview still from `main_cam` (seed 100) | Junhao Chen | Rendered directly from this MuJoCo 4.2.0 EGL environment | Apache-2.0 | None |
| `results/wrist.png` | Mid-grasp 640x480 robot-view still from `wrist_cam` (seed 100) | Junhao Chen | Rendered directly from this MuJoCo 4.2.0 EGL environment | Apache-2.0 | None |
| `robot3_work.png`, `win_tidybot.mp4`, `recordings_tidybot.zip` (external release archive) | Live MuJoCo EGL Robot 3 hero close-up, 720p H.264 Robot 3 winning video with `wrist_cam` PiP HUD (seed 100), and 20 Hz gzipped full-state recordings (`win` seeds 100–115 + `lose` seed 100) | Junhao Chen | [GitHub Release `v3-fall-guys-egg-scramble`](https://github.com/yisuanwang/Game2Sim/releases/tag/v3-fall-guys-egg-scramble) | Apache-2.0 | Hosted externally outside git to keep repository size small |

All stadium floor checkerboard/sunburst textures, striped game-show wall textures, recessed Blue/Red terraced nests, scoreboard arches, score-lock buzzer podium, glossy White/Golden eggs, and Rival Red Raider geometry are generated procedurally in memory by `env/scene.py` (identical to [`tasks/fall-guys-egg-scramble`](../fall-guys-egg-scramble) and [`tasks/fall-guys-egg-scramble-ur5e-allegro`](../fall-guys-egg-scramble-ur5e-allegro)).

**How to get them.** Nothing to download to run the environment, unit tests, layout scanner, or trials (`env/tidybot/` is bundled in this folder). To download the pre-rendered video and 20 Hz state recordings:

```bash
curl -LO https://github.com/yisuanwang/Game2Sim/releases/download/v3-fall-guys-egg-scramble/win_tidybot.mp4
curl -LO https://github.com/yisuanwang/Game2Sim/releases/download/v3-fall-guys-egg-scramble/recordings_tidybot.zip
```
