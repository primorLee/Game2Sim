# Assets

Everything in the scene that was not made by code in this folder. Nothing comes from The Talos Principle or any other Croteam product: no models, textures, sounds, levels, or code.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/mujoco_menagerie` | Franka Emika Panda arm and hand, MJCF with visual and collision meshes | Google DeepMind, MuJoCo Menagerie | [github.com/google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie), the commit and SHA-256 of every file in `env/assets.json` | Apache-2.0 (`LICENSE` in the folder) | None to the files. At load time, `env/robot.py` makes the finger pads stiffer and rougher, and the gripper stiffer, limited to 70 N. `env/world.py` mounts the arm on a column on the base |
| `downloads/generated` | Textures: paving slabs, ashlar stone, dark stone, moss, bronze, dark metal (PNG) | `env/textures.py` in this folder, from a fixed seed | this folder | Apache-2.0, with the task | Written on the first render with `look=True` |
| Everything else in the scene | The stone courtyard, the dividing wall with its doorway and purple barrier, the ruined block, the bay wall, the emitter, the receivers, the two connectors on tripods, the gate, the plinth, the sigil, rubble, plants, trees, the base of the robot | `env/world.py` in this folder, from boxes, cylinders, capsules, and spheres | this folder | Apache-2.0, with the task | |

The base of the robot is drawn as a box of the size of a Clearpath Ridgeback, 0.96 m × 0.79 m × 0.30 m, without its wheels, with a column of 0.30 m that carries the arm. No model file of the Ridgeback is used. The Talos Principle is a trademark of its owner, and this task is not connected with it.

**How to get them.**

```bash
python env/fetch_assets.py     # run in the task folder. Downloads the Panda at the fixed commit and checks every file against its SHA-256 in env/assets.json
```

The textures need no download. Rendering makes them. The videos and the recordings of every seed are in the Hugging Face dataset [HanyueShen/the-talos-principle-connectors](https://huggingface.co/datasets/HanyueShen/the-talos-principle-connectors), tag `v1`.
