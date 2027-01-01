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

## Local and published files

| File or folder | Contents | License |
|---|---|---|
| `env/` | Procedural hearth and room, rigid-body wrappers, camera export and Cycles scene | Apache-2.0 for original work |
| `downloads/` | Model from Menagerie and optional Poly Haven scans listed above. These stay local. Supply Blender separately. | Upstream terms above. [Blender](https://www.blender.org/about/license/) runs as a separate application. |
| `evidence/`, `preview/` | Original offline RGB renders of recorded simulator states and local render cache | Apache-2.0 for the original renders. Upstream model and surface credits above apply. |
| `recordings/` | [Fixed recording archive](https://github.com/ZSHYC/Game2Sim/tree/d29a2e85dc4ce0a5f96d55a5f74ba0c78ab88404/recordings/valheim-iron-rack-mixed-batch) of simulation data with SHA-256 checksums | Apache-2.0 |
| Win and loss videos | [Published MP4 files and decoded contact sheets](https://github.com/ZSHYC/Game2Sim/tree/e4f682e7481b8b0e696afa351d97581efad27376/recordings/valheim-iron-rack-mixed-batch) from the seed 0 recordings and original procedural scenes | Apache-2.0 for original footage. Model and material credits above apply. |

For physics alone, `python fetch_assets.py --robot-only` downloads the pinned model and verifies every file against `robot.sha256.json`. The full command checks 22 further files against the URLs and SHA-256 digests in `materials.json`. This includes the environment light. Blender 4.5.3 and downloaded assets are excluded from this pull request.

## Evidence tools

`fetch_recordings.py` retrieves only the public gzip files listed in `results/recordings.sha256`. They are stored in `downloads/trials/` to keep locally generated traces separate. The original recording and video scripts are released under Apache-2.0. The optional renderer uses locally installed [DejaVu fonts](https://dejavu-fonts.github.io/License.html), [Blender](https://www.blender.org/about/license/) and [FFmpeg](https://ffmpeg.org/legal.html). No fonts, executables, game images, audio or game models are bundled.
