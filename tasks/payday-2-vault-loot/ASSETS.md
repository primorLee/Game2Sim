# Assets

Meridian Bank is an original layout. The implementation uses no PAYDAY art, maps, recordings, sounds, code or logos. All downloaded files stay in the ignored `downloads/` directory. The repository contains source, state logs and a short preview.

## Public release dataset (`v1`)

The rendered evidence videos (`win.mp4`, `lose.mp4`), four 1280×720 RTX plates (`issue_01..04_*.png`), and one full state recording for every declared seed (`recordings/wait_in_cover_and_haul-{0..15}.json.gz`) are hosted publicly under Apache-2.0 at [`lyang116/payday-2-vault-loot`](https://huggingface.co/datasets/lyang116/payday-2-vault-loot/tree/v1):

```bash
hf download lyang116/payday-2-vault-loot --repo-type dataset --revision v1 --local-dir tasks/payday-2-vault-loot/downloads
```

## Reproduce the assets

From the task directory, in the simulator's Python environment, run `python -m env.get_assets`. The [manifest](env/assets.json) lists 30 entries and 66 downloaded files, including the USD dependencies. For each file it specifies the HTTPS source, local name, byte count, MD5 and optional ZIP member. The unpacked input files total 73,895,979 bytes. Running the command again checks complete files and resumes missing ones. The optional `PD2_REAL` directory replaces the default asset cache for surfaces, models, sky and fonts.

The robot is **Clearpath Ridgeback + Franka Emika Panda** with a Franka Hand. [The loader](env/isaac/robot.py) prefers `PD2_ROBOT_USD`, then `downloads/ridgeback/ridgeback_franka.usd`, then the Isaac 5.1 Nucleus path `Robots/Clearpath/RidgebackFranka/ridgeback_franka.usd`. When downloading to an alternate cache, set `PD2_ROBOT_USD="$PD2_REAL/ridgeback/ridgeback_franka.usd"` too. Keep all relative USD dependencies beside the root file. The root has MD5 `30ac2aca6d4c4c22de8a33c1d78e6582`. No sign-in or game installation is needed to fetch the manifest. Use the simulator under its own terms.

| File or folder | Asset and creator | Source and terms | Use and changes |
|---|---|---|---|
| `downloads/ridgeback` | RidgebackFranka, NVIDIA | [Official 5.1 USD](https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/5.1/Isaac/Robots/Clearpath/RidgebackFranka/ridgeback_franka.usd) and [Isaac terms](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/common/license-isaac-sim-additional.html) | Native base, arm and hand articulation. Stage overrides for the ground reference, finite drives, self-contact, compensating gravity, paint and tactile pad geometry. The source files stay unchanged. |
| `OmniPBR.mdl`, `OmniPBR_ClearCoat.mdl`, `OmniGlass.mdl` | NVIDIA | [Bundled in Isaac Sim](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/common/license-isaac-sim-additional.html) | Loaded at runtime for mapped surfaces, varnish and glass. No MDL is copied. |
| `downloads/textures` | Poly Haven artists listed below | [CC0](https://polyhaven.com/license) | Tile in physical units, tune tint, roughness, normals and clear coat in [materials.py](env/materials.py). |
| `downloads/more` | ambientCG | [CC0](https://docs.ambientcg.com/license/) | Pack ambient occlusion, roughness and metalness as RGB channels in a local `arm.png`. |
| `downloads/models` | [Potted Plant 02](https://polyhaven.com/a/potted_plant_02), Rico Cilliers | [Poly Haven CC0](https://polyhaven.com/license) | Scale the glTF foliage and planter as lobby dressing. |
| `downloads/skies` | [Modern Evening Street](https://polyhaven.com/a/modern_evening_street), Grzegorz Wronkowski | [Poly Haven CC0](https://polyhaven.com/license) | An EXR panorama provides the exterior and incident sky light. |
| `downloads/human` | MakeHuman contributors, core `base.obj` | [Core asset CC0 terms](https://static.makehumancommunity.org/about/license.html), pinned source in the manifest | Read only the head and neck faces for the uniformed guard. The clothed body, cap, boots, badge, hands, torch and motion are authored in this task. |
| `downloads/fonts` | The Roboto Project Authors, Roboto Regular, Medium and Bold | [Roboto](https://github.com/googlefonts/roboto-2) under [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) | Pinned TTFs for signs, duffel labels and the film HUD. |
| `downloads` | Task authors, four `issue_*.png` plates, `win.mp4` and `lose.mp4` | Local Isaac Sim renders of the assets above | Recreate with the [render commands](README.md#render-the-evidence). Films are silent. The stills and MP4s stay local. |
| `results/win.webp` | Task authors | Apache-2.0 preview depicting the assets above | Selected frames from the winning film. |
| `results/crossing.svg` | Task authors | Apache-2.0 | Diagram computed by [crossing.py](crossing.py) from the two seed-zero recordings, with no external graphics. |
| `results/games` | Task authors | Apache-2.0 simulation data | Two gzip state recordings, no USD data or video frames. |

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
