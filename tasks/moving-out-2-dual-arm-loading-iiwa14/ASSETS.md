# Assets

## Get the robot

Run this command in the task folder before the first reset.

```bash
python fetch_models.py
```

[The downloader](fetch_models.py) uses the Python standard library and public HTTPS.
The common hand and base XML template come from [panda.sha256](panda.sha256) from MuJoCo Menagerie
commit [`0b8773ab17a2472e819ac366cd9f73d4df352435`][panda]. The 69 files total 34,317,272 bytes.
The additional 15 files are listed in [iiwa14.sha256](iiwa14.sha256) at that same revision. Only the gripper assembly and relevant defaults of the Panda are retained.
No account, API key or Git checkout of Menagerie is needed.

The script verifies each SHA-256 digest, keeps matching local files and replaces
missing or damaged files only after verification. It checks the mesh list against
each robot XML. The cache lives under `downloads/` relative to the
script. To work offline, copy the complete verified folder to that same location
and rerun the command. Git ignores the cache.

## Provenance

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/franka_emika_panda/panda.xml` | Robot and gripper MJCF | MuJoCo Menagerie contributors, derived from Franka Emika's URDF | [Pinned model][panda] | [Apache-2.0][license] | Original file kept intact. The simulator builds two instances in memory and adjusts the base poses, gripper servo and pad contact parameters. |
| `downloads/franka_emika_panda/assets` | 67 collision and visual meshes in STL and OBJ format | MuJoCo Menagerie contributors, from Franka Emika meshes | [Model conversion notes][notes] and [file list](panda.sha256) | [Apache-2.0][license] | Unchanged. Both arms share the meshes. |
| `downloads/franka_emika_panda/LICENSE` | Model license text | MuJoCo Menagerie contributors | [Upstream file][license] | Apache-2.0 | Unchanged |
| `downloads/kuka_iiwa_14/` | KUKA LBR iiwa 14 R820 arm MJCF, meshes and license | MuJoCo Menagerie contributors | [Pinned model](https://github.com/google-deepmind/mujoco_menagerie/tree/0b8773ab17a2472e819ac366cd9f73d4df352435/kuka_iiwa_14) and [manifest](iiwa14.sha256) | [BSD-3-Clause](https://github.com/google-deepmind/mujoco_menagerie/blob/0b8773ab17a2472e819ac366cd9f73d4df352435/kuka_iiwa_14/LICENSE) | Keep files intact. The adapter imports the arm links, collision shapes, inertias and joints twice, adds the Panda Hand at the flange and sets position servos and limits in memory. |
| `env/` | Mobile base, mast, camera housings, room, truck, fixtures, pallets, furniture and cargo | Task contributor with Codex | Procedural primitives built by the scene code | [Apache-2.0](../../LICENSE) | Original geometry. All Menagerie parts are credited above |
| `env/skins/floor.png` | Worn concrete | Dimitrios Savva and Rico Cilliers | [Poly Haven](https://polyhaven.com/a/concrete_floor_worn_001) | [CC0][cc0] | Diffuse texture prepared for MuJoCo |
| `env/skins/wall.png` | Concrete wall | Charlotte Baglioni | [Poly Haven](https://polyhaven.com/a/concrete_wall_009) | [CC0][cc0] | Diffuse texture prepared for MuJoCo |
| `env/skins/wood.png` | Silver oak veneer | Jenelle van Heerden | [Poly Haven](https://polyhaven.com/a/silver_oak_veneer_01) | [CC0][cc0] | Diffuse texture prepared for MuJoCo |
| `env/skins/` | Two carton atlases, traffic markings and bay, robot, warning, pickup and drop signs | Task contributor with Codex | Original labels generated for this dock | [Apache-2.0](../../LICENSE) | Raster labels and UV atlases. Poly Haven materials listed separately above |
| `media/` | Native stills and linked videos | Task contributor with Codex | [Film renderer](film.py) and [stills](pictures.py) | [Apache-2.0](../../LICENSE) | Pillow labels and FFmpeg compression |
| `recordings/` | Dynamic states from the submitted simulations and the held-object control | Task contributor with Codex | [Download v3](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v3/recordings-iiwa14.zip) | [Apache-2.0](../../LICENSE) | Lossless NPZ state arrays, JSON events and a SHA-256 inventory. [Format](RECORDINGS.md) |

[Poly Haven's asset license](https://polyhaven.com/license) permits adaptation and redistribution. The archive of states is optional for running the task. Unzip it in a separate folder for playback. It contains no meshes or textures.

Video labels use [DejaVu Sans](https://github.com/dejavu-fonts/dejavu-fonts)
under the [DejaVu font terms](https://github.com/dejavu-fonts/dejavu-fonts/blob/version_2_37/LICENSE).
The videos include rendered text only. No font files are bundled. Evaluation
does not require fonts, a video encoder or a renderer.

No game models, textures, recordings, audio or code are included.

[panda]: https://github.com/google-deepmind/mujoco_menagerie/tree/0b8773ab17a2472e819ac366cd9f73d4df352435/franka_emika_panda
[notes]: https://github.com/google-deepmind/mujoco_menagerie/blob/0b8773ab17a2472e819ac366cd9f73d4df352435/franka_emika_panda/README.md
[license]: https://github.com/google-deepmind/mujoco_menagerie/blob/0b8773ab17a2472e819ac366cd9f73d4df352435/franka_emika_panda/LICENSE

[cc0]: https://creativecommons.org/publicdomain/zero/1.0/

The [v3 archive](https://github.com/ZZongzheng0918/Game2Sim/releases/tag/moving-out-2-loading-v3) also holds the player images and instructions, two independent player videos and NPZ tapes and the no-push control archive. They come from these simulations and the same renderer. Original evidence is licensed under Apache-2.0. Download named files with `gh release download moving-out-2-loading-v3 --repo ZZongzheng0918/Game2Sim --pattern "recordings-iiwa14.zip"` or use the direct links without an account.
