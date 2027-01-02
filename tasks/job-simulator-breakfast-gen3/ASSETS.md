# Assets

Everything in the scene that was not made by code in this folder, and every picture and video that you keep here. Do not use files, textures, sounds, or models taken from the game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/textures/kitchen_wood.png` | Colour map of the counter top and the base of the bell, 1024 x 1024 | Rob Tuytel, Poly Haven | [Kitchen Wood](https://polyhaven.com/a/kitchen_wood) | CC0 | None to the file. Tinted by the material in `env/look.py` |
| `downloads/textures/floor_tiles_06.png` | Colour map of the floor, 1024 x 1024 | Rob Tuytel, Poly Haven | [Floor Tiles 06](https://polyhaven.com/a/floor_tiles_06) | CC0 | None to the file. Tinted darker by the material |
| `downloads/textures/long_white_tiles.png` | Colour map of the tiles behind the counter, 1024 x 1024 | Jenelle van Heerden and Sergej Majboroda, Poly Haven | [Long White Tiles](https://polyhaven.com/a/long_white_tiles) | CC0 | None to the file |
| `downloads/textures/plastered_wall_04.png` | Colour map of the walls above, 1024 x 1024 | Rob Tuytel, Poly Haven | [Plastered Wall 04](https://polyhaven.com/a/plastered_wall_04) | CC0 | None to the file. Tinted warmer by the material |
| `downloads/videos/` | The video of the README, `win-0.mp4`: seed 0 of the winning plan, 1280 x 720 | pentium3, rendered by `env/film.py` from `recordings/win-0.jsonl.gz` | [Release job-simulator-breakfast-gen3-v1](https://github.com/pentium3/Game2Sim/releases/download/job-simulator-breakfast-gen3-v1/win-0.mp4) of our fork, with `recordings.zip` and `SHA256SUMS` | Apache-2.0, like the repository. It shows the Gen3 and Allegro Hand models and the Poly Haven textures above, under their own licenses | None after rendering |
| `downloads/kinova_gen3/` | The arm: Kinova Gen3 with seven joints, as an MJCF model with its meshes | MuJoCo Menagerie (Google DeepMind), from the URDF of Kinova | [mujoco_menagerie at 75baad4](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/kinova_gen3) | BSD-3-Clause | None to the files. When it loads the model, `env/arm.py` moves its base 7 cm forward, renames its camera to `bracelet`, and lets the controllers carry the weight |
| `downloads/wonik_allegro/` | The hand: Wonik Robotics Allegro Hand, right, as an MJCF model with its meshes | MuJoCo Menagerie (Google DeepMind), from the URDF of SimLab | [mujoco_menagerie at 75baad4](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/wonik_allegro) | BSD-2-Clause | None to the files. `env/arm.py` puts it on a 12 mm adapter on the flange, adds a point between the tips and the camera `wrist`, makes the joints stiffer within 0.7 N m, and gives the tips stiffer contacts |

The shapes that touch are boxes, cylinders, and an ellipsoid made by code in `env/kitchen.py`. The shapes that are drawn, the room, the lights, and the other textures (the griddle, brushed steel, the bacon, paint, the marks of the dial, the order ticket) are made by code in `env/look.py`.

**The video and the recordings** are not in git. To get them, from the task folder:

```bash
mkdir -p downloads/videos && cd downloads/videos
for f in win-0.mp4 recordings.zip SHA256SUMS; do curl -LO https://github.com/pentium3/Game2Sim/releases/download/job-simulator-breakfast-gen3-v1/$f; done
sha256sum -c SHA256SUMS && unzip recordings.zip -d ../..   # the recordings go to recordings/
```

**How to get them.** `python env/get_assets.py` from the task folder. It downloads the 21 files of the Gen3 and the Allegro Hand that the models use, and their licenses, from the fixed commit above, and the four colour maps from Poly Haven, and checks each file against its SHA-256. Without the colour maps the scene still runs, with plain colours in their place.
