# Assets

Everything in the scene that was not made by code in this folder. Nothing comes from the game. The hall, the crates, and the base of the robot are boxes built in `env/scene.py`. `env/look.py` draws the finished shapes over them, and the lamps.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/franka_emika_panda` | Model of the Franka Emika Panda arm and hand, with its meshes | Google DeepMind, from the description files of Franka Emika | [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda), version 75baad4 | Apache-2.0, in `LICENSE` beside the model | The files are not changed. While it loads the model, `env/scene.py` puts the arm on a wheeled base, gives the finger pads a friction of 2.0 and a stiffer contact, and raises the stiffness of the finger motor from 100 to 2400 N/m. Its limit of 100 N stays |
| `textures/floor_color.png`, `textures/floor_normal.png`, `textures/floor_orm.png` | Worn concrete of the floor | Dimitrios Savva, Rico Cilliers | [Poly Haven](https://polyhaven.com/a/concrete_floor_worn_001), `concrete_floor_worn_001`, 1K, taken 2027-01-01 | [CC0](https://polyhaven.com/license) | Color reduced to 256 colors, relief and roughness made smaller, saved as PNG |
| `textures/brick_color.png`, `textures/brick_normal.png`, `textures/brick_orm.png` | Brick of the walls | Rob Tuytel | [Poly Haven](https://polyhaven.com/a/factory_brick), `factory_brick`, 1K, taken 2027-01-01 | [CC0](https://polyhaven.com/license) | Color reduced to 256 colors, saved as PNG |
| `textures/coping_color.png`, `textures/coping_normal.png`, `textures/coping_orm.png` | Concrete slabs on the walls | Dario Barresi, Charlotte Baglioni | [Poly Haven](https://polyhaven.com/a/concrete_wall_008), `concrete_wall_008`, 1K, taken 2027-01-01 | [CC0](https://polyhaven.com/license) | Made smaller, color reduced to 256 colors, saved as PNG |
| `textures/planks_color.png`, `textures/planks_normal.png`, `textures/planks_orm.png` | Planks of the crate | Charlotte Baglioni | [Poly Haven](https://polyhaven.com/a/hinoki_planks), `hinoki_planks`, 1K, taken 2027-01-01 | [CC0](https://polyhaven.com/license) | Color reduced to 256 colors, relief and roughness made smaller, saved as PNG |
| `textures/board_color.png`, `textures/board_normal.png`, `textures/board_orm.png` | Boards of the crate | Rob Tuytel | [Poly Haven](https://polyhaven.com/a/plywood), `plywood`, 1K, taken 2027-01-01 | [CC0](https://polyhaven.com/license) | Made smaller, color reduced to 256 colors, saved as PNG |
| `textures/steel_normal.png`, `textures/steel_orm.png` | Relief and roughness of all steel | Rob Tuytel | [Poly Haven](https://polyhaven.com/a/blue_metal_plate), `blue_metal_plate`, 1K, taken 2027-01-01 | [CC0](https://polyhaven.com/license) | Made smaller, saved as PNG |
| `textures/yellow_color.png`, `textures/green_color.png` | Chipped paint | This task | Drawn by `tools/get_textures.py` | As this repository | |
| `results/win.mp4`, `results/lose.mp4` | Videos of two trials of the table | This task | Drawn with MuJoCo from the recorded poses, by `tools/video.py` | As this repository | |

**How to get them.** `python env/get_robot.py`, started in the folder of the task, downloads the 69 files of the arm (33 MB) at this version into `downloads/` and compares them with a checksum.
`python tools/get_textures.py` makes the pictures in `textures/` again. They are in the repository (8.7 MB, the largest 2.1 MB), so nobody needs it to run the task.
