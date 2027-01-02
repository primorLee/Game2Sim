# Item 4c · Moving masses

**Within the factor of three for the stated comparisons.** Across the four seed-0 scenes, the ratios of compiled mass to reference mass run from 0.637 to 2.236. There are 43 moving objects per scene plus 10 industrial arms, their 10 hands and two mobile robots, giving 194 comparisons. Repeated instances share references. Fixed furnishings and the fixed console deck require no mass comparison.

Run `python -B mass.py geoms.csv check.log` beside the output of `objects.py`. [The calculation](mass.py) expands grouped team names and reads one compiled mass per assembly. Summing geom rows would count the same body repeatedly. For articulated objects it uses `subtree_kg`. The banana roots have no geoms, so their totals come from `drop fruit_*_free` in the log (`objects.py:152–171`). The lid uses `body_kg` because the wires have their own rows. Gravity compensation on the lid, keys, plungers and fixed-base arms affects loading. The ratios below compare inertia-bearing mass.

## Loose objects and mechanisms

Each figure is per object. Dimensions are full sizes in mm from the indicated files under `env/`. The fruit reference is a measured sample mean. The other values in this table are **estimates** for comparable constructions. No custom part was weighed. Multiply volume in cm³ by density in g/cm³. The calculations use [aluminum 2.70](https://www.hydro.com/globalassets/08-about-hydro/hydro-worldwide/germany/extrusion-germany/rackwitz/environmental-product-declaration-aluminium-profile-anodized.pdf#page=3), [steel 7.85](https://www.thyssenkrupp-steel.com/media/content_1/publikationen/epd/thyssenkrupp_epd_hot_rolled_steel_coil_en_steel.pdf#page=3), [brass 8.50](https://www.wieland.com/fr/content/download/9839/file/Z23_EX_EN.pdf#page=1) and [ABS 1.04](https://www.ensingerplastics.com/en/shapes/tecaran-abs-grey). A closed shell uses outer volume less the cavity, subtracting two wall thicknesses from each dimension.

| Assembly | Compiled g | Reference g | Ratio | Comparison and source |
|---|---:|---:|---:|---|
| Three bananas | 146 / 130 / 115 | 180.56 each | 0.81 / 0.72 / 0.64 | [Whole Cavendish fruit, Table 1](https://www.ijmse.org/Volume2/Issue2/paper1.pdf#page=4), range 121.1–272.5 g. The smallest model is 6.1 g below the sample minimum. Axial spans 222 / 205 / 198 differ from the study’s curved length measure. `props.py:48–119,146–154` |
| Two practice balls | 72 | 83.55 | 0.86 | Solid Ø64 sphere, 137.26 cm³. [A 63.5 mm solid birch ball](https://woodpeckerscrafts.com/products/2-1-2-wooden-ball) provides the construction. [USDA paper birch at 12% moisture](https://research.fs.usda.gov/download/treesearch/32163.pdf#page=10) gives 38 lb/ft³, about 0.609 g/cm³. `fixtures.py:31–51` |
| Two spring targets | 31 | 45.81 | 0.68 | 98×8×114 ABS shell with 1.5 mm walls, plus Ø14×24 steel piston tube with a 1 mm wall. `fixtures.py:52–81` |
| Lid, display, lift and bearings | 538 | 781.23 | 0.69 | ABS shells 502×310×22 and 286×126×8 with 1.5 mm walls. Aluminum lift shell 108×18×84 with 1 mm walls, and two Ø28×72 aluminum hinge tubes with 2 mm walls. `scene.py:125–196` |
| Three wire loops | 7.5 | 10.64 | 0.70 | Six centerline segments total 81.88 mm. [HELUKABEL 11161](https://assets-cdn.helukabel.com/suppliers/Helukabel/documents/db/HELUKABEL_M11161_EN_GB.pdf#page=1) at Ø8.6 and 130 g/m. Compiled lid including all wires is 560.5 g. `fixtures.py:228–275` |
| Four selectors | 64 | 54.43 | 1.18 | Solid aluminum 28×20×36, 20.16 cm³. `scene.py:199–219` |
| Service tab | 75 | 69.98 | 1.07 | Solid aluminum 36×20×36, 25.92 cm³. `scene.py:220–243` |
| Four arrow keys | 62 | 34.07 | 1.82 | Solid ABS 39×35×24, 32.76 cm³. `scene.py:244–269` |
| Six plungers | 6 | 2.684 | 2.24 | Ø6.8×3.7 brass head (1.142 g) plus Ø5×10 steel shaft (1.541 g), one sliding body. `fixture.py:76–81` |
| Four curtains | 84.50 | 98.39 | 0.86 | Assume a flat 798×274 blank, before gathering, at [450 g/m²](https://www.showtex.com/en/products/soft-goods/masking-draping/dim-blackout-fabric/velours-garnier-cs). The simulator uses seven varying band widths. `drapes.py:12–28,74–99` |
| Three bench drawers | 1230.59 / 1045.31 | 780.62 / 602.78 | 1.58 / 1.73 | Width 505, or 340.666 for mixed. Depth 180, front 169, back 152. `interior.py:230–285` |
| Three rear drawers | 1582.76 | 1127.93 | 1.40 | Width 564, depth 187, front 253, back 236. `interior.py:230–265,311–324` |
| Five sliding locker doors | 1741 | 1644.50 | 1.06 | 251×774 steel sheet, 1 mm thick, plus pull. `interior.py:287–310` |
| Two tuning knobs | 48.1 | 54.74 | 0.88 | Ø48×26 aluminum cup open at the rear, 3 mm sides and face, plus Ø36×5 cap. `interior.py:396–403` |

Drawer estimates use 0.8 mm aluminum across the five panel faces. Pulls on drawers and doors use the three rectangular sections in the model as steel tubes with 1 mm walls. Estimates omit runner and stiffener allowances, small trim, electronics and paint. Simulated drawer fronts and sides include 440 g of allowances (`interior.py:241,262`). Wall thicknesses, infill and materials are construction assumptions unless specified in the task. A solid ABS lid plate alone would weigh 3.56 kg, outside the range. The 4 g assigned to the plunger head alone is 3.50 times its brass estimate. The compiled plunger includes the shaft and passes as a unit.

## Robot assemblies

For each industrial robot, subtract the closed-hand subtree from the base subtree, then compare both parts separately. The mixed crew uses a Panda for A. B and C use the complete `B_base_link` and `C_pelvis` subtrees. All masses here are in kg.

| Robot | Compiled total | Arm / hand or whole robot | Manufacturer reference | Ratio |
|---|---:|---:|---|---:|
| Panda | 17.4519 | 16.6919 / 0.760 | [Arm ~18](https://download.franka.de/Product-Manual-Franka-Emika-Robot_EN_10_2021.pdf#page=94) / [Hand 0.730](https://franka.de/franka-hand) | 0.93 / 1.04 |
| UR5e | 22.0475 | 20.9949 / 1.0526 | [Arm 20.7](https://www.universal-robots.com/manuals/EN/HTML/SW5_25_1/Content/prod-usr-man/complianceUR5e/H_g5_sections/appendix_g5/tech_spec_sheet.htm) / [Robotiq 2F-85 0.925](https://assets.robotiq.com/website-assets/support_documents/document/2F-85_2F-140_UR_PDF_20210623.pdf#page=123) | 1.01 / 1.14 |
| xArm7 | 12.0685 | 11.3171 / 0.7514 | [Body 13.7](https://docs.supportarticle.ufactory.cc/support_articles/hardware/the-difference-between-ufactory-xarm5-xarm6-and-xarm7.html) / [Gripper 0.802](https://www.ufactory.cc/wp-content/uploads/2023/11/xArm-Gripper-User-Manual-V2.2.0.pdf#page=34) | 0.83 / 0.94 |
| Stretch 3 | 23.6950 | 23.6950 | [Stretch with Dex Wrist ~24](https://docs-arch.hello-robot.com/latest/hardware/safety_guide/) | 0.99 |
| Unitree G1 | 33.3411 | 33.3411 | [G1 with battery ~35](https://www.unitree.com/g1/) | 0.95 |

The last two references are family comparisons. The task fixes Stretch’s gripper and wrist, and uses a 29-actuator G1. The check does not validate individual link inertias.

A’s probe and ferrule specify 1.5 and 1 g (`fixture.py:104–137`), but each hand has an explicit inertia (`robots/panda/robot.xml:161`, `robots/ur5e/robot.xml:92`, `robots/xarm/robot.xml:56`). The compiled hand totals match across A, B and C in every single-model crew. A solid brass ferrule (Ø8.4×3.2) and steel capsule (Ø5, straight length 4.3) would total about 2.68 g before allowing for overlap. No separate increment is present. The beacon, badges and headset also share host masses (`scene.py:346–385`, `fleet.py:65–151,220–262`). These fittings are covered only at assembly level.
