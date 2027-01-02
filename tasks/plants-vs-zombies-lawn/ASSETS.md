# Assets

Everything in the scene that was not made by code in this folder. Nothing comes from any Plants vs. Zombies product: no models, textures, sounds, character designs, names of characters, logos, or code. The plants are plain original "shooter" plants in nursery pots, and the attackers are plain grey mannequin-like walkers.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/mujoco_menagerie` | Franka Emika Panda arm and hand, MJCF with visual and collision meshes (34 MB) | Google DeepMind, MuJoCo Menagerie | [github.com/google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda), commit `75baad4` | Apache-2.0 (`LICENSE` in the folder) | None to the files. At load time, `env/robot.py` tunes the finger pads and the gripper, and `env/world.py` mounts the arm on a column on the base |
| `downloads/generated` | Textures: mown grass in two shades, patio pavers, brick, wood, soil, terracotta, hedge leaves, siding (PNG) | `env/textures.py` in this folder, from fixed seeds | this folder | Apache-2.0, with the task | Written on the first render with `look=True` |
| Everything else in the scene | The back wall of the house, the patio, the striped lawn with five lanes, the raised planters, the potting bench, the sun collector button and its dish, the pots with their shooter plants and wire carriers, the walkers, the peas, the fence and hedge, the base of the robot | `env/world.py` in this folder, from boxes, cylinders, capsules, and spheres | this folder | Apache-2.0, with the task | |

The base of the robot is drawn as a box of the size of a Clearpath Ridgeback, 0.96 m × 0.79 m, without its wheels, with a column of 0.30 m that carries the arm. No model file of the Ridgeback is used. Plants vs. Zombies is a trademark of its owner, and this task is not connected with it.

**How to get them.**

```bash
python env/fetch_assets.py     # run in the task folder. Downloads the Panda at the fixed commit and checks every file against its SHA-256 in env/assets.json
```

The textures need no download. Rendering makes them. The videos and the recordings of every seed are in a Hugging Face dataset, see the README.
