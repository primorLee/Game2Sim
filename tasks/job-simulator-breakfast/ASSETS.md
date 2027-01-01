# Assets

Everything in the scene that was not made by code in this folder, and every picture and video that you keep here. Do not use files, textures, sounds, or models taken from the game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/franka_emika_panda/` | The robot: Franka Emika Panda arm with the Franka Hand, as an MJCF model with its meshes | MuJoCo Menagerie (Google DeepMind), from the CAD of Franka Robotics | [mujoco_menagerie at 75baad4](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) | Apache-2.0 | None to the files. When it loads the model, `env/arm.py` adds a point between the fingers, gives the hand a squeeze of 70 N, and sets friction and contact of the finger pads |

The kitchen itself, the food, the printer, the drawer, the dial, and the bell are boxes, cylinders, and an ellipsoid made by code in `env/kitchen.py`.

**How to get them.** `python env/get_assets.py` from the task folder. It downloads the 69 files that `panda.xml` uses and its license, from the fixed commit above, and checks each against its SHA-256.
