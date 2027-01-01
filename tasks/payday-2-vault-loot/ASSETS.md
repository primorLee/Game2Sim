# Assets

Meridian Bank is an original layout. The implementation uses no PAYDAY art, maps, recordings, sounds, code or logos. All downloaded files stay in the ignored `downloads/` directory. The repository contains source, state logs and a short preview.

## Release files at revision `v2`

The fixed target for the [winning film](https://huggingface.co/datasets/lyang116/payday-2-vault-loot/resolve/v2/win.mp4), [failed run](https://huggingface.co/datasets/lyang116/payday-2-vault-loot/resolve/v2/lose.mp4), four 1280×720 PNGs and 16 winning state logs is [`lyang116/payday-2-vault-loot` at `v2`](https://huggingface.co/datasets/lyang116/payday-2-vault-loot/tree/v2). The logs use the names `recordings/wait_in_cover_and_haul-{0..15}.json.gz`. To download the release from the repository root, run the following command.

```bash
hf download lyang116/payday-2-vault-loot --repo-type dataset --revision v2 --local-dir tasks/payday-2-vault-loot/downloads
```

The four plates show the [bank and dock](https://huggingface.co/datasets/lyang116/payday-2-vault-loot/resolve/v2/issue_01_whole_scene.png), [bags, lever and laser](https://huggingface.co/datasets/lyang116/payday-2-vault-loot/resolve/v2/issue_02_objects_closeup.png), [first lift](https://huggingface.co/datasets/lyang116/payday-2-vault-loot/resolve/v2/issue_03_robot_at_work.png) and [live head and wrist views](https://huggingface.co/datasets/lyang116/payday-2-vault-loot/resolve/v2/issue_04_robot_camera.png). The [media checksums](results/media.sha256) also cover the preview in this repository.

From the task directory, verify the six downloaded renders and the 16 release logs against the corresponding rows of the [full trial manifest](results/recordings.sha256). Downloading into the cache keeps these logs separate from locally run trials.

```bash
sha256sum -c results/media.sha256
(cd downloads && grep -E '  recordings/wait_in_cover_and_haul-([0-9]|1[0-5])\.json\.gz$' ../results/recordings.sha256 | sha256sum -c -)
```

## Reproduce the assets

From the task directory, in the simulator's Python environment, run `python -m env.get_assets`. The [manifest](env/assets.json) lists 52 entries and 193 downloaded files, including the USD dependencies. For each file it specifies the HTTPS source, local name, byte count, MD5 and optional ZIP member. The unpacked input files total 134,325,281 bytes. Running the command again checks complete files and resumes missing ones. Run `python -S -m env.get_assets --verify` to check the size and MD5 of every input offline. This also verifies that every glTF buffer and image URI resolves to a file pinned in the same entry. The optional `PD2_REAL` directory replaces the default asset cache for surfaces, models, sky and fonts.

The robot is **Clearpath Ridgeback + Franka Emika Panda** with a Franka Hand. [The loader](env/isaac/robot.py) prefers `PD2_ROBOT_USD`, then `downloads/ridgeback/ridgeback_franka.usd`, then the Isaac 5.1 Nucleus path `Robots/Clearpath/RidgebackFranka/ridgeback_franka.usd`. When downloading to an alternate cache, set `PD2_ROBOT_USD="$PD2_REAL/ridgeback/ridgeback_franka.usd"` too. Keep all relative USD dependencies beside the root file. The root has MD5 `30ac2aca6d4c4c22de8a33c1d78e6582`. No sign-in or game installation is needed to fetch the manifest. Use the simulator under its own terms.

| File or folder | Asset and creator | Source and terms | Use and changes |
|---|---|---|---|
| `downloads/ridgeback` | RidgebackFranka, NVIDIA | [Official 5.1 USD](https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/5.1/Isaac/Robots/Clearpath/RidgebackFranka/ridgeback_franka.usd) and [Isaac terms](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/common/license-isaac-sim-additional.html) | Native base, arm and hand articulation. Stage overrides for the ground reference, finite drives, self-contact, compensating gravity, paint and tactile pad geometry. The source files stay unchanged. |
| `OmniPBR.mdl`, `OmniPBR_ClearCoat.mdl`, `OmniGlass.mdl` | NVIDIA | [Bundled in Isaac Sim](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/common/license-isaac-sim-additional.html) | Loaded at runtime for mapped surfaces, varnish and glass. No MDL is copied. |
| `downloads/textures` | Poly Haven artists listed below | [CC0](https://polyhaven.com/license) | Tile in physical units, tune tint, roughness, normals and clear coat in [materials.py](env/materials.py). |
| `downloads/more` | ambientCG | [CC0](https://docs.ambientcg.com/license/) | Pack ambient occlusion, roughness and metalness as RGB channels in a local `arm.png`. |
| `downloads/models` | 23 Poly Haven glTF models, detailed below | [Poly Haven CC0](https://polyhaven.com/license) | Select parts, scale to the measured bounds and place on existing supports. |
| `downloads/skies` | [Modern Evening Street](https://polyhaven.com/a/modern_evening_street), Grzegorz Wronkowski | [Poly Haven CC0](https://polyhaven.com/license) | An EXR panorama provides the exterior and incident sky light. |
| `downloads/human` | MakeHuman contributors, core `base.obj` | [Core asset CC0 terms](https://static.makehumancommunity.org/about/license.html), pinned source in the manifest | Read only the head and neck faces for the uniformed guard. The clothed body, cap, boots, badge, hands, torch and motion are authored in this task. |
| `downloads/fonts` | The Roboto Project Authors, Roboto Regular, Medium and Bold | [Roboto](https://github.com/googlefonts/roboto-2) under [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) | Pinned TTFs for signs, duffel labels and the film HUD. |
| `downloads` | Task authors, four `issue_*.png` plates, `win.mp4` and `lose.mp4` | Local Isaac Sim renders of the assets above | Recreate with the [render commands](README.md#render-the-evidence). Films are silent. The stills and MP4s stay local. |
| `results/win.webp` | Task authors | Apache-2.0 preview depicting the assets above | Selected frames from the winning film. |
| `results/crossing.svg` | Task authors | Apache-2.0 | Diagram computed by [crossing.py](crossing.py) from the two seed-zero recordings, with no external graphics. |
| `results/games` | Task authors | Apache-2.0 simulation data | Two gzip state recordings, no USD data or video frames. |

## 3D model inventory

All 23 [Poly Haven models are CC0](https://polyhaven.com/license). The links use the upstream identifiers, including the spelling of `industrial_pastic_container`. [The material registry](env/stuffs.json) maps glTF parts to their textures. [The placement list](env/dressing.py) specifies 60 instances, their chosen parts, supports, dimensions and rotations. All use the same meshes in live sensors and offline playback. The models add no rigid bodies or raycast surfaces.

| File or folder | Source | Artist | Placement |
|---|---|---|---|
| `downloads/models/potted_plant_01` | [`potted_plant_01`](https://polyhaven.com/a/potted_plant_01) | Rico Cilliers | Teller window and facade planters |
| `downloads/models/potted_plant_02` | [`potted_plant_02`](https://polyhaven.com/a/potted_plant_02) | Rico Cilliers | Counter foliage and two outer planters |
| `downloads/models/potted_plant_04` | [`potted_plant_04`](https://polyhaven.com/a/potted_plant_04) | James Ray Cock | Small plant at the private teller window |
| `downloads/models/binder_notebook` | [`binder_notebook`](https://polyhaven.com/a/binder_notebook) | DaDrood | Open teller ledger and closed vault ledger |
| `downloads/models/clipboard` | [`clipboard`](https://polyhaven.com/a/clipboard) | ProgrammerOnCoffee | Teller paperwork and second deposit table |
| `downloads/models/office_notepads` | [`office_notepads`](https://polyhaven.com/a/office_notepads) | Ulan Cabanilla | Stack of A4 paper, sticky notes and vault tally pad |
| `downloads/models/stationery_supplies` | [`stationery_supplies`](https://polyhaven.com/a/stationery_supplies) | Mateusz Sadek | Pencil cup, pencils and pens behind the counter glass |
| `downloads/models/tea_set_01` | [`tea_set_01`](https://polyhaven.com/a/tea_set_01) | James Ray Cock, Rico Cilliers, Jurita Burger | Matching cup and saucer at the teller station |
| `downloads/models/wall_clock` | [`wall_clock`](https://polyhaven.com/a/wall_clock) | PierreB3D | Clock on the teller fascia |
| `downloads/models/industrial_wall_lamp` | [`industrial_wall_lamp`](https://polyhaven.com/a/industrial_wall_lamp) | Kuutti Siitonen | Vault jamb and custody rack lighting fixtures |
| `downloads/models/fire_alarm` | [`fire_alarm`](https://polyhaven.com/a/fire_alarm) | Slinc | Call point above the lever |
| `downloads/models/ammo_box` | [`ammo_box`](https://polyhaven.com/a/ammo_box) | DanKit | Steel cases on the back edges of the vault tables |
| `downloads/models/vintage_suitcase` | [`vintage_suitcase`](https://polyhaven.com/a/vintage_suitcase) | Maximilian Schuster | Two case variants on the custody rack |
| `downloads/models/metal_toolbox` | [`metal_toolbox`](https://polyhaven.com/a/metal_toolbox) | Mateusz Sadek | Custody shelf and front of van cargo hold |
| `downloads/models/wooden_crate_01` | [`wooden_crate_01`](https://polyhaven.com/a/wooden_crate_01) | James Ray Cock | Table shelf, high rack and loading apron |
| `downloads/models/plastic_crate_02` | [`plastic_crate_02`](https://polyhaven.com/a/plastic_crate_02) | Fabi_G | Second table shelf and dock rack |
| `downloads/models/plastic_crate_03` | [`plastic_crate_03`](https://polyhaven.com/a/plastic_crate_03) | Pacific Penguin | Stack inside the van and crate on the apron |
| `downloads/models/industrial_pastic_container` | [`industrial_pastic_container`](https://polyhaven.com/a/industrial_pastic_container) | Galo Benivegna | Loading apron and van hold |
| `downloads/models/cardboard_box_01` | [`cardboard_box_01`](https://polyhaven.com/a/cardboard_box_01) | Rahul Chaudhary | Freight rack, van and exterior parcels |
| `downloads/models/barrel_03` | [`barrel_03`](https://polyhaven.com/a/barrel_03) | Serhii Khromov | Drums on the loading apron |
| `downloads/models/security_light` | [`security_light`](https://polyhaven.com/a/security_light) | Maximilian Schuster | Two high dock fixtures |
| `downloads/models/power_box_01` | [`power_box_01`](https://polyhaven.com/a/power_box_01) | Rico Cilliers, Yann Kervran | High electrical enclosure on the dock wall |
| `downloads/models/flood_lights` | [`flood_lights`](https://polyhaven.com/a/flood_lights) | James Ray Cock | Portable double floodlight on the freight rack |

## Surface inventory

| File or folder | Source | Artist | Application |
|---|---|---|---|
| `downloads/textures/marble_01` | [Marble 01](https://polyhaven.com/a/marble_01) | Rob Tuytel | Floor, fluted columns and polished trim |
| `downloads/textures/marble_tiles` | [Marble Tiles](https://polyhaven.com/a/marble_tiles) | Charlotte Baglioni | Architectural veining |
| `downloads/textures/rosewood_veneer1` | [Rosewood Veneer 1](https://polyhaven.com/a/rosewood_veneer1) | Jenelle van Heerden | Stained to a dark walnut finish on the teller counter |
| `downloads/textures/concrete_floor_02` | [Concrete Floor 02](https://polyhaven.com/a/concrete_floor_02) | Rob Tuytel | Dock, service corridor and vault floor |
| `downloads/textures/grey_plaster_02` | [Grey Plaster 02](https://polyhaven.com/a/grey_plaster_02) | Rob Tuytel | Ceilings and walls |
| `downloads/textures/rough_linen` | [Rough Linen](https://polyhaven.com/a/rough_linen) | colormass and Rico Cilliers | Duffel fabric and uniform |
| `downloads/textures/denim_fabric` | [Denim Fabric](https://polyhaven.com/a/denim_fabric) | Rob Tuytel | Webbing and uniform |
| `downloads/textures/leather_white` | [Leather White](https://polyhaven.com/a/leather_white) | Rob Tuytel | Boots, belts, cable and rubber grain |
| `downloads/more/Metal009` | [Metal009](https://ambientcg.com/view?id=Metal009) | ambientCG | Brushed steel and anodised fixtures |
| `downloads/more/Metal035` | [Metal035](https://ambientcg.com/view?id=Metal035) | ambientCG | Warm brass details |
| `downloads/more/Metal063` | [Metal063](https://ambientcg.com/view?id=Metal063) | ambientCG | Chrome, fasteners and lock rims |
| `downloads/more/Plastic010` | [Plastic010](https://ambientcg.com/view?id=Plastic010) | ambientCG | Van paint, lens housing and robot finish |

The USD package contains the root, `Materials/Materials.usd`, `configuration/ridgeback_franka_robot_schema.usd` and eleven files in `Props/` for links 0–7, the hand and two fingers. Each of the fourteen has its own manifest entry. The official robot and bundled shaders retain NVIDIA's terms.

The remaining architecture, van, turntable camera, lever, shutter, emitters and bags are generated locally. The simulator launch, USD stage, geometry, material and sensor helpers adapt Apache-2.0 Game2Sim code from `repo-arctic-station`. All imports resolve inside this task or its declared dependencies.
