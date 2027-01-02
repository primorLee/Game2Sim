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

The [event audit](analysis/audit.py) compares both complete successful
skill streams, then compares the losing prefix to each. In seed 0
the holder has a choice at 15.130 s. Water crosses at 19.820 s and
loads the return switch at 26.045 s. Both springs are loaded for
2.640 s before Fire releases the outer switch at 28.685 s.
Fire crosses at 37.610 s.

In the early-departure run Fire releases the switch at 16.435 s.
The gate closes at 17.130 s. Water's position error first exceeds
130 mm at 17.770 s. The drive waits three 100 ms intervals and
tries one more 10 ms tick at 18.070 s. Its reference then stays
fixed through timeout at 300 s. At the last sample it is still
136 mm ahead of the base. Switch off only the hold requirement and
the same approach clears the opening. The team finishes at 196.720 s.

The [retry check](tests/test_variant.py) accepts only the receiver
alternating between a blocked drive and a resumed drive on the
controller's tick boundaries. An extra skill, a change of robot,
a change in score or an early retry fails the check. The full
recording audit also compares motor targets until the first block
and requires a constant final target and persistent encoder error.
In all 16 losses the first obstruction occurs 0.640–0.650 s after A
closes. During each 300 ms wait the sampled error briefly falls
below the 130 mm threshold. A single 10 ms retry follows. Across
90,289 recorded states after the last block, the receiver's planar
error is 133.982–136.357 mm.

The [sump control](results/counterfactuals.csv) isolates a different rule.
The team takes the open bypass carrying its first pair of crystals.
Turning off `goo_fatal` removes the consequence of touching the green
channel. This route skips both relay presses and both A crossings.
The [rulebook](RULES.md) separates completion from milestone credit.

### Matched comparisons

The [100-run audit](analysis/audit.py) binds 68 official rows and
[32 controls](results/controls.jsonl) to their starts and events. It
compares every available sampled motor target up to the point of the
intervention or obstruction. Each robot holds the outer plate on eight
of the 16 declared layouts. Each pair has exactly one skill change.
The two springs share load for 2.630–2.645 s.
The alternative with the rule disabled saves 2.700 s on average
relative to waiting. None of the early departures clears A with the
hold rule enabled.

The toxic bypass ends the round after 18.78–19.58 s. With only
`goo_fatal` disabled it finishes in 187.70–193.39 s. That saves
7.16–7.85 s per layout (mean 7.617 s) while giving up four milestones.
All 16 `nothing` runs time out with no points or milestones.

The [delivery ledger](results/deliveries.csv) covers 312 deposits
in 52 completions. These are 20 wins, 16 latched-gate rescues and
16 nonlethal bypasses, each with six crystals. The planar path lengths
range from 6.945 to 20.088 m. First release gaps are 1.468–1.620 mm.
At credit, centre errors are 0.774–1.160 mm. Every credited 20 Hz sample
retains at least 3.430 N of bed force and zero pad force. All 68 fresh
official [replays](results/replay.csv) match the original rows, event
streams and compressed recording bytes.

### Comparison with the parallel grippers

Pairing the [original trial rows](../fireboy-watergirl-temple-gate/results/trials.csv)
at `49cf127` with [these rows](results/trials.csv) by condition and seed
gives the same terminal event, both scores and the same completion and
timeout flags in **68 of 68** pairs. Each of the 36 successful rounds
takes 30 ms longer. The 16 timeouts and 16 sump losses end at the
same times as before.

| Measured quantity | Two Panda grippers | Two iiwa arms with Allegro Hands |
|---|---:|---:|
| Mean finish, 16 declared wins | 198.6575 s | 198.6875 s |
| Mean centre error at credit, 96 deliveries | 0.346 mm | 1.001 mm |
| Largest centre error, same 96 | 0.628 mm | 1.159 mm |
| Peak moving-frame slip, 120 carries at 200 Hz | 0.177 mm | 1.163 mm |
| Peak moving-frame slip, 120 carries at 400 Hz | 0.284 mm | 1.377 mm |

The [original delivery ledger](../fireboy-watergirl-temple-gate/results/deliveries.csv)
and [carry measurements](../fireboy-watergirl-temple-gate/results/rates.csv)
use the same credit event and the same lift-to-release window. The
four-finger setup has larger placement errors and more slip. It stays
within the 3 mm slip budget. The arm, hand, fitted contact surfaces
and low-level skills change together, so the data cannot isolate
the effect of finger count.

## Apparatus and limits

This is a simulation study. The [reference](../fireboy-watergirl-temple-gate/)
at `49cf127` supplies the entire level and the policy decision. The
[layout table](results/layouts.csv) and the seed 0
[placement inventory](results/placements.csv) match the corresponding
reference files byte for byte. The [code revision](env/recording.py)
stored in each round follows `env`, `policies` and `task.json`. The
[runner](../../skills/game2sim/scripts/run_trials.py) also records a
digest of the simulation code. The [comparison tests](tests/test_variant.py)
protect the contents of all 160 surveys, 30 physical and timing parameters,
nine rule switches and every non-robot source asset against the reference.
They use stored digests so they run without a second task folder.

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
0.70 N·m and 6.28 rad/s and sends motor targets at 100 Hz.
The implicit angular drives use stiffness and damping of 4,400 N·m/rad and 180 N·m·s/rad on the arm,
20 N·m/rad and 0.07 N·m·s/rad on the hand. The full
hand weighs 1.08 kg in the model. The hand plus a 350 g specimen
weighs 1.43 kg, below the 7 kg and 14 kg nominal payloads. This
comparison excludes the flange mount, camera and cabling.
The [mass allocation](env/allegro.py) uses 170 g each for index, middle and ring, 190 g for the thumb and the
remaining 380 g for the palm. The individual link splits, centres of
mass and equivalent box inertias are estimates. These limits and inputs do not
establish hardware safety or endurance.

The [joint survey](results/joint-travel.csv) compares both the encoder
readings and motor targets with those limits. Each of the 46 arm and
finger axes has 63,602 samples across the 16 declared wins. The largest
observed speeds are 0.897 rad/s on A4 and 1.883 rad/s on the middle
finger's first flexion joint. The tightest angular margin occurs at
the thumb base. Its maximum angle is 89.341° measured and 89.562°
commanded, against 89.997° in the USD. These are 20 Hz observations.
The torque column gives actuator caps, not torque measurements.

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
boxes. The coefficient of friction is 2.0 with maximum combination.
The rubber material uses a normal stiffness of 20,000 N/m and
damping of 24 N·s/m per contact.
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
The torque becomes an angular offset through the drive stiffness.
The assembly check reconstructs the Jacobian columns from the authored joint axes and the centre of each
pad face. The design uses 1.97, 2.14 and 1.89 N on the long fingers
and 6 N on the thumb. The largest nominal torque is 0.631 N·m at
thumb joint 2. The independently reconstructed torques agree with
the 16 controller offsets times stiffness to within 0.9 µN·m.
The preload keeps the middle finger aligned with
the palm. Its small abduction target change (0.41 µrad) rounds away
in the state log. Friction carries the weight.

The simulator's pairwise normal-force readings refer to a distal link including its sleeve. The [detector](env/detectors.py)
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

The [envelope survey](analysis/envelope.py) transforms mesh vertices
and conservative bounds on collision primitives with the measured poses
of both loaded robots. It includes the camera housings, rear mast and
crystal. The chassis diameter remains 0.50 m. The hand reaches ahead
of it and the arm bends to one side.

| Measurement | [200 Hz](results/envelope-200hz.json) | [400 Hz](results/envelope-400hz.json) | Comparison |
|---|---:|---:|---|
| Loaded width | 0.5371 m | 0.5371 m | Narrowest clear opening 1.476 m at A |
| Diameter for a centred turn | 1.3633 m | 1.3633 m | 0.1127 m diametral clearance |
| Top of loaded assembly | 1.5381 m | 1.5381 m | Open gate travel 1.82 m |
| Peak speed on unladen approach | 0.7257 m/s | 0.7263 m/s | Chassis limit 0.75 m/s |
| Peak speed in ordinary transport | 0.5271 m/s | 0.5272 m/s | Same route and commanded speed profile |
| Smallest simultaneous sum of four normal forces | 9.755 N | 9.993 N | 3.434 N weight |
| Estimated friction capacity / weight | 5.68 | 5.82 | Target ≥2 |
| One grasp from a docked base | 2.96 s | 2.96 s | Both arms run in parallel |
| Loaded transport including lane changes | 15.16 s | 15.16 s | 3,032 and 6,064 physics steps |
| One placement including retraction | 3.55 s | 3.55 s | Final bed support exceeds 3.43 N |

The capacity estimate multiplies the weakest simultaneous normal-force
sum by the friction coefficient of 2.0 and divides by the weight. It
assumes vertical contact planes. Direct measurements of opposed loads
and moving-frame slip below test how well the approximation holds
under motion.

### Contact measurements

The [empty-room results](results/calibration.json) use two distinct
windows. The travel measurement above ends at the destination. The
contact measurement below continues through lowering, up to the
command to open. Both robots stay forward-facing on this rig, so the
opposed force uses the smaller projection along ±X. Minima and maxima
are over both hands. A row of four values uses index, middle, ring,
thumb order.

| Empty-room measurement | 5 ms (200 Hz) | 2.5 ms (400 Hz) |
|---|---:|---:|
| Smallest open gap across opposing pads | 72.834 mm | 72.834 mm |
| Largest position error across 10 targets | 0.407 mm | 1.362 mm |
| Minimum observed lift | 231.46 mm | 231.36 mm |
| Contact samples per hand | 3,304 | 6,608 |
| Steps losing any of the eight contacts | 0 | 0 |
| Smallest normal force by digit (N) | 1.507, 1.537, 1.426, 4.981 | 1.284, 1.318, 1.493, 5.284 |
| Mean force by digit, both hands averaged (N) | 1.701, 1.685, 1.660, 5.044 | 1.747, 1.821, 1.849, 5.405 |
| Minimum opposed force | 4.650 N | 4.537 N |
| Maximum moving-frame slip | 0.149 mm | 0.142 mm |
| Maximum placement error | 1.238 mm | 1.299 mm |
| Lever travel | −44.992° to +49.034° | −44.998° to +49.054° |
| Three distal roller peaks (N) | 3.98, 4.38, 3.96 | 4.20, 4.21, 4.09 |
| Central fork contact | 0 N | 0 N |
| Peak bumper load on the 7 kg crate | 59.10 N | 93.69 N |
| Crate travel | 1.2075 m | 1.2075 m |

The measured bumper peak rises by about 59% when the time step
halves. Both are below the 150 N motor budget. A sampled peak depends
on how PhysX distributes a short contact impulse. Crate travel and
settled support provide more stable comparisons between the two rates.
On the seed 20 ramp, the crate travels 1.1212 and 1.1213 m, with
settled loads of 68.670 N at both rates. The final centre offsets
from the target are 7.18 and 7.27 mm.

### Twelve temple probes at both rates

All 12 cases passed at each rate. The [calibration file](results/calibration.json)
contains these 24 records and both empty-room reports. Each rate also
has a separate repeat of the reset in a fresh simulator process.

| Case | Measured result |
|---|---|
| `grip` | Six turns and stops reach 0.734 and 0.735 m/s. Maximum slip is 0.410 and 0.393 mm. The weakest pad stays above 1.15 N. |
| `mechanisms` | The full team carries six specimens, clears all three gates and exits. The instrumentation below checks individual steps. |
| `solo_rush` | With elemental hazards disabled and the other base parked, the driver reaches 0.748 m/s. The gate closes in 0.695 and 0.730 s. Neither run crosses. |
| `solo_latched` | Disable the hold requirement too and Fire crosses in both trials. Crossing alone does not finish the level. |
| `gem_on_button` | A free crystal compresses a spring about 2.75 mm, below the 28 mm switch threshold. |
| `wrong_element_gem` | A real wrong-colour lift ends both trials at 12.61 s. |
| `wedge_gate_a` | The moving gate reports `gate_wedged` at 15.56 and 15.55 s. |
| `collision` | Driving the robots into one another leaves centre separations of 499.62 and 499.61 mm. |
| `overheat` | Water on the lava grate loses at 5.690 and 5.685 s. |
| `short_circuit` | Fire on the water grate loses at 5.710 and 5.705 s. |
| `reset` | Two fresh starts agree with the passive start at each rate. One joint call advances 10 ms. |
| `idle` | In 60 s, body drift stays below 0.001 mm and the score stays zero. The 300 s idle controls exercise the actual timeout. |

### Between servo ticks

The independent [substep observer](analysis/substeps.py) follows every
qualifying lift to the first release without changing either motor stream.
It reads the palm frame and contact vectors directly from PhysX.
With the deadline off on build seed 20, the instrumented runs reproduce
the mechanism probes' finish times and six placement errors.

| All six carries, seed 20 | [200 Hz](results/substeps-200hz.json) | [400 Hz](results/substeps-400hz.json) |
|---|---:|---:|
| Elapsed time | 198.8000 s | 198.8025 s |
| Held-crystal steps | 47,724 | 95,436 |
| Weakest digit at any held step | 0.178 N | 0.173 N |
| Minimum opposed force | 0.758 N | 0.663 N |
| Maximum moving-frame slip | 1.077 mm | 1.211 mm |

Each held crystal contributes one sample per step, so simultaneous
carries contribute twice. These measurements include the falling
preload as the hand opens. The shorter empty-room contact window
ends before opening begins.

The [deposit controls](analysis/deposit_controls.py) repeat six
physical checks at [200 Hz](results/deposit-controls-200hz.json)
and [400 Hz](results/deposit-controls-400hz.json). Returning a crystal
to its plinth and holding one over a matching tray both earn zero.
The release comparison uses the same opening profile for both hands,
with a 0.50 s minimum in this probe. The first free samples are 1.102
and 1.139 mm above the ruby bed, versus 77.380 and 77.369 mm above
the sapphire bed. Both settle upright with zero pad force. Only the
ruby earns credit because the sapphire left the hand above the
40 mm limit. Lifting the ruby again revokes that point. The opposite
trays earn nothing. The same two crystals eventually score when
seated in their own trays.

### Per-step comparison on all twenty winning layouts

The [carry table](results/rates.csv) measures each of the six crystals
on the 16 declared layouts and four unseen layouts, twice. At 200 Hz
every instrumented recording matches its replay SHA-256. Changing only
the physics step to 2.5 ms changes finish time by at most 0.0025 s.

| 120 carries per rate | 200 Hz | 400 Hz |
|---|---:|---:|
| Loaded samples, all four pads above 0.10 N | 958,716 | 1,917,192 |
| Smallest force by digit (N) | 0.224, 0.169, 0.245, 0.911 | 0.214, 0.159, 0.275, 0.857 |
| Minimum opposed load | 0.748 N | 0.653 N |
| Worst displacement in palm frame | 1.163 mm | 1.377 mm |
| Largest seating offset | 1.159 mm | 1.086 mm |

The [crossing observer](analysis/relay.py) examines the intervals when
the base or its first crystal is at Gate A. The other robot supplies
the load on the relevant deck. At all [60,880 crossing samples](results/relay-loads.csv)
the passing robot exerts zero force on that deck, the partner applies
at least 37.058 N, and the clearance from the gate to a bounding sphere
around the crystal exceeds 0.683 m. The weakest of the four fingers
during these crossings reads at least 1.590 N.

A compressed spring can remain above threshold briefly as a tyre
unloads. Among intervals when **both springs** are over threshold,
60 samples at 200 Hz and 99 at 400 Hz register direct contact on only
one deck. At least one direct load is present throughout. The gate
responds to measured spring compression.

### Changing the solver rate on the same interventions

The [400 Hz control ledger](results/fine-controls.csv) repeats four
conditions on each of the 16 declared layouts. The
[comparison](analysis/fine_controls.py) matches all 64 outcomes,
both scores, milestone counts and numbers of deliveries to their
200 Hz event streams. End times differ by at most 2.5 ms. The gate's
transient response changes more. It takes 0.695 s at 200 Hz and
0.730 s at 400 Hz from the outer release to full closure in every
early-departure loss. In both cases the gate closes before the receiver
can cross.

| Plan and rule setting at 400 Hz | Result on 16 layouts | Deliveries | Worst seating error |
|---|---|---:|---:|
| Leave early, hold required | 16 timeouts | 0 | — |
| Leave early, hold disabled | 16 finishes with 13 milestones | 96 | 1.053 mm |
| Cross the toxic sump | 16 losses on contact | 0 | — |
| Cross the sump, toxicity disabled | 16 finishes with 9 milestones | 96 | 1.049 mm |

Each layout has one shared settled start across its four 400 Hz
conditions. The two physics rates can settle to different encoder
readings. The layout itself stays fixed.

## Survey and clock

The 160 surveyed layouts share a 24.8 × 11.6 × 3.8 m shell. In each
one the 26 scanned models occupy 69 slots outside the playable lanes.
The [clearance check](analysis/clearance.py) measures support and tests
2,346 pairs of scan bounds per layout. The clock uses only
[build seeds 20–35](results/build.csv), with the deadline disabled.
Multiply the slowest time by 1.5 and round up to a multiple of 5 s.
Each successful run took 0.03 s longer than its
[reference counterpart](../fireboy-watergirl-temple-gate/results/build.csv).
The mean rose from 198.5375 to 198.5675 s. The new range is 195.43 to
199.97 s. Both maxima round to a 300 s limit, so the uniform factor
between robot versions remains **1.00×**. Later tests have no effect
on the deadline.

The [full survey](results/sweep.csv) combines the 16 declared wins,
four extra test wins and 140 additional runs with all rules enabled.
Each robot started as the holder 80 times. All 160 teams finished
with 13 milestones and six deliveries. Mean time was 198.674 s, from
194.75 s on seed 83 to 201.77 s on seed 87. Across the 960 deposits
the greatest centre error at credit was 1.168 mm (seed 140). On all
1,669,241 credited samples the bed carried at least 3.430 N and the
pads registered zero load. At sampled crossings the [clearance
calculation](analysis/audit.py) bounds the crystal by a sphere around
its foot. This sphere cleared the narrowest opening by at least 365 mm.
The bound applies to the specimen alone.

The full [joint survey](results/sweep-joint-travel.csv) includes 635,986
readings per axis. Both measured and commanded angles stayed inside
the USD ranges. The highest speed as a fraction of the corresponding
axis limit was 70.4%. The [facet measurements](results/sweep-facet-loads.csv)
cover 765,885 observations of the 960 carried crystals at 20 Hz,
for a total of 3,063,540 pad projections. Each pad overlapped its face by at least 0.625 mm
along the narrower direction. The closest signed distances ranged
from −0.181 to +0.060 mm. These checks bind each recording to the
survey digest and all 20 formal wins to their replay receipts.

## Live HTTP evaluation

A fresh seed 0 [server](env/server.py) accepted 1,993 simultaneous
[joint commands](results/http.json). Each command gives 27 coordinates
per robot. The client sampled references from the archived win at 10 Hz
and expressed the base relative to each robot's initial odometry. The
simulation finished at 199.29 s with all six deposits and 13 milestones.
The [client](analysis/http_replay.py) decoded 7,976 PNGs, including the
initial observation. Each of the four cameras produced 1,994 distinct
640 × 360 RGB images.

A second process used the [tool route](analysis/tool_route.py), a
different path through the same survey. The [88 calls](results/actions.json)
combined 75 drive, 33 tool-position, 14 grip and 14 hold commands.
A single call can move both robots. Each grip supplies four closure
fractions. The final score was 8 at 187.34 s. Each camera yielded 89
distinct images. A third fresh process replayed these 88 requests.
Every returned HUD matched the transcript, including the terminal clock,
six crystal IDs and score. Every run rejected a further command with
HTTP 409. In all three sessions the client validated the four images,
each 27-element position and velocity vector and the public HUD fields.
The formal plans and deadline were unchanged.

## Reviewing the films

The offline observer reconstructs each articulated pose from recorded
joint angles and uses the recorded poses of the other moving bodies. Both [camera
mounts](env/cameras.py) are rigid. The mast lens has a 63° vertical
field of view. The 55° wrist lens sits to the side of the palm with
a view across the pinch axis and down into the matching basin. The
head and wrist views belong to the two live robots. The broadcast
adds a spectator camera, clock, event captions and an overhead map.
The HTTP observer never receives that spectator panel or map.

[Plate 4](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/issue_04_robot_camera.png)
puts Fire above Water, with mast views on the left and wrists on the
right. At 47.65 s the ruby is **2.54 mm above** the red bed. Index,
middle, ring and thumb read 1.429, 1.498, 1.540 and 4.468 N in the
[recorded trajectory](results/games/win-0.json.gz). The sapphire
already rests on its bed with 3.433 N of support and zero force
from all four fingers. By 48.05 s both crystals are supported at
3.434 N with both hands open.

At all 15 [live checkpoints](results/live.json), the HUD matches
the recorded one. The maximum body translation difference is below
0.0005 mm, consistent with six-place logging. The four views of the
plate match the raw camera RGB hashes pixel for pixel.

The [facet check](analysis/facets.py) reconstructs the hand in the
crystal frame using both local frames of each USD joint. It clips
the flat part of each rubber pad to the finite rectangle on the
visible mesh and measures the closest signed distance along its normal.
Negative distances indicate overlap. The measurement includes soft pad
compression and the difference between the original box collider and the
faceted mesh. It is independent of the contact force test.

In the [seed 0 survey](results/facets.json), the four pads project
onto their respective facets in all 4,817 recorded held-crystal samples.
The smallest projected width is 0.642 mm. Closest edges range from
−0.169 to +0.042 mm. At film cadence, time compression and interpolation
give 3,635 held-crystal samples with minimum width 0.381 mm and edges
from −0.208 to +0.603 mm. The greatest gap is in the last frame before
a release. Use physics substeps to decide contact continuity.

Across the [16 winning recordings](results/facet-loads.csv), 76,537
held-crystal samples yield 306,148 projected contact polygons. The
smallest overlaps along the two facet axes are 0.629 and 14.586 mm.
Closest edges range from −0.180 to +0.060 mm at 20 Hz. These submillimetre
distances describe the visible model and its pads. Contact qualification
uses the 200 Hz force readings.

The [media audit](analysis/audit_media.py) selects a half-second
interval around each lift and release. The operating hand must appear
through its wrist lens at normal speed for all 12 frames. It projects
the nominal pinch point using the recorded palm-to-camera transform
and vertical field of view, including the panel crop. In the 24 × 24
pixel region centred there, the appropriate red or blue channel must
exceed the other two channels by at least 12 levels for a majority
of pixels. This checks framing and colour. The independent geometric
and force measurements above check the actual grasp.

The [decoded films](results/media.json) contain 3,225 winning frames
and 697 losing frames, including a two-second hold at each ending.
Both are 1280 × 720, 24 fps, H.264, yuv420p with the MP4 index ahead
of the video data. The win is split at nine existing camera cuts
because long Kit sessions stalled during rendering. The final ten
segments come from clean runs. Joining them preserves every decoded
frame by SHA-256 and every pre-encode sensor sample. No simulation
interval was removed.

The audit checks 98,050 discrete HUD and map marks, both selected
camera panels in all 3,922 frames and 168 wrist views around 14 events.
The saved report records a minimum colour fraction of 97.74%
over the 72 release views and 60.42% over the 72 lifts in the win.
These colour ratios and compression-error summaries can vary slightly
between decoders. Both host checks use the same original file hashes.

A separate visual review covered all four plates, both sides of each
join, the relay, lever, push, gate passages and each pair of pickups
and releases. The third ruby is in shadow near a blue bin. Its waist
remains visible in the wrist view. The inspected frames show no visible
clipping or floating. The submillimetre bounds above describe the limits
of that observation. The preview contains 110 frames at 704 × 396,
including a 1.25 s pause on the final score.

The table gives the first film frame at or after each event.
The HUD clocks show simulation time rounded up to tenths of a second.

| Event, seed 0 | Film time (s) | Simulation time (s) |
|---|---:|---:|
| Ruby and sapphire qualified lifts | 5.67, 5.75 | 5.655, 5.735 |
| Water and Fire clear A | 17.96, 31.08 | 19.820, 37.610 |
| First pair released, Water then Fire | 37.42, 37.79 | 47.365, 47.715 |
| B roller crosses its detent | 44.46 | 56.850 |
| Second pair released, Water then Fire | 67.88, 67.92 | 96.075, 96.105 |
| Crate holds C | 83.17 | 116.690 |
| Last pair released, Water then Fire | 123.67, 124.50 | 190.595, 191.425 |
| Both exits held for 0.50 s | 132.33 | 199.290 |
