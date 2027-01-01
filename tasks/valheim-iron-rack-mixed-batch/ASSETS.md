# Cooking station assets

The hearth, ironwork, cooking grate, cuts, tableware, furnishings and lighting are original procedural models in `env/`. Their geometry is generated locally. All external files live under `downloads/`.

| Asset | Source and credit | Terms |
| --- | --- | --- |
| Stretch 3 MJCF, meshes and labels | Hello Robot, [MuJoCo Menagerie, revision 71f066ad](https://github.com/google-deepmind/mujoco_menagerie/tree/71f066ad0be9cd271f7ed58c030243ef157af9f4/hello_robot_stretch_3) | [Apache 2.0](https://github.com/google-deepmind/mujoco_menagerie/blob/71f066ad0be9cd271f7ed58c030243ef157af9f4/hello_robot_stretch_3/LICENSE) |
| Wood and bark | Rob Tuytel, [Medieval Wood](https://polyhaven.com/a/medieval_wood), [Rough Wood](https://polyhaven.com/a/rough_wood), [Bark Brown 02](https://polyhaven.com/a/bark_brown_02) | [CC0](https://polyhaven.com/license) |
| Hearth, floor and metal | Amal Kumar, [Dark Rock](https://polyhaven.com/a/dark_rock), [Monastery Stone Floor](https://polyhaven.com/a/monastery_stone_floor), [Rusty Metal 03](https://polyhaven.com/a/rusty_metal_03) | [CC0](https://polyhaven.com/license) |
| Cutting board | Dimitrios Savva and Rico Cilliers, [Wood Table Worn](https://polyhaven.com/a/wood_table_worn) | [CC0](https://polyhaven.com/license) |
| Environment light | Greg Zaal, [Misty Pines](https://polyhaven.com/a/misty_pines) | [CC0](https://polyhaven.com/license) |

Run `python fetch_assets.py` in this folder to retrieve the robot and scans. The renderer uses the 2K diffuse, roughness and normal maps with material tints and a cool 4K sky. The controller uses the upstream articulated robot, joint limits, fingertip contacts and model cameras. The robot's initial joint configuration and world position are set for the prep station.
