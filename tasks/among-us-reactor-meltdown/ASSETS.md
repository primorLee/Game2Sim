# Assets

Everything in the scene that was not made by code in this folder, and every picture and video that you keep here. Do not use files, textures, sounds, or models taken from the game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/mujoco_menagerie/hello_robot_stretch_3/` | the model of the robot, Hello Robot Stretch 3 | Hello Robot, Google DeepMind | [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/hello_robot_stretch_3) | Apache-2.0 | the wheels may turn faster, see `RULES.md` |
| the letters on signs and screens | Aileron, the font that comes with Pillow | Sora Sagano | [Pillow](https://github.com/python-pillow/Pillow) | CC0 | none |
| the light that metal reflects | `ibl.ktx`, the default surroundings of the renderer | Google DeepMind | the Python package `mujoco` 4.2.0 | Apache-2.0 | none |

The recordings lie in a [dataset of our own on Hugging Face](https://huggingface.co/datasets/liangqiy/game2sim-among-us-reactor-meltdown/tree/d92d8b2999c824bb616a993ff72844aff624b1b4) under the Apache License 2.0. Nothing in this folder needs them.

Everything else is made by the code in `env/`: the shapes in `env/ship.py`, and every surface, sign, and screen in `env/surfaces.py`. Nothing is taken from Among Us, and the ship is our own design.

**How to get them.** Only the robot has to be downloaded, with git:

```
git clone --filter=blob:none --no-checkout https://github.com/google-deepmind/mujoco_menagerie downloads/mujoco_menagerie
git -C downloads/mujoco_menagerie sparse-checkout set hello_robot_stretch_3
git -C downloads/mujoco_menagerie checkout 75baad4273c9baa79bbafd158a96098831a96b3a
```
