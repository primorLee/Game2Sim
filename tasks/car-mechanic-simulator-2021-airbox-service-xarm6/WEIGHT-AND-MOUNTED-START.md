# Native mounted starting state, collision and mass rationale

All three current exact seed81 native raw winning model trajectories were
independently streamed and inspected at t=0. The actual old filter is
under the installed lid in the collision-bearing housing, not a loose
removed replacement on a table. Native old center is approximately
(0,−0.182001,0.074972)m, lid center (0,−0.182,0.1205)m, both mechanical
retainers locked, bonnet closed, no held object, unknown work item and
offer not accepted, actual credits100 and score0. Each old filter has
four native positive normal contacts on the original housing support
(body159), whose forces sum approximately 0.5886N, consistent with the
compiled 0.060kg cartridge under 9.81m/s² gravity. The exact raw SHA and
t=0 contact/pose data for every model are in
CURRENT-EXACT-MOUNTED-START-EVIDENCE.json. Source construction is
env/workshop.py world(), spawn(), fix_lid(); the subsequent actual traces
must physically pull both retainers, park the lid, inspect and remove the
old cartridge, align and support the new one, restore and relock the
cover, close the bonnet and finish. Both the original lid support
constraint and later latch reengagement hold the actual current native
pose; there is no teleport or carried-object gripper attachment.

## Physical geometry and soft things

Current native shape inventories inspect the compiled visual and collision
shapes, link masses, contacts and joint limits, not just comments.
Panda/xArm have 186 bodies,629 visual entries and335 collider entries;
iiwa186/630/336. The only four opaque marking links without a separate
collider are flat PROP lettering on actual physical substrate; 28
transparent legacy links are not separate visible objects. Robot–case and
robot–environment collision are enabled. Native self collision is
enabled with parent exclusion; the Panda's original fixed adjacent
flange/hand self pair alone has an internal mesh-overlap exclusion (not
an environment-collision exclusion). All three compiled named native
robots retain their actual link and finger collision models. The lid's
principal grasp and support envelopes coincide with the underlying
compound box geometry; its authored flat markings are under 1mm from the
physical surfaces. Filter frame and each individual paper leaf have
matching native visual/collision primitives. Bonnet, guide and spring-cap
visual/collider geometry are paired in their native URDF. A general
millimeter resolved ray-cast error between every native vendor robot
visual and collision mesh is not claimed.

Paper filter leaves (including the untouched stock and mounted old
element) and both mounted tire treads have actual compliant native
joints, finite inertia and physical pressing/recovery. Current native
soft test receipts report 600 actual paper contacts, measured 3.77mm
compression at about1.187N and recovery, and 568 actual mounted tire
contacts,4.33mm compression at about1.186N and recovery. There is no
visible independent loose cloth, cloth curtain, rope, or electrical
cable in this authored garage. The closed black molded intake duct is
intentionally a rigid hard-polymer pipe, not a flexible rubber hose;
its visible static mesh itself is collidable. The cabinet tools and
background shapes are fixed on furniture, as the current objects.md
explicitly recognizes that category. Actual shape counts and force data
are in PHYSICAL-INVENTORY.md and CURRENT-EXACT-SOFT-CONTACT-EVIDENCE.json.

## Compiled moving-object masses and size-appropriate comparisons

The game-level geometry is a **small authored repair training fixture**,
not the exact full-size OEM car or a certified production replica.
The values below are based on exact compiled body/link masses, and
transparent material/size estimates or directly comparable compact
products. Manufacturer material/product references provide reasons for
the mass scale; they are not claims that the original game uses those
parts. The rightmost comparison is explicitly same-size/same-type
engineering context, not a substitute for comparing an actual full-size
licensed original vehicle if that is required.

| Actual object | Quantity, native mass | Comparable real mass basis and assumption | Ratio, same-size estimate |
|---|---|---|---|
| Paper filter cartridge | 3 ×0.060kg (0.046 frame + seven0.002kg leaves), 60×54×46mm nominal outer envelope | Manufacturer [K&N RC-2540](https://www.knfilters.com/rc-2540-universal-clamp-on-air-filter) compact 57×64mm air filter lists mass0.1kg (rounded SI value, used conservatively; media differs). Its larger [BM-3117 panel filter](https://www.knfilters.com/bm-3117-replacement-air-filter) is102×85×39mm,0.2kg nominal; area-scaling to60×54mm at comparable areal mass predicts0.0747kg (a simple estimate, not the exact coefficient). | 60% of directly listed compact filter; 80% of size-normalized larger panel estimate. |
| Molded cover | 1 ×0.090kg; 94×122mm shell with 60×54mm handle envelope | [SABIC CYCOLAC MG47/MG94](https://www.sabic.com/ar/Images/Polymers-All-Products_tcm12-42650.pdf#page=14) ABS technical density1.04g/cm³. A same-size shell surface0.011468m² plus 0.432×0.032m² sidewalls, assumed2mm wall, gives0.0526kg without molded handle/reinforcement. Mass is therefore compatible with a thicker molded cap/grip. Solid collision envelope is not asserted to be solid plastic throughout. | Over100% of thin-shell reference before handle; exact OEM mass not measured. |
| Small hinged bonnet | 1 ×0.230kg; 400×220mm native panel | [WorldAutoSteel fka reference hood](https://www.worldautosteel.org/wp-content/uploads/2025/08/fka_Report_MassReduction_Potential.pdf#page=61) steel skin0.72mm; nominal steel density7850kg/m³ gives same projected panel skin mass0.4974kg, no frame. Paired inner/outer skins or actual full-size car vary substantially. | 46% of same-area single skin reference. Actual reference full-sized two-skin hood is12.61kg, so this reduced-scale fixture is **not** one-third the actual full-size hood mass. |
| Captive retainer slide | 2 ×0.060kg;50×28×26mm handle plus23×32×8mm pin envelope | Thin steel shell assumed0.8mm (same panel-material context) around handle plus solid smaller steel pin gives approximate0.089kg; actual clip metallurgy and internal voids unknown. | 67% of same-size hollow handle + solid pin estimate. |
| JOB/PROP captive cap | 2 ×0.050kg,32mm diameter ×12mm cap | Same-size solid brass cylinder at assumed nominal density8500kg/m³ approximately0.082kg. Real industrial pushbutton assembly may include plastic and spring; configured native moving mass is not a vendor claim. | 61% of solid-brass conservative size estimate. |
| Mounted rubber tread (fixed hub excluded) | 2 ×1.120kg,16 individually compliant0.070kg sectors;100×26×56mm native sector extents | [Trelleborg BLACKSKIRT natural rubber technical specification](https://www.trelleborg.com/en-us/fluidhandling/products-and-solutions/rubber-sheeting-and-matting/wear-resistance/special-wear-sheeting/blackskirt) nominal density1.18±0.05g/cm³. Sixteen solid sector bounding boxes give volume0.0023296m³, equivalent rubber mass2.749kg; actual tire tread gaps reduce volume, real tire compound unknown. | 41% of same-size solid rubber upper-box estimate; not the real full-sized tire mass. |

These calculations help explain plausible non-negligible inertia of
the chosen reduced-size authored fixture; actual native gravity/support
was measured, and every reference and negative-control native trial
audits manufacturer/fixture limits. They do not establish a general
one-third OEM full-size mass guarantee. If the standard is interpreted
as requiring the original game's actual full-scale named vehicle
component masses, a full-sized vehicle environment and fresh mechanical
qualification are a separate change that must be judged explicitly.

The full native player footage presents the actual current action label
(move/grasp/release/wait), measured clock, order/inspection state, stock
conditions, source/benchmark score and terminal outcome. The HUD never
prints a reference plan or future action sequence. Independent models
receive only the public native starting images/state and bounded physical
player API; the raw current input packet was verified byte-identical
across the final runtime revisions.

Current independent winning raw sources further establish actual positive
robot–fixture contact samples, including incidental nonfinger collisions:
Panda 5,474 native recorded frames, hood1,318/lid2,491 contact samples;
iiwa 6,000 frames, hood1,518/lid1,568; xArm 4,913 frames, hood4,391/
lid766. Recorded nonfinger hood examples include Panda native link8
20.02N, iiwa link8 16.73N and xArm link7 18.85N. These are actual
contact-force examples showing colliders are enabled, not an assertion
that every freely generated model trajectory avoids incidental
collisions. Source raw SHA, per-object samples and examples are in
CURRENT-EXACT-ROBOT-CONTACT-EVIDENCE.json.
