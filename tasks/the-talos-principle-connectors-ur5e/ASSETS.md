# Assets

Everything in the scene that was not made by code in this folder. Nothing comes from The Talos Principle or any other Croteam product: no models, textures, sounds, levels, or code.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/mujoco_menagerie` | Universal Robots UR5e arm with a Robotiq 2F-85 gripper, MJCF with visual and collision meshes | Google DeepMind, MuJoCo Menagerie | [universal_robots_ur5e](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/universal_robots_ur5e) and [robotiq_2f85](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/robotiq_2f85), commit `75baad4` | BSD-3-Clause for the arm and BSD-2-Clause for the 2F-85 (`LICENSE` in each folder) | None to the files. At load time, `env/world.py` mounts the arm on a column on the base and the 2F-85 on its flange, and `env/robot.py` makes the finger pads stiffer and rougher |
| `downloads/generated` | Textures: paving slabs, ashlar stone, dark stone, moss, bronze, dark metal (PNG) | `env/textures.py` in this folder, from a fixed seed | this folder | Apache-2.0, with the task | Written on the first render with `look=True` |
| Everything else in the scene | The stone courtyard, the dividing wall with its doorway and purple barrier, the ruined block, the bay wall, the emitter, the receivers, the two connectors on tripods, the gate, the plinth, the sigil, rubble, plants, trees, the base of the robot | `env/world.py` in this folder, from boxes, cylinders, capsules, and spheres | this folder | Apache-2.0, with the task | |

The base of the robot is drawn as a box of the size of a Clearpath Ridgeback, 0.96 m × 0.79 m × 0.30 m, without its wheels, with a column of 0.30 m that carries the arm. No model file of the Ridgeback is used. The Talos Principle is a trademark of its owner, and this task is not connected with it.

**How to get them.**

```bash
python env/fetch_assets.py     # run in the task folder. Downloads the UR5e and the 2F-85 at the fixed commit and checks every file against its SHA-256 in env/assets.json
```

The textures need no download. Rendering makes them. The videos and the recordings of every seed are in the Hugging Face dataset [HanyueShen/the-talos-principle-connectors](https://huggingface.co/datasets/HanyueShen/the-talos-principle-connectors), tag `v1`.
