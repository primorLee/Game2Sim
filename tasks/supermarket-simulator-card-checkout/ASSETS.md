# Assets

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| env/ | Procedural geometry, gripper, keys, packages, cameras and markings | Task contributors with Codex | [scene](env/scene.py), [markings](env/paint.py) | Apache-2.0 | New geometry from primitives |
| skins/oak.png | Varnished wood diffuse map | Dimitrios Savva and Rico Cilliers | [Wood Table 001](https://polyhaven.com/a/wood_table_001), [1K file](https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/wood_table_001/wood_table_001_diff_1k.png) | [CC0](https://polyhaven.com/license) | Renamed only |
| skins/a.png, skins/b.png, skins/c.png, skins/d.png, skins/e.png, skins/f.png | Original miniature carton labels | Task contributors with Codex | [Label generator](skins/generate.py) | Apache-2.0 | Drawn from simple shapes with Pillow's default font |
| skins/steel.png, skins/rubber.png | Brushed metal and conveyor rubber | Task contributors with Codex | [Surface generator](skins/finishes.py) | Apache-2.0 | Procedural noise |
| media/ | Two silent 720p videos, one station still and 16 full winning recordings | Task contributors with Codex | MuJoCo output and [renderer](render.py) | Apache-2.0 | Camera insets, scoreboard and final hold. The PNG shows the station camera after transferring item 0 on seed 102 |
| results/ | Seed scan, trial table and event traces | Task contributors with Codex | Game2Sim runner on this task | Apache-2.0 | None |
| env/detect.py, tests/test_detect.py | Event helpers and tests | Game2Sim contributors | Repository task template | Apache-2.0 | None |

All files travel with this task at its Git revision. Each is below 10 MB and the folder is below 50 MB. No extra downloads or credentials are needed for data. The robot uses dimensions and limits documented in [NOTES.md](NOTES.md). No manufacturer CAD, font files or material from the game is redistributed.

To remake the videos, replay the trial table first. Then enter the task directory on an OpenGL machine and run the following commands. The renderer uses Pillow's built-in font and imageio-ffmpeg to encode H.264. Neither is needed for physics.

```sh
python -m pip install Pillow==13.0.0 imageio-ffmpeg==0.8.2
python render.py win
python render.py lose
```

Each `media/runs/win-<seed>.json.gz` is gzip-compressed JSON. `start` includes reset positions, prices and the layout version. `frames` stores poses and velocities, actuator targets, the current action, contact geometry ID pairs, grasped IDs, display state and the cumulative event count at 20 Hz plus the final step. The first five coordinates are the gantry and jaws, followed by six XYZ and quaternion poses, then 12 key positions. Rigid camera extrinsics are part of the scene. Use MuJoCo forward kinematics with the recorded coordinates to recover link and camera transforms. The command log and timestamped events are separate arrays. Local replays write to ignored `recordings/` and preserve the included dataset.
