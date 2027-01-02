# Assets

The arm and the base are models of real robots, the zombies are people of MakeHuman, and the surfaces, trees, and things in the yard are scans, see the table. Everything else is made by code in this folder: the plain shapes of the yard and of the accessories of the robot in `env/world.py` and `env/robot.py`, what is seen of the robot in `env/look.py`, and the wall, the stakes, the house, the chest for the wood, the panels, the hammer, the flames, and the ground in `env/real.py`. How the zombies move is code in `env/horde.py`. No file, texture, sound, or model of the game is used, and no artwork or character of it was rebuilt.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/panda` | The Franka Panda arm with its gripper | Franka Robotics, Google DeepMind | [MuJoCo Menagerie, version fb36886](https://github.com/google-deepmind/mujoco_menagerie/tree/fb36886b3023db08c198264e1e9956ab202c3e3b/franka_emika_panda) | Apache-2.0, see `env/panda/LICENSE` | Drawn meshes packed by `pilot/pack_panda.py`, shapes unchanged. `env/arm.py` puts it on the base, replaces the finger tips, and uses its own motor for each finger |
| `env/omron` | The Omron LD-60 mobile base with its column | Omron, ARISE Initiative | [robosuite, version 5ce6643](https://github.com/ARISE-Initiative/robosuite/tree/5ce6643f3092639d08f7b0f90ed1c6a84f50552c/robosuite/models/assets/bases) | MIT, see `env/omron/LICENSE` | Drawn meshes packed by `pilot/pack_omron.py`, shapes unchanged. `env/robot.py` adds a rack, a holder, and a mast |
| `env/zombies` | Four people with clothes, shoes, hair, and teeth | MakeHuman team and community | [MakeHuman](https://github.com/makehumancommunity/makehuman) and its pack [makehuman_system_assets](https://files2.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip) | CC0 | Shaped by the targets of MakeHuman, weights joined to 15 bones, skin and cloth stained, by `pilot/pack_zombies.py` |
| `env/scenery` | Scans of surfaces, trees, and things of a yard, one line for each below | Poly Haven | [polyhaven.com](https://polyhaven.com/license) | CC0 | Downloaded by `pilot/fetch_scenery.py` and packed by `pilot/pack_scenery.py` |
| `downloads/` | Two videos of this task, a win and a loss, pictures, and the recordings of the 64 trials. No trial needs them, and git ignores the folder | Made with `pilot/demo.py` and `pilot/stills.py` | [Dataset, version v1](https://huggingface.co/datasets/Lucas12122002/7-days-to-die-wall-repair/tree/v1). Get it with `hf download Lucas12122002/7-days-to-die-wall-repair --repo-type dataset --revision v1 --local-dir tasks/7-days-to-die-wall-repair/downloads` | Apache-2.0 | None |

## The scans in `env/scenery`

All from Poly Haven under CC0, downloaded on 1 January 2027. The file names begin with the name of the scan, the trees are `fir_b`, `fir_c`, and `pine_b`, each for near and far, and the sky is `sky.jpg`.

| Name | What it is | Made by | Changes |
|---|---|---|---|
| [barrel_03](https://polyhaven.com/a/barrel_03) | Model: Barrel 03 | Serhii Khromov | Shape unchanged. Pictures at 1024 x 1024 |
| [barrel_stove](https://polyhaven.com/a/barrel_stove) | Model: Barrel Stove | MP | Shape unchanged. Pictures at 1024 x 1024 |
| [boulder_01](https://polyhaven.com/a/boulder_01) | Model: Boulder 01 | Rico Cilliers | Shape unchanged. Pictures at 1024 x 1024 |
| [covered_car](https://polyhaven.com/a/covered_car) | Model: Covered Car | MP | Shape unchanged. Pictures at 1024 x 1024 |
| [dead_tree_trunk_02](https://polyhaven.com/a/dead_tree_trunk_02) | Model: Dead Tree Trunk 02 | Jenelle van Heerden, Rico Cilliers | Shape unchanged. Pictures at 1024 x 1024 |
| [dirt](https://polyhaven.com/a/dirt) | Surface: Dirt | Charlotte Baglioni | Pictures at 1024 x 1024 |
| [fern_02](https://polyhaven.com/a/fern_02) | Model: Fern 02 | Rob Tuytel, Rico Cilliers | Shape unchanged. Pictures at 1024 x 1024 |
| [fir_tree_01](https://polyhaven.com/a/fir_tree_01) | Model: Fir Tree 01 | Rob Tuytel, Rico Cilliers | Two of its three trees. A share of the needles is kept, from 2 % to 45 %, and each one is larger. Trunks and far trees have a coarser skin. Needles are kept without normals |
| [forest_ground_04](https://polyhaven.com/a/forest_ground_04) | Surface: Forest Ground 04 | Rob Tuytel, Rico Cilliers | Pictures at 1024 x 1024 |
| [metal_jerrycan](https://polyhaven.com/a/metal_jerrycan) | Model: Metal Jerrycan | Sean Buckley | Shape unchanged. Pictures at 1024 x 1024 |
| [old_military_crate](https://polyhaven.com/a/old_military_crate) | Model: Old Military Crate | Jack Mavar | Shape unchanged. Pictures at 1024 x 1024 |
| [old_tyre](https://polyhaven.com/a/old_tyre) | Model: Old Tyre | MP | Shape unchanged. Pictures at 1024 x 1024 |
| [pine_bark](https://polyhaven.com/a/pine_bark) | Surface: Pine Bark | Dimitrios Savva | Pictures at 1024 x 1024 |
| [pine_tree_01](https://polyhaven.com/a/pine_tree_01) | Model: Pine Tree 01 | Rob Tuytel, Rico Cilliers | One of its three trees. 1 % to 5 % of the needles are kept, and each one is larger. Trunks and far trees have a coarser skin. Needles are kept without normals |
| [belfast_sunset_puresky](https://polyhaven.com/a/belfast_sunset_puresky) | The sky: Belfast Sunset (Pure Sky) | Dimitrios Savva, Greg Zaal, Jarod Guest | Packed into six squares, turned so that the glow is in the north-west, and its colors replaced by reds from dark to bright, which is our own choice for the evening of a Blood Moon |
| [rough_wood](https://polyhaven.com/a/rough_wood) | Surface: Rough Wood | Rob Tuytel | Pictures at 1024 x 1024 |
| [rusty_corrugated_iron](https://polyhaven.com/a/rusty_corrugated_iron) | Surface: Rusty Corrugated Iron | Charlotte Baglioni | Pictures at 1024 x 1024 |
| [rusty_metal_sheet](https://polyhaven.com/a/rusty_metal_sheet) | Surface: Rusty Metal Sheet | Amal Kumar | Pictures at 1024 x 1024 |
| [tree_stump_01](https://polyhaven.com/a/tree_stump_01) | Model: Tree Stump 01 | Rob Tuytel | Shape unchanged. Pictures at 1024 x 1024 |
| [weathered_brown_planks](https://polyhaven.com/a/weathered_brown_planks) | Surface: Weathered Brown Planks | Dimitrios Savva, Rico Cilliers | Pictures at 1024 x 1024 |
| [weathered_planks](https://polyhaven.com/a/weathered_planks) | Surface: Weathered Planks | Dario Barresi, Dimitrios Savva | Pictures at 1024 x 1024 |
| [wooden_crate_02](https://polyhaven.com/a/wooden_crate_02) | Model: Wooden Crate 02 | James Ray Cock, Jurita Burger | Shape unchanged. Pictures at 1024 x 1024 |
| [wooden_lantern_01](https://polyhaven.com/a/wooden_lantern_01) | Model: Wooden Lantern 01 | James Ray Cock | Shape unchanged, the panes of glass left out. Pictures at 1024 x 1024 |
| [worn_planks](https://polyhaven.com/a/worn_planks) | Surface: Worn Planks | Dimitrios Savva | Pictures at 1024 x 1024 |

**How to get them.** Everything that a trial or a picture needs is in this folder. `python -m pilot.fetch_scenery <folder>` downloads the scans again, about 1.5 GB because of the trees, and `python -m pilot.pack_scenery <folder>` packs them.
