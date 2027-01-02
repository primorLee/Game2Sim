# Assets

Nothing is taken from the files of the game: no model, picture, sound, name of a character, or text, and no character, logo, or drawing of it was rebuilt. The kitchen follows the look and the arrangement of the one in the game, see [README.md](README.md), and every shape and surface in it is our own or a free scan. What the table does not list is made by code in this folder: the plain shapes in `env/world.py` and `env/layout.py`, and the stoves, the clocks, the pots, the prep tables, the fridges, the sinks, the tools, and the partition in `env/look.py` and `env/shapes.py`.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/tidybot` | The base of the Stanford TidyBot | Jimmy Wu and others, Google DeepMind | [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie), version 75baad4, folder `stanford_tidybot` | MIT, see `LICENSE-stanford_tidybot` | Only the base is used, without its arm and gripper. Other colors and gloss. The drives of the base have limits of 300 N and 120 Nm, where the published file has none |
| `env/ur5e` | The Universal Robots UR5e arm | ROS Industrial Consortium, Google DeepMind | MuJoCo Menagerie, folder `universal_robots_ur5e` | BSD-3-Clause, see `env/ur5e/LICENSE` | The shapes are packed as binary files by `pilot/pack_ur5e.py`, with the same corners, directions, and triangles. Everything else in the files is as published. `env/arm.py` changes the model when it is loaded: the arm carries its own weight, and the gripper is mounted on it |
| `env/2f85` | The Robotiq 2F-85 gripper | ROS-Industrial, Google DeepMind | MuJoCo Menagerie, folder `robotiq_2f85` | BSD-2-Clause, see `env/2f85/LICENSE` | The files are as published. A camera is added at the wrist |
| `env/scenery`, scans | Scans of surfaces and things of a kitchen, one line for each below | Poly Haven | [polyhaven.com](https://polyhaven.com/license) | CC0 | Packed by `pilot/pack_scenery.py` |
| `env/scenery`, surfaces | `steel`, `iron`, `red_enamel`, `dark_enamel`, `stove_top`, `fridge`, `drinks`, `mint`, `lilac`, `stone_floor`, `plaster`, `walnut`, `honey`, `cloth_plum`, `cloth_rose`, `towel`, and `crust` | Ours | `pilot/make_surfaces.py` | Apache-2.0 | Computed. `plaster`, `walnut`, `honey`, and `mint` use the grain of two scans, see below |
| `env/scenery`, prints | `poster_day` and `poster_dusk`, two views of a country estate, `poster_menu`, a menu, and `dial_face`, the face of the clocks | Ours | `pilot/make_posters.py` | Apache-2.0 | Drawn by code. The photos on the menu are pictures of the pots in this kitchen. The letters are the font that comes with Pillow |
| `downloads/` | The video of this robot, a win, and the recordings of its 64 trials. No trial needs them | Made with `pilot/demo.py` and `env/record.py` | [Hugging Face, version v2](https://huggingface.co/datasets/Lucas12122002/moles-world-kitchen/tree/v2), folder `ur5e` | Apache-2.0 | None |

## The scans in `env/scenery`

All from Poly Haven under CC0. The file names begin with the name of the scan, and the sky is `sky.jpg`. Pictures are 1024 x 1024. Two scans are not in the folder any more. They are only needed to make our own surfaces again.

| Name | What it is | Made by |
|---|---|---|
| [beige_wall_001](https://polyhaven.com/a/beige_wall_001) | Surface: plaster, the start of our `plaster`. Not in the folder | Dimitrios Savva, Rico Cilliers |
| [dining_chair_02](https://polyhaven.com/a/dining_chair_02) | Model: chair | James Ray Cock |
| [food_apple_01](https://polyhaven.com/a/food_apple_01) | Model: apple | Oliver Harries |
| [hanging_industrial_lamp](https://polyhaven.com/a/hanging_industrial_lamp) | Model: lamp | Kuutti Siitonen |
| [jug_01](https://polyhaven.com/a/jug_01) | Model: jug | Kuutti Siitonen |
| [long_white_tiles](https://polyhaven.com/a/long_white_tiles) | Surface: wall tiles | Jenelle van Heerden, Sergej Majboroda |
| [oak_veneer_01](https://polyhaven.com/a/oak_veneer_01) | Surface: oak, the start of our `walnut`, `honey`, and `mint`. Not in the folder | Jenelle van Heerden |
| [round_wooden_table_01](https://polyhaven.com/a/round_wooden_table_01) | Model: table | Ulan Cabanilla |
| [sweet_potato](https://polyhaven.com/a/sweet_potato) | Model: sweet potato | Jan Martens |
| [wall_clock](https://polyhaven.com/a/wall_clock) | Model: clock | PierreB3D |
| [warm_restaurant](https://polyhaven.com/a/warm_restaurant) | The light from outside | Greg Zaal, Jarod Guest |
| [wicker_basket_01](https://polyhaven.com/a/wicker_basket_01) | Model: basket | Kuutti Siitonen |
| [wood_table_001](https://polyhaven.com/a/wood_table_001) | Surface: table top | Dimitrios Savva, Rico Cilliers |
| [wooden_bowl_01](https://polyhaven.com/a/wooden_bowl_01) | Model: bowl | Oliver Harries |
| [wooden_cutting_board](https://polyhaven.com/a/wooden_cutting_board) | Model: cutting board | Kuutti Siitonen |
| [wooden_spoon](https://polyhaven.com/a/wooden_spoon) | Model: spoon | Ronnie Barter |
| [yellow_onion](https://polyhaven.com/a/yellow_onion) | Model: onion | Kuutti Siitonen |

**How to get them.** Nothing to download. Everything that a trial needs is in this folder. The videos and the recordings come with

```bash
hf download Lucas12122002/moles-world-kitchen --repo-type dataset --revision v2 --include "ur5e/*" --local-dir tasks/moles-world-kitchen-ur5e/downloads
```
