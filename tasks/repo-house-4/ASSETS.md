# Assets

Everything in the scene that was not made by code in this folder, and every picture that is kept here. No model, picture, or sound was taken from the game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `results/win.webp` | A short moving picture from the film of the winning plan | The authors of this task, in Isaac Sim | This task | Apache-2.0. It shows the assets below | |
| `downloads/textures` | 52 photographed surfaces | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/textures) | [CC0](https://polyhaven.com/license) | Brought to other colors while the scene is built |
| `downloads/more` | 41 surfaces, most of them made on a computer | ambientCG | [ambientCG](https://ambientcg.com) | [CC0](https://docs.ambientcg.com/license/) | Shade, roughness, and metal are packed into one picture |
| `downloads/models` | 41 models of furniture, lamps, plants, and dishes | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/models) | [CC0](https://polyhaven.com/license) | Scaled. They are only seen: what is solid is made of our own simple shapes |
| `downloads/skies` | A photograph of the sky and the land around | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/hdris) | [CC0](https://polyhaven.com/license) | Cut for the windows |
| `downloads/made` | Worn paint in other colors, used lacquer, and views through windows and doors | `env/haul/made.py`, from the files above. The views are cut out of the skies | This task | Apache-2.0 | |
| `panda_instanceable.usd`, not in this folder | The Franka Panda arm with its gripper | Franka Robotics and NVIDIA | Isaac Lab loads it from NVIDIA's server when the level starts | [Apache-2.0](https://github.com/isaac-sim/IsaacLab/blob/v2.3.2/docs/licenses/assets/franka-license.txt), as Isaac Lab lists it | Stands on a column and a base that we built, in other paint |
| `OmniPBR.mdl`, `OmniPBR_ClearCoat.mdl`, `OmniGlass.mdl`, not in this folder | The materials that hold these surfaces | NVIDIA | Part of Isaac Sim | [Additional license of Isaac Sim](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/common/license-isaac-sim-additional.html) | |
| `DejaVuSans.ttf`, `DejaVuSans-Bold.ttf`, not in this folder | The letters in the films | The DejaVu team | Part of matplotlib | [DejaVu license](https://github.com/dejavu-fonts/dejavu-fonts/blob/master/LICENSE) | |

These are our own shapes, made by the code in `env/haul/`: the robot without its arm, the cart, the docks, the rooms, the goods, and most of the furniture. They are part of this task under Apache-2.0.

**How to get them.** From the root of the repository:

```bash
python tasks/repo-house-4/env/get_assets.py
```

It makes 463 downloads, 981 MB in all, puts them into `downloads/`, and needs no account. The five houses of this repository use the same files. Set the environment variable `HAUL_REAL` to the full path of one folder, and they share it. The two libraries do not number their versions. So [env/assets.json](env/assets.json) holds the size and the checksum of every file, and a file that has changed is named and left out. Run the script again after an interruption, and it goes on where it stopped.

The level plays the same without these files. Everything is then drawn in plain colors.

**The arm** is not among them. It comes from NVIDIA's server when a game starts, so a game needs the internet. To play without the internet, copy the folder `Robots/FrankaEmika` of Isaac Lab's assets to your computer, and set `HAUL_PANDA_USD` to the path of its `panda_instanceable.usd`.

## Every download

<details>
<summary>135 surfaces, models, and skies, with their makers</summary>

| Name | What it is | Made by | MB |
|---|---|---|---|
| [bark_brown_02](https://polyhaven.com/a/bark_brown_02) | surface: Bark Brown 02 | Rob Tuytel | 6.91 |
| [blue_metal_plate](https://polyhaven.com/a/blue_metal_plate) | surface: Blue Metal Plate | Rob Tuytel | 4.11 |
| [brown_floor_tiles](https://polyhaven.com/a/brown_floor_tiles) | surface: Brown Floor Tilles | Rob Tuytel | 8.19 |
| [brown_leather](https://polyhaven.com/a/brown_leather) | surface: Brown Leather | Rob Tuytel | 7.04 |
| [brown_mud_dry](https://polyhaven.com/a/brown_mud_dry) | surface: Brown Mud Dry | Rob Tuytel | 9.58 |
| [concrete_floor_02](https://polyhaven.com/a/concrete_floor_02) | surface: Concrete Floor 02 | Rob Tuytel | 4.95 |
| [concrete_floor_worn_001](https://polyhaven.com/a/concrete_floor_worn_001) | surface: Concrete Floor Worn 001 | Dimitrios Savva, Rico Cilliers | 2 |
| [concrete_slab_wall](https://polyhaven.com/a/concrete_slab_wall) | surface: Concrete Slab Wall | Dimitrios Savva | 8.23 |
| [concrete_wall_006](https://polyhaven.com/a/concrete_wall_006) | surface: Concrete Wall 006 | Dario Barresi, Charlotte Baglioni | 12.04 |
| [concrete_wall_008](https://polyhaven.com/a/concrete_wall_008) | surface: Concrete Wall 008 | Dario Barresi, Charlotte Baglioni | 7.59 |
| [coral_gravel](https://polyhaven.com/a/coral_gravel) | surface: Coral Gravel | Rob Tuytel | 9.65 |
| [cotton_jersey](https://polyhaven.com/a/cotton_jersey) | surface: Cotton Jersey | colormass, Rico Cilliers | 10.93 |
| [crepe_satin](https://polyhaven.com/a/crepe_satin) | surface: Crepe Satin | colormass, Rico Cilliers | 11.35 |
| [curly_teddy_natural](https://polyhaven.com/a/curly_teddy_natural) | surface: Curly Teddy Natural | colormass, Rico Cilliers | 7.79 |
| [dark_wood](https://polyhaven.com/a/dark_wood) | surface: Dark Wood | Dario Barresi, Dimitrios Savva, Rico Cilliers | 7.1 |
| [fabric_leather_01](https://polyhaven.com/a/fabric_leather_01) | surface: Fabric Leather 01 | Rob Tuytel | 6.88 |
| [flamed_black_veneer](https://polyhaven.com/a/flamed_black_veneer) | surface: Flamed Black Veneer | Jenelle van Heerden | 5.62 |
| [floor_tiles_06](https://polyhaven.com/a/floor_tiles_06) | surface: Floor Tiles 06 | Rob Tuytel | 2.67 |
| [floral_jacquard](https://polyhaven.com/a/floral_jacquard) | surface: Floral Jacquard | colormass, Rico Cilliers | 19.56 |
| [garage_floor](https://polyhaven.com/a/garage_floor) | surface: Garage Floor | Jenelle van Heerden | 8.16 |
| [gingham_check](https://polyhaven.com/a/gingham_check) | surface: Gingham Check | colormass, Rico Cilliers | 13.14 |
| [green_metal_rust](https://polyhaven.com/a/green_metal_rust) | surface: Green Metal Rust | Rob Tuytel | 1.62 |
| [grey_plaster](https://polyhaven.com/a/grey_plaster) | surface: Grey Plaster | Rob Tuytel | 6.17 |
| [herringbone_parquet](https://polyhaven.com/a/herringbone_parquet) | surface: Herringbone Parquet | Jenelle van Heerden, Sergej Majboroda | 7.84 |
| [hessian_230](https://polyhaven.com/a/hessian_230) | surface: Hessian 230 | colormass, Rico Cilliers | 12.28 |
| [lacquered_cherry_wood](https://polyhaven.com/a/lacquered_cherry_wood) | surface: Lacquered Cherry Wood | Jenelle van Heerden, Rico Cilliers | 6.24 |
| [leather_white](https://polyhaven.com/a/leather_white) | surface: Leather White | Rob Tuytel | 10.75 |
| [linoleum_brown](https://polyhaven.com/a/linoleum_brown) | surface: Linoleum Brown | Rob Tuytel | 8.21 |
| [long_white_tiles](https://polyhaven.com/a/long_white_tiles) | surface: Long White Tiles | Jenelle van Heerden, Sergej Majboroda | 7.31 |
| [metal_plate_02](https://polyhaven.com/a/metal_plate_02) | surface: Metal Plate 02 | Rob Tuytel | 7.62 |
| [oak_veneer_01](https://polyhaven.com/a/oak_veneer_01) | surface: Oak Veneer 01 | Jenelle van Heerden | 9.73 |
| [painted_concrete](https://polyhaven.com/a/painted_concrete) | surface: Painted Concrete | Dario Barresi, Dimitrios Savva | 10.81 |
| [painted_metal_shutter](https://polyhaven.com/a/painted_metal_shutter) | surface: Painted Metal Shutter | Dario Barresi, Rico Cilliers, Charlotte Baglioni | 8.14 |
| [painted_plaster_wall](https://polyhaven.com/a/painted_plaster_wall) | surface: Painted Plaster Wall | Amal Kumar | 9.34 |
| [plastered_wall_04](https://polyhaven.com/a/plastered_wall_04) | surface: Plastered Wall 04 | Rob Tuytel | 4.31 |
| [plywood](https://polyhaven.com/a/plywood) | surface: Plywood | Rob Tuytel | 10.89 |
| [raw_plank_wall](https://polyhaven.com/a/raw_plank_wall) | surface: Raw Plank Wall | Dimitrios Savva | 8.18 |
| [rosewood_veneer1](https://polyhaven.com/a/rosewood_veneer1) | surface: Rosewood Veneer1 | Jenelle van Heerden | 6.52 |
| [rough_linen](https://polyhaven.com/a/rough_linen) | surface: Rough Linen | colormass, Rico Cilliers | 12.65 |
| [rough_wood](https://polyhaven.com/a/rough_wood) | surface: Rough Wood | Rob Tuytel | 5.32 |
| [rusty_metal_02](https://polyhaven.com/a/rusty_metal_02) | surface: Rusty Metal 02 | Rob Tuytel | 3.97 |
| [rusty_metal_sheet](https://polyhaven.com/a/rusty_metal_sheet) | surface: Rusty Metal Sheet | Amal Kumar | 7.39 |
| [teak_veneer](https://polyhaven.com/a/teak_veneer) | surface: Teak Veneer | Jenelle van Heerden | 7.9 |
| [thatch_roof_angled](https://polyhaven.com/a/thatch_roof_angled) | surface: Thatch Roof Angled | Rob Tuytel, Dimitrios Savva | 11.52 |
| [velour_velvet](https://polyhaven.com/a/velour_velvet) | surface: Velour Velvet | colormass, Rico Cilliers | 10.53 |
| [weathered_brown_planks](https://polyhaven.com/a/weathered_brown_planks) | surface: Weathered Brown Planks | Dimitrios Savva, Rico Cilliers | 2.77 |
| [white_maple_veneer](https://polyhaven.com/a/white_maple_veneer) | surface: White Maple Veneer | Jenelle van Heerden | 6.51 |
| [whitewashed_brick](https://polyhaven.com/a/whitewashed_brick) | surface: Whitewashed Brick | Charlotte Baglioni | 9.28 |
| [wood_cabinet_worn_long](https://polyhaven.com/a/wood_cabinet_worn_long) | surface: Wood Cabinet Worn Long | Dimitrios Savva, Rico Cilliers | 5.07 |
| [wood_table_001](https://polyhaven.com/a/wood_table_001) | surface: Wood Table 001 | Dimitrios Savva, Rico Cilliers | 2.25 |
| [wood_table_worn](https://polyhaven.com/a/wood_table_worn) | surface: Wood Table Worn | Dimitrios Savva, Rico Cilliers | 9.55 |
| [wool_boucle](https://polyhaven.com/a/wool_boucle) | surface: Wool Boucle | colormass, Rico Cilliers | 15.54 |
| [Carpet012](https://ambientcg.com/view?id=Carpet012) | surface: carpet | ambientCG | 36.59 |
| [DiamondPlate009](https://ambientcg.com/view?id=DiamondPlate009) | surface: diamond plate | ambientCG | 32.06 |
| [Fabric028](https://ambientcg.com/view?id=Fabric028) | surface: fabric | ambientCG | 8.23 |
| [Fingerprints002](https://ambientcg.com/view?id=Fingerprints002) | surface: fingerprints | ambientCG | 5.24 |
| [Lava004](https://ambientcg.com/view?id=Lava004) | surface: lava | ambientCG | 32.37 |
| [Leather014](https://ambientcg.com/view?id=Leather014) | surface: leather | ambientCG | 7.56 |
| [Leather026](https://ambientcg.com/view?id=Leather026) | surface: leather | ambientCG | 6.84 |
| [Leather030](https://ambientcg.com/view?id=Leather030) | surface: leather | ambientCG | 7.53 |
| [Leather037](https://ambientcg.com/view?id=Leather037) | surface: leather | ambientCG | 7.32 |
| [Marble006](https://ambientcg.com/view?id=Marble006) | surface: marble | ambientCG | 14.81 |
| [Marble016](https://ambientcg.com/view?id=Marble016) | surface: marble | ambientCG | 11.92 |
| [Marble020](https://ambientcg.com/view?id=Marble020) | surface: marble | ambientCG | 11.77 |
| [Metal007](https://ambientcg.com/view?id=Metal007) | surface: metal | ambientCG | 4.95 |
| [Metal009](https://ambientcg.com/view?id=Metal009) | surface: metal | ambientCG | 4.77 |
| [Metal012](https://ambientcg.com/view?id=Metal012) | surface: metal | ambientCG | 3.96 |
| [Metal028](https://ambientcg.com/view?id=Metal028) | surface: metal | ambientCG | 7.05 |
| [Metal035](https://ambientcg.com/view?id=Metal035) | surface: metal | ambientCG | 3.74 |
| [Metal038](https://ambientcg.com/view?id=Metal038) | surface: metal | ambientCG | 5.29 |
| [Metal042A](https://ambientcg.com/view?id=Metal042A) | surface: metal | ambientCG | 3.54 |
| [Metal048C](https://ambientcg.com/view?id=Metal048C) | surface: metal | ambientCG | 4.47 |
| [Metal049B](https://ambientcg.com/view?id=Metal049B) | surface: metal | ambientCG | 2.98 |
| [Metal063](https://ambientcg.com/view?id=Metal063) | surface: metal | ambientCG | 5.62 |
| [Paper001](https://ambientcg.com/view?id=Paper001) | surface: paper | ambientCG | 5.03 |
| [Paper003](https://ambientcg.com/view?id=Paper003) | surface: paper | ambientCG | 2.55 |
| [Paper004](https://ambientcg.com/view?id=Paper004) | surface: paper | ambientCG | 7.9 |
| [Paper005](https://ambientcg.com/view?id=Paper005) | surface: paper | ambientCG | 5.35 |
| [Plastic006](https://ambientcg.com/view?id=Plastic006) | surface: plastic | ambientCG | 4.45 |
| [Plastic010](https://ambientcg.com/view?id=Plastic010) | surface: plastic | ambientCG | 3.54 |
| [Plastic012A](https://ambientcg.com/view?id=Plastic012A) | surface: plastic | ambientCG | 6.37 |
| [Plastic018A](https://ambientcg.com/view?id=Plastic018A) | surface: plastic | ambientCG | 6.43 |
| [Rope001](https://ambientcg.com/view?id=Rope001) | surface: rope | ambientCG | 4.23 |
| [Rust004](https://ambientcg.com/view?id=Rust004) | surface: rust | ambientCG | 8.16 |
| [Scratches003](https://ambientcg.com/view?id=Scratches003) | surface: scratches | ambientCG | 5.93 |
| [SurfaceImperfections003](https://ambientcg.com/view?id=SurfaceImperfections003) | surface: surface imperfections | ambientCG | 5.38 |
| [SurfaceImperfections013](https://ambientcg.com/view?id=SurfaceImperfections013) | surface: surface imperfections | ambientCG | 6.98 |
| [Wallpaper001A](https://ambientcg.com/view?id=Wallpaper001A) | surface: wallpaper | ambientCG | 20.35 |
| [Wallpaper001B](https://ambientcg.com/view?id=Wallpaper001B) | surface: wallpaper | ambientCG | 20.15 |
| [Wallpaper001C](https://ambientcg.com/view?id=Wallpaper001C) | surface: wallpaper | ambientCG | 20.72 |
| [Wallpaper002A](https://ambientcg.com/view?id=Wallpaper002A) | surface: wallpaper | ambientCG | 19.6 |
| [Wallpaper002B](https://ambientcg.com/view?id=Wallpaper002B) | surface: wallpaper | ambientCG | 20.18 |
| [Wallpaper002C](https://ambientcg.com/view?id=Wallpaper002C) | surface: wallpaper | ambientCG | 21.2 |
| [Chandelier_01](https://polyhaven.com/a/Chandelier_01) | model: Chandelier 01 | Kirill Sannikov | 2.14 |
| [Chandelier_02](https://polyhaven.com/a/Chandelier_02) | model: Chandelier 02 | Kirill Sannikov | 2.51 |
| [Chandelier_03](https://polyhaven.com/a/Chandelier_03) | model: Chandelier 03 | Kirill Sannikov | 2.67 |
| [GothicCommode_01](https://polyhaven.com/a/GothicCommode_01) | model: Gothic Commode 01 | Kirill Sannikov | 1.67 |
| [Sofa_01](https://polyhaven.com/a/Sofa_01) | model: Sofa 01 | Kirill Sannikov | 2.22 |
| [antique_ceramic_vase_01](https://polyhaven.com/a/antique_ceramic_vase_01) | model: Antique Ceramic Vase 01 | James Ray Cock | 1.16 |
| [book_encyclopedia_set_01](https://polyhaven.com/a/book_encyclopedia_set_01) | model: Book Encyclopedia Set 01 | John Malcolm | 4.68 |
| [brass_candleholders](https://polyhaven.com/a/brass_candleholders) | model: Brass Candleholders | Tina | 9.5 |
| [brass_goblets](https://polyhaven.com/a/brass_goblets) | model: Brass Goblets | Tina | 17.28 |
| [caged_hanging_light](https://polyhaven.com/a/caged_hanging_light) | model: Caged Hanging Light | Ulan Cabanilla | 3.07 |
| [can_rusted](https://polyhaven.com/a/can_rusted) | model: Can Rusted | Rahul Chaudhary | 2.11 |
| [cardboard_box_01](https://polyhaven.com/a/cardboard_box_01) | model: Cardboard Box 01 | Rahul Chaudhary | 2.17 |
| [dining_chair_02](https://polyhaven.com/a/dining_chair_02) | model: Dining Chair 02 | James Ray Cock | 1.92 |
| [electric_stove](https://polyhaven.com/a/electric_stove) | model: Electric Stove | Kuutti Siitonen | 2.05 |
| [fancy_picture_frame_01](https://polyhaven.com/a/fancy_picture_frame_01) | model: Fancy Picture Frame 01 | Rob Tuytel, Rico Cilliers | 2.7 |
| [fancy_picture_frame_02](https://polyhaven.com/a/fancy_picture_frame_02) | model: Fancy Picture Frame 02 | Rob Tuytel, Rico Cilliers | 4.24 |
| [hanging_industrial_lamp](https://polyhaven.com/a/hanging_industrial_lamp) | model: Hanging Industrial Lamp | Kuutti Siitonen | 3.24 |
| [hanging_picture_frame_02](https://polyhaven.com/a/hanging_picture_frame_02) | model: Hanging Picture Frame 02 | James Ray Cock | 0.7 |
| [hanging_picture_frame_03](https://polyhaven.com/a/hanging_picture_frame_03) | model: Hanging Picture Frame 03 | James Ray Cock | 1.26 |
| [industrial_wall_lamp](https://polyhaven.com/a/industrial_wall_lamp) | model: Industrial Wall Lamp | Kuutti Siitonen | 3.78 |
| [jug_01](https://polyhaven.com/a/jug_01) | model: Jug 01 | Kuutti Siitonen | 1.23 |
| [long_life_food](https://polyhaven.com/a/long_life_food) | model: Long Life Food | Mia Pecina Zorko | 2.03 |
| [modern_ceiling_lamp_01](https://polyhaven.com/a/modern_ceiling_lamp_01) | model: Modern Ceiling Lamp 01 | James Ray Cock | 0.44 |
| [modular_electric_cables](https://polyhaven.com/a/modular_electric_cables) | model: Modular Electric Cables | Kuutti Siitonen | 6.02 |
| [modular_industrial_pipes_01](https://polyhaven.com/a/modular_industrial_pipes_01) | model: Modular Industrial Pipes 01 | Jorge Camacho | 4.82 |
| [oil_tin](https://polyhaven.com/a/oil_tin) | model: Oil Tin | Niklas | 2.09 |
| [ornate_mirror_01](https://polyhaven.com/a/ornate_mirror_01) | model: Ornate Mirror 01 | James Ray Cock | 1.32 |
| [pachira_aquatica_01](https://polyhaven.com/a/pachira_aquatica_01) | model: Pachira Aquatica 01 | Rob Tuytel, Rico Cilliers | 5.14 |
| [painted_wooden_cabinet](https://polyhaven.com/a/painted_wooden_cabinet) | model: Painted Wooden Cabinet | Kirill Sannikov | 1.86 |
| [planter_pot_clay](https://polyhaven.com/a/planter_pot_clay) | model: Planter Pot Clay | Amal Kumar | 1.8 |
| [plastic_crate_02](https://polyhaven.com/a/plastic_crate_02) | model: Plastic Crate 02 | Fabi_G | 2 |
| [pot_enamel_01](https://polyhaven.com/a/pot_enamel_01) | model: Pot Enamel 01 | Kuutti Siitonen | 1.74 |
| [power_box_01](https://polyhaven.com/a/power_box_01) | model: Power Box 01 | Rico Cilliers, Yann Kervran | 2.73 |
| [standing_picture_frame_02](https://polyhaven.com/a/standing_picture_frame_02) | model: Standing Picture Frame 02 | James Ray Cock | 0.57 |
| [vintage_grandfather_clock_01](https://polyhaven.com/a/vintage_grandfather_clock_01) | model: Vintage Grandfather Clock 01 | Yann Kervran, James Ray Cock | 7.13 |
| [vintage_oil_lamp](https://polyhaven.com/a/vintage_oil_lamp) | model: Vintage Oil Lamp | Monsta3D | 2.07 |
| [vintage_pocket_watch](https://polyhaven.com/a/vintage_pocket_watch) | model: Vintage Pocket Watch | Tal Swicegood | 6.24 |
| [vintage_suitcase](https://polyhaven.com/a/vintage_suitcase) | model: Vintage Suitcase | Maximilian Schuster | 4.29 |
| [wall_clock](https://polyhaven.com/a/wall_clock) | model: Wall Clock | PierreB3D | 1.56 |
| [wicker_basket_02](https://polyhaven.com/a/wicker_basket_02) | model: Wicker Basket 02 | Kuutti Siitonen | 3.06 |
| [wine_barrel_01](https://polyhaven.com/a/wine_barrel_01) | model: Wine Barrel 01 | James Ray Cock | 2.23 |
| [moonless_golf](https://polyhaven.com/a/moonless_golf) | sky: Moonless Golf | Greg Zaal | 6.69 |

</details>
