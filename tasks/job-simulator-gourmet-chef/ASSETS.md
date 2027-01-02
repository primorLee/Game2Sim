# Assets

Everything in the scene that was not made by code in this folder. Nothing comes from Job Simulator: no models, textures, sounds, levels, or text of the game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/mujoco_menagerie/franka_emika_panda` | Franka Emika Panda arm and hand, MJCF with visual and collision meshes (69 files, 34 MB) | Google DeepMind, MuJoCo Menagerie | [github.com/google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda), commit `75baad4` | Apache-2.0 (`LICENSE` in the folder) | None to the files. At load time, `env/robot.py` makes the finger pads stiffer and rougher, and the gripper stiffer, limited to 70 N. `env/world.py` mounts the arm on a column on the base |
| `downloads/generated` | Six textures: floor tiles, wall tiles, brushed steel, butcher-block wood, cabinet paint, cast iron (PNG, 512 px) | `env/textures.py` in this folder, from fixed seeds | this folder | Apache-2.0, with the task | Written on the first render with `look=True` |
| Everything else in the scene | The kitchen, the counters, the stove and griddle, the tray, the buttons, the food, the fridge, the sink, shelves, jars, pots, the dining room beyond the window, the base of the robot | `env/world.py` in this folder, from boxes, cylinders, and capsules | this folder | Apache-2.0, with the task | |

The base of the robot is drawn as a box of the size of a Clearpath Ridgeback, 0.96 m × 0.79 m × 0.30 m, without its wheels, with a column of 0.30 m, 0.15 m ahead of the middle of the base, that carries the arm (see `env/robot.py`). No model file of the Ridgeback is used.

**How to get them.**

```bash
python env/fetch_assets.py     # run in the task folder. Downloads the robot of env/robot.py at the fixed commit and checks every file against its SHA-256 in env/assets.json
```

The textures need no download. Rendering makes them. The videos and the recordings of every seed are in a Hugging Face dataset, see the README.
