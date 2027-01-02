# Assets

The arm is a model of a real robot, and the surfaces and plants are scans, see the table. Everything else is made by code in this folder: the plain shapes of the farm and the base of the robot in `env/world.py`, what is seen of the robot and the pump in `env/look.py`, and the farmhouse, the shipping bin, the fence, the pond, the pump, and the parsnips in `env/real.py`. No file, texture, sound, or model of the game is used, and no artwork of it was rebuilt.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/panda` | The Franka Panda arm with its gripper | Franka Robotics, Google DeepMind | [MuJoCo Menagerie, version fb36886](https://github.com/google-deepmind/mujoco_menagerie/tree/fb36886b3023db08c198264e1e9956ab202c3e3b/franka_emika_panda) | Apache-2.0, see `env/panda/LICENSE` | Drawn meshes packed by `pilot/pack_panda.py`, shapes unchanged. `env/arm.py` puts it on our base, replaces the finger tips, and uses its own motor for each finger |
| `env/scenery` | Scans of surfaces, plants, and things of a farm, one line for each below | Poly Haven | [polyhaven.com](https://polyhaven.com/license) | CC0 | Packed by `pilot/pack_scenery.py` |
| `downloads/` | Videos of this task, a win, a loss, and all 64 trials side by side, and the recordings of the 64 trials. No trial needs them | Made with `pilot/demo.py` and `env/record.py` | [Hugging Face, version v3](https://huggingface.co/datasets/Lucas12122002/stardew-valley-field/tree/v3) | Apache-2.0 | None |

## The scans in `env/scenery`

All from Poly Haven under CC0, downloaded on 1 January 2027. The file names begin with the name of the scan, and the sky is `sky.jpg`.

| Name | What it is | Made by | Changes |
|---|---|---|---|
| [dandelion_01](https://polyhaven.com/a/dandelion_01) | Model: Dandelion 01 | Rob Tuytel, Rico Cilliers | Empty parts of the picture cut away. Pictures at 1024 x 1024 |
| [farm_field](https://polyhaven.com/a/farm_field) | The sky and its light: Farm Field | Dimitrios Savva, Jarod Guest | Packed into six squares, brightness limited |
| [farm_soil](https://polyhaven.com/a/farm_soil) | Surface: Farm Soil | Amal Kumar | Pictures at 1024 x 1024 |
| [grass_medium_01](https://polyhaven.com/a/grass_medium_01) | Model: Grass Medium 01 | Rob Tuytel, Rico Cilliers | Empty parts of the picture cut away. Pictures at 1024 x 1024 |
| [grass_path_2](https://polyhaven.com/a/grass_path_2) | Surface: Grass Path 2 | Rob Tuytel | Pictures at 1024 x 1024 |
| [green_metal_rust](https://polyhaven.com/a/green_metal_rust) | Surface: Green Metal Rust | Rob Tuytel | Pictures at 1024 x 1024 |
| [island_tree_02](https://polyhaven.com/a/island_tree_02) | Model: Island Tree 02 | Rob Tuytel, Rico Cilliers | About a third of the leaves, each one larger. Pictures at 1024 x 1024 |
| [leafy_grass](https://polyhaven.com/a/leafy_grass) | Surface: Leafy Grass | Charlotte Baglioni | Pictures at 1024 x 1024 |
| [namaqualand_stones_01](https://polyhaven.com/a/namaqualand_stones_01) | Model: Namaqualand Stones 01 | Greg Zaal, Jenelle van Heerden | Shape unchanged. Pictures at 1024 x 1024 |
| [rustic_stone_wall](https://polyhaven.com/a/rustic_stone_wall) | Surface: Rustic Stone Wall | Dimitrios Savva | Pictures at 1024 x 1024 |
| [shrub_03](https://polyhaven.com/a/shrub_03) | Model: Shrub 03 | Rico Cilliers | Shape unchanged. Pictures at 1024 x 1024 |
| [shrub_04](https://polyhaven.com/a/shrub_04) | Model: Shrub 04 | Rico Cilliers | Shape unchanged. Pictures at 1024 x 1024 |
| [watering_can_metal_01](https://polyhaven.com/a/watering_can_metal_01) | Model: Watering Can Metal 01 | Charles Nderitu | Shape unchanged, with a wooden grip of our own on top |
| [weathered_planks](https://polyhaven.com/a/weathered_planks) | Surface: Weathered Planks | Dario Barresi, Dimitrios Savva | Pictures at 1024 x 1024 |
| [weed_plant_02](https://polyhaven.com/a/weed_plant_02) | Model: Weed Plant 02 | Rob Tuytel, Rico Cilliers | Empty parts of the picture cut away. Pictures at 1024 x 1024 |
| [wine_barrel_01](https://polyhaven.com/a/wine_barrel_01) | Model: Wine Barrel 01 | James Ray Cock | Shape unchanged. Pictures at 1024 x 1024 |
| [wooden_bucket_01](https://polyhaven.com/a/wooden_bucket_01) | Model: Wooden Bucket 01 | James Ray Cock | Shape unchanged. Pictures at 1024 x 1024 |
| [wooden_crate_01](https://polyhaven.com/a/wooden_crate_01) | Model: Wooden Crate 01 | James Ray Cock | Shape unchanged. Pictures at 1024 x 1024 |

**How to get them.** Everything that a trial needs is in this folder. The two videos and the recordings are on Hugging Face:

```bash
hf download Lucas12122002/stardew-valley-field --repo-type dataset --revision v3 --local-dir tasks/stardew-valley-field/downloads
```
