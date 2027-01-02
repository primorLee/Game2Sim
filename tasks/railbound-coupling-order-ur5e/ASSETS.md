# Assets

The code in `env/scene.py` and `look/` builds the board, the track, the cars, the engine, the station, the trees, the lever, the tray, the window, the camera beside the hand, the poster, and all numbers and signs. Nothing comes from the game: no picture, sound, model, or text. The files of other people are the robot, six scanned surfaces, one photo of a landscape, and 12 things that stand in the room. None of these things is part of the task, and the arm never comes near them.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/universal_robots_ur5e` | The model of the Universal Robots UR5e | ROS Industrial Consortium, and the authors of MuJoCo Menagerie | [MuJoCo Menagerie, `universal_robots_ur5e`, commit 77fad60](https://github.com/google-deepmind/mujoco_menagerie/tree/77fad6025a4c754fafd0ae5954c43881f74e1cf7/universal_robots_ur5e) | BSD-3-Clause, in `downloads/universal_robots_ur5e/LICENSE` | The files stay as they are. `env/arms.py` changes the loaded model: the motors have other gains and the limits of the makers, they hold the weight of the arm, and a camera sits beside the hand |
| `downloads/robotiq_2f85` | The model of the Robotiq 2F-85 | ROS-Industrial, and the authors of MuJoCo Menagerie | [MuJoCo Menagerie, `robotiq_2f85`, commit 77fad60](https://github.com/google-deepmind/mujoco_menagerie/tree/77fad6025a4c754fafd0ae5954c43881f74e1cf7/robotiq_2f85) | BSD-2-Clause, in `downloads/robotiq_2f85/LICENSE` | The files stay as they are. `env/arms.py` changes the loaded model: the motors have other gains and the limits of the makers, they hold the weight of the arm, and a camera sits beside the hand |
| `downloads/surfaces` | Six scanned surfaces and a photo, named in the next seven rows | see there | [Poly Haven](https://polyhaven.com) | [CC0](https://polyhaven.com/license) | see there |
| `downloads/surfaces/table_*.jpg` | Wood Table 001: the table. Color, normal, and roughness, 1024 pixels | Dimitrios Savva and Rico Cilliers | [Poly Haven](https://polyhaven.com/a/wood_table_001) | CC0 | Less red, darker, and repeated every 60 cm, so that its grain is finer than that of the real table |
| `downloads/surfaces/floor_*.jpg` | Herringbone Parquet: the floor of the room. Color, normal, and roughness, 1024 pixels | Jenelle van Heerden and Sergej Majboroda | [Poly Haven](https://polyhaven.com/a/herringbone_parquet) | CC0 | Tinted |
| `downloads/surfaces/wall_*.jpg` | Yellow Plaster: the walls. Color, normal, and roughness, 1024 pixels | Rob Tuytel | [Poly Haven](https://polyhaven.com/a/yellow_plaster) | CC0 | Spots made fainter, and lighter |
| `downloads/surfaces/grass_*.jpg` | Leafy Grass: the ground of the model landscape. Color, normal, and roughness, 1024 pixels | Charlotte Baglioni | [Poly Haven](https://polyhaven.com/a/leafy_grass) | CC0 | Tinted |
| `downloads/surfaces/gravel_*.jpg` | Gravel Stones: the ballast under the rails. Color, normal, and roughness, 1024 pixels | Amal Kumar | [Poly Haven](https://polyhaven.com/a/gravel_stones) | CC0 | Made gray |
| `downloads/surfaces/oak_*.jpg` | Oak Veneer 01: the pieces of track, the tray, and the frames of the cells. Color, normal, and roughness, 1024 pixels | Jenelle van Heerden | [Poly Haven](https://polyhaven.com/a/oak_veneer_01) | CC0 | Tinted, and once more dark |
| `downloads/surfaces/window_color.jpg` | Immenstädter Horn: a photo of a meadow with firs, taken all around from one place. It is the view from the window. 8192 x 4096 pixels | Andreas Mischok | [Poly Haven](https://polyhaven.com/a/immenstadter_horn) | CC0 | A third of it is cut out, made smaller, blurred a little, and given more contrast and less red |
| `downloads/props/wooden_display_shelves_01` | Wooden Display Shelves 01 | James Ray Cock | [Poly Haven](https://polyhaven.com/a/wooden_display_shelves_01) | CC0 | None |
| `downloads/props/book_encyclopedia_set_01` | Book Encyclopedia Set 01 | John Malcolm | [Poly Haven](https://polyhaven.com/a/book_encyclopedia_set_01) | CC0 | None |
| `downloads/props/potted_plant_02` | Potted Plant 02 | Rico Cilliers | [Poly Haven](https://polyhaven.com/a/potted_plant_02) | CC0 | None |
| `downloads/props/potted_plant_04` | Potted Plant 04 | James Ray Cock | [Poly Haven](https://polyhaven.com/a/potted_plant_04) | CC0 | None |
| `downloads/props/alarm_clock_01` | Alarm Clock 01 | James Ray Cock and Yann Kervran | [Poly Haven](https://polyhaven.com/a/alarm_clock_01) | CC0 | None |
| `downloads/props/standing_picture_frame_01` | Standing Picture Frame 01 | James Ray Cock | [Poly Haven](https://polyhaven.com/a/standing_picture_frame_01) | CC0 | None |
| `downloads/props/rubber_duck_toy` | Rubber Duck Toy | Plat251 | [Poly Haven](https://polyhaven.com/a/rubber_duck_toy) | CC0 | None |
| `downloads/props/spray_paint_bottles` | Spray Paint Bottles. The name "Paint Haven" on the cans is part of the model | James Ray Cock | [Poly Haven](https://polyhaven.com/a/spray_paint_bottles) | CC0 | None |
| `downloads/props/GreenChair_01` | Green Chair 01 | Kirill Sannikov | [Poly Haven](https://polyhaven.com/a/GreenChair_01) | CC0 | None |
| `downloads/props/desk_lamp_arm_01` | Desk Lamp Arm 01 | Yann Kervran and Kuutti Siitonen | [Poly Haven](https://polyhaven.com/a/desk_lamp_arm_01) | CC0 | None |
| `downloads/props/pliers` | Pliers | PierreB3D | [Poly Haven](https://polyhaven.com/a/pliers) | CC0 | None |
| `downloads/props/screwdrivers_02` | Screwdrivers 02 | BKS | [Poly Haven](https://polyhaven.com/a/screwdrivers_02) | CC0 | None |
| `ibl.ktx`, inside the MuJoCo package | The light of the surroundings | The authors of MuJoCo. The package does not say where the picture was taken | The Python package `mujoco` 4.2.0 | Apache-2.0, as the package | Dimmed. It is not copied into this folder |
| The font inside the Pillow package | Aileron Regular: the letters on the signs and on the videos | Sora Sagano | [Dot Colon](https://dotcolon.net/fonts/aileron), in the Python package `pillow` | CC0, as that page says | None. It is not copied into this folder |
| `results/rounds` | Recordings of our own trials | This task | `env/recording.py` | Apache-2.0 | |

**How to get them.** `python env/get_robot.py`, in this folder, downloads 36 files, 34 MB, from that fixed commit without an account, and compares each one with `env/robots.sha256`. `python look/get_assets.py` downloads the surfaces, the photo, and the things, 43 MB, and compares them with the checksums in `look/assets.json`. Only pictures need those.
