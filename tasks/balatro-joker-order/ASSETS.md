# Assets

Everything in the scene that was not made by code in this folder. Nothing comes from Balatro: no artwork, textures, sounds, music, fonts, or code.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/mujoco_menagerie` | Franka Emika Panda arm and hand, MJCF with visual and collision meshes (69 files, 34 MB) | Google DeepMind, MuJoCo Menagerie | [github.com/google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda), commit `75baad4` | Apache-2.0 (`LICENSE` in the folder) | None to the files. At load time, `env/sim.py` makes the finger pads stiffer and rougher, and the gripper stiffer, limited to 70 N. `env/world.py` mounts the arm on a column on the base |
| `downloads/generated` | Pictures: floor, wall paper, wood, felt, brass, the faces of the cards and Jokers, signs, and three invented landscapes (PNG) | `env/textures.py` in this folder, from fixed numbers. The letters are drawn with the font that comes with Pillow | this folder | Apache-2.0, with the task | Written on the first render with `look=True` |
| Everything else in the scene | The card room, the tables with their stands, the cards, the button, the bar with its bottles, bookshelves, lamps, chairs, chips, the base of the robot | `env/world.py` and `env/decor.py` in this folder, from boxes, cylinders, and spheres | this folder | Apache-2.0, with the task | |

The base of the robot is drawn as a box of the size of a Clearpath Ridgeback, 0.96 m × 0.79 m × 0.30 m, without its wheels, with a column of 0.30 m, 0.15 m ahead of the middle of the base, that carries the arm. No model file of the Ridgeback is used. The faces of the cards and Jokers are our own plain design and show only a rank and a suit, or what the Joker does. Balatro is a trademark of its owner, and this task is not connected with it.

**How to get them.**

```bash
python env/fetch_assets.py     # run in the task folder. Downloads the Panda at the fixed commit and checks every file against its SHA-256 in env/assets.json
```

The pictures need no download. Rendering makes them. The videos and the recordings of every seed are in a Hugging Face dataset, see the README.
