# Smithy assets

The workshop, ingots, forge, bench, tools, furnishings and lighting are original procedural models in `env/`. Their geometry is generated locally. All external files live under `downloads/`.

| Asset | Source and credit | Terms |
| --- | --- | --- |
| Stretch 3 MJCF, meshes and labels | Hello Robot, [MuJoCo Menagerie, revision 71f066ad](https://github.com/google-deepmind/mujoco_menagerie/tree/71f066ad0be9cd271f7ed58c030243ef157af9f4/hello_robot_stretch_3) | [Apache 2.0](https://github.com/google-deepmind/mujoco_menagerie/blob/71f066ad0be9cd271f7ed58c030243ef157af9f4/hello_robot_stretch_3/LICENSE) |
| Wood and bark | Rob Tuytel, [Medieval Wood](https://polyhaven.com/a/medieval_wood), [Rough Wood](https://polyhaven.com/a/rough_wood), [Bark Brown 02](https://polyhaven.com/a/bark_brown_02) | [CC0](https://polyhaven.com/license) |
| Hearth, floor and metal | Amal Kumar, [Dark Rock](https://polyhaven.com/a/dark_rock), [Monastery Stone Floor](https://polyhaven.com/a/monastery_stone_floor), [Rusty Metal 03](https://polyhaven.com/a/rusty_metal_03) | [CC0](https://polyhaven.com/license) |
| Woodwork | Dimitrios Savva and Rico Cilliers, [Wood Table Worn](https://polyhaven.com/a/wood_table_worn) | [CC0](https://polyhaven.com/license) |
| Environment light | Greg Zaal, [Misty Pines](https://polyhaven.com/a/misty_pines) | [CC0](https://polyhaven.com/license) |

Run `python fetch_assets.py` in this folder to retrieve the robot and scans. The renderer uses the 2K diffuse, roughness and normal maps with material tints and a cool 4K sky. The controller uses the upstream articulated robot, joint limits, fingertip contacts and model cameras. The initial robot configuration and world position are set for the smithy.

## Local and published files

| File or folder | Contents | License |
|---|---|---|
| `env/` | Procedural workshop, ore trays, billets, ingots, chest and anvil. The script also creates the physical scene and cameras. | Apache-2.0 for original work |
| `downloads/` | Stretch 3 model and optional Poly Haven surfaces, all excluded from git. Install Blender separately. | Upstream terms above. [Blender](https://www.blender.org/about/license/) runs as a separate application. |
| `evidence/`, `preview/` | Original views rendered from simulator states and a local geometry cache | Apache-2.0 for original renders with model and surface credits above |
| `recordings/` | [Fixed recording archive](https://github.com/ZSHYC/Game2Sim/tree/f48f388a8b1e6a3b1c35511b5517d4ea869253fa/recordings/terraria-chest-and-anvil) with SHA-256 checksums | Apache-2.0 for original work |
| Win and loss videos | [Published MP4 files and decoded contact sheets](https://github.com/ZSHYC/Game2Sim/tree/00756c890cddfe10cbff0d6586e4e07ac3683130/recordings/terraria-chest-and-anvil) from the seed 0 recordings and original procedural scenes | Apache-2.0 for original footage. Model and material credits above apply. |

`python fetch_assets.py --robot-only` downloads the version of Stretch used for physics. The full command adds 22 files for the scene materials. The downloader checks both new and cached bytes against `robot.sha256.json` and `materials.json`. No game assets are redistributed.

## Evidence tools

`fetch_recordings.py` retrieves only the public gzip files listed in `results/recordings.sha256`. They are stored in `downloads/trials/` to keep locally generated traces separate. The original recording and video scripts are released under Apache-2.0. The optional renderer uses locally installed [DejaVu fonts](https://dejavu-fonts.github.io/License.html), [Blender](https://www.blender.org/about/license/) and [FFmpeg](https://ffmpeg.org/legal.html). No fonts, executables, game images, audio or game models are bundled.
