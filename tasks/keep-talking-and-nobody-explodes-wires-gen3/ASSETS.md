# Assets

Everything in the scene that was not made by code in this folder. Nothing comes from Keep Talking and Nobody Explodes: no models, textures, sounds, logos, manual pages, or code.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/mujoco_menagerie/kinova_gen3` | Kinova Gen3 arm (7 joints), MJCF with visual and collision meshes | Google DeepMind, MuJoCo Menagerie | [github.com/google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/kinova_gen3), commit `75baad4` | BSD-3-Clause (`LICENSE` in the folder) | None to the files. At load time, `env/robot.py` lowers the damping of the joint servos (kv 100 and 50 to 20 and 10), and `env/world.py` mounts the arm on a column on the base |
| `downloads/mujoco_menagerie/robotiq_2f85` | Robotiq 2F-85 gripper, MJCF with visual and collision meshes | Google DeepMind, MuJoCo Menagerie | [github.com/google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/robotiq_2f85), commit `75baad4` | BSD-2-Clause (`LICENSE` in the folder) | None to the files. At load time, `env/robot.py` gives the pads friction 2.0 and stiffer contacts, and mounts the gripper on the flange of the arm |
| `downloads/generated` | Textures: concrete floor, painted block wall, bench wood, steel, bomb casing, pegboard, cabinet enamel, module panels (PNG) | `env/textures.py` in this folder, from fixed seeds | this folder | Apache-2.0, with the task | Written on the first render with `look=True` |
| Everything else in the scene | The workshop, the workbench, the bomb with its timer, five modules, sockets and pull-out leads, the serial plate in a dot font of our own, the tool cabinet, pegboard, shelf, desk, stool, lamps, the base of the robot | `env/world.py` in this folder, from boxes, cylinders, and capsules | this folder | Apache-2.0, with the task | |

The base of the robot is drawn as a box of the size of a Clearpath Ridgeback, 0.96 m × 0.79 m × 0.30 m, without its wheels, with a column of 0.50 m that carries the arm 0.37 m ahead of its middle. No model file of the Ridgeback is used. Keep Talking and Nobody Explodes is a trademark of Steel Crate Games, and this task is not connected with it.

**How to get them.**

```bash
python env/fetch_assets.py     # run in the task folder. Downloads the Gen3 and the 2F-85 at the fixed commit and checks every file against its SHA-256 in env/assets.json
```

The textures need no download. Rendering makes them. The videos and the recordings of every seed are in the Hugging Face dataset [HanyueShen/keep-talking-and-nobody-explodes-wires](https://huggingface.co/datasets/HanyueShen/keep-talking-and-nobody-explodes-wires/tree/v4), tag `v4`, under Apache-2.0, made by `tools/record.py` and `tools/render.py` of the task folders. Local copies go into `downloads/`, which git ignores.
