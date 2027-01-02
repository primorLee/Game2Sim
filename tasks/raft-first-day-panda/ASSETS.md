# Assets

Everything in the scene that was not made by code in this folder, and every picture and video that you keep here. Do not use files, textures, sounds, or models taken from the game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/mujoco_menagerie/franka_emika_panda/` | the model of the arm and its hand, Franka Emika Panda | Franka Emika, Google DeepMind | [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) | Apache-2.0 | see `env/panda.py`. The files stay as they are |
| `downloads/mujoco_menagerie/stanford_tidybot/` | the model of the wheeled base of Stanford TidyBot. Only `base.xml` and what it loads are used | Stanford University, Google DeepMind | [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/stanford_tidybot) | MIT | see `env/panda.py`. The files stay as they are |
| the letters on the signs of the videos | Aileron, the font that comes with Pillow | Sora Sagano | [Pillow](https://github.com/python-pillow/Pillow) | CC0 | none |

Everything else is made by the code in `env/`: the shapes in `env/things.py`, every surface in `env/surfaces.py`, the sky, its light, and the waves in `env/sea.py`, and the signs of the videos in `env/film.py`.

**The look is our own design.** Nothing is taken from Raft or drawn after it: no model, texture, logo, sign, or artwork. The scene has its own things: a raft of old boat planks with the rest of their paint, a copper still on an iron stove, a fire bowl, a mug of red enamel, and a pole with an iron rake.

**How to get them.** Only the robot has to be downloaded, with git:

```
git clone --filter=blob:none --no-checkout https://github.com/google-deepmind/mujoco_menagerie downloads/mujoco_menagerie
git -C downloads/mujoco_menagerie sparse-checkout set stanford_tidybot franka_emika_panda
git -C downloads/mujoco_menagerie checkout 75baad4273c9baa79bbafd158a96098831a96b3a
```
