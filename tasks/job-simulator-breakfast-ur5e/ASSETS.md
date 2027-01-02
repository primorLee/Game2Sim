# Assets

Everything in the scene that was not made by code in this folder, and every picture and video that you keep here. Do not use files, textures, sounds, or models taken from the game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/textures/kitchen_wood.png` | Colour map of the counter top and the base of the bell, 1024 x 1024 | Rob Tuytel, Poly Haven | [Kitchen Wood](https://polyhaven.com/a/kitchen_wood) | CC0 | None to the file. Tinted by the material in `env/look.py` |
| `downloads/textures/floor_tiles_06.png` | Colour map of the floor, 1024 x 1024 | Rob Tuytel, Poly Haven | [Floor Tiles 06](https://polyhaven.com/a/floor_tiles_06) | CC0 | None to the file. Tinted darker by the material |
| `downloads/textures/long_white_tiles.png` | Colour map of the tiles behind the counter, 1024 x 1024 | Jenelle van Heerden and Sergej Majboroda, Poly Haven | [Long White Tiles](https://polyhaven.com/a/long_white_tiles) | CC0 | None to the file |
| `downloads/textures/plastered_wall_04.png` | Colour map of the walls above, 1024 x 1024 | Rob Tuytel, Poly Haven | [Plastered Wall 04](https://polyhaven.com/a/plastered_wall_04) | CC0 | None to the file. Tinted warmer by the material |
| `downloads/videos/` | The video of the README, `win-0.mp4`: seed 0 of the winning plan, 1280 x 720 | pentium3, rendered by `env/film.py` from `recordings/win-0.jsonl.gz` | [Release job-simulator-breakfast-ur5e-v1](https://github.com/pentium3/Game2Sim/releases/download/job-simulator-breakfast-ur5e-v1/win-0.mp4) of our fork, with `recordings.zip` and `SHA256SUMS` | Apache-2.0, like the repository. It shows the UR5e and 2F-85 models and the Poly Haven textures above, under their own licenses | None after rendering |
| `downloads/universal_robots_ur5e/` | The arm: Universal Robots UR5e, as an MJCF model with its meshes | MuJoCo Menagerie (Google DeepMind), from the URDF of the ROS-Industrial Consortium | [mujoco_menagerie at 75baad4](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/universal_robots_ur5e) | BSD-3-Clause | None to the files. When it loads the model, `env/arm.py` makes the servos of the arm twice as stiff and lets the controllers carry the weight |
| `downloads/robotiq_2f85/` | The gripper: Robotiq 2F-85, as an MJCF model with its meshes | MuJoCo Menagerie (Google DeepMind), from the URDF of ROS-Industrial | [mujoco_menagerie at 75baad4](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/robotiq_2f85) | BSD-2-Clause | None to the files. `env/arm.py` puts it on the flange of the arm, adds a point between the pads, and gives it a squeeze of 70 N and a stiffer servo |

The shapes that touch are boxes, cylinders, and an ellipsoid made by code in `env/kitchen.py`. The shapes that are drawn, the room, the lights, and the other textures (the griddle, brushed steel, the bacon, paint, the marks of the dial, the order ticket) are made by code in `env/look.py`.

**The video and the recordings** are not in git. To get them, from the task folder:

```bash
mkdir -p downloads/videos && cd downloads/videos
for f in win-0.mp4 recordings.zip SHA256SUMS; do curl -LO https://github.com/pentium3/Game2Sim/releases/download/job-simulator-breakfast-ur5e-v1/$f; done
sha256sum -c SHA256SUMS && unzip recordings.zip -d ../..   # the recordings go to recordings/
```

**How to get them.** `python env/get_assets.py` from the task folder. It downloads the 30 files of the UR5e and the 2F-85 that the models use, and their licenses, from the fixed commit above, and the four colour maps from Poly Haven, and checks each file against its SHA-256. Without the colour maps the scene still runs, with plain colours in their place.
