# Assets

Everything in the scene that was not made by code in this folder, and every picture that is kept here. No model, picture, or sound was taken from the game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `results/win.webp` | A short moving picture from the film of the winning plan | The authors of this task, in Isaac Sim | This task | Apache-2.0. It shows the assets below | |
| `downloads/textures` | 42 photographed surfaces | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/textures) | [CC0](https://polyhaven.com/license) | Brought to other colors while the scene is built |
| `downloads/more` | 36 surfaces, most of them made on a computer | ambientCG | [ambientCG](https://ambientcg.com) | [CC0](https://docs.ambientcg.com/license/) | Shade, roughness, and metal are packed into one picture |
| `downloads/models` | 56 models of furniture, lamps, plants, and dishes | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/models) | [CC0](https://polyhaven.com/license) | Scaled. They are only seen: what is solid is made of our own simple shapes |
| `downloads/skies` | A photograph of the sky and the land around | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/hdris) | [CC0](https://polyhaven.com/license) | Seen through the windows |
| `downloads/made` | Worn paint in other colors, used lacquer, and views through windows and doors | `env/haul/made.py`, from the files above. The views are cut out of the skies | This task | Apache-2.0 | |
| `panda_instanceable.usd`, not in this folder | The Franka Panda arm with its gripper | Franka Robotics and NVIDIA | Isaac Lab loads it from NVIDIA's server when the level starts | [Apache-2.0](https://github.com/isaac-sim/IsaacLab/blob/v2.3.2/docs/licenses/assets/franka-license.txt), as Isaac Lab lists it | Stands on a column and a base that we built, in other paint |
| `OmniPBR.mdl`, `OmniPBR_ClearCoat.mdl`, `OmniGlass.mdl`, not in this folder | The materials that hold these surfaces | NVIDIA | Part of Isaac Sim | [Additional license of Isaac Sim](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/common/license-isaac-sim-additional.html) | |
| `DejaVuSans.ttf`, `DejaVuSans-Bold.ttf`, not in this folder | The letters in the films | The DejaVu team | Part of matplotlib | [DejaVu license](https://github.com/dejavu-fonts/dejavu-fonts/blob/master/LICENSE) | |

These are our own shapes, made by the code in `env/haul/`: the robot without its arm, the cart, the docks, the rooms, the goods, and most of the furniture. They are part of this task under Apache-2.0.

**How to get them.** From the root of the repository:

```bash
python tasks/repo-old-manor/env/get_assets.py
```

It makes 521 downloads, 1,011 MB in all, puts them into `downloads/`, and needs no account. The two libraries do not number their versions. So [env/assets.json](env/assets.json) holds the size and the checksum of every file, and a file that has changed is named and left out. Run the script again after an interruption, and it goes on where it stopped.

The level plays the same without these files. Everything is then drawn in plain colors.

**The arm** is not among them. It comes from NVIDIA's server when a game starts, so a game needs the internet. To play without the internet, copy the folder `Robots/FrankaEmika` of Isaac Lab's assets to your computer, and set `HAUL_PANDA_USD` to the path of its `panda_instanceable.usd`.

## Every download

<details>
<summary>135 surfaces, models, and skies, with their makers</summary>

| Name | What it is | Made by | MB |
|---|---|---|---|
| [american_walnut_veneer](https://polyhaven.com/a/american_walnut_veneer) | surface: American Walnut Veneer | Jenelle van Heerden | 7.34 |
| [bark_brown_02](https://polyhaven.com/a/bark_brown_02) | surface: Bark Brown 02 | Rob Tuytel | 6.91 |
| [blue_metal_plate](https://polyhaven.com/a/blue_metal_plate) | surface: Blue Metal Plate | Rob Tuytel | 4.11 |
| [brown_leather](https://polyhaven.com/a/brown_leather) | surface: Brown Leather | Rob Tuytel | 7.04 |
| [brown_mud_dry](https://polyhaven.com/a/brown_mud_dry) | surface: Brown Mud Dry | Rob Tuytel | 9.58 |
| [castle_brick_07](https://polyhaven.com/a/castle_brick_07) | surface: Castle Brick 07 | Rob Tuytel | 7.38 |
| [concrete_floor_02](https://polyhaven.com/a/concrete_floor_02) | surface: Concrete Floor 02 | Rob Tuytel | 4.95 |
| [concrete_floor_worn_001](https://polyhaven.com/a/concrete_floor_worn_001) | surface: Concrete Floor Worn 001 | Dimitrios Savva, Rico Cilliers | 2 |
| [concrete_slab_wall](https://polyhaven.com/a/concrete_slab_wall) | surface: Concrete Slab Wall | Dimitrios Savva | 8.23 |
| [concrete_wall_006](https://polyhaven.com/a/concrete_wall_006) | surface: Concrete Wall 006 | Dario Barresi, Charlotte Baglioni | 12.04 |
| [concrete_wall_008](https://polyhaven.com/a/concrete_wall_008) | surface: Concrete Wall 008 | Dario Barresi, Charlotte Baglioni | 7.59 |
| [crepe_satin](https://polyhaven.com/a/crepe_satin) | surface: Crepe Satin | colormass, Rico Cilliers | 11.35 |
| [curly_teddy_natural](https://polyhaven.com/a/curly_teddy_natural) | surface: Curly Teddy Natural | colormass, Rico Cilliers | 7.79 |
| [dark_wood](https://polyhaven.com/a/dark_wood) | surface: Dark Wood | Dario Barresi, Dimitrios Savva, Rico Cilliers | 7.1 |
| [fabric_leather_01](https://polyhaven.com/a/fabric_leather_01) | surface: Fabric Leather 01 | Rob Tuytel | 6.88 |
| [flamed_black_veneer](https://polyhaven.com/a/flamed_black_veneer) | surface: Flamed Black Veneer | Jenelle van Heerden | 5.62 |
| [floral_jacquard](https://polyhaven.com/a/floral_jacquard) | surface: Floral Jacquard | colormass, Rico Cilliers | 19.56 |
| [gravel_floor](https://polyhaven.com/a/gravel_floor) | surface: Gravel Floor | Jenelle van Heerden, Matterfield | 15.28 |
| [grey_plaster](https://polyhaven.com/a/grey_plaster) | surface: Grey Plaster | Rob Tuytel | 6.17 |
| [herringbone_parquet](https://polyhaven.com/a/herringbone_parquet) | surface: Herringbone Parquet | Jenelle van Heerden, Sergej Majboroda | 7.84 |
| [leather_white](https://polyhaven.com/a/leather_white) | surface: Leather White | Rob Tuytel | 10.75 |
| [metal_plate_02](https://polyhaven.com/a/metal_plate_02) | surface: Metal Plate 02 | Rob Tuytel | 7.62 |
| [oak_veneer_01](https://polyhaven.com/a/oak_veneer_01) | surface: Oak Veneer 01 | Jenelle van Heerden | 9.73 |
| [painted_metal_shutter](https://polyhaven.com/a/painted_metal_shutter) | surface: Painted Metal Shutter | Dario Barresi, Rico Cilliers, Charlotte Baglioni | 8.14 |
| [plastered_wall](https://polyhaven.com/a/plastered_wall) | surface: Plastered Wall | Amal Kumar | 9.32 |
| [plywood](https://polyhaven.com/a/plywood) | surface: Plywood | Rob Tuytel | 10.89 |
| [rock_surface](https://polyhaven.com/a/rock_surface) | surface: Rock Surface | Amal Kumar | 11.51 |
| [rosewood_veneer1](https://polyhaven.com/a/rosewood_veneer1) | surface: Rosewood Veneer1 | Jenelle van Heerden | 6.52 |
| [rough_linen](https://polyhaven.com/a/rough_linen) | surface: Rough Linen | colormass, Rico Cilliers | 12.65 |
| [rough_wood](https://polyhaven.com/a/rough_wood) | surface: Rough Wood | Rob Tuytel | 5.32 |
| [rust_coarse_01](https://polyhaven.com/a/rust_coarse_01) | surface: Rust Coarse 01 | Dimitrios Savva, Rico Cilliers | 10.73 |
| [rusty_metal_02](https://polyhaven.com/a/rusty_metal_02) | surface: Rusty Metal 02 | Rob Tuytel | 3.97 |
| [sandstone_cracks](https://polyhaven.com/a/sandstone_cracks) | surface: Sandstone Cracks | Rob Tuytel | 8.34 |
| [teak_veneer](https://polyhaven.com/a/teak_veneer) | surface: Teak Veneer | Jenelle van Heerden | 7.9 |
| [thatch_roof_angled](https://polyhaven.com/a/thatch_roof_angled) | surface: Thatch Roof Angled | Rob Tuytel, Dimitrios Savva | 11.52 |
| [velour_velvet](https://polyhaven.com/a/velour_velvet) | surface: Velour Velvet | colormass, Rico Cilliers | 10.53 |
| [weathered_brown_planks](https://polyhaven.com/a/weathered_brown_planks) | surface: Weathered Brown Planks | Dimitrios Savva, Rico Cilliers | 2.77 |
| [weathered_planks](https://polyhaven.com/a/weathered_planks) | surface: Weathered Planks | Dario Barresi, Dimitrios Savva | 7.87 |
| [white_maple_veneer](https://polyhaven.com/a/white_maple_veneer) | surface: White Maple Veneer | Jenelle van Heerden | 6.51 |
| [wood_cabinet_worn_long](https://polyhaven.com/a/wood_cabinet_worn_long) | surface: Wood Cabinet Worn Long | Dimitrios Savva, Rico Cilliers | 5.07 |
| [wood_table_worn](https://polyhaven.com/a/wood_table_worn) | surface: Wood Table Worn | Dimitrios Savva, Rico Cilliers | 9.55 |
| [wool_boucle](https://polyhaven.com/a/wool_boucle) | surface: Wool Boucle | colormass, Rico Cilliers | 15.54 |
| [Carpet012](https://ambientcg.com/view?id=Carpet012) | surface: carpet | ambientCG | 36.59 |
| [DiamondPlate009](https://ambientcg.com/view?id=DiamondPlate009) | surface: diamond plate | ambientCG | 32.06 |
| [Fingerprints002](https://ambientcg.com/view?id=Fingerprints002) | surface: fingerprints | ambientCG | 5.24 |
| [Lava004](https://ambientcg.com/view?id=Lava004) | surface: lava | ambientCG | 32.37 |
| [Leather014](https://ambientcg.com/view?id=Leather014) | surface: leather | ambientCG | 7.56 |
| [Leather026](https://ambientcg.com/view?id=Leather026) | surface: leather | ambientCG | 6.84 |
| [Leather037](https://ambientcg.com/view?id=Leather037) | surface: leather | ambientCG | 7.32 |
| [Marble006](https://ambientcg.com/view?id=Marble006) | surface: marble | ambientCG | 14.81 |
| [Marble016](https://ambientcg.com/view?id=Marble016) | surface: marble | ambientCG | 11.92 |
| [Marble020](https://ambientcg.com/view?id=Marble020) | surface: marble | ambientCG | 11.77 |
| [Marble021](https://ambientcg.com/view?id=Marble021) | surface: marble | ambientCG | 11.43 |
| [Metal007](https://ambientcg.com/view?id=Metal007) | surface: metal | ambientCG | 4.95 |
| [Metal009](https://ambientcg.com/view?id=Metal009) | surface: metal | ambientCG | 4.77 |
| [Metal012](https://ambientcg.com/view?id=Metal012) | surface: metal | ambientCG | 3.96 |
| [Metal028](https://ambientcg.com/view?id=Metal028) | surface: metal | ambientCG | 7.05 |
| [Metal035](https://ambientcg.com/view?id=Metal035) | surface: metal | ambientCG | 3.74 |
| [Metal042A](https://ambientcg.com/view?id=Metal042A) | surface: metal | ambientCG | 3.54 |
| [Metal048C](https://ambientcg.com/view?id=Metal048C) | surface: metal | ambientCG | 4.47 |
| [Metal049A](https://ambientcg.com/view?id=Metal049A) | surface: metal | ambientCG | 2.74 |
| [Metal063](https://ambientcg.com/view?id=Metal063) | surface: metal | ambientCG | 5.62 |
| [PaintedMetal009](https://ambientcg.com/view?id=PaintedMetal009) | surface: painted metal | ambientCG | 35.24 |
| [Paper001](https://ambientcg.com/view?id=Paper001) | surface: paper | ambientCG | 5.03 |
| [Paper005](https://ambientcg.com/view?id=Paper005) | surface: paper | ambientCG | 5.35 |
| [Plastic006](https://ambientcg.com/view?id=Plastic006) | surface: plastic | ambientCG | 4.45 |
| [Plastic010](https://ambientcg.com/view?id=Plastic010) | surface: plastic | ambientCG | 3.54 |
| [Plastic012A](https://ambientcg.com/view?id=Plastic012A) | surface: plastic | ambientCG | 6.37 |
| [Rope001](https://ambientcg.com/view?id=Rope001) | surface: rope | ambientCG | 4.23 |
| [Scratches003](https://ambientcg.com/view?id=Scratches003) | surface: scratches | ambientCG | 5.93 |
| [SurfaceImperfections003](https://ambientcg.com/view?id=SurfaceImperfections003) | surface: surface imperfections | ambientCG | 5.38 |
| [SurfaceImperfections013](https://ambientcg.com/view?id=SurfaceImperfections013) | surface: surface imperfections | ambientCG | 6.98 |
| [Wallpaper001A](https://ambientcg.com/view?id=Wallpaper001A) | surface: wallpaper | ambientCG | 20.35 |
| [Wallpaper001B](https://ambientcg.com/view?id=Wallpaper001B) | surface: wallpaper | ambientCG | 20.15 |
| [Wallpaper001C](https://ambientcg.com/view?id=Wallpaper001C) | surface: wallpaper | ambientCG | 20.72 |
| [Wallpaper002A](https://ambientcg.com/view?id=Wallpaper002A) | surface: wallpaper | ambientCG | 19.6 |
| [Wallpaper002B](https://ambientcg.com/view?id=Wallpaper002B) | surface: wallpaper | ambientCG | 20.18 |
| [Wallpaper002C](https://ambientcg.com/view?id=Wallpaper002C) | surface: wallpaper | ambientCG | 21.2 |
| [ArmChair_01](https://polyhaven.com/a/ArmChair_01) | model: Arm Chair 01 | Kirill Sannikov | 2.81 |
| [Chandelier_01](https://polyhaven.com/a/Chandelier_01) | model: Chandelier 01 | Kirill Sannikov | 2.14 |
| [Chandelier_02](https://polyhaven.com/a/Chandelier_02) | model: Chandelier 02 | Kirill Sannikov | 2.51 |
| [Chandelier_03](https://polyhaven.com/a/Chandelier_03) | model: Chandelier 03 | Kirill Sannikov | 2.67 |
| [ClassicConsole_01](https://polyhaven.com/a/ClassicConsole_01) | model: Classic Console 01 | Kirill Sannikov | 2.04 |
| [GothicCabinet_01](https://polyhaven.com/a/GothicCabinet_01) | model: Gothic Cabinet 01 | Kirill Sannikov | 2.12 |
| [Rockingchair_01](https://polyhaven.com/a/Rockingchair_01) | model: Rockingchair 01 | Jorge Camacho | 0.8 |
| [anthurium_botany_01](https://polyhaven.com/a/anthurium_botany_01) | model: Anthurium Botany 01 | Rob Tuytel, Rico Cilliers | 3.34 |
| [antique_ceramic_vase_01](https://polyhaven.com/a/antique_ceramic_vase_01) | model: Antique Ceramic Vase 01 | James Ray Cock | 1.16 |
| [antique_estoc](https://polyhaven.com/a/antique_estoc) | model: Antique Estoc | James Ray Cock, Ulan Cabanilla | 2.53 |
| [bench_vice_01](https://polyhaven.com/a/bench_vice_01) | model: Bench Vice 01 | Yann Kervran, Antanas Kep | 2.44 |
| [book_encyclopedia_set_01](https://polyhaven.com/a/book_encyclopedia_set_01) | model: Book Encyclopedia Set 01 | John Malcolm | 4.68 |
| [brass_candleholders](https://polyhaven.com/a/brass_candleholders) | model: Brass Candleholders | Tina | 9.5 |
| [brass_goblets](https://polyhaven.com/a/brass_goblets) | model: Brass Goblets | Tina | 17.28 |
| [caged_hanging_light](https://polyhaven.com/a/caged_hanging_light) | model: Caged Hanging Light | Ulan Cabanilla | 3.07 |
| [calathea_orbifolia_01](https://polyhaven.com/a/calathea_orbifolia_01) | model: Calathea Orbifolia 01 | Rob Tuytel, Rico Cilliers | 1.97 |
| [can_rusted](https://polyhaven.com/a/can_rusted) | model: Can Rusted | Rahul Chaudhary | 2.11 |
| [chess_set](https://polyhaven.com/a/chess_set) | model: Chess Set | Riley Queen | 19.65 |
| [chinese_screen_panels](https://polyhaven.com/a/chinese_screen_panels) | model: Chinese Screen Panels | Kirill Sannikov | 1.69 |
| [concrete_cat_statue](https://polyhaven.com/a/concrete_cat_statue) | model: Concrete Cat Statue | Rico Cilliers, Riley Queen | 3.1 |
| [crowbar_01](https://polyhaven.com/a/crowbar_01) | model: Crowbar 01 | Alexander Otterbeck | 1.59 |
| [fancy_picture_frame_01](https://polyhaven.com/a/fancy_picture_frame_01) | model: Fancy Picture Frame 01 | Rob Tuytel, Rico Cilliers | 2.7 |
| [fancy_picture_frame_02](https://polyhaven.com/a/fancy_picture_frame_02) | model: Fancy Picture Frame 02 | Rob Tuytel, Rico Cilliers | 4.24 |
| [fern_02](https://polyhaven.com/a/fern_02) | model: Fern 02 | Rob Tuytel, Rico Cilliers | 1.39 |
| [fishermans_hat](https://polyhaven.com/a/fishermans_hat) | model: Fishermans Hat | PierreB3D | 2.34 |
| [gothic_statue](https://polyhaven.com/a/gothic_statue) | model: Gothic Statue | Benny Weimer | 11.12 |
| [handsaw_wood](https://polyhaven.com/a/handsaw_wood) | model: Handsaw Wood | Konrad Szałankiewicz | 2.48 |
| [hanging_picture_frame_03](https://polyhaven.com/a/hanging_picture_frame_03) | model: Hanging Picture Frame 03 | James Ray Cock | 1.26 |
| [industrial_wall_lamp](https://polyhaven.com/a/industrial_wall_lamp) | model: Industrial Wall Lamp | Kuutti Siitonen | 3.78 |
| [jug_01](https://polyhaven.com/a/jug_01) | model: Jug 01 | Kuutti Siitonen | 1.23 |
| [kite_shield](https://polyhaven.com/a/kite_shield) | model: Kite Shield | Ulan Cabanilla | 3.82 |
| [lion_head](https://polyhaven.com/a/lion_head) | model: Lion Head | Tina | 3.2 |
| [marble_bust_01](https://polyhaven.com/a/marble_bust_01) | model: Marble Bust 01 | Rico Cilliers | 2.02 |
| [metal_toolbox](https://polyhaven.com/a/metal_toolbox) | model: Metal Toolbox | Mateusz Sadek | 2.75 |
| [modular_electric_cables](https://polyhaven.com/a/modular_electric_cables) | model: Modular Electric Cables | Kuutti Siitonen | 6.02 |
| [modular_industrial_pipes_01](https://polyhaven.com/a/modular_industrial_pipes_01) | model: Modular Industrial Pipes 01 | Jorge Camacho | 4.82 |
| [moss_01](https://polyhaven.com/a/moss_01) | model: Moss 01 | Rob Tuytel | 1.1 |
| [oil_tin](https://polyhaven.com/a/oil_tin) | model: Oil Tin | Niklas | 2.09 |
| [ornate_mirror_01](https://polyhaven.com/a/ornate_mirror_01) | model: Ornate Mirror 01 | James Ray Cock | 1.32 |
| [outdoor_table_chair_set_01](https://polyhaven.com/a/outdoor_table_chair_set_01) | model: Outdoor Table Chair Set 01 | James Ray Cock | 1.24 |
| [pachira_aquatica_01](https://polyhaven.com/a/pachira_aquatica_01) | model: Pachira Aquatica 01 | Rob Tuytel, Rico Cilliers | 5.14 |
| [planter_pot_clay](https://polyhaven.com/a/planter_pot_clay) | model: Planter Pot Clay | Amal Kumar | 1.8 |
| [potted_plant_01](https://polyhaven.com/a/potted_plant_01) | model: Potted Plant 01 | Rico Cilliers | 6.4 |
| [potted_plant_02](https://polyhaven.com/a/potted_plant_02) | model: Potted Plant 02 | Rico Cilliers | 2.69 |
| [potted_plant_04](https://polyhaven.com/a/potted_plant_04) | model: Potted Plant 04 | James Ray Cock | 2.12 |
| [power_box_01](https://polyhaven.com/a/power_box_01) | model: Power Box 01 | Rico Cilliers, Yann Kervran | 2.73 |
| [standing_picture_frame_01](https://polyhaven.com/a/standing_picture_frame_01) | model: Standing Picture Frame 01 | James Ray Cock | 0.45 |
| [tea_set_01](https://polyhaven.com/a/tea_set_01) | model: Tea Set 01 | James Ray Cock, Rico Cilliers, Jurita Burger | 5.18 |
| [vintage_grandfather_clock_01](https://polyhaven.com/a/vintage_grandfather_clock_01) | model: Vintage Grandfather Clock 01 | Yann Kervran, James Ray Cock | 7.13 |
| [vintage_pocket_watch](https://polyhaven.com/a/vintage_pocket_watch) | model: Vintage Pocket Watch | Tal Swicegood | 6.24 |
| [wild_rooibos_bush](https://polyhaven.com/a/wild_rooibos_bush) | model: Wild Rooibos Bush | James Ray Cock, Jenelle van Heerden | 2.58 |
| [wine_barrel_01](https://polyhaven.com/a/wine_barrel_01) | model: Wine Barrel 01 | James Ray Cock | 2.23 |
| [wooden_axe](https://polyhaven.com/a/wooden_axe) | model: Wooden Axe | Ulan Cabanilla | 2.03 |
| [wooden_barrels_01](https://polyhaven.com/a/wooden_barrels_01) | model: Wooden Barrels 01 | James Ray Cock | 23.8 |
| [wooden_bucket_01](https://polyhaven.com/a/wooden_bucket_01) | model: Wooden Bucket 01 | James Ray Cock | 2.33 |
| [wooden_bucket_02](https://polyhaven.com/a/wooden_bucket_02) | model: Wooden Bucket 02 | James Ray Cock | 2.51 |
| [moonless_golf](https://polyhaven.com/a/moonless_golf) | sky: Moonless Golf | Greg Zaal | 6.69 |

</details>
