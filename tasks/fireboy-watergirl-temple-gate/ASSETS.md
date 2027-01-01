# Temple Gate assets

The two **Franka Emika Panda** arms and hands come from the public Isaac Lab
asset collection. The room, mechanisms and experiment are original. The game
supplies a question about cooperation. No level geometry, imagery, characters,
sound, or code from the game is used.

## Public release dataset (`v1`)

The rendered evidence videos (`win.mp4`, `lose.mp4`), four 1280×720 RTX plates (`issue_01..04_*.png`), and one full state recording for every declared seed (`recordings/cooperate_and_hold-{0..15}.json.gz`) are hosted publicly under Apache-2.0 at [`lyang116/fireboy-watergirl-temple-gate`](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/tree/v1):

```bash
hf download lyang116/fireboy-watergirl-temple-gate --repo-type dataset --revision v1 --local-dir tasks/fireboy-watergirl-temple-gate/downloads
```

## Rebuild the cache

With the environment in [Run it](README.md#run-it), run these commands from
this task directory.

```bash
python -m env.get_assets
python -m unittest tests.test_assets -v
```

The [download manifest](env/assets.json) specifies the source URL, archive
member where applicable, destination, length and MD5 of each of 81 originals
(86,302,815 bytes). There are 23 sets. These files require no account. Running
the fetcher again verifies the originals and resumes missing or damaged files.
An upstream edit fails verification. [The material catalog](env/stuffs.json)
gives component maps, colour, scale and model associations. The renderer
generates derived maps locally. Use `FW_REAL` to select a different cache
root containing the same subdirectories. Physics-only runs need the Panda but
do not need the downloaded dressing or typefaces.

## Models, code and generated media

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `panda_instanceable.usd` | 7-DoF arm and Franka Hand, twice | Franka Emika and NVIDIA | [Isaac Lab 2.3.2 reference](https://github.com/isaac-sim/IsaacLab/blob/v2.3.2/source/isaaclab_assets/isaaclab_assets/robots/franka.py) | [Apache-2.0 asset notice](https://github.com/isaac-sim/IsaacLab/blob/v2.3.2/docs/licenses/assets/franka-license.txt) | Reference the USD, attach the existing root mount to each lift, set actuation and compensation, pad friction, cameras and finishes. Preserve the arm links, joints and hand. |
| `OmniPBR.mdl`, `OmniPBR_ClearCoat.mdl`, `OmniGlass.mdl` | Standard renderer materials | NVIDIA | [Isaac Sim 5.1.0](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/common/license-isaac-sim-additional.html) | Installed runtime | Resolve in Kit. No material definitions or runtime binaries redistributed. |
| `env` | Geometry, finishing, Kit, camera, mobile base, recording and fetch helpers | Game2Sim contributors | [Arctic Station](../repo-arctic-station/env/haul/) | [Apache-2.0](../../LICENSE) | Local copies adapted for the plant, actuators, controls and two camera pairs. No imports from another task. |
| `env/architecture.py`, `env/channels.py`, `env/metalwork.py`, `env/temple_scene.py` | Vaults, floor, beams, channels, grates, wall plant, lift gates, plates, hinge, ballast, crystals, plinths, airlocks and contact hulls | Temple Gate contributors | [Stage assembly](env/visuals.py) | Apache-2.0 | Procedural solids and faceted meshes, with the materials below. |
| `downloads` | Untracked local asset cache and render output | Contributors and sources below | [Loader](env/stuff.py) | Source terms below | Generated channel maps and local media. No downloaded meshes, textures or fonts committed. |
| `downloads/issue_01_whole_scene.png`, `downloads/issue_02_objects_closeup.png`, `downloads/issue_03_robot_at_work.png` | Overview, five detail views and outer button transfer | Temple Gate contributors | [RTX projection](env/render.py) | Apache-2.0 for original work | Seed 0 poses. The second image tiles five views of the same instant. |
| `downloads/issue_04_robot_camera.png` | Two head views and two wrist views | Temple Gate contributors | [Live RGB check](env/live_cameras.py) | Apache-2.0 for original work | Tile the four native sensor arrays at 4.70 s without rescaling or overlays. |
| `downloads/win.mp4`, `downloads/lose.mp4` | H.264 evidence films | Temple Gate contributors | [Film pipeline](env/film.py) | Apache-2.0 for original work | Render states, edit camera and speed, show two native feeds, score and clock. Silent. |
| `results/games` | Portable state and contact recordings | Temple Gate contributors | [Recorder](env/recording.py) | Apache-2.0 | Compressed measurements and references, no third-party binaries. |
| `results/win.webp` | Animated preview | Temple Gate contributors | [Film excerpts](analysis/highlights.py) | Apache-2.0 for original work | Resample chronological frames of the winning film. |
| `results/relay.svg`, `results/contacts.svg` | Gate handover and manipulation measurements | Temple Gate contributors | [Trace figures](analysis/figures.py) | Apache-2.0 | Vector plots from the two archived runs. |

The reference resolves as
`ISAACLAB_NUCLEUS_DIR/Robots/FrankaEmika/panda_instanceable.usd`. For offline
use set `FW_PANDA_USD` to that official file in a local copy of the same
collection with its referenced dependencies intact.

## Downloaded originals

[Poly Haven](https://polyhaven.com/license) and
[ambientCG](https://docs.ambientcg.com/license/) publish the listed scans and
surfaces under CC0. The three Roboto faces come from the
[Apache-licensed source revision](https://github.com/googlefonts/roboto-2/tree/38062f4b4a0be4346d07a928408da21602545e9e).
Scans are visual dressing. A separate [collision model](env/temple_scene.py)
keeps them out of the playable space.

| File or folder | Use | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/models/barrel_03` | Storage drums | Serhii Khromov | [Poly Haven · barrel_03](https://polyhaven.com/a/barrel_03) | CC0 | Extract selected meshes, scale and place |
| `downloads/models/rock_moss_set_01` | Stone rubble | Kless Gyzen | [Poly Haven · rock_moss_set_01](https://polyhaven.com/a/rock_moss_set_01) | CC0 | Extract selected meshes, scale and place |
| `downloads/models/wooden_lantern_01` | Service lantern | James Ray Cock | [Poly Haven · wooden_lantern_01](https://polyhaven.com/a/wooden_lantern_01) | CC0 | Extract selected meshes, scale and place |
| `downloads/models/wine_barrel_01` | Wooden casks | James Ray Cock | [Poly Haven · wine_barrel_01](https://polyhaven.com/a/wine_barrel_01) | CC0 | Extract selected meshes, scale and place |
| `downloads/textures/leather_white` | Robot cladding grain | Rob Tuytel | [Poly Haven · leather_white](https://polyhaven.com/a/leather_white) | CC0 | Adjust UV scale, finish and tint |
| `downloads/more/Metal009` | Steel and painted panels | ambientCG | [ambientCG · Metal009](https://ambientcg.com/view?id=Metal009) | CC0 | Adjust UV scale, finish and tint |
| `downloads/more/Metal035` | Copper, brass and inlays | ambientCG | [ambientCG · Metal035](https://ambientcg.com/view?id=Metal035) | CC0 | Adjust UV scale, finish and tint |
| `downloads/more/Metal063` | Worn edges and rings | ambientCG | [ambientCG · Metal063](https://ambientcg.com/view?id=Metal063) | CC0 | Adjust UV scale, finish and tint |
| `downloads/more/Plastic010` | Panda shell | ambientCG | [ambientCG · Plastic010](https://ambientcg.com/view?id=Plastic010) | CC0 | Adjust UV scale, finish and tint |
| `downloads/more/Plastic012A` | Insulators and trim | ambientCG | [ambientCG · Plastic012A](https://ambientcg.com/view?id=Plastic012A) | CC0 | Adjust UV scale, finish and tint |
| `downloads/textures/monastery_stone_floor` | Flagstones | Amal Kumar | [Poly Haven · monastery_stone_floor](https://polyhaven.com/a/monastery_stone_floor) | CC0 | Adjust UV scale, finish and tint |
| `downloads/textures/medieval_blocks_05` | Masonry courses | Rob Tuytel | [Poly Haven · medieval_blocks_05](https://polyhaven.com/a/medieval_blocks_05) | CC0 | Adjust UV scale, finish and tint |
| `downloads/textures/rock_wall_09` | Rock walls | Dimitrios Savva | [Poly Haven · rock_wall_09](https://polyhaven.com/a/rock_wall_09) | CC0 | Adjust UV scale, finish and tint |
| `downloads/textures/medieval_wood` | Crate and overhead beams | Rob Tuytel | [Poly Haven · medieval_wood](https://polyhaven.com/a/medieval_wood) | CC0 | Adjust UV scale, finish and tint |
| `downloads/textures/rusty_metal_04` | Ironwork and pipes | Amal Kumar | [Poly Haven · rusty_metal_04](https://polyhaven.com/a/rusty_metal_04) | CC0 | Adjust UV scale, finish and tint |
| `downloads/textures/mossy_rock` | Weathered stone | Rob Tuytel | [Poly Haven · mossy_rock](https://polyhaven.com/a/mossy_rock) | CC0 | Adjust UV scale, finish and tint |
| `downloads/textures/dark_rock` | Slag and basin stone | Amal Kumar | [Poly Haven · dark_rock](https://polyhaven.com/a/dark_rock) | CC0 | Adjust UV scale, finish and tint |
| `downloads/textures/dry_river_pebbles` | Canal bed | Amal Kumar | [Poly Haven · dry_river_pebbles](https://polyhaven.com/a/dry_river_pebbles) | CC0 | Adjust UV scale, finish and tint |
| `downloads/textures/rock_boulder_cracked` | Fissured basalt | Dario Barresi, Dimitrios Savva | [Poly Haven · rock_boulder_cracked](https://polyhaven.com/a/rock_boulder_cracked) | CC0 | Adjust UV scale, finish and tint |
| `downloads/textures/metal_plate` | Tread plates | Rob Tuytel | [Poly Haven · metal_plate](https://polyhaven.com/a/metal_plate) | CC0 | Adjust UV scale, finish and tint |
| `downloads/textures/wet_mossy_concrete_wall` | Wet stone and plinths | Dario Barresi | [Poly Haven · wet_mossy_concrete_wall](https://polyhaven.com/a/wet_mossy_concrete_wall) | CC0 | Adjust UV scale, finish and tint |
| `downloads/skies/urban_courtyard_02.exr` | Daylight EXR | Sergej Majboroda | [Poly Haven · urban_courtyard_02](https://polyhaven.com/a/urban_courtyard_02) | CC0 | Normalize dome brightness |
| `downloads/fonts` | Film labels and readouts | The Roboto Project Authors | [Google Fonts · Roboto](https://github.com/googlefonts/roboto-2) | Apache-2.0 | Use original TTFs in Pillow |
