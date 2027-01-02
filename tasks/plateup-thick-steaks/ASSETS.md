# Assets

Everything in the scene that was not made by code in this folder. Nothing comes from the game. The counter, the hobs, the tables, the buttons, the guests, the steaks, and the dishes are plain shapes built in `env/scene.py`.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/stanford_tidybot` | Model of the Stanford TidyBot: its base, the Kinova Gen3 manipulator, and the Robotiq 2F-85 gripper, with their meshes | Interactive Perception and Robot Learning Lab at Stanford, Kinova, ROS-Industrial, and the authors of MuJoCo Menagerie | [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/stanford_tidybot), version 75baad4 | Base: MIT. Manipulator: BSD-3-Clause. Gripper: BSD-2-Clause. All three are beside the model as `LICENSE`, `LICENSE-arm`, and `LICENSE-gripper` | The files are not changed. While it loads the model, `env/scene.py` replaces the motors of the base by weaker ones and lowers the torque limits of the manipulator to those of its manual |

**How to get them.** `python env/get_robot.py`, started in the folder of the task, downloads the files of the robot (6.5 MB) at this version into `downloads/` and compares them with a checksum.
