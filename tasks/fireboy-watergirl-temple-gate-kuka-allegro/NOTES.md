# Temple Gate · KUKA and Allegro experimental record

## What the handover changes

The gate has two switches, one before and one after the opening. A visit
leaves no memory. By the time a robot can drive from a switch to the
opening, the moving bars have already closed. The first pair of crystals
makes the handover a simultaneous navigation and manipulation problem.

[Both plans](policies/plans.py) share pickup, pressing, lever, push,
transport and placement skills. Only the first departure changes.
In `cooperate_and_hold` the outside robot waits while its partner crosses
and loads the return plate. In `rush_without_holding` the holder leaves
as the receiver sets off. The receiver has the same waypoints and speed
limits in each trial. A drive waits on encoder error when an obstruction
prevents it from tracking its target. In the counterfactual, only
`button_requires_hold` is disabled. The same first press then latches A.

The [sump control](results/counterfactuals.csv) isolates a different rule.
The team takes the open bypass carrying its first pair of crystals.
Turning off `goo_fatal` removes the consequence of touching the green
channel. This route skips both relay presses and both A crossings.
The [rulebook](RULES.md) separates completion from milestone credit.

## Apparatus and limits

This is a simulation study. The [reference](../fireboy-watergirl-temple-gate/)
at `49cf127` supplies the entire level and the policy decision. The
[layout table](results/layouts.csv) and the seed 0
[placement inventory](results/placements.csv) match the corresponding
reference files byte for byte. The [code revision](env/recording.py)
stored in each round follows `env`, `policies` and `task.json`. The
[runner](../../skills/game2sim/scripts/run_trials.py) also records a
digest of the simulation code. Evidence follows the code commit.

### Which model is in the public USD?

[The NVIDIA entry layer](https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/5.1/Isaac/IsaacLab/Robots/KukaAllegro/kuka.usd)
composes a Z-up, metre-scale `/kuka`. The model identifies its arm
links as `iiwa7_link_0` through `iiwa7_link_7`, with the 340 mm
shoulder height and 400 mm upper and lower links of the **7 R800**.
The 14 R820 supplies a second set of manufacturer limits for comparison.
The public geometry stays unchanged. This experiment makes no claim
to have simulated the 14 R820 link geometry.

The [assembly inspection](analysis/assembly.py) reads the actual
composition, including instance proxies. Run `python -m analysis.assembly`
with the cached layers and Isaac installed. The [report](results/assembly.json)
lists the 23 revolute paths, parent and child links, authored limits and
22 enabled primitive colliders. Six of the eight pinned files are active
in the default primitive-collider composition. Both alternate configuration
layers are also present and verified. The two `allegro_mount_joint` paths
connect link 7 to the mount and that mount to `ee_link/palm_link`.
The four fixed BioTac tips follow their distal links.

| Chain | Lower and upper joint angles from the composed USD, rounded to degrees |
|---|---|
| `iiwa7_joint_1` through `iiwa7_joint_7` | ±170, ±120, ±170, ±120, ±170, ±120, ±175 |
| `index`, `middle`, `ring`, joints 0–3 each | ±32, −16…99, −16…99, −16…99 |
| `thumb`, joints 0–3 | 16…90, −19…66, −16…99, −16…101 |

### Motor budgets

The [KUKA axis table](https://www.kuka.com/-/media/kuka-downloads/imported/87f2706ce77c4318877932fb36f6002d/lbr_iiwa_insider_ja.pdf#page=3)
and [14 R820 data sheet](https://www.kuka.com/-/media/kuka-downloads/imported/8350ff3ca11642998dbdc81dcc2ed44c/0000246833_en.pdf)
give the manufacturer reference. Per axis the simulation takes the
lower limit across the two models. Values in each cell run from A1 to A7.

| Arm | Torque cap (N·m) | Speed cap (°/s) |
|---|---|---|
| LBR iiwa 7 R800 | 176, 176, 110, 110, 110, 40, 40 | 98, 98, 100, 130, 140, 180, 180 |
| LBR iiwa 14 R820 | 320, 320, 176, 176, 110, 40, 40 | 85, 85, 100, 75, 130, 135, 135 |
| [PhysX drives](env/isaac/robot.py) | 176, 176, 110, 110, 110, 40, 40 | 85, 85, 100, 75, 130, 135, 135 |

[Wonik's V4 specifications](https://www.allegrohand.com/sub/product/p.php?idx=1)
give a 0.70 N·m joint maximum, 0.11 s per 60° (about 9.52 rad/s)
and a 333 Hz control frequency. The simulation caps all 16 joints at
0.70 N·m and 6.28 rad/s and sends motor targets at 100 Hz. The implicit angular drives use
stiffness and damping of 4,400 N·m/rad and 180 N·m·s/rad on the arm,
20 N·m/rad and 0.07 N·m·s/rad on the hand. The full
hand weighs 1.08 kg in the model. The [mass allocation](env/allegro.py)
uses 170 g each for index, middle and ring, 190 g for the thumb and the
remaining 380 g for the palm. The individual link splits, centres of
mass and equivalent box inertias are estimates. The mass of one
specimen is 350 g. These are limits and model inputs. They do not
establish hardware safety or endurance.

| Chassis drive | Effort limit | Speed limit |
|---|---:|---:|
| Planar, combined x and y | 150 N | 0.75 m/s |
| Yaw | 120 N·m | 1.6 rad/s |
| Column, 0.30 m travel | 900 N | 0.30 m/s |

The KUKA pedestal's existing fixed joint attaches to the lift column
350 mm above the base origin. Only the base guide attaches to the
world. Four tyre contact shapes load the spring ramps. The planar
guide supports each chassis and the robot uses gravity compensation.
Both articulations enable self-collision and interact with each other.
No robot joint references a specimen. Crystals and the crate remain
dynamic under gravity. Pose reconstruction is confined to offline
display of recorded frames after the simulation has stopped.

### Opposed grip

[Analytic IK](env/robot.py) sets the wrist roll to 135° and the palm
pitch to 35°. The tool descends vertically with the contact planes
upright. At 552 mm reach the target height is 863 mm for pickup,
1,095 mm for travel and 786 mm for ordinary release. On the last
approach the requested gap under the specimen is 3 mm. Servo tracking,
contact and gravity determine the observed gap.

Each digit retains its native distal box and capsule. A fitted rubber
sleeve on each `*_link_3` is 8 mm thick and 16 mm tall. The thumb and
middle pads are 12 mm wide. The index and ring pads span 21 mm so
each overlaps the flat octagonal facet by 1.46 mm after rounding its
edges. These dimensions apply to the visible sleeves and their contact
boxes. The coefficient
of friction is 2.0 with maximum combination. The rubber material uses a
normal stiffness of 20,000 N/m and damping of 24 N·s/m per contact.
A single 6 N static load would compress that spring by 0.30 mm.
These are simulation parameters. The three long digits
converge at lateral offsets +18.7, 0 and −18.7 mm. The opposing thumb
is centred on the other face. Starting with the USD's joint frames
and applying forward kinematics independently places the four inner
faces at ±25 mm along the pinch axis. The grip centre comes from
the palm transform, without reading the crystal pose.

The [grasp skill](env/skills.py) moves all 16 motors from the approach
shape through contact to loaded targets. A joint preload derived from
`JᵀF` distributes 6 N of normal preload to the thumb and a combined
6 N across the three fingers, with half the weight on each side.
The torque becomes an angular offset through the drive stiffness. Friction
carries the weight. The simulator's pairwise normal-force readings
refer to a distal link including its sleeve. The [detector](env/detectors.py)
requires every digit on one hand above 0.10 N. The separate
[observer](analysis/substeps.py) projects normal forces onto the moving
pinch axis and measures both opposing sides independently. It records
the smaller of the thumb projection and the opposite sum of index,
middle and ring. Slip is the maximum displacement of the crystal foot
in the moving palm frame from its position at qualified lift.

### Bench and controls

The [empty-room fixture](env/isaac/bench.py) uses both complete robots
with the same manipulands in parallel lanes near the far end of the
working range. Ten targets combine two radii (552 and 680 mm) with five
heights (58, 786, 863, 1,095 and 1,200 mm). The two hands lift separate
crystals, move across lanes and along a 4.61 m run, lower them and
release onto rigid beds. The same rehearsal ends with the lever and
crate in parallel. Each report reads back the actual PhysX caps and
hand masses. The distinct [temple probes](env/calibrate_robot.py) use
build seed 20, including repeated starts, six braking turns, direct
inter-robot contact and attempts to defeat the gate.

The hinge roller is swept by three distal links. Their curved surfaces
lead the pinch centre by 85 mm so they clear the central fork. The
bumper brakes 10 mm before the crate, takes up contact at 32 mm/s and
then advances at up to 205 mm/s. Two 1,250 N/m spring decks switch at
28 mm. The ballast scale requires both spring compression and direct
crate load above the threshold for 0.25 s. A crystal weighs about 3.43 N,
well below either switch threshold.

## Survey and clock

The 160 surveyed layouts share a 24.8 × 11.6 × 3.8 m shell. In each
one the 26 scanned models occupy 69 slots outside the playable lanes.
The [clearance check](analysis/clearance.py) measures support and tests
2,346 pairs of scan bounds per layout. The clock uses only
[build seeds 20–35](results/build.csv), with the deadline disabled.
Multiply the slowest time by 1.5 and round up to a multiple of 5 s.
The factor between robot versions remains **1.00×**.

## Reviewing the films

The observer uses the recorded root and link poses. Both [camera
mounts](env/cameras.py) are rigid. The mast lens has a 63° vertical
field of view. The 55° wrist lens sits to the side of the palm with
a view across the pinch axis and down into the matching basin. The
head and wrist views belong to the two live robots. The broadcast
adds a spectator camera, clock, event captions and an overhead map.
The HTTP observer never receives that spectator panel or map.
