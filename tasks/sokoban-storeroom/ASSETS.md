# Assets

Everything in the scene that was not made by code in this folder. Nothing comes from the game. The hall, the crates, and the base of the robot are boxes built in `env/scene.py`.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/franka_emika_panda` | Model of the Franka Emika Panda arm and hand, with its meshes | Google DeepMind, from the description files of Franka Emika | [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda), version 75baad4 | Apache-2.0, in `LICENSE` beside the model | The files are not changed. While it loads the model, `env/scene.py` puts the arm on a wheeled base, gives the finger pads a friction of 2.0 and a stiffer contact, and raises the stiffness of the finger motor from 100 to 2400 N/m. Its limit of 100 N stays |
| `results/win.mp4`, `results/lose.mp4` | Videos of two trials of the table | This task | Rendered with MuJoCo from the recorded poses | As this repository | |

**How to get them.** `python env/get_robot.py`, started in the folder of the task, downloads the 69 files of the arm (33 MB) at this version into `downloads/` and compares them with a checksum.
