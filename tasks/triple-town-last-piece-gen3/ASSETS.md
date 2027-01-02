# Assets

Everything in the scene that was not made by code in this folder. Nothing comes from Triple Town: no models, textures, sounds, logos, or code.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/mujoco_menagerie/kinova_gen3` | Kinova Gen3 arm with 7 joints, MJCF with visual and collision meshes (11 files, 5.7 MB) | Google DeepMind, MuJoCo Menagerie, from the description of the maker | [github.com/google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/kinova_gen3), commit `75baad4` | BSD-3-Clause (`LICENSE` in the folder) | None to the files. `env/world.py` mounts the arm on a column on the base. The damping of its joint servos is lowered at load time, see `env/robot.py`. |
| `downloads/mujoco_menagerie/robotiq_2f85` | Robotiq 2F-85 gripper, MJCF with visual and collision meshes (10 files, 3.2 MB) | Google DeepMind, MuJoCo Menagerie | [github.com/google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/robotiq_2f85), commit `75baad4` | BSD-2-Clause (`LICENSE` in the folder) | None to the files. `env/robot.py` attaches it to the arm and, at load time, makes the finger pads stiffer and rougher |
| `downloads/generated` | Textures: parquet, plaster, oak, steel, cork, turf, cabinet fronts, the paper of the board, nine signs in a dot font, four invented town plans, and three views from a window (PNG) | `env/textures.py` in this folder, from fixed seeds | this folder | Apache-2.0, with the task | Written on the first render with `look=True` |
| Everything else in the scene | The planning office, the landscape table with its model landscape, the board, the pieces, the tray, the shelf, the button, desks, books, plants, lamps, the base of the robot | `env/world.py` and `env/decor.py` in this folder, from boxes, cylinders, ellipsoids, cones, and a roof shape | this folder | Apache-2.0, with the task | |

The base of the robot is drawn as a box of the size of a Clearpath Ridgeback, 0.96 m × 0.79 m × 0.30 m, without its wheels, with a column of 0.50 m, 0.37 m ahead of the middle of the base, that carries the arm. No model file of the Ridgeback is used. Triple Town is a game of Spry Fox, and this task is not connected with it.

**How to get them.**

```bash
python env/fetch_assets.py     # run in the task folder. Downloads the arm and the gripper of env/robot.py at the fixed commit and checks every file against its SHA-256 in env/assets.json
```

The textures need no download. Rendering makes them. The videos, the pictures, and the recordings of every seed of all three robots are in the Hugging Face dataset [HanyueShen/triple-town-last-piece](https://huggingface.co/datasets/HanyueShen/triple-town-last-piece), tag `v2`, under Apache-2.0 like the task. The recordings of the Panda are in `recordings/`, those of the UR5e and the Gen3 in `ur5e/recordings/` and `gen3/recordings/`:

```bash
hf download HanyueShen/triple-town-last-piece --repo-type dataset --revision v2 --local-dir hf-triple-town
```
