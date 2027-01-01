# Assets

| File or folder | Source and author | License | Changes |
|---|---|---|---|
| downloads/menagerie/fanuc_crx5ia | [MuJoCo Menagerie FANUC model](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/fanuc_crx5ia), FANUC Corporation / Google DeepMind | Apache-2.0 | Mounted on pedestal; flange attachment and camera |
| downloads/menagerie/robotiq_2f85 | [MuJoCo Menagerie gripper](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/robotiq_2f85) | BSD-2-Clause | Namespaced assets, attached at flange; original model joints and finger linkage retained |
| env/brushed_steel.png | Original deterministic procedural brushed-metal texture made for task | Apache-2.0 | No external imagery |
| media | Original simulator renderings of this environment using the listed models | Apache-2.0 for original task content; upstream models retain individual licenses | Replays with score and camera inset |

Run `bash env/setup_models.sh` from this folder to fetch both model directories at the pinned commit. Their native license files remain in the downloaded tree. Downloads and recordings are ignored by Git. No material was extracted from the game. The complete 64-trial recording archive is available at [immutable evidence commit](https://github.com/AnasBedr/Game2Sim/tree/281613dc5e30a441b4449e6ae356c62a704ad256); download [ZIP](https://github.com/AnasBedr/Game2Sim/archive/281613dc5e30a441b4449e6ae356c62a704ad256.zip). Original recorded simulator state is compressed with XZ and checked against the manifest; the archive has no game assets or meshes.
