# Assets and provenance

ZSHYC created the original environment, controls, tests, interface, camera work and evaluation tools. Original work is available under the [repository license](../../LICENSE). No game files, sprites, textures, sound, footage, player likenesses or game models are included.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/` | Timber hall, hearth, iron grate and hooks, fire bed, bellows, provisions, platter and deforming cuts | ZSHYC | [Scene](env/workshop.py) and [detectors](env/detect.py) | Apache-2.0 | Procedural geometry in metres, separate contact shapes and original materials |
| `downloads/ufactory_xarm7/` | UFACTORY xArm7 MJCF, meshes, labels and upstream license | UFACTORY and Menagerie contributors | [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/ufactory_xarm7) | [BSD-3-Clause](https://github.com/google-deepmind/mujoco_menagerie/blob/75baad4273c9baa79bbafd158a96098831a96b3a/ufactory_xarm7/LICENSE) | Applied in memory only. Mount on a rigid pedestal. Add virtual cameras and tune gripper compliance, force limits and pads. See [adapter](env/pipeline/hardware.py) |
| `downloads/` | Wood, bark, leather, plate and masonry maps | Rob Tuytel | [Medieval Wood](https://polyhaven.com/a/medieval_wood), [Rough Wood](https://polyhaven.com/a/rough_wood), [Bark Brown 02](https://polyhaven.com/a/bark_brown_02), [Brown Leather](https://polyhaven.com/a/brown_leather), [Metal Plate](https://polyhaven.com/a/metal_plate), [Rock Wall 02](https://polyhaven.com/a/rock_wall_02) | [CC0](https://polyhaven.com/license) | UVs, tint, selected normal and roughness maps |
| `downloads/` | Rock, floor and weathered metal | Amal Kumar | [Dark Rock](https://polyhaven.com/a/dark_rock), [Monastery Stone Floor](https://polyhaven.com/a/monastery_stone_floor), [Rusty Metal 03](https://polyhaven.com/a/rusty_metal_03) | [CC0](https://polyhaven.com/license) | Material scale, color, roughness and normal maps |
| `downloads/` | Wood grain | Dimitrios Savva and Rico Cilliers | [Wood Table Worn](https://polyhaven.com/a/wood_table_worn) | [CC0](https://polyhaven.com/license) | UVs, tint, normal and roughness |
| `downloads/` | Environmental backdrop | Greg Zaal | [Misty Pines](https://polyhaven.com/a/misty_pines) | [CC0](https://polyhaven.com/license) | Dynamic range compressed and tinted for distant scenery |
| `evidence/` | Seed 0 simulator pictures and camera metadata | ZSHYC | [Capture script](video/make.py) | Apache-2.0 for original captures, model credits above | JPEG encoding from the sensor or an inspection camera |
| `recordings/` | 20 Hz trial states and event lists | ZSHYC | [Public data](https://github.com/ZSHYC/Game2Sim/tree/b79c758a067041943b4cab4b73e98843b7da91db/recordings/xarm) | Apache-2.0 for original work | Numeric channels compressed in NPZ, no model meshes |
| `video/` | Pairview and the task-specific camera and scoring overlays | ZSHYC | [Video tools](video/) and [output files](https://github.com/ZSHYC/Game2Sim/tree/b79c758a067041943b4cab4b73e98843b7da91db/movies) | Apache-2.0 for original work | Silent H.264, aligned inset, speed changes, frame sheets and measurements |

## Fetch and check

Run `python fetch_assets.py --robot-only` here for physics, or `python fetch_assets.py` to include all 29 visual files. [Robot manifest](env/robots.json) pins the exact revision, individual paths and hashes for each supported model. Only the selected model is fetched. [Surface manifest](env/materials.json) pins the exact public file URLs and SHA-256 digests. Changed bytes stop the download. The local cache stays outside version control. The downloader retains the applicable model license in that cache.

Use `python fetch_recordings.py` for [the recording manifest](results/recordings.sha256). The archive includes the videos, sample sheets, source tick indexes and hashes. No third-party meshes, fonts, encoder binaries or asset packs are bundled. The drawings use local [DejaVu](https://dejavu-fonts.github.io/License.html) fonts. Image processing and encoding dependencies are listed in [visuals.txt](env/visuals.txt) and [requirements.txt](video/requirements.txt).

## UFACTORY notice

```text
Copyright (c) 2018, UFACTORY Inc.

All rights reserved.

Redistribution and use in source and binary forms, with or without modification,
are permitted provided that the following conditions are met:

    * Redistributions of source code must retain the above copyright notice,
      this list of conditions and the following disclaimer.
    * Redistributions in binary form must reproduce the above copyright notice,
      this list of conditions and the following disclaimer in the documentation
      and/or other materials provided with the distribution.
    * Neither the name of the copyright holder nor the names of its contributors
      may be used to endorse or promote products derived from this software
      without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
"AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR
CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,
EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO,
PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR
PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF
LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING
NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```
