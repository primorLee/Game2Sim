# Assets

Everything in the scene that was not made by code in this folder, and every picture and video that you keep here. Do not use files, textures, sounds, or models taken from the game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/mujoco_menagerie/pal_tiago/` | the model of the robot, PAL Robotics TIAGo | PAL Robotics, Google DeepMind | [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/pal_tiago) | Apache-2.0 | the gripper is taken off, and no robot touches its own body, apart from the arm |
| `downloads/hey5_description/` | the shapes and the measures of the Hey5 hand | PAL Robotics | [hey5_description](https://github.com/pal-robotics/hey5_description/tree/345a28a6fe52752b4ef26f9028d7565bf015ebe3) | Apache-2.0 | built for MuJoCo in `env/tiago.py`, with one joint for each knuckle instead of two that roll on each other |
| the letters on signs and screens | Aileron, the font that comes with Pillow | Sora Sagano | [Pillow](https://github.com/python-pillow/Pillow) | CC0 | none |
| the light that metal reflects | `ibl.ktx`, the default surroundings of the renderer | Google DeepMind | the Python package `mujoco` 4.2.0 | Apache-2.0 | none |

The recordings lie in a [dataset of our own on Hugging Face](https://huggingface.co/datasets/liangqiy/game2sim-among-us-reactor-meltdown/tree/d92d8b2999c824bb616a993ff72844aff624b1b4) under the Apache License 2.0. Nothing in this folder needs them.

Everything else is made by the code in `env/`: the shapes in `env/ship.py`, and every surface, sign, and screen in `env/surfaces.py`. Nothing is taken from Among Us, and the ship is our own design.

**How to get them.** Only the robot and its hand have to be downloaded, with git:

```
git clone --filter=blob:none --no-checkout https://github.com/google-deepmind/mujoco_menagerie downloads/mujoco_menagerie
git -C downloads/mujoco_menagerie sparse-checkout set pal_tiago
git -C downloads/mujoco_menagerie checkout 75baad4273c9baa79bbafd158a96098831a96b3a
git clone https://github.com/pal-robotics/hey5_description downloads/hey5_description
git -C downloads/hey5_description checkout 345a28a6fe52752b4ef26f9028d7565bf015ebe3
```
