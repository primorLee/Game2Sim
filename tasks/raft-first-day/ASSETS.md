# Assets

Everything in the scene that was not made by code in this folder, and every picture and video that you keep here. Do not use files, textures, sounds, or models taken from the game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/mujoco_menagerie/stanford_tidybot/` | the model of the robot, Stanford TidyBot with a Kinova Gen3 arm and a Robotiq 2F-85 gripper | Stanford University, Kinova, Robotiq, Google DeepMind | [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/stanford_tidybot) | MIT | see `env/tidybot.py` |
| the letters on the signs of the videos | Aileron, the font that comes with Pillow | Sora Sagano | [Pillow](https://github.com/python-pillow/Pillow) | CC0 | none |

Everything else is made by the code in `env/`: the shapes in `env/things.py`, every surface in `env/surfaces.py`, the sky, its light, and the waves in `env/sea.py`, and the signs of the videos in `env/film.py`.

**The look is our own design.** Nothing is taken from Raft or drawn after it: no model, texture, logo, sign, or artwork. The scene has its own name in the videos, *Four Planks Adrift*, and its own things: a raft of old boat planks with the rest of their paint, a copper still on an iron stove, a fire bowl, a mug of red enamel, and a pole with an iron rake.

**How to get them.** Only the robot has to be downloaded, with git:

```
git clone --filter=blob:none --no-checkout https://github.com/google-deepmind/mujoco_menagerie downloads/mujoco_menagerie
git -C downloads/mujoco_menagerie sparse-checkout set stanford_tidybot
git -C downloads/mujoco_menagerie checkout 75baad4273c9baa79bbafd158a96098831a96b3a
```
