# Assets

The code in `env/scene.py` builds the desk, the drawer, the papers, and the stamps from boxes. The code in `look/` makes the shapes of the booth that the pictures show, and prints the papers. Nothing comes from the game: no picture, sound, map, character, name of a country, or text, and no shape follows its artwork. The files of other people are the robot, scanned surfaces, props, and one picture of a sky.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/franka_emika_panda/` | The model of the Franka Emika Panda with its hand | Franka Emika GmbH, and the authors of MuJoCo Menagerie | [MuJoCo Menagerie, `franka_emika_panda`, commit 77fad60](https://github.com/google-deepmind/mujoco_menagerie/tree/77fad6025a4c754fafd0ae5954c43881f74e1cf7/franka_emika_panda) | Apache 2.0, in `downloads/franka_emika_panda/LICENSE` | The files stay as they are. `env/scene.py` changes the loaded model: a camera and its case at the hand, a stronger grip, more friction at the fingertips, and an arm without weight |
| `downloads/polyhaven/surfaces/wall_*.jpg` | Painted Plaster Wall, used for the walls and the ceiling | Amal Kumar | [Poly Haven](https://polyhaven.com/a/painted_plaster_wall) | CC0 | Tinted |
| `downloads/polyhaven/surfaces/desk_*.jpg` | Wood Table Worn, used for the desk and the wooden rails | Dimitrios Savva and Rico Cilliers | [Poly Haven](https://polyhaven.com/a/wood_table_worn) | CC0 | Tinted |
| `downloads/polyhaven/surfaces/floor_*.jpg` | Linoleum Brown, used for the floor of the booth | Rob Tuytel | [Poly Haven](https://polyhaven.com/a/linoleum_brown) | CC0 | Tinted |
| `downloads/polyhaven/surfaces/ground_*.jpg` | Asphalt Snow, used for the road outside | eye-candy.xyz | [Poly Haven](https://polyhaven.com/a/asphalt_snow) | CC0 | Tinted |
| `downloads/polyhaven/surfaces/concrete_*.jpg` | Concrete Wall 006, used for the wall outside | Charlotte Baglioni and Dario Barresi | [Poly Haven](https://polyhaven.com/a/concrete_wall_006) | CC0 | Tinted |
| `downloads/polyhaven/surfaces/metal_*.jpg` | Green Metal Rust, used for the frame of the window, the case of the stamps, and the post of the barrier | Rob Tuytel | [Poly Haven](https://polyhaven.com/a/green_metal_rust) | CC0 | Tinted |
| `downloads/polyhaven/surfaces/leather_*.jpg` | Brown Leather, used for the mat on the desk and the covers of the passports | Rob Tuytel | [Poly Haven](https://polyhaven.com/a/brown_leather) | CC0 | Tinted |
| `downloads/polyhaven/surfaces/snow_*.jpg` | Snow 02, used for the snow | Rob Tuytel | [Poly Haven](https://polyhaven.com/a/snow_02) | CC0 | Tinted |
| `downloads/polyhaven/lamp/` | Desk Lamp Arm 01, on the desk | Kuutti Siitonen and Yann Kervran | [Poly Haven](https://polyhaven.com/a/desk_lamp_arm_01) | CC0 | The files stay as they are. `look/booth.py` chooses size and place |
| `downloads/polyhaven/clock/` | Wall Clock, on the wall | PierreB3D | [Poly Haven](https://polyhaven.com/a/wall_clock) | CC0 | The files stay as they are. `look/booth.py` chooses size and place |
| `downloads/polyhaven/binders/` | Binder Notebook, on the desk, the closed one | DaDrood | [Poly Haven](https://polyhaven.com/a/binder_notebook) | CC0 | The files stay as they are. `look/booth.py` chooses size and place |
| `downloads/polyhaven/pens/` | Stationery Supplies, the cup on the desk | Mateusz Sadek | [Poly Haven](https://polyhaven.com/a/stationery_supplies) | CC0 | The files stay as they are. `look/booth.py` chooses size and place |
| `downloads/polyhaven/barrier/` | Concrete Road Barrier, outside | Amal Kumar | [Poly Haven](https://polyhaven.com/a/concrete_road_barrier) | CC0 | The files stay as they are. `look/booth.py` chooses size and place |
| `downloads/polyhaven/streetlamp/` | Street Lamp 01, outside | Josh Dean | [Poly Haven](https://polyhaven.com/a/street_lamp_01) | CC0 | The files stay as they are. `look/booth.py` chooses size and place |
| `downloads/polyhaven/tube/` | Mounted Fluorescent Lights, under the ceiling, one of seven | Ulan Cabanilla | [Poly Haven](https://polyhaven.com/a/mounted_fluorescent_lights) | CC0 | The files stay as they are. `look/booth.py` chooses size and place |
| `downloads/polyhaven/thermos/` | Plastic Thermos, on the desk | PierreB3D | [Poly Haven](https://polyhaven.com/a/plastic_thermos) | CC0 | The files stay as they are. `look/booth.py` chooses size and place |
| `downloads/polyhaven/shelves/` | Steel Frame Shelves 01, at the wall | James Ray Cock | [Poly Haven](https://polyhaven.com/a/steel_frame_shelves_01) | CC0 | The files stay as they are. `look/booth.py` chooses size and place |
| `downloads/polyhaven/carton/` | Cardboard Box 01, on the shelves | Rahul Chaudhary | [Poly Haven](https://polyhaven.com/a/cardboard_box_01) | CC0 | The files stay as they are. `look/booth.py` chooses size and place |
| `downloads/polyhaven/camera/` | Security Camera 01, below the ceiling, where the camera `desk` is | Alexander Otterbeck and Yann Kervran | [Poly Haven](https://polyhaven.com/a/security_camera_01) | CC0 | The files stay as they are. `look/booth.py` chooses size and place |
| `downloads/polyhaven/fuses/` | Power Box 01, on the wall | Rico Cilliers and Yann Kervran | [Poly Haven](https://polyhaven.com/a/power_box_01) | CC0 | The files stay as they are. `look/booth.py` chooses size and place |
| `ibl.ktx`, inside the MuJoCo package | The light of the sky | The authors of MuJoCo. The package does not say where the picture was taken | The Python package `mujoco` 4.2.0, folder `assets` | Apache 2.0, as the package | None. It is not copied into this folder |
| `results/rounds/` | Recordings of our own trials of the table | This task | `env/recording.py` | Apache 2.0 | |
| `results/first_rounds/` | Recordings of our own single rounds on seeds 1 to 3, before the table, and two small tables about them | This task | `env/recording.py`, and `table.py` in that folder | Apache 2.0 | |

**How to get them.** `python env/get_robot.py`, in this folder, downloads 69 files, 34 MB, from that fixed commit without an account. It compares each one with `env/robot.sha256` and keeps nothing that differs. `python look/get_assets.py` downloads the surfaces and props, 42 MB, and compares them with the checksums in `look/assets.json`. Only pictures need them.
