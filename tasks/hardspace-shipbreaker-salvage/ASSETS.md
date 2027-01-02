# Assets

Everything in the scene that was not made by code in this folder. Nothing comes from Hardspace: Shipbreaker: no models, textures, sounds, logos, or code.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/mujoco_menagerie` | Franka Emika Panda arm and hand, MJCF with visual and collision meshes (69 files, 34 MB) | Google DeepMind, MuJoCo Menagerie | [github.com/google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda), commit `75baad4` | Apache-2.0 (`LICENSE` in the folder) | None to the files. At load time, `env/robot.py` adjusts the finger pads and the gripper, and `env/world.py` mounts the arm on a column on the base |
| `downloads/generated` | Textures: deck plate, wall panels, steel, hazard stripes, machine paint, dark iron, the signs FURNACE, PROCESSOR and BARGE in a bitmap font, and one label texture for each part (PNG) | `env/textures.py` in this folder, from fixed seeds | this folder | Apache-2.0, with the task | Written on the first render with `look=True` |
| Everything else in the scene | The salvage bay, the work table, the three machines with their intake wells, the tool rack, lamps, the six parts, the base of the robot | `env/world.py` in this folder, from boxes and cylinders | this folder | Apache-2.0, with the task | |

The base of the robot is drawn as a box of the size of a Clearpath Ridgeback, 0.96 m × 0.79 m × 0.30 m, without its wheels, with a column of 0.30 m that carries the arm. No model file of the Ridgeback is used. `env/fetch_assets.py --look` would also fetch textures listed under `textures` in `env/assets.json`, but that list is empty: every texture is made by code. Hardspace: Shipbreaker is a trademark of its owners, and this task is not connected with them.

**How to get them.**

```bash
python env/fetch_assets.py     # run in the task folder. Downloads the Panda at the fixed commit (the robot of env/robot.py) and checks every file against its SHA-256 in env/assets.json
```

The textures need no download. Rendering makes them. The videos and the recordings of every seed are in the Hugging Face dataset [HanyueShen/hardspace-shipbreaker-salvage](https://huggingface.co/datasets/HanyueShen/hardspace-shipbreaker-salvage/tree/v3), tag `v3`, under Apache-2.0, made by `tools/record.py` and `tools/render.py` of the task folders. Local copies go into `downloads/`, which git ignores.
