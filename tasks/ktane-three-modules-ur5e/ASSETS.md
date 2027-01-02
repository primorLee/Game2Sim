# Assets

The code in `env/scene.py` and `look/` builds the bomb, its turntable, the cutters and their stand, the wires, the table, the room, and all digits, labels, and signs. Nothing comes from the game: no picture, sound, model, or text. The pages of the manual are rules, which we tell in our own words, and [RULES.md](RULES.md) names their source. The files of other people are the robot, five scanned surfaces, and 13 things that stand in the workshop. None of these things is part of the task, and the arm never comes near them.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/universal_robots_ur5e` | The model of the UR5e | ROS Industrial Consortium 2018, and the authors of MuJoCo Menagerie | [MuJoCo Menagerie, commit 77fad60](https://github.com/google-deepmind/mujoco_menagerie/tree/77fad6025a4c754fafd0ae5954c43881f74e1cf7/universal_robots_ur5e) | BSD-3-Clause, in `downloads/universal_robots_ur5e/LICENSE` | The files stay as they are. `env/arms.py` changes the loaded model: the stiffness, the damping, and the limits of the motors, a controller that holds the weight of the arm, and a camera beside the hand |
| `downloads/robotiq_2f85` | The model of the Robotiq 2F-85 gripper | ROS-Industrial 2013, and the authors of MuJoCo Menagerie | [MuJoCo Menagerie, commit 77fad60](https://github.com/google-deepmind/mujoco_menagerie/tree/77fad6025a4c754fafd0ae5954c43881f74e1cf7/robotiq_2f85) | BSD-2-Clause, in `downloads/robotiq_2f85/LICENSE` | The files stay as they are. `env/arms.py` changes the loaded model: the stiffness, the damping, and the limits of the motors, a controller that holds the weight of the arm, and a camera beside the hand |
| `downloads/surfaces` | Five scanned surfaces, named in the next five rows | see there | [Poly Haven](https://polyhaven.com) | [CC0](https://polyhaven.com/license) | see there |
| `downloads/surfaces/metal_*.jpg` | Green Metal Rust: the casing, the plates of the modules, and the legs of the table, with its color taken out. Color, normal, and roughness, 1024 pixels | Rob Tuytel | [Poly Haven](https://polyhaven.com/a/green_metal_rust) | CC0 | Tinted |
| `downloads/surfaces/wood_*.jpg` | Plywood: the top of the table and the stand of the cutters. Color, normal, and roughness, 1024 pixels | Rob Tuytel | [Poly Haven](https://polyhaven.com/a/plywood) | CC0 | Tinted |
| `downloads/surfaces/wall_*.jpg` | Painted Plaster Wall: the wall. Color, normal, and roughness, 1024 pixels | Amal Kumar | [Poly Haven](https://polyhaven.com/a/painted_plaster_wall) | CC0 | Tinted |
| `downloads/surfaces/floor_*.jpg` | Garage Floor: the floor. Color, normal, and roughness, 1024 pixels | Jenelle van Heerden | [Poly Haven](https://polyhaven.com/a/garage_floor) | CC0 | Tinted |
| `downloads/surfaces/leather_*.jpg` | Brown Leather: the mat. Color, normal, and roughness, 1024 pixels | Rob Tuytel | [Poly Haven](https://polyhaven.com/a/brown_leather) | CC0 | Tinted |
| `downloads/props/desk_lamp_arm_01` | Desk Lamp Arm 01 | Yann Kervran and Kuutti Siitonen | [Poly Haven](https://polyhaven.com/a/desk_lamp_arm_01) | CC0 | None |
| `downloads/props/retro_multimeter` | Retro Multimeter | elli moeller | [Poly Haven](https://polyhaven.com/a/retro_multimeter) | CC0 | None |
| `downloads/props/screwdrivers_02` | Screwdrivers 02 | BKS | [Poly Haven](https://polyhaven.com/a/screwdrivers_02) | CC0 | None |
| `downloads/props/pliers` | Pliers | PierreB3D | [Poly Haven](https://polyhaven.com/a/pliers) | CC0 | None |
| `downloads/props/worn_metal_rack` | Worn Metal Rack | Luca B | [Poly Haven](https://polyhaven.com/a/worn_metal_rack) | CC0 | None |
| `downloads/props/vintage_radio_transceiver` | Vintage Radio Transceiver | Mateusz Sadek | [Poly Haven](https://polyhaven.com/a/vintage_radio_transceiver) | CC0 | None |
| `downloads/props/measuring_tape_01` | Measuring Tape 01 | Kuutti Siitonen | [Poly Haven](https://polyhaven.com/a/measuring_tape_01) | CC0 | None |
| `downloads/props/wall_clock` | Wall Clock | PierreB3D | [Poly Haven](https://polyhaven.com/a/wall_clock) | CC0 | None |
| `downloads/props/ammo_box` | Ammo Box | DanKit | [Poly Haven](https://polyhaven.com/a/ammo_box) | CC0 | None |
| `downloads/props/metal_toolbox` | Metal Toolbox | Mateusz Sadek | [Poly Haven](https://polyhaven.com/a/metal_toolbox) | CC0 | None |
| `downloads/props/metal_tool_chest` | Metal Tool Chest | Yann Kervran and John Hutcheson | [Poly Haven](https://polyhaven.com/a/metal_tool_chest) | CC0 | None |
| `downloads/props/mounted_fluorescent_lights` | Mounted Fluorescent Lights | Ulan Cabanilla | [Poly Haven](https://polyhaven.com/a/mounted_fluorescent_lights) | CC0 | None |
| `downloads/props/plastic_crate_01` | Plastic Crate 01 | PierreB3D | [Poly Haven](https://polyhaven.com/a/plastic_crate_01) | CC0 | None |
| `ibl.ktx`, inside the MuJoCo package | The light of the surroundings | The authors of MuJoCo. The package does not say where the picture was taken | The Python package `mujoco` 4.2.0 | Apache-2.0, as the package | Dimmed. It is not copied into this folder |
| The font inside the Pillow package | Aileron Regular: the letters on the signs and on the videos | Sora Sagano | [Dot Colon](https://dotcolon.net/fonts/aileron), in the Python package `pillow` | CC0, as that page says | None. It is not copied into this folder |
| `results/rounds` | Recordings of our own trials | This task | `env/recording.py` | Apache-2.0 | |

**How to get them.** `python env/get_robot.py`, in this folder, downloads the robot from that fixed commit without an account, and compares each file with `env/robots.sha256`. `python look/get_assets.py` downloads the surfaces and the things, 41 MB, and compares them with the checksums in `look/assets.json`. Only pictures need those.
