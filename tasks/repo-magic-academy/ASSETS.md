# Assets

Everything in the scene that was not made by code in this folder, and every picture that is kept here. No model, picture, or sound was taken from the game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `results/win.webp` | A short moving picture from the film of the winning plan | The authors of this task, in Isaac Sim | This task | Apache-2.0. It shows the assets below | |
| `downloads/textures` | 53 photographed surfaces | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/textures) | [CC0](https://polyhaven.com/license) | Brought to other colors while the scene is built |
| `downloads/more` | 45 surfaces, most of them made on a computer | ambientCG | [ambientCG](https://ambientcg.com) | [CC0](https://docs.ambientcg.com/license/) | Shade, roughness, and metal are packed into one picture |
| `downloads/models` | 41 models of furniture, candles, plants, and dishes | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/models) | [CC0](https://polyhaven.com/license) | Scaled. They are only seen: what is solid is made of our own simple shapes |
| `downloads/skies` | Three photographs of the sky and the land around | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/hdris) | [CC0](https://polyhaven.com/license) | Seen through the windows |
| `downloads/made` | Worn paint in other colors, used lacquer, fire, smoke, and views through windows and doors | `env/haul/made.py`, from the files above. The fire comes from the candle flame of `brass_candleholders`, the views are cut out of the skies, and smoke, soot, and the fireball come from random numbers | This task | Apache-2.0 | |
| `panda_instanceable.usd`, not in this folder | The Franka Panda arm with its gripper | Franka Robotics and NVIDIA | Isaac Lab loads it from NVIDIA's server when the level starts | [Apache-2.0](https://github.com/isaac-sim/IsaacLab/blob/v2.3.2/docs/licenses/assets/franka-license.txt), as Isaac Lab lists it | Stands on a column and a base that we built, in other paint |
| `OmniPBR.mdl`, `OmniPBR_ClearCoat.mdl`, `OmniGlass.mdl`, not in this folder | The materials that hold these surfaces | NVIDIA | Part of Isaac Sim | [Additional license of Isaac Sim](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/common/license-isaac-sim-additional.html) | |
| `DejaVuSans.ttf`, `DejaVuSans-Bold.ttf`, not in this folder | The letters in the films | The DejaVu team | Part of matplotlib | [DejaVu license](https://github.com/dejavu-fonts/dejavu-fonts/blob/master/LICENSE) | |

These are our own shapes, made by the code in `env/haul/`: the robot without its arm, the cart, the docks, the rooms, the goods, and most of the furniture. They are part of this task under Apache-2.0.

**How to get them.** From the root of the repository:

```bash
python tasks/repo-magic-academy/env/get_assets.py
```

It makes 453 downloads, 1,097 MB in all, puts them into `downloads/`, and needs no account. The two libraries do not number their versions. So [env/assets.json](env/assets.json) holds the size and the checksum of every file, and a file that has changed is named and left out. Run the script again after an interruption, and it goes on where it stopped.

The level plays the same without these files. Everything is then drawn in plain colors.

**The arm** is not among them. It comes from NVIDIA's server when a game starts, so a game needs the internet. To play without the internet, copy the folder `Robots/FrankaEmika` of Isaac Lab's assets to your computer, and set `HAUL_PANDA_USD` to the path of its `panda_instanceable.usd`.

## Every download

<details>
<summary>142 surfaces, models, and skies, with their makers</summary>

| Name | What it is | Made by | MB |
|---|---|---|---|
| [american_walnut_veneer](https://polyhaven.com/a/american_walnut_veneer) | surface: American Walnut Veneer | Jenelle van Heerden | 7.34 |
| [bark_brown_02](https://polyhaven.com/a/bark_brown_02) | surface: Bark Brown 02 | Rob Tuytel | 6.91 |
| [blue_metal_plate](https://polyhaven.com/a/blue_metal_plate) | surface: Blue Metal Plate | Rob Tuytel | 4.11 |
| [brown_leather](https://polyhaven.com/a/brown_leather) | surface: Brown Leather | Rob Tuytel | 7.04 |
| [brown_mud_dry](https://polyhaven.com/a/brown_mud_dry) | surface: Brown Mud Dry | Rob Tuytel | 9.58 |
| [castle_brick_01](https://polyhaven.com/a/castle_brick_01) | surface: Castle Brick 01 | Rob Tuytel | 7.54 |
| [castle_wall_slates](https://polyhaven.com/a/castle_wall_slates) | surface: Castle Wall Slates | Rob Tuytel | 7.59 |
| [castle_wall_varriation](https://polyhaven.com/a/castle_wall_varriation) | surface: Castle Wall Variation | Rob Tuytel | 6.85 |
| [coast_sand_01](https://polyhaven.com/a/coast_sand_01) | surface: Coast Sand 01 | Rob Tuytel | 10.88 |
| [cobblestone_floor_04](https://polyhaven.com/a/cobblestone_floor_04) | surface: Cobblestone Floor 04 | Rob Tuytel | 6.1 |
| [concrete_floor_02](https://polyhaven.com/a/concrete_floor_02) | surface: Concrete Floor 02 | Rob Tuytel | 4.95 |
| [crepe_satin](https://polyhaven.com/a/crepe_satin) | surface: Crepe Satin | colormass, Rico Cilliers | 11.35 |
| [dark_rock](https://polyhaven.com/a/dark_rock) | surface: Dark Rock | Amal Kumar | 8.72 |
| [dark_wood](https://polyhaven.com/a/dark_wood) | surface: Dark Wood | Dario Barresi, Dimitrios Savva, Rico Cilliers | 7.1 |
| [dirt](https://polyhaven.com/a/dirt) | surface: Dirt | Charlotte Baglioni | 10.53 |
| [fabric_leather_01](https://polyhaven.com/a/fabric_leather_01) | surface: Fabric Leather 01 | Rob Tuytel | 6.88 |
| [floor_tiles_06](https://polyhaven.com/a/floor_tiles_06) | surface: Floor Tiles 06 | Rob Tuytel | 2.67 |
| [floral_jacquard](https://polyhaven.com/a/floral_jacquard) | surface: Floral Jacquard | colormass, Rico Cilliers | 19.56 |
| [gravel_floor](https://polyhaven.com/a/gravel_floor) | surface: Gravel Floor | Jenelle van Heerden, Matterfield | 15.28 |
| [gravelly_sand](https://polyhaven.com/a/gravelly_sand) | surface: Gravelly Sand | Dario Barresi | 13.77 |
| [grey_plaster](https://polyhaven.com/a/grey_plaster) | surface: Grey Plaster | Rob Tuytel | 6.17 |
| [hangar_concrete_floor](https://polyhaven.com/a/hangar_concrete_floor) | surface: Hangar Concrete Floor | Dimitrios Savva | 8.65 |
| [hessian_230](https://polyhaven.com/a/hessian_230) | surface: Hessian 230 | colormass, Rico Cilliers | 12.28 |
| [lacquered_cherry_wood](https://polyhaven.com/a/lacquered_cherry_wood) | surface: Lacquered Cherry Wood | Jenelle van Heerden, Rico Cilliers | 6.24 |
| [large_grey_tiles](https://polyhaven.com/a/large_grey_tiles) | surface: Large Grey Tiles | Rob Tuytel | 4.73 |
| [leather_white](https://polyhaven.com/a/leather_white) | surface: Leather White | Rob Tuytel | 10.75 |
| [lichen_rock](https://polyhaven.com/a/lichen_rock) | surface: Lichen Rock | Rico Cilliers | 11.83 |
| [marble_01](https://polyhaven.com/a/marble_01) | surface: Marble 01 | Rob Tuytel | 1.89 |
| [medieval_blocks_03](https://polyhaven.com/a/medieval_blocks_03) | surface: Medieval Blocks 03 | Rob Tuytel | 11.2 |
| [metal_plate_02](https://polyhaven.com/a/metal_plate_02) | surface: Metal Plate 02 | Rob Tuytel | 7.62 |
| [oak_veneer_01](https://polyhaven.com/a/oak_veneer_01) | surface: Oak Veneer 01 | Jenelle van Heerden | 9.73 |
| [old_planks_02](https://polyhaven.com/a/old_planks_02) | surface: Old Planks 02 | Rob Tuytel | 4.28 |
| [painted_metal_shutter](https://polyhaven.com/a/painted_metal_shutter) | surface: Painted Metal Shutter | Dario Barresi, Rico Cilliers, Charlotte Baglioni | 8.14 |
| [plastered_wall](https://polyhaven.com/a/plastered_wall) | surface: Plastered Wall | Amal Kumar | 9.32 |
| [plywood](https://polyhaven.com/a/plywood) | surface: Plywood | Rob Tuytel | 10.89 |
| [rock_surface](https://polyhaven.com/a/rock_surface) | surface: Rock Surface | Amal Kumar | 11.51 |
| [rock_wall_08](https://polyhaven.com/a/rock_wall_08) | surface: Rock Wall 08 | Amal Kumar | 10.33 |
| [rosewood_veneer1](https://polyhaven.com/a/rosewood_veneer1) | surface: Rosewood Veneer1 | Jenelle van Heerden | 6.52 |
| [rough_linen](https://polyhaven.com/a/rough_linen) | surface: Rough Linen | colormass, Rico Cilliers | 12.65 |
| [rough_wood](https://polyhaven.com/a/rough_wood) | surface: Rough Wood | Rob Tuytel | 5.32 |
| [rusty_metal_02](https://polyhaven.com/a/rusty_metal_02) | surface: Rusty Metal 02 | Rob Tuytel | 3.97 |
| [slate_floor_02](https://polyhaven.com/a/slate_floor_02) | surface: Slate Floor 02 | Dimitrios Savva | 6.2 |
| [smooth_concrete_floor](https://polyhaven.com/a/smooth_concrete_floor) | surface: Smooth Concrete Floor | Dimitrios Savva | 9.31 |
| [stone_brick_wall_001](https://polyhaven.com/a/stone_brick_wall_001) | surface: Stone Brick Wall 001 | Dimitrios Savva, Rico Cilliers | 3.2 |
| [stone_tiles](https://polyhaven.com/a/stone_tiles) | surface: Stone Tiles | Christopher Melani | 10.91 |
| [thatch_roof_angled](https://polyhaven.com/a/thatch_roof_angled) | surface: Thatch Roof Angled | Rob Tuytel, Dimitrios Savva | 11.52 |
| [velour_velvet](https://polyhaven.com/a/velour_velvet) | surface: Velour Velvet | colormass, Rico Cilliers | 10.53 |
| [weathered_planks](https://polyhaven.com/a/weathered_planks) | surface: Weathered Planks | Dario Barresi, Dimitrios Savva | 7.87 |
| [white_plaster_02](https://polyhaven.com/a/white_plaster_02) | surface: White Plaster 02 | Rob Tuytel | 6.84 |
| [wood_peeling_paint_weathered](https://polyhaven.com/a/wood_peeling_paint_weathered) | surface: Wood Peeling Paint Weathered | Rob Tuytel, Dimitrios Savva | 8.78 |
| [wood_table_worn](https://polyhaven.com/a/wood_table_worn) | surface: Wood Table Worn | Dimitrios Savva, Rico Cilliers | 9.55 |
| [worn_plaster_wall](https://polyhaven.com/a/worn_plaster_wall) | surface: Worn Plaster Wall | Dimitrios Savva | 7.68 |
| [worn_tile_floor](https://polyhaven.com/a/worn_tile_floor) | surface: Worn Tile Floor | Dimitrios Savva | 9.65 |
| [Carpet012](https://ambientcg.com/view?id=Carpet012) | surface: carpet | ambientCG | 36.59 |
| [DiamondPlate009](https://ambientcg.com/view?id=DiamondPlate009) | surface: diamond plate | ambientCG | 32.06 |
| [Fabric022](https://ambientcg.com/view?id=Fabric022) | surface: fabric | ambientCG | 8.46 |
| [Fabric028](https://ambientcg.com/view?id=Fabric028) | surface: fabric | ambientCG | 8.23 |
| [Fingerprints002](https://ambientcg.com/view?id=Fingerprints002) | surface: fingerprints | ambientCG | 5.24 |
| [Ice001](https://ambientcg.com/view?id=Ice001) | surface: ice | ambientCG | 18.75 |
| [Ice002](https://ambientcg.com/view?id=Ice002) | surface: ice | ambientCG | 19.81 |
| [Ice003](https://ambientcg.com/view?id=Ice003) | surface: ice | ambientCG | 15.56 |
| [Lava004](https://ambientcg.com/view?id=Lava004) | surface: lava | ambientCG | 32.37 |
| [Lava005](https://ambientcg.com/view?id=Lava005) | surface: lava | ambientCG | 35.38 |
| [Leather008](https://ambientcg.com/view?id=Leather008) | surface: leather | ambientCG | 8.79 |
| [Leather014](https://ambientcg.com/view?id=Leather014) | surface: leather | ambientCG | 7.56 |
| [Leather026](https://ambientcg.com/view?id=Leather026) | surface: leather | ambientCG | 6.84 |
| [Leather030](https://ambientcg.com/view?id=Leather030) | surface: leather | ambientCG | 7.53 |
| [Leather037](https://ambientcg.com/view?id=Leather037) | surface: leather | ambientCG | 7.32 |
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
| [Metal049A](https://ambientcg.com/view?id=Metal049A) | surface: metal | ambientCG | 2.74 |
| [Metal049B](https://ambientcg.com/view?id=Metal049B) | surface: metal | ambientCG | 2.98 |
| [Metal063](https://ambientcg.com/view?id=Metal063) | surface: metal | ambientCG | 5.62 |
| [Onyx010](https://ambientcg.com/view?id=Onyx010) | surface: onyx | ambientCG | 11.44 |
| [Onyx013](https://ambientcg.com/view?id=Onyx013) | surface: onyx | ambientCG | 12.25 |
| [PaintedMetal009](https://ambientcg.com/view?id=PaintedMetal009) | surface: painted metal | ambientCG | 35.24 |
| [Paper001](https://ambientcg.com/view?id=Paper001) | surface: paper | ambientCG | 5.03 |
| [Paper003](https://ambientcg.com/view?id=Paper003) | surface: paper | ambientCG | 2.55 |
| [Paper004](https://ambientcg.com/view?id=Paper004) | surface: paper | ambientCG | 7.9 |
| [Paper005](https://ambientcg.com/view?id=Paper005) | surface: paper | ambientCG | 5.35 |
| [Plastic010](https://ambientcg.com/view?id=Plastic010) | surface: plastic | ambientCG | 3.54 |
| [Plastic012A](https://ambientcg.com/view?id=Plastic012A) | surface: plastic | ambientCG | 6.37 |
| [Plastic018A](https://ambientcg.com/view?id=Plastic018A) | surface: plastic | ambientCG | 6.43 |
| [Rope001](https://ambientcg.com/view?id=Rope001) | surface: rope | ambientCG | 4.23 |
| [Rust004](https://ambientcg.com/view?id=Rust004) | surface: rust | ambientCG | 8.16 |
| [Scratches003](https://ambientcg.com/view?id=Scratches003) | surface: scratches | ambientCG | 5.93 |
| [SurfaceImperfections003](https://ambientcg.com/view?id=SurfaceImperfections003) | surface: surface imperfections | ambientCG | 5.38 |
| [SurfaceImperfections013](https://ambientcg.com/view?id=SurfaceImperfections013) | surface: surface imperfections | ambientCG | 6.98 |
| [SurfaceImperfections015](https://ambientcg.com/view?id=SurfaceImperfections015) | surface: surface imperfections | ambientCG | 8.2 |
| [Travertine009](https://ambientcg.com/view?id=Travertine009) | surface: travertine | ambientCG | 9.12 |
| [WoodenChair_01](https://polyhaven.com/a/WoodenChair_01) | model: Wooden Chair 01 | Jake Mobley | 1.08 |
| [anthurium_botany_01](https://polyhaven.com/a/anthurium_botany_01) | model: Anthurium Botany 01 | Rob Tuytel, Rico Cilliers | 3.34 |
| [antique_ceramic_vase_01](https://polyhaven.com/a/antique_ceramic_vase_01) | model: Antique Ceramic Vase 01 | James Ray Cock | 1.16 |
| [book_encyclopedia_set_01](https://polyhaven.com/a/book_encyclopedia_set_01) | model: Book Encyclopedia Set 01 | John Malcolm | 4.68 |
| [brass_candleholders](https://polyhaven.com/a/brass_candleholders) | model: Brass Candleholders | Tina | 9.5 |
| [brass_goblets](https://polyhaven.com/a/brass_goblets) | model: Brass Goblets | Tina | 17.28 |
| [brass_pot_02](https://polyhaven.com/a/brass_pot_02) | model: Brass Pot 02 | Rico Cilliers | 1.41 |
| [brass_vase_02](https://polyhaven.com/a/brass_vase_02) | model: Brass Vase 02 | Rico Cilliers | 1.83 |
| [brass_vase_03](https://polyhaven.com/a/brass_vase_03) | model: Brass Vase 03 | Rico Cilliers | 1.58 |
| [calathea_orbifolia_01](https://polyhaven.com/a/calathea_orbifolia_01) | model: Calathea Orbifolia 01 | Rob Tuytel, Rico Cilliers | 1.97 |
| [chemistry_set](https://polyhaven.com/a/chemistry_set) | model: Chemistry Set | Jiří Ptáček | 3.21 |
| [concrete_cat_statue](https://polyhaven.com/a/concrete_cat_statue) | model: Concrete Cat Statue | Rico Cilliers, Riley Queen | 3.1 |
| [fern_02](https://polyhaven.com/a/fern_02) | model: Fern 02 | Rob Tuytel, Rico Cilliers | 1.39 |
| [gallinera_chair](https://polyhaven.com/a/gallinera_chair) | model: Gallinera Chair | Ulan Cabanilla | 2.36 |
| [gothic_statue](https://polyhaven.com/a/gothic_statue) | model: Gothic Statue | Benny Weimer | 11.12 |
| [hanging_picture_frame_03](https://polyhaven.com/a/hanging_picture_frame_03) | model: Hanging Picture Frame 03 | James Ray Cock | 1.26 |
| [horse_statue_01](https://polyhaven.com/a/horse_statue_01) | model: Horse Statue 01 | Rico Cilliers | 2.37 |
| [jug_01](https://polyhaven.com/a/jug_01) | model: Jug 01 | Kuutti Siitonen | 1.23 |
| [lambis_shell](https://polyhaven.com/a/lambis_shell) | model: Lambis Shell | Kuutti Siitonen | 2.25 |
| [large_castle_door](https://polyhaven.com/a/large_castle_door) | model: Large Castle Door | Tina | 11.54 |
| [lion_head](https://polyhaven.com/a/lion_head) | model: Lion Head | Tina | 3.2 |
| [mantel_clock_01](https://polyhaven.com/a/mantel_clock_01) | model: Mantel Clock 01 | Yann Kervran, Rico Cilliers | 6.95 |
| [marble_bust_01](https://polyhaven.com/a/marble_bust_01) | model: Marble Bust 01 | Rico Cilliers | 2.02 |
| [moon_rock_02](https://polyhaven.com/a/moon_rock_02) | model: Moon Rock 02 | Rico Cilliers, Greg Zaal, Jenelle van Heerden | 5.15 |
| [moon_rock_03](https://polyhaven.com/a/moon_rock_03) | model: Moon Rock 03 | Greg Zaal, Rico Cilliers, Jenelle van Heerden | 4.89 |
| [moss_01](https://polyhaven.com/a/moss_01) | model: Moss 01 | Rob Tuytel | 1.1 |
| [planter_pot_clay](https://polyhaven.com/a/planter_pot_clay) | model: Planter Pot Clay | Amal Kumar | 1.8 |
| [potted_plant_01](https://polyhaven.com/a/potted_plant_01) | model: Potted Plant 01 | Rico Cilliers | 6.4 |
| [potted_plant_02](https://polyhaven.com/a/potted_plant_02) | model: Potted Plant 02 | Rico Cilliers | 2.69 |
| [rock_07](https://polyhaven.com/a/rock_07) | model: Rock 07 | Jenelle van Heerden | 6.31 |
| [rusted_spade_01](https://polyhaven.com/a/rusted_spade_01) | model: Rusted Spade 01 | Blemonade | 2.42 |
| [seadogs_compass](https://polyhaven.com/a/seadogs_compass) | model: Seadogs Compass | Benny Weimer | 8.42 |
| [standing_picture_frame_01](https://polyhaven.com/a/standing_picture_frame_01) | model: Standing Picture Frame 01 | James Ray Cock | 0.45 |
| [vintage_binocular](https://polyhaven.com/a/vintage_binocular) | model: Vintage Binoculars | Luke | 2.75 |
| [vintage_microscope](https://polyhaven.com/a/vintage_microscope) | model: Vintage Microscope | Luis José Fernández Rodríguez | 2.31 |
| [vintage_pocket_watch](https://polyhaven.com/a/vintage_pocket_watch) | model: Vintage Pocket Watch | Tal Swicegood | 6.24 |
| [vintage_suitcase](https://polyhaven.com/a/vintage_suitcase) | model: Vintage Suitcase | Maximilian Schuster | 4.29 |
| [watering_can_metal_01](https://polyhaven.com/a/watering_can_metal_01) | model: Watering Can Metal 01 | Charles Nderitu | 2.61 |
| [wicker_basket_02](https://polyhaven.com/a/wicker_basket_02) | model: Wicker Basket 02 | Kuutti Siitonen | 3.06 |
| [wooden_crate_02](https://polyhaven.com/a/wooden_crate_02) | model: Wooden Crate 02 | James Ray Cock, Jurita Burger | 2.24 |
| [wooden_stool_01](https://polyhaven.com/a/wooden_stool_01) | model: Wooden Stool 01 | Kuutti Siitonen | 0.96 |
| [qwantani_night_puresky](https://polyhaven.com/a/qwantani_night_puresky) | sky: Qwantani Night (Pure Sky) | Greg Zaal, Jarod Guest | 5.46 |
| [rogland_clear_night](https://polyhaven.com/a/rogland_clear_night) | sky: Rogland Clear Night | Greg Zaal | 6.84 |
| [snowy_hillside](https://polyhaven.com/a/snowy_hillside) | sky: Snowy Hillside | Andreas Mischok | 6.36 |

</details>
