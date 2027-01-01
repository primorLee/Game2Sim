# Assets

Everything in the scene that was not made by code in this folder, and every picture that is kept here. No model, picture, or sound was taken from the game.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `results/win.webp` | A short moving picture from the film of the winning plan | The authors of this task, in Isaac Sim | This task | Apache-2.0. It shows the assets below | |
| `downloads/textures` | 51 photographed surfaces | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/textures) | [CC0](https://polyhaven.com/license) | Brought to other colors while the scene is built |
| `downloads/more` | 44 surfaces, most of them made on a computer | ambientCG | [ambientCG](https://ambientcg.com) | [CC0](https://docs.ambientcg.com/license/) | Shade, roughness, and metal are packed into one picture |
| `downloads/models` | 29 models of sculptures, picture frames, lamps, and cakes | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/models) | [CC0](https://polyhaven.com/license) | Scaled. They are only seen: what is solid is made of our own simple shapes |
| `downloads/skies` | A photograph of the sky and the land around | [Listed below](#every-download) | [Poly Haven](https://polyhaven.com/hdris) | [CC0](https://polyhaven.com/license) | Seen through the skylight |
| `downloads/made` | Worn paint in other colors and used lacquer | `env/haul/made.py`, from the files above. | This task | Apache-2.0 | |
| `panda_instanceable.usd`, not in this folder | The Franka Panda arm with its gripper | Franka Robotics and NVIDIA | Isaac Lab loads it from NVIDIA's server when the level starts | [Apache-2.0](https://github.com/isaac-sim/IsaacLab/blob/v2.3.2/docs/licenses/assets/franka-license.txt), as Isaac Lab lists it | Stands on a column and a base that we built, in other paint |
| `OmniPBR.mdl`, `OmniPBR_ClearCoat.mdl`, `OmniGlass.mdl`, not in this folder | The materials that hold these surfaces | NVIDIA | Part of Isaac Sim | [Additional license of Isaac Sim](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/common/license-isaac-sim-additional.html) | |
| `DejaVuSans.ttf`, `DejaVuSans-Bold.ttf`, not in this folder | The letters in the films | The DejaVu team | Part of matplotlib | [DejaVu license](https://github.com/dejavu-fonts/dejavu-fonts/blob/master/LICENSE) | |

These are our own shapes, made by the code in `env/haul/`: the robot without its arm, the cart, the docks, the rooms, the goods, and most of the furniture. They are part of this task under Apache-2.0.

**How to get them.** From the root of the repository:

```bash
python tasks/repo-dark-museum/env/get_assets.py
```

It makes 372 downloads, 960 MB in all, puts them into `downloads/`, and needs no account. The two libraries do not number their versions. So [env/assets.json](env/assets.json) holds the size and the checksum of every file, and a file that has changed is named and left out. Run the script again after an interruption, and it goes on where it stopped.

The level plays the same without these files. Everything is then drawn in plain colors.

**The arm** is not among them. It comes from NVIDIA's server when a game starts, so a game needs the internet. To play without the internet, copy the folder `Robots/FrankaEmika` of Isaac Lab's assets to your computer, and set `HAUL_PANDA_USD` to the path of its `panda_instanceable.usd`.

## Every download

<details>
<summary>125 surfaces, models, and skies, with their makers</summary>

| Name | What it is | Made by | MB |
|---|---|---|---|
| [blue_metal_plate](https://polyhaven.com/a/blue_metal_plate) | surface: Blue Metal Plate | Rob Tuytel | 4.11 |
| [brown_leather](https://polyhaven.com/a/brown_leather) | surface: Brown Leather | Rob Tuytel | 7.04 |
| [caban](https://polyhaven.com/a/caban) | surface: Caban | colormass, Rico Cilliers | 10.32 |
| [concrete_floor_02](https://polyhaven.com/a/concrete_floor_02) | surface: Concrete Floor 02 | Rob Tuytel | 4.95 |
| [concrete_floor_worn_001](https://polyhaven.com/a/concrete_floor_worn_001) | surface: Concrete Floor Worn 001 | Dimitrios Savva, Rico Cilliers | 2 |
| [concrete_slab_wall](https://polyhaven.com/a/concrete_slab_wall) | surface: Concrete Slab Wall | Dimitrios Savva | 8.23 |
| [concrete_wall_006](https://polyhaven.com/a/concrete_wall_006) | surface: Concrete Wall 006 | Dario Barresi, Charlotte Baglioni | 12.04 |
| [concrete_wall_008](https://polyhaven.com/a/concrete_wall_008) | surface: Concrete Wall 008 | Dario Barresi, Charlotte Baglioni | 7.59 |
| [crepe_satin](https://polyhaven.com/a/crepe_satin) | surface: Crepe Satin | colormass, Rico Cilliers | 11.35 |
| [curly_teddy_natural](https://polyhaven.com/a/curly_teddy_natural) | surface: Curly Teddy Natural | colormass, Rico Cilliers | 7.79 |
| [dark_wood](https://polyhaven.com/a/dark_wood) | surface: Dark Wood | Dario Barresi, Dimitrios Savva, Rico Cilliers | 7.1 |
| [dirty_carpet](https://polyhaven.com/a/dirty_carpet) | surface: Dirty Carpet | Rohit Seervi | 12.77 |
| [dry_ground_01](https://polyhaven.com/a/dry_ground_01) | surface: Dry Ground 01 | Rob Tuytel | 4.41 |
| [fabric_leather_01](https://polyhaven.com/a/fabric_leather_01) | surface: Fabric Leather 01 | Rob Tuytel | 6.88 |
| [garage_floor](https://polyhaven.com/a/garage_floor) | surface: Garage Floor | Jenelle van Heerden | 8.16 |
| [green_metal_rust](https://polyhaven.com/a/green_metal_rust) | surface: Green Metal Rust | Rob Tuytel | 1.62 |
| [grey_plaster](https://polyhaven.com/a/grey_plaster) | surface: Grey Plaster | Rob Tuytel | 6.17 |
| [hangar_concrete_floor](https://polyhaven.com/a/hangar_concrete_floor) | surface: Hangar Concrete Floor | Dimitrios Savva | 8.65 |
| [hessian_230](https://polyhaven.com/a/hessian_230) | surface: Hessian 230 | colormass, Rico Cilliers | 12.28 |
| [lacquered_cherry_wood](https://polyhaven.com/a/lacquered_cherry_wood) | surface: Lacquered Cherry Wood | Jenelle van Heerden, Rico Cilliers | 6.24 |
| [leather_white](https://polyhaven.com/a/leather_white) | surface: Leather White | Rob Tuytel | 10.75 |
| [long_white_tiles](https://polyhaven.com/a/long_white_tiles) | surface: Long White Tiles | Jenelle van Heerden, Sergej Majboroda | 7.31 |
| [metal_plate_02](https://polyhaven.com/a/metal_plate_02) | surface: Metal Plate 02 | Rob Tuytel | 7.62 |
| [oak_veneer_01](https://polyhaven.com/a/oak_veneer_01) | surface: Oak Veneer 01 | Jenelle van Heerden | 9.73 |
| [oriented_strand_board](https://polyhaven.com/a/oriented_strand_board) | surface: Oriented Strand Board | Dimitrios Savva | 12.73 |
| [painted_brick](https://polyhaven.com/a/painted_brick) | surface: Painted Brick | Amal Kumar | 9.84 |
| [painted_metal_shutter](https://polyhaven.com/a/painted_metal_shutter) | surface: Painted Metal Shutter | Dario Barresi, Rico Cilliers, Charlotte Baglioni | 8.14 |
| [painted_plaster_wall](https://polyhaven.com/a/painted_plaster_wall) | surface: Painted Plaster Wall | Amal Kumar | 9.34 |
| [plastered_wall](https://polyhaven.com/a/plastered_wall) | surface: Plastered Wall | Amal Kumar | 9.32 |
| [plastered_wall_04](https://polyhaven.com/a/plastered_wall_04) | surface: Plastered Wall 04 | Rob Tuytel | 4.31 |
| [plywood](https://polyhaven.com/a/plywood) | surface: Plywood | Rob Tuytel | 10.89 |
| [red_brick](https://polyhaven.com/a/red_brick) | surface: Red Brick | Rob Tuytel | 10.3 |
| [rock_surface](https://polyhaven.com/a/rock_surface) | surface: Rock Surface | Amal Kumar | 11.51 |
| [rough_linen](https://polyhaven.com/a/rough_linen) | surface: Rough Linen | colormass, Rico Cilliers | 12.65 |
| [rough_wood](https://polyhaven.com/a/rough_wood) | surface: Rough Wood | Rob Tuytel | 5.32 |
| [rust_coarse_01](https://polyhaven.com/a/rust_coarse_01) | surface: Rust Coarse 01 | Dimitrios Savva, Rico Cilliers | 10.73 |
| [rusty_metal_02](https://polyhaven.com/a/rusty_metal_02) | surface: Rusty Metal 02 | Rob Tuytel | 3.97 |
| [rusty_painted_metal](https://polyhaven.com/a/rusty_painted_metal) | surface: Rusty Painted Metal | Amal Kumar | 5.78 |
| [sandstone_cracks](https://polyhaven.com/a/sandstone_cracks) | surface: Sandstone Cracks | Rob Tuytel | 8.34 |
| [teak_veneer](https://polyhaven.com/a/teak_veneer) | surface: Teak Veneer | Jenelle van Heerden | 7.9 |
| [terrazzo_tiles](https://polyhaven.com/a/terrazzo_tiles) | surface: Terrazzo Tiles | Amal Kumar | 7.09 |
| [thatch_roof_angled](https://polyhaven.com/a/thatch_roof_angled) | surface: Thatch Roof Angled | Rob Tuytel, Dimitrios Savva | 11.52 |
| [velour_velvet](https://polyhaven.com/a/velour_velvet) | surface: Velour Velvet | colormass, Rico Cilliers | 10.53 |
| [weathered_brown_planks](https://polyhaven.com/a/weathered_brown_planks) | surface: Weathered Brown Planks | Dimitrios Savva, Rico Cilliers | 2.77 |
| [white_maple_veneer](https://polyhaven.com/a/white_maple_veneer) | surface: White Maple Veneer | Jenelle van Heerden | 6.51 |
| [white_plaster_02](https://polyhaven.com/a/white_plaster_02) | surface: White Plaster 02 | Rob Tuytel | 6.84 |
| [wood_cabinet_worn_long](https://polyhaven.com/a/wood_cabinet_worn_long) | surface: Wood Cabinet Worn Long | Dimitrios Savva, Rico Cilliers | 5.07 |
| [wood_table_001](https://polyhaven.com/a/wood_table_001) | surface: Wood Table 001 | Dimitrios Savva, Rico Cilliers | 2.25 |
| [wood_table_worn](https://polyhaven.com/a/wood_table_worn) | surface: Wood Table Worn | Dimitrios Savva, Rico Cilliers | 9.55 |
| [wool_boucle](https://polyhaven.com/a/wool_boucle) | surface: Wool Boucle | colormass, Rico Cilliers | 4.61 |
| [worn_plaster_wall](https://polyhaven.com/a/worn_plaster_wall) | surface: Worn Plaster Wall | Dimitrios Savva | 7.68 |
| [Cardboard001](https://ambientcg.com/view?id=Cardboard001) | surface: cardboard | ambientCG | 6.71 |
| [Carpet001](https://ambientcg.com/view?id=Carpet001) | surface: carpet | ambientCG | 29.56 |
| [Carpet012](https://ambientcg.com/view?id=Carpet012) | surface: carpet | ambientCG | 36.59 |
| [CorrugatedSteel005](https://ambientcg.com/view?id=CorrugatedSteel005) | surface: corrugated steel | ambientCG | 19.49 |
| [DiamondPlate009](https://ambientcg.com/view?id=DiamondPlate009) | surface: diamond plate | ambientCG | 32.06 |
| [Fabric022](https://ambientcg.com/view?id=Fabric022) | surface: fabric | ambientCG | 8.46 |
| [Fabric028](https://ambientcg.com/view?id=Fabric028) | surface: fabric | ambientCG | 8.23 |
| [Fingerprints002](https://ambientcg.com/view?id=Fingerprints002) | surface: fingerprints | ambientCG | 5.24 |
| [Leather014](https://ambientcg.com/view?id=Leather014) | surface: leather | ambientCG | 7.56 |
| [Leather026](https://ambientcg.com/view?id=Leather026) | surface: leather | ambientCG | 6.84 |
| [Leather037](https://ambientcg.com/view?id=Leather037) | surface: leather | ambientCG | 7.32 |
| [Marble006](https://ambientcg.com/view?id=Marble006) | surface: marble | ambientCG | 14.81 |
| [Marble012](https://ambientcg.com/view?id=Marble012) | surface: marble | ambientCG | 14.79 |
| [Marble016](https://ambientcg.com/view?id=Marble016) | surface: marble | ambientCG | 11.92 |
| [Marble020](https://ambientcg.com/view?id=Marble020) | surface: marble | ambientCG | 11.77 |
| [Marble021](https://ambientcg.com/view?id=Marble021) | surface: marble | ambientCG | 11.43 |
| [Metal007](https://ambientcg.com/view?id=Metal007) | surface: metal | ambientCG | 4.95 |
| [Metal009](https://ambientcg.com/view?id=Metal009) | surface: metal | ambientCG | 4.77 |
| [Metal012](https://ambientcg.com/view?id=Metal012) | surface: metal | ambientCG | 3.96 |
| [Metal028](https://ambientcg.com/view?id=Metal028) | surface: metal | ambientCG | 7.05 |
| [Metal035](https://ambientcg.com/view?id=Metal035) | surface: metal | ambientCG | 3.74 |
| [Metal038](https://ambientcg.com/view?id=Metal038) | surface: metal | ambientCG | 5.29 |
| [Metal042A](https://ambientcg.com/view?id=Metal042A) | surface: metal | ambientCG | 3.54 |
| [Metal048C](https://ambientcg.com/view?id=Metal048C) | surface: metal | ambientCG | 4.47 |
| [Metal049A](https://ambientcg.com/view?id=Metal049A) | surface: metal | ambientCG | 2.74 |
| [Metal063](https://ambientcg.com/view?id=Metal063) | surface: metal | ambientCG | 5.62 |
| [Onyx010](https://ambientcg.com/view?id=Onyx010) | surface: onyx | ambientCG | 11.44 |
| [PaintedMetal004](https://ambientcg.com/view?id=PaintedMetal004) | surface: painted metal | ambientCG | 25.75 |
| [PaintedMetal009](https://ambientcg.com/view?id=PaintedMetal009) | surface: painted metal | ambientCG | 35.24 |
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
| [Snow006](https://ambientcg.com/view?id=Snow006) | surface: snow | ambientCG | 28.72 |
| [SurfaceImperfections003](https://ambientcg.com/view?id=SurfaceImperfections003) | surface: surface imperfections | ambientCG | 5.38 |
| [SurfaceImperfections013](https://ambientcg.com/view?id=SurfaceImperfections013) | surface: surface imperfections | ambientCG | 6.98 |
| [Wicker010A](https://ambientcg.com/view?id=Wicker010A) | surface: wicker | ambientCG | 7.22 |
| [Barrel_01](https://polyhaven.com/a/Barrel_01) | model: Barrel_01 | Jorge Camacho | 0.69 |
| [Barrel_02](https://polyhaven.com/a/Barrel_02) | model: Barrel 02 | Jorge Camacho | 0.42 |
| [Television_01](https://polyhaven.com/a/Television_01) | model: Television 01 | Gabriel Radić | 0.53 |
| [antique_ceramic_vase_01](https://polyhaven.com/a/antique_ceramic_vase_01) | model: Antique Ceramic Vase 01 | James Ray Cock | 1.16 |
| [book_encyclopedia_set_01](https://polyhaven.com/a/book_encyclopedia_set_01) | model: Book Encyclopedia Set 01 | John Malcolm | 4.68 |
| [brass_goblets](https://polyhaven.com/a/brass_goblets) | model: Brass Goblets | Tina | 17.28 |
| [caged_hanging_light](https://polyhaven.com/a/caged_hanging_light) | model: Caged Hanging Light | Ulan Cabanilla | 3.07 |
| [cardboard_box_01](https://polyhaven.com/a/cardboard_box_01) | model: Cardboard Box 01 | Rahul Chaudhary | 2.17 |
| [carrot_cake](https://polyhaven.com/a/carrot_cake) | model: Carrot Cake | Greg Zaal, James Ray Cock | 3.36 |
| [croissant](https://polyhaven.com/a/croissant) | model: Croissant | Greg Zaal, Dario Barresi | 2.1 |
| [fancy_picture_frame_01](https://polyhaven.com/a/fancy_picture_frame_01) | model: Fancy Picture Frame 01 | Rob Tuytel, Rico Cilliers | 2.7 |
| [fancy_picture_frame_02](https://polyhaven.com/a/fancy_picture_frame_02) | model: Fancy Picture Frame 02 | Rob Tuytel, Rico Cilliers | 4.24 |
| [filmstrip_projector_8mm](https://polyhaven.com/a/filmstrip_projector_8mm) | model: Filmstrip Projector 8mm | PeterM | 3.14 |
| [fire_alarm](https://polyhaven.com/a/fire_alarm) | model: Fire Alarm | Slinc | 1.95 |
| [flood_lights](https://polyhaven.com/a/flood_lights) | model: Flood Lights | James Ray Cock | 6.88 |
| [horse_head](https://polyhaven.com/a/horse_head) | model: Horse Head | Tina | 1.77 |
| [industrial_wall_lamp](https://polyhaven.com/a/industrial_wall_lamp) | model: Industrial Wall Lamp | Kuutti Siitonen | 3.78 |
| [jug_01](https://polyhaven.com/a/jug_01) | model: Jug 01 | Kuutti Siitonen | 1.23 |
| [lion_head](https://polyhaven.com/a/lion_head) | model: Lion Head | Tina | 3.2 |
| [marble_bust_01](https://polyhaven.com/a/marble_bust_01) | model: Marble Bust 01 | Rico Cilliers | 2.02 |
| [modular_electric_cables](https://polyhaven.com/a/modular_electric_cables) | model: Modular Electric Cables | Kuutti Siitonen | 6.02 |
| [modular_industrial_pipes_01](https://polyhaven.com/a/modular_industrial_pipes_01) | model: Modular Industrial Pipes 01 | Jorge Camacho | 4.82 |
| [office_notepads](https://polyhaven.com/a/office_notepads) | model: Office Notepads | Ulan Cabanilla | 1.33 |
| [postcard_set_01](https://polyhaven.com/a/postcard_set_01) | model: Postcard Set 01 | James Ray Cock, Jurita Burger | 0.52 |
| [power_box_01](https://polyhaven.com/a/power_box_01) | model: Power Box 01 | Rico Cilliers, Yann Kervran | 2.73 |
| [security_camera_02](https://polyhaven.com/a/security_camera_02) | model: Security Camera 02 | Garrison Gager, Yann Kervran | 1.69 |
| [strawberry_chocolate_cake](https://polyhaven.com/a/strawberry_chocolate_cake) | model: Strawberry Chocolate Cake | Kuutti Siitonen | 3.33 |
| [television_02](https://polyhaven.com/a/television_02) | model: Television 02 | Benny Weimer | 1.24 |
| [vintage_pocket_watch](https://polyhaven.com/a/vintage_pocket_watch) | model: Vintage Pocket Watch | Tal Swicegood | 6.24 |
| [kloppenheim_02_puresky](https://polyhaven.com/a/kloppenheim_02_puresky) | sky: Kloppenheim 02 (Pure Sky) | Greg Zaal, Jarod Guest | 5.56 |

</details>
