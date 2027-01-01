# Assets

Everything in the scene that was not made by code in this folder, and every picture that is kept here. No model, picture, or sound was taken from the game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `results/win.webp` | A short moving picture from the film of the winning plan | The authors of this task, in Isaac Sim | This task | Apache-2.0. It shows the assets below | |
| `downloads/textures` | 42 photographed surfaces | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/textures) | [CC0](https://polyhaven.com/license) | Brought to other colors while the scene is built |
| `downloads/more` | 27 surfaces, most of them made on a computer | ambientCG | [ambientCG](https://ambientcg.com) | [CC0](https://docs.ambientcg.com/license/) | Shade, roughness, and metal are packed into one picture |
| `downloads/models` | 23 models of crates, lamps, rocks, and cactuses | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/models) | [CC0](https://polyhaven.com/license) | Scaled. They are only seen: what is solid is made of our own simple shapes |
| `downloads/skies` | Two photographs of the sky and the land around | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/hdris) | [CC0](https://polyhaven.com/license) | Seen through the windows and over the yard |
| `downloads/made` | Worn paint in other colors, used lacquer, and views through windows and doors | `env/haul/made.py`, from the files above. The views are cut out of the skies | This task | Apache-2.0 | |
| `panda_instanceable.usd`, not in this folder | The Franka Panda arm with its gripper | Franka Robotics and NVIDIA | Isaac Lab loads it from NVIDIA's server when the level starts | [Apache-2.0](https://github.com/isaac-sim/IsaacLab/blob/v2.3.2/docs/licenses/assets/franka-license.txt), as Isaac Lab lists it | Stands on a column and a base that we built, in other paint |
| `OmniPBR.mdl`, `OmniPBR_ClearCoat.mdl`, `OmniGlass.mdl`, not in this folder | The materials that hold these surfaces | NVIDIA | Part of Isaac Sim | [Additional license of Isaac Sim](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/common/license-isaac-sim-additional.html) | |
| `DejaVuSans.ttf`, `DejaVuSans-Bold.ttf`, not in this folder | The letters in the films | The DejaVu team | Part of matplotlib | [DejaVu license](https://github.com/dejavu-fonts/dejavu-fonts/blob/master/LICENSE) | |

These are our own shapes, made by the code in `env/haul/`: the robot without its arm, the cart, the docks, the rooms, the goods, and most of the furniture. They are part of this task under Apache-2.0.

**How to get them.** From the root of the repository:

```bash
python tasks/repo-western-mine/env/get_assets.py
```

It makes 279 downloads, 736 MB in all, puts them into `downloads/`, and needs no account. The two libraries do not number their versions. So [env/assets.json](env/assets.json) holds the size and the checksum of every file, and a file that has changed is named and left out. Run the script again after an interruption, and it goes on where it stopped.

The level plays the same without these files. Everything is then drawn in plain colors.

**The arm** is not among them. It comes from NVIDIA's server when a game starts, so a game needs the internet. To play without the internet, copy the folder `Robots/FrankaEmika` of Isaac Lab's assets to your computer, and set `HAUL_PANDA_USD` to the path of its `panda_instanceable.usd`.

## Every download

<details>
<summary>94 surfaces, models, and skies, with their makers</summary>

| Name | What it is | Made by | MB |
|---|---|---|---|
| [blue_metal_plate](https://polyhaven.com/a/blue_metal_plate) | surface: Blue Metal Plate | Rob Tuytel | 4.11 |
| [blue_painted_planks](https://polyhaven.com/a/blue_painted_planks) | surface: Blue Painted Planks | Rob Tuytel | 5.74 |
| [brown_mud_dry](https://polyhaven.com/a/brown_mud_dry) | surface: Brown Mud Dry | Rob Tuytel | 9.58 |
| [castle_brick_07](https://polyhaven.com/a/castle_brick_07) | surface: Castle Brick 07 | Rob Tuytel | 7.38 |
| [concrete_floor_02](https://polyhaven.com/a/concrete_floor_02) | surface: Concrete Floor 02 | Rob Tuytel | 4.95 |
| [dark_rock](https://polyhaven.com/a/dark_rock) | surface: Dark Rock | Amal Kumar | 8.72 |
| [dark_wood](https://polyhaven.com/a/dark_wood) | surface: Dark Wood | Dario Barresi, Dimitrios Savva, Rico Cilliers | 7.1 |
| [dirt_floor](https://polyhaven.com/a/dirt_floor) | surface: Dirt Floor | eye-candy.xyz | 11.64 |
| [dry_ground_01](https://polyhaven.com/a/dry_ground_01) | surface: Dry Ground 01 | Rob Tuytel | 4.41 |
| [gravelly_sand](https://polyhaven.com/a/gravelly_sand) | surface: Gravelly Sand | Dario Barresi | 13.77 |
| [grey_plaster](https://polyhaven.com/a/grey_plaster) | surface: Grey Plaster | Rob Tuytel | 6.17 |
| [hessian_230](https://polyhaven.com/a/hessian_230) | surface: Hessian 230 | colormass, Rico Cilliers | 12.28 |
| [leather_white](https://polyhaven.com/a/leather_white) | surface: Leather White | Rob Tuytel | 10.75 |
| [metal_plate_02](https://polyhaven.com/a/metal_plate_02) | surface: Metal Plate 02 | Rob Tuytel | 7.62 |
| [old_planks_02](https://polyhaven.com/a/old_planks_02) | surface: Old Planks 02 | Rob Tuytel | 4.28 |
| [painted_concrete](https://polyhaven.com/a/painted_concrete) | surface: Painted Concrete | Dario Barresi, Dimitrios Savva | 10.81 |
| [painted_metal_shutter](https://polyhaven.com/a/painted_metal_shutter) | surface: Painted Metal Shutter | Dario Barresi, Rico Cilliers, Charlotte Baglioni | 8.14 |
| [painted_plaster_wall](https://polyhaven.com/a/painted_plaster_wall) | surface: Painted Plaster Wall | Amal Kumar | 9.34 |
| [plastered_wall_04](https://polyhaven.com/a/plastered_wall_04) | surface: Plastered Wall 04 | Rob Tuytel | 4.31 |
| [plywood](https://polyhaven.com/a/plywood) | surface: Plywood | Rob Tuytel | 10.89 |
| [red_brick](https://polyhaven.com/a/red_brick) | surface: Red Brick | Rob Tuytel | 10.3 |
| [red_sand](https://polyhaven.com/a/red_sand) | surface: Red Sand | Rohit Seervi | 9.7 |
| [rock_boulder_dry](https://polyhaven.com/a/rock_boulder_dry) | surface: Rock Boulder Dry | Dimitrios Savva, Rico Cilliers | 9.91 |
| [rock_face](https://polyhaven.com/a/rock_face) | surface: Rock Face | Greg Zaal, Dario Barresi | 8.73 |
| [rock_face_03](https://polyhaven.com/a/rock_face_03) | surface: Rock Face 03 | Dario Barresi, Rico Cilliers | 11.5 |
| [rock_surface](https://polyhaven.com/a/rock_surface) | surface: Rock Surface | Amal Kumar | 11.51 |
| [rocky_trail](https://polyhaven.com/a/rocky_trail) | surface: Rocky Trail | Amal Kumar | 13.72 |
| [rough_linen](https://polyhaven.com/a/rough_linen) | surface: Rough Linen | colormass, Rico Cilliers | 12.65 |
| [rough_wood](https://polyhaven.com/a/rough_wood) | surface: Rough Wood | Rob Tuytel | 5.32 |
| [rust_coarse_01](https://polyhaven.com/a/rust_coarse_01) | surface: Rust Coarse 01 | Dimitrios Savva, Rico Cilliers | 10.73 |
| [rusty_metal_02](https://polyhaven.com/a/rusty_metal_02) | surface: Rusty Metal 02 | Rob Tuytel | 3.97 |
| [rusty_metal_sheet](https://polyhaven.com/a/rusty_metal_sheet) | surface: Rusty Metal Sheet | Amal Kumar | 7.39 |
| [sandstone_cracks](https://polyhaven.com/a/sandstone_cracks) | surface: Sandstone Cracks | Rob Tuytel | 8.34 |
| [sandy_gravel](https://polyhaven.com/a/sandy_gravel) | surface: Sandy Gravel | Charlotte Baglioni | 11.96 |
| [smooth_concrete_floor](https://polyhaven.com/a/smooth_concrete_floor) | surface: Smooth Concrete Floor | Dimitrios Savva | 9.31 |
| [thatch_roof_angled](https://polyhaven.com/a/thatch_roof_angled) | surface: Thatch Roof Angled | Rob Tuytel, Dimitrios Savva | 11.52 |
| [velour_velvet](https://polyhaven.com/a/velour_velvet) | surface: Velour Velvet | colormass, Rico Cilliers | 10.53 |
| [wood_peeling_paint_weathered](https://polyhaven.com/a/wood_peeling_paint_weathered) | surface: Wood Peeling Paint Weathered | Rob Tuytel, Dimitrios Savva | 8.78 |
| [wood_planks_dirt](https://polyhaven.com/a/wood_planks_dirt) | surface: Wood Planks Dirt | Rob Tuytel | 8.34 |
| [wood_table_worn](https://polyhaven.com/a/wood_table_worn) | surface: Wood Table Worn | Dimitrios Savva, Rico Cilliers | 9.55 |
| [worn_corrugated_iron](https://polyhaven.com/a/worn_corrugated_iron) | surface: Worn Corrugated Iron | Jenelle van Heerden, Dimitrios Savva | 10.38 |
| [worn_plaster_wall](https://polyhaven.com/a/worn_plaster_wall) | surface: Worn Plaster Wall | Dimitrios Savva | 7.68 |
| [DiamondPlate009](https://ambientcg.com/view?id=DiamondPlate009) | surface: diamond plate | ambientCG | 32.06 |
| [Fingerprints002](https://ambientcg.com/view?id=Fingerprints002) | surface: fingerprints | ambientCG | 5.24 |
| [Ice004](https://ambientcg.com/view?id=Ice004) | surface: ice | ambientCG | 18.52 |
| [Lava004](https://ambientcg.com/view?id=Lava004) | surface: lava | ambientCG | 32.37 |
| [Leather026](https://ambientcg.com/view?id=Leather026) | surface: leather | ambientCG | 6.84 |
| [Marble021](https://ambientcg.com/view?id=Marble021) | surface: marble | ambientCG | 11.43 |
| [Metal007](https://ambientcg.com/view?id=Metal007) | surface: metal | ambientCG | 4.95 |
| [Metal009](https://ambientcg.com/view?id=Metal009) | surface: metal | ambientCG | 4.77 |
| [Metal012](https://ambientcg.com/view?id=Metal012) | surface: metal | ambientCG | 3.96 |
| [Metal028](https://ambientcg.com/view?id=Metal028) | surface: metal | ambientCG | 7.05 |
| [Metal035](https://ambientcg.com/view?id=Metal035) | surface: metal | ambientCG | 3.74 |
| [Metal038](https://ambientcg.com/view?id=Metal038) | surface: metal | ambientCG | 5.29 |
| [Metal048C](https://ambientcg.com/view?id=Metal048C) | surface: metal | ambientCG | 4.47 |
| [Metal063](https://ambientcg.com/view?id=Metal063) | surface: metal | ambientCG | 5.62 |
| [PaintedMetal009](https://ambientcg.com/view?id=PaintedMetal009) | surface: painted metal | ambientCG | 35.24 |
| [Paper001](https://ambientcg.com/view?id=Paper001) | surface: paper | ambientCG | 5.03 |
| [Paper004](https://ambientcg.com/view?id=Paper004) | surface: paper | ambientCG | 7.9 |
| [Paper005](https://ambientcg.com/view?id=Paper005) | surface: paper | ambientCG | 5.35 |
| [Plastic010](https://ambientcg.com/view?id=Plastic010) | surface: plastic | ambientCG | 3.54 |
| [Plastic012A](https://ambientcg.com/view?id=Plastic012A) | surface: plastic | ambientCG | 6.37 |
| [Rope001](https://ambientcg.com/view?id=Rope001) | surface: rope | ambientCG | 4.23 |
| [Rust004](https://ambientcg.com/view?id=Rust004) | surface: rust | ambientCG | 8.16 |
| [Rust007](https://ambientcg.com/view?id=Rust007) | surface: rust | ambientCG | 7.57 |
| [Scratches003](https://ambientcg.com/view?id=Scratches003) | surface: scratches | ambientCG | 5.93 |
| [SurfaceImperfections003](https://ambientcg.com/view?id=SurfaceImperfections003) | surface: surface imperfections | ambientCG | 5.38 |
| [SurfaceImperfections013](https://ambientcg.com/view?id=SurfaceImperfections013) | surface: surface imperfections | ambientCG | 6.98 |
| [Travertine009](https://ambientcg.com/view?id=Travertine009) | surface: travertine | ambientCG | 9.12 |
| [CashRegister_01](https://polyhaven.com/a/CashRegister_01) | model: Cash Register 01 | Joe Seabuhr | 1.04 |
| [Lantern_01](https://polyhaven.com/a/Lantern_01) | model: Lantern 01 | Rajil Jose Macatangay | 1.42 |
| [ammo_box](https://polyhaven.com/a/ammo_box) | model: Ammo Box | DanKit | 1.47 |
| [antique_ceramic_vase_01](https://polyhaven.com/a/antique_ceramic_vase_01) | model: Antique Ceramic Vase 01 | James Ray Cock | 1.16 |
| [boulder_01](https://polyhaven.com/a/boulder_01) | model: Boulder 01 | Rico Cilliers | 13.54 |
| [brass_goblets](https://polyhaven.com/a/brass_goblets) | model: Brass Goblets | Tina | 17.28 |
| [can_rusted](https://polyhaven.com/a/can_rusted) | model: Can Rusted | Rahul Chaudhary | 2.11 |
| [fishermans_hat](https://polyhaven.com/a/fishermans_hat) | model: Fishermans Hat | PierreB3D | 2.34 |
| [jug_01](https://polyhaven.com/a/jug_01) | model: Jug 01 | Kuutti Siitonen | 1.23 |
| [namaqualand_boulders_01](https://polyhaven.com/a/namaqualand_boulders_01) | model: Namaqualand Boulders 01 | Greg Zaal, Jenelle van Heerden | 3.64 |
| [namaqualand_rocks_01](https://polyhaven.com/a/namaqualand_rocks_01) | model: Namaqualand Rocks 01 | Greg Zaal, Jenelle van Heerden | 4.8 |
| [namaqualand_stones_01](https://polyhaven.com/a/namaqualand_stones_01) | model: Namaqualand Stones 01 | Greg Zaal, Jenelle van Heerden | 4.15 |
| [oil_tin](https://polyhaven.com/a/oil_tin) | model: Oil Tin | Niklas | 2.09 |
| [picke_dirty_01](https://polyhaven.com/a/picke_dirty_01) | model: Picke Dirty 01 | Dennis Halbeck | 7.74 |
| [planter_pot_clay](https://polyhaven.com/a/planter_pot_clay) | model: Planter Pot Clay | Amal Kumar | 1.8 |
| [rock_07](https://polyhaven.com/a/rock_07) | model: Rock 07 | Jenelle van Heerden | 6.31 |
| [rusted_spade_01](https://polyhaven.com/a/rusted_spade_01) | model: Rusted Spade 01 | Blemonade | 2.42 |
| [sledgehammer_01](https://polyhaven.com/a/sledgehammer_01) | model: Sledgehammer 01 | Dylan Guzman | 1.78 |
| [small_oil_can_01](https://polyhaven.com/a/small_oil_can_01) | model: Small Oil Can 01 | Raven van de Werken | 0.93 |
| [vintage_binocular](https://polyhaven.com/a/vintage_binocular) | model: Vintage Binoculars | Luke | 2.75 |
| [vintage_pocket_watch](https://polyhaven.com/a/vintage_pocket_watch) | model: Vintage Pocket Watch | Tal Swicegood | 6.24 |
| [wine_barrel_01](https://polyhaven.com/a/wine_barrel_01) | model: Wine Barrel 01 | James Ray Cock | 2.23 |
| [wooden_bucket_02](https://polyhaven.com/a/wooden_bucket_02) | model: Wooden Bucket 02 | James Ray Cock | 2.51 |
| [cowboy_town_saloon](https://polyhaven.com/a/cowboy_town_saloon) | sky: Cowboy Town Saloon | Dimitrios Savva, Jarod Guest | 6.76 |
| [rogland_clear_night](https://polyhaven.com/a/rogland_clear_night) | sky: Rogland Clear Night | Greg Zaal | 6.84 |

</details>
