### 4b. Shape agreement

**The working tips stayed inside 3 mm. The largest remaining accessible offset in the rechecks was 10.40 mm on the UR5e follower.** This is close to the self-check's “about 1 cm” for other moving parts. It exceeds a strict 10.00 mm cutoff by 0.40 mm. The closed linkage has a convex contact surface across its recess. Its two pads per side have separate calibrated boxes (`env/robots/ur5e/robot.xml` lines 98–119 and `env/robot_contacts.py` lines 19–36). The follower is proximal to the working pad. No loose object is held by these jaws.

#### Measurements at seed 0

[Local scans](shapes.csv) compare rigidly connected parts in their welded parent frame and group fixed surfaces by fixture. [Whole-robot scans](assembled.csv) include all neighboring links at the reset pose. Each comparison uses first hits from ±X, ±Y and ±Z. V→C measures each sampled visible point to the nearest contact triangle. C→V reverses the sets. These are Euclidean distances, so a grazing ray can travel farther between surfaces. The percentages below measure six-view projected samples, with no correction for repeated views.

| Whole team at reset | V→C max mm | C→V max mm | Over 10 mm / total hits | Within 10 mm | Largest contact recheck on these rays, mm |
|---|---:|---:|---:|---:|---:|
| Panda | 9.301 | 7.506 | 0 / 2,012,766 | 100% | — |
| Mixed | 11.823 | 9.926 | 5 / 2,574,090 | 99.9998% | 0.883 |
| UR5e | 7.932 | 12.337 | 87 / 1,819,686 | 99.9952% | 9.971 |
| xArm7 | 7.562 | 19.299 | 2 / 1,450,826 | 99.9999% | 0.470 |

**Access test.** The [665 rechecks](contact-rays.csv) cover every robot ray over 10 mm in the two scans, 94 on whole robots and 571 on individual assemblies. An infinitesimal ray can enter gaps between pieces. On disposable data, [verify_contacts.py](verify_contacts.py) instead approaches on the same line with a sphere of radius 2.5 mm, the radius of A's probe. It uses MuJoCo's signed distance to stop within 0.005 mm of the first collider, then measures that contact point to the nearest visible triangle. At the xArm7 peak, `B_link3_shell_0` stopped the sphere before the apparent 19.299 mm gap at `B_link3_shell_6`. Its contact point was 0.168 mm from the visible surface.

The local scan isolated 50 gauge contacts over 10 mm. Repeating those approaches with all neighboring links in place put the two G1 waist contacts on the pelvis at 0.878 and 0.995 mm. The other 48 reached the UR5e followers (`shape_34` and `shape_40`, 16 hits per arm), up to 10.398 mm. The CSV also records the signed difference in first contact depth along each ray against the visible and collision surfaces. This separate axial measure reached 16.404 mm on an isolated G1 torso. These tests measure local clearance for a spherical gauge. They do not prove that another arm can reach every point, or cover every joint pose.

**Hands.** The [distal bands](tips.csv) start at the proximal face of the named tip box. The largest two-way offsets in mm were Panda 0.533, UR5e 2.531, xArm7 2.591 and Stretch 0.070. The xArm7 finger reached 6.952 mm near its knuckle. The two rigid G1 wrist and hand assemblies reached 8.462 and 7.348 mm. A's probe and ferrule, the beacon, added badges and headset use active visible primitives. [Signed distances](probe.log) showed 0.65 mm seating at each closed tip and 3.85 mm overlap between probe and ferrule on every team. These parts are fixed together (`env/fixture.py` lines 104–149).

**Scene.** The largest sampled gaps in mm were 8.671 on the articulated curtains, 2.773 on the 18 peel sections, 0.353 on ball stripes, 2.291 on the lift cap, 2.000 on selectors, 0.600 on the service tab, 0.500 on arrow markings, 0.110 on pin LEDs and 0.550 on targets. The case print spans recessed key pockets by up to 10.0 mm. The mixed worktop rear edge reached 3.5, the chart and sleeve ribs 2.0, riser trim 1.118 and ledges 0.8. The tray, drawer pulls, cables and room panels use the same solid primitives for contact and display. The compiled mixed base and both wheels reached 9.828 and 9.057 mm locally.

#### Reproduction

From the repository root with the task Python environment, MuJoCo 4.0.1 and a C++17 compiler, run the following commands in order. The script compiles [surface.cpp](surface.cpp) in a temporary folder.

```sh
T=tasks/bombanana-04-direction
D="$T/results/self-check/objects"
python -B "$D/verify_shapes.py" "$T"* > "$D/shapes.csv"
python -B "$D/verify_shapes.py" "$T"* --assembled --pitch 1.5 > "$D/assembled.csv"
python -B "$D/verify_shapes.py" "$T"* --tips > "$D/tips.csv"
python -B "$D/verify_contacts.py" "$T"* > "$D/contact-rays.csv" 2> "$D/probe.log"
python -B "$D/signatures.py" "$T"* > "$D/signatures.csv"
```

[verify_shapes.py](verify_shapes.py) uses default visual groups and opacity. Every contact-enabled geom admits A's probe or C's beacon under the compiled masks and exclusions. Mixed `B_geom_73` is an invisible disabled slider mass. Shared solid primitives match by construction. Flat print is measured against its backing. The other checks use compiled visual faces, contact hull triangles from MuJoCo's convex graph, exact boxes and 64-sided approximations for curved primitives. The grid pitch in mm is 1.5 for whole robots and typical rigid parts, 4 for the bench, 0.5 for small controls and hands, 0.4 for curtain bands and 0.2 for peel sections and the dedicated finger scans. Narrow features can fall between samples. Internal target faces may reduce a nearest distance. Coordinates are in mm relative to the indicated root, with 0 denoting world coordinates.

[signatures.py](signatures.py) compares compiled parameters. [Before](signatures-before.csv) at `da815fc` and [after](signatures.csv) at `464d462`, the 12 robot rows match exactly for masses, inertial frames, diagonal inertias, joint ranges and resistance, armatures, actuator ranges, gains and biases. The scene masses match. The fruit geometry update changes the scene inertia signatures. To reproduce the earlier CSV, pass the four task paths from a checkout of `da815fc` to the same script.
