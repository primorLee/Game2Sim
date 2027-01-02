# Assets

| File or folder | Source and author | License | Changes |
|---|---|---|---|
| downloads/menagerie/universal_robots_ur10e | [MuJoCo Menagerie UR model](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/universal_robots_ur10e), ROS Industrial Consortium / Google DeepMind | BSD-3-Clause | Mounted on pedestal; flange attachment and camera |
| downloads/menagerie/robotiq_2f85 | [MuJoCo Menagerie gripper](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/robotiq_2f85) | BSD-2-Clause | Namespaced assets, attached at flange; original model joints and finger linkage retained |
| env/brushed_steel.png | Original deterministic procedural brushed-metal texture made for task | Apache-2.0 | No external imagery |
| media | Original simulator renderings of this environment using the listed models | Apache-2.0 for original task content; upstream models retain individual licenses | Replays with score and camera inset |

Run `bash env/setup_models.sh` from this folder to fetch all four pinned model directories at the pinned commit. Their native license files remain in the downloaded tree. Downloads and recordings are ignored by Git. No material was extracted from the game.

Complete seed-by-robot simulator trajectory archive: [recordings at pinned evidence commit](https://github.com/AnasBedr/Game2Sim/tree/59b85673321fdc809d163d06144f3d97d8ff3263/recordings/ur10e), [manifest and SHA-256 hashes](https://github.com/AnasBedr/Game2Sim/blob/59b85673321fdc809d163d06144f3d97d8ff3263/manifest.json).
