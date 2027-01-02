# Assets

Everything in the scene that was not made by code in this folder, and every picture and video that you keep here. No files, textures, sounds, or models were taken from *Fall Guys*.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/ur5e_allegro/ur5e_allegro.xml` | Combined Universal Robots UR5e 6-DOF arm + Wonik Allegro Right 16-DOF 4-finger dexterous hand MJCF | Universal Robots / Wonik Robotics / Google DeepMind | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie) (`universal_robots_ur5e` + `wonik_allegro`, commit `75baad4273c9baa79bbafd158a96098831a96b3a`) | BSD-3-Clause (`env/ur5e_allegro/LICENSE_UR5E`, `env/ur5e_allegro/LICENSE_ALLEGRO`) | Mounted Allegro palm onto UR5e `wrist_3_link`, added `grip_site` at opposing thumb-finger pinch center and `wrist_cam` on palm; mounted UR5e `base` onto procedural wheeled mobile rover chassis |
| `env/ur5e_allegro/ur5e_allegro_assets.zip` | Official UR5e arm & Wonik Allegro 4-finger hand STL/OBJ collision and visual meshes | Universal Robots / Wonik Robotics / Google DeepMind | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie) (`universal_robots_ur5e/assets` + `wonik_allegro/assets`, commit `75baad4273c9baa79bbafd158a96098831a96b3a`) | BSD-3-Clause (`env/ur5e_allegro/LICENSE_UR5E`, `env/ur5e_allegro/LICENSE_ALLEGRO`) | Bundled into a single zip archive loaded in-memory by `env/scene.py` via MuJoCo virtual `assets=` map |
| `env/ur5e_allegro/LICENSE_UR5E` | BSD-3-Clause license for `universal_robots_ur5e` | Universal Robots / Google DeepMind | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/blob/main/universal_robots_ur5e/LICENSE) | BSD-3-Clause | None |
| `env/ur5e_allegro/LICENSE_ALLEGRO` | BSD-3-Clause license for `wonik_allegro` | Wonik Robotics / Google DeepMind | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/blob/main/wonik_allegro/LICENSE) | BSD-3-Clause | None |
| `results/preview.png` | Mid-trial 1280x720 overview still from `main_cam` (seed 100) | Junhao Chen | Rendered directly from this MuJoCo 4.2.0 EGL environment | Apache-2.0 | None |
| `results/wrist.png` | Mid-grasp 640x480 robot-view still from `wrist_cam` (seed 100) | Junhao Chen | Rendered directly from this MuJoCo 4.2.0 EGL environment | Apache-2.0 | None |
| `scene.png`, `closeup.png`, `robot1_work.png`, `robot2_work.png`, `model_view.png`, `win_ur5e_allegro.mp4`, `recordings_ur5e_allegro.zip` (external release archive) | Live MuJoCo EGL showcase pictures, 720p H.264 Robot 2 winning video with `wrist_cam` PiP HUD (seed 100), and 20 Hz gzipped full-state recordings (`win` seeds 100–115 + `lose` seed 100) | Junhao Chen | [GitHub Release `v2-fall-guys-egg-scramble`](https://github.com/yisuanwang/Game2Sim/releases/tag/v2-fall-guys-egg-scramble) | Apache-2.0 | Hosted externally outside git to keep repository size small |

All stadium floor checkerboard/sunburst textures, striped game-show wall textures, recessed Blue/Red terraced nests, scoreboard arches, score-lock buzzer podium, glossy White/Golden eggs, wheeled rover chassis, and Rival Red Raider geometry are generated procedurally in memory by `env/scene.py` (identical to [`tasks/fall-guys-egg-scramble`](../fall-guys-egg-scramble)).

**How to get them.** Nothing to download to run the environment, unit tests, layout scanner, or trials (`env/ur5e_allegro/` is bundled in this folder). To download the pre-rendered video and 20 Hz state recordings:

```bash
curl -LO https://github.com/yisuanwang/Game2Sim/releases/download/v2-fall-guys-egg-scramble/win_ur5e_allegro.mp4
curl -LO https://github.com/yisuanwang/Game2Sim/releases/download/v2-fall-guys-egg-scramble/recordings_ur5e_allegro.zip
```
