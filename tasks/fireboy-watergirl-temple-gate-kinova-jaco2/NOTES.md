# Temple Gate · Jaco2 experimental record

[Arm limits](#comparison-to-kinova-specifications) ·
[Clock and trial outcomes](#survey-and-clock) ·
[Bench measurements](#empty-room) ·
[Step sizes](#does-the-physics-step-change-the-result) ·
[Mesh checks](#do-the-fingers-meet-the-visible-crystal) ·
[HTTP runs](#playing-through-http) ·
[Film timecodes](#reviewing-the-films)

## What the handover changes

On seed 0, Fire and Water start empty. They lift Ruby 1 at 7.260 s and
Sapphire 1 at 7.340 s. Fire reaches the outer plate at 13.665 s. The
gate finishes rising at 14.360 s. At **17.150 s**, both robots have a
crystal in hand and Water is about to drive through the opening.

| First departure | What happens at A | Outcome on seed 0 |
|---|---|---|
| [Wait](results/traces/win-0-0.jsonl) | Water clears at 21.840 s and loads the inner switch at 28.065 s. Fire unloads the outer one at 30.705 s and clears at 39.630 s. | Six deposits and both exits at 218.800 s |
| [Drive immediately](results/traces/lose-0-0.jsonl) | The outer load disappears at 18.455 s. A is shut at 19.150 s. Water reports an obstructed drive at 19.690 s. | Neither chassis crosses. Timeout at 329.220 s |
| [Drive immediately with the latch](results/traces/lose_rule_off-0-0.jsonl) | The same departure leaves A raised because only `button_requires_hold` is off. | Six deposits and both exits at 216.230 s |

The [policy](policies/plans.py) schedules both motion streams together.
The holder either waits for the receiving stream to finish, or starts
the same departure beside it. No instruction checks a gate state. The
[comparison](analysis/audit.py) checks the full skill sequences on the
two successful paths, including the times of later actions. On seed 0
one of 40 skill events changes. Later commands move up by a constant
2.570 s. The blocked path agrees up to the decision, then matches the
early-departure prefix through release. With the local recordings present
the check also compares the 20 Hz states, targets, contacts and HUD on
these shared intervals. The [switch traces](results/relay.svg) show why
the next event differs.

## Apparatus and limits

### What is in the USD

The [manifest](env/assets.json) pins the three files in NVIDIA's public
[Isaac Sim 5.1 J2N7S300 directory](ASSETS.md#rebuild-the-local-cache).
Inspection in Isaac before solving the kinematics gave the following
hierarchy. The stage is Z up, in metres. Its default prim is `/j2n7s300`.
The names below omit `j2n7s300_` except for `root_joint`.

| Connection | Body and joint names | Authored range |
|---|---|---|
| Pedestal | `root_joint` fixes `link_base` | Fixed |
| Serial arm | `link_base` to `link_1` … `link_7`, `joint_1` … `joint_7` | J2 and J4 30–329.99997°, other axes unbounded |
| Tool marker | `joint_end_effector` from `link_7` to `end_effector` | Fixed 160 mm down local Z |
| Three proximal links | `joint_finger_1` … `_3` on `link_7` to `link_finger_1` … `_3` | 0–1.51 rad each |
| Three distal links | `joint_finger_tip_1` … `_3` to the respective `link_finger_tip_1` … `_3` | 0–2 rad each |

The revolute axes are authored as X in the rotated joint frames.
The [assembler](env/isaac/robot.py) references the unmodified asset at
`/World/jaco_fire/arm` and `/World/jaco_water/arm`. It moves the pedestal
joint's parent to the corresponding moving column at 0.350 m plus lift.
The nested articulation root is removed on the composed stage. Each
complete robot has one fixed base guide and 17 driven coordinates.
[Command order](env/robot.py) is resolved by name because the simulator
can enumerate the three finger branches differently. The two
articulations use self-collision, 24 position and four velocity solver
iterations and normal inter-robot contact.

The original link masses including the 10 g finger segments sum to
5.484 kg. The fixed 10⁻⁷ kg tool marker has no collider. PhysX reports
a fallback inertia for this frame. Grasp position comes from the palm
link and contact forces from the three moving distal links. The marker
never carries a specimen.

### Comparison to Kinova specifications

Three references bound the engineering choices. Kinova's [2018 seven-axis
data sheet](https://docs.rs-online.com/cd2b/A700000015465228.pdf#page=2)
describes the **spherical** seven-axis variant with a KG-3. The
[Gen2 user guide, pp. 40–42](https://device.report/m/0f6db708784136c96349aa1e4f92ad8b5a0444be08e007f356d807445647cdd8)
gives actuator speeds and software limits. The Kinova authors' [module
and hand tables 2–3](https://www.researchgate.net/publication/322410820_Kinova_Modular_Robot_Arms_for_Service_Robotics_Applications)
supply torque and hand ratings. The NVIDIA J2N7S300 has an oblique
wrist. Module ratings are comparison values. Its joint zeroes, inertias,
workspace and finger transmission do not reproduce a spherical arm.

| Quantity | Published reference | Simulation choice |
|---|---|---|
| J1–4, 75 mm modules | KA-75+, 12 N·m nominal, 30.5 peak, 6 rpm | 12 N·m, 34.92°/s |
| J5–7, 58 mm modules | KA-58, 3.6 N·m nominal, 6.8 peak, 8 rpm | 3.6 N·m, 46.56°/s |
| Hand | KG-3, three motors, 175 mm fingertip opening, 40 N grip rating | Six revolute drives. 1 rad/s, 0.95 / 0.48 / 0.48 N·m proximal and 0.42 N·m per distal. Working aperture measured below. |
| Arm and load | 6.18 kg, 985 mm reach, 1.4 kg continuous at mid-range, 1.1 kg transient at full reach | USD masses retained. One 0.35 kg crystal per hand at 552 mm nominal reach. The chassis pushes the 7 kg crate. |
| Motion | 100 Hz high-level API, 0.20 m/s arm speed | 10 ms references. Straight tool moves command up to 0.19 m/s relative to the base. The mobile base has a separate 0.75 m/s limit. |

The USD already limits speed to 36°/s and 48°/s. Motor paths use less
than 95% of those rates. Drives use 97% to leave margin for passive
motion under load. The imported arm `maxForce` fields are 2400, 4800,
2400, 2400, 1200, 1200 and 1200, and each finger field is 120.
The simulator overrides these with the caps above. The [bench](env/bench.py)
reads back velocity and effort limits for **both** installations through
PhysX. The [full-log audit](analysis/audit.py) also checks sampled joint
speeds against the nominal speed bounds. This is a gravity-compensated
simulation with force-limited implicit drives. It does not establish
real motor currents, thermal duty or safe hardware commands.

Across 537,276 robot samples in the 68 formal 20 Hz logs, the
highest measured speed among J1–4
was 34.921°/s or less. J5–7 reached at most 46.561°/s and the fingers
1.00001 rad/s. The largest planar speed was 0.719 m/s and the largest
lift speed 0.172 m/s, both rounded up. The joint-speed audit allows
10⁻⁴ rad/s for solver and recording precision. These sampled peaks
cannot bound impulses between frames.

### Working posture and grip

[Inverse kinematics](env/robot.py) fixes J3 at zero and solves the
elbow-up branch for a downward tool. The two skew wrist joints give
a combined bend `b = acos(0.25 + 0.75 cos(q6))`. Removing their offsets
and the forearm leaves a 410 mm upper-arm constraint. Bisection in J6
closes the chain. A separate [forward calculation](tests/test_jaco.py)
uses the USD joint transforms to check position and orientation.
The controller uses J2 within 47–313°, J4 within 30–329.99°, J6 within
0–180° on this branch and one turn on the remaining axes. The spherical
guide's J6 range of 65–295° is in a different wrist frame.

The grip centre in `link_7` is (0, 2.5, −180) mm. At a radius of
552 mm, pickup, carry and tray release heights are 863, 1040 and 786 mm.
Release starts with the foot 3 mm above the bed. The three distal links
retain the original curved hulls and each adds a 24 × 10 × 23 mm
rubber pad. The friction coefficient is 2.0 with maximum combination.
This is a high-friction modelling assumption. The faceted crystal
retains the first task's 50 × 50 × 97 mm collision box.

For the scripted skills, a nominal gap `g` in metres defines
`u = (0.050 − g) / 0.14`. All three proximal targets are `0.85 + u`
rad and all three distal targets are `0.26 + 0.30u` rad. An 80 mm
command opens the hand. A 48.4 mm command loads the pads against the
waist. Real KG-3 fingers are underactuated. This model couples the
references in software and allows contact to deflect each drive.
The low-level joint interface exposes all six finger coordinates.

### Changes prompted by measurement

* In early tests, the light finger segments lost grip near the joint
  velocity limit. Comparing reflected inertias of 0.001, 0.003 and
  0.006 kg·m² led to the smallest stable value, 0.001 per finger joint.
  The one opposing finger has roughly twice the proximal stiffness of
  either finger on the paired side. The scored run uses the same hand
  for every specimen.
* With the first 16 mm pads, PhysX registered all three contacts on the
  rectangular collision body. A mesh check found over 1 mm of daylight
  between the paired treads and the narrower flats of the octagonal
  crystal at 8 s on seed 0. Four alternative widths and mount offsets
  passed the empty-room test. With a 2 mm inward shift on each of the
  paired fingers, a 22 mm tread missed part of the test patch at 400 Hz.
  A 24 mm tread covered it at both rates. The final assembly uses that
  width on all three tips for both physics and rendering. The crystal
  geometry, mass and material are unchanged.
* A low horizontal approach hit the roller before the pull. The
  [lever skill](env/skills.py) now clears it at 1.073 m, descends to
  the handle, then follows a 142 mm radius arc through +48°. The
  measured angle comes from the pivot and roller positions.
* The closed gate could backdrive a loaded arm while the base kept
  advancing. A drive now holds its current references when planar lag
  exceeds 130 mm or any arm tracking error exceeds 0.005 rad. It checks
  again every 0.10 s until both fall within 50 mm and 0.002 rad.
  The same brake works on either robot and in any chamber. Its only
  input is the joint encoder vector.
* A low broadcast camera entered a wall near Ruby 1. The corrected
  shot stays on the open side of the plinth. This edit affects only
  the spectator camera.

## Survey and clock

The [generator](env/layout.py), temple geometry, fixtures, grates,
[placement inventory](results/placements.csv) and 13 scoring milestones
come from `49cf127`. The only change to the plan source is the access
name for the pair of arms. The six chambers still occupy 24.8 × 11.6 ×
3.8 m. The scene contains 26 Poly Haven models at 69 fixed placements.
[Clearance checks](analysis/clearance.py) tested 11,040 placements over
160 layouts for support and unresolved intersections. The nearest
scan was 55 mm beyond the playable edge. The regenerated
`layouts.csv` and `placements.csv` match their first-model counterparts
byte for byte. Among the 30 numerical rule entries only the time limit
changes. The task descriptor also names the new arms in its `part` string.

[All 16 build runs](results/build.csv) used `cooperate_and_hold` with
only the deadline off. They finished in 214.94–219.48 s. Seed 31 fixed
the new deadline at **329.22 s**. This is 1.5 times the slowest build
run and 1.0974 times the first task's 300 s. See the [clock rule](RULES.md#uniform-time-factor)
for the unscored ceiling and unchanged physical dwells. Declared seeds
0–15 and unseen seeds 100–103 were excluded from clock calibration.
A second, serial pass reproduced all 16 rows byte for byte, including
the times at which the lever crossed threshold and the scale latched.
The full survey below played these 16 layouts again with the clock
enabled. The decompressed JSON records matched byte for byte across
69,809 frames after accounting for just two fields, the initial
disabled-rule list and each HUD's deadline. This includes all motor
targets, states, contacts, object trajectories and subsequent events.

### Paired evaluation

The [68 formal runs](results/trials.csv) all use code revision
`17ea26e`. The 64 declared runs cross seeds 0–15 with four
conditions. The four additional wins use 100–103. Every condition on
one seed starts from the same layout and settled state. Eight declared
seeds start with Fire holding the outer button and eight with Water.

| Condition | Completed | Range of terminal times (s) | Source score | Milestones |
|---|---:|---:|---:|---:|
| Hold, declared | 16/16 | 215.06–220.60 | 8 | 13 |
| Rush | 0/16 | 329.22 | 0 | 1 |
| Rush with `button_requires_hold` off | 16/16 | 212.33–217.96 | 8 | 13 |
| Shortcut | 0/16 | 20.80–21.60 | 0 | 0 |
| Hold, unseen | 4/4 | 219.15–220.86 | 8 | 13 |

[All 68 replays](results/replay.csv) reproduced the original rows and
events. Every gzip file was rewritten and matched its original SHA-256,
including the serialized contact and motor records. The stored gzip
header omits the file name and uses a zero timestamp.

On each declared seed the decision came between 16.66 and 17.21 s.
One of 39 or 40 skill events changed. The cooperative schedules
overlapped plate loads for 2.630–2.645 s. With the latch, the rush
saved 2.57–2.81 s (mean 2.70). With the ordinary spring, unloading
closed A in 0.695 s. The incoming drive blocked another 0.540–0.550 s
later. These comparisons test a fixed strategy on surveyed layouts.
They do not show that every possible strategy needs the same timing.

### All 160 layouts with every rule on

The [survey of completed games](results/sweep.csv) reuses the 20 formal
wins after checking their hashes and runs the other 140 layouts at
200 Hz. Separate from the paired comparison, this asks whether the same
controller works across the whole geometry survey. It includes the 16
build layouts. Only seeds 100–103 are the designated unseen set.

All 160 games reached 13/13 milestones and 8 points, with Fire starting
on the outer plate 80 times and Water 80 times. Finishing times ranged
from 214.26 to 221.28 s (mean 218.184 s). The slowest run, seed 87,
left 107.94 s on the clock. The six loaded paths per layout summed to
73.76–77.26 m in the horizontal plane. At sampled passages, a sphere
enclosing the crystal about its foot cleared the opening by at least
365.7 mm. This bound applies to the crystal alone.

All 960 deliveries retained support through the last recorded frame.
Across 1,826,802 post-credit samples the minimum bed load was 3.430 N
and the largest recorded pad load was 0.000 N. The largest centre
error at credit was 0.429 mm (seed 127). Recheck the full logs with
`python -S -m analysis.sweep --records recordings` after reproduction.
The table alone can be checked without those local logs.

### Is the shortcut genuinely shorter?

Every [paired comparison](results/counterfactuals.csv) uses the same
initial state on both routes. With toxicity on, all 16 shortcuts end
at first sump contact. With only `goo_fatal` off, the **same shortcut**
completes all 16 layouts in 207.21–212.90 s, saving 7.16–7.85 s
relative to the paired handover (mean 7.617 s). Each collects 8 game
points but skips both button presses and both A crossings, ending at
9/13 milestones. All 16 `nothing` controls wait 329.22 s for a
zero-score timeout.

The [100-run audit](analysis/audit.py) combines the 68 formal games
with these [32 controls](results/controls.jsonl). Its [delivery
ledger](results/deliveries.csv) has 120 cooperative deposits including
the unseen layouts, 96 with the button latched and 96 by the nonlethal
shortcut. Across these 312 transports the feet were 2.245–2.267 mm
above the bed at release. No deposit lost support in any of the
595,303 post-credit samples. The other 48 games earned no deposit.

### Can a crystal score without a proper delivery?

The [intervention sequence](analysis/deposit_controls.py) runs on seed
20 at both [200 Hz](results/deposit-controls-200hz.json) and
[400 Hz](results/deposit-controls-400hz.json). The hands manipulate the
same two specimens continuously, with no reset between challenges.
The table counts the specimens that still earn credit after each step.

| Operation on Ruby 1 and Sapphire 1 | At 200 Hz | At 400 Hz |
|---|---:|---:|
| Grasp and put back on the original plinths | 0 | 0 |
| Suspend over their assigned beds, still touching the pads | 0 | 0 |
| Lower ruby into its tray but drop sapphire from above the rim | 1 | 1 |
| Pick the credited ruby up again | 0 | 0 |
| Set both down in each other's trays | 0 | 0 |
| Recover and return both to their assigned trays | 2 | 2 |

The first free sample was 1.947 mm above the bed for the lowered ruby
and 78.955 mm for the dropped sapphire at 200 Hz. At 400 Hz the gaps
were 1.945 and 78.955 mm. Both specimens came to rest in their beds.
Only the controlled release met the 40 mm rule. This distinguishes
resting in a tray from a delivery with an eligible carry and release.

## Contact calibration

The [calibration file](results/calibration.json) contains one empty-room
test and 12 temple probes at each step size. [Each process](analysis/rerun.py)
rebuilds its own world. Reset is exercised in two fresh processes at
each frequency. The two starts must match before one row per rate is
kept. Motor commands still arrive every 10 ms at both frequencies.

### Empty room

Run `python -m env.calibrate_robot --case bench --seed 20 --dt 0.005`
and repeat with `--dt 0.0025`. The [stand](env/bench.py) contains a floor,
two plinths with real dynamic loads, a hinged lever and a 7 kg crate.
There are no walls, level gates or scoring logic. Both arms use the
same assembly, drives and contact reader as in a scored game.

1. Measure each grip centre after reaching seven (radius, height) targets
   in metres. The targets are (0.552, 1.073), (0.590, 0.863),
   (0.500, 0.786), (0.552, 0.089), (0.600, 0.089), (0.552, 0.863)
   and (0.552, 1.040). This samples the working envelope only.
2. Transform all eight corners of each open pad into the grip frame.
   Measure each inner face against a 25 mm half-width. Add the opposing
   gap to the smaller of the paired gaps to obtain the clear opening.
3. Grasp both specimens. At each 10 ms motor update during six turns,
   stops and reversals, transform the crystal foot into the moving hand
   frame and compare it with its position just after pickup.
4. Put both loads back, approach the fixtures and pull and push
   concurrently. Measure the actual hinge and crate displacement.

| Empty-room measurement | 200 Hz | 400 Hz |
|---|---:|---:|
| Maximum error over 14 reach measurements | 0.0232 mm | 0.0481 mm |
| Clear opening, nominal command 80 mm | 73.702 mm | 73.701 mm |
| Narrowest single-side margin for the 50 mm waist | 11.653 mm | 11.653 mm |
| Fire, settled contacts 1 / 2 / 3 (N) | 9.229 / 4.523 / 4.712 | 9.657 / 4.726 / 4.972 |
| Water, settled contacts 1 / 2 / 3 (N) | 9.183 / 4.530 / 4.647 | 9.508 / 4.541 / 4.948 |
| Sum per hand, Fire / Water (N) | 18.464 / 18.359 | 19.356 / 18.997 |
| Weakest loaded finger during travel | 4.100 N | 3.936 N |
| Largest hand-frame slip in the turning test | 0.0089 mm | 0.0063 mm |
| Peak speed and braking | 0.724 m/s, 1.519 m/s² | 0.725 m/s, 1.526 m/s² |
| Lever start → settled | −44.990° → +49.008° | −44.998° → +49.002° |
| Peak handle contact | 18.35 N | 19.64 N |
| Crate displacement | 1.1567 m | 1.1568 m |
| Peak bumper contact | 46.14 N | 69.18 N |

Each contact value is the norm of a PhysX body-pair force vector.
The sum quantifies opposed finger loading. A separate test would be
needed to establish maximum payload. Changing the step size alters
contact impulses, particularly at first bumper contact. Steady load,
travel, threshold crossing and slip are more useful comparisons than
equality of impact peaks.

### Does the lift depend on friction?

In the [empty-room control](analysis/friction.py) both robots execute
their ordinary grasp from the same start. Four fresh processes run
the two frequencies with and without pad friction. The control sets
static and dynamic pad friction to zero and uses minimum combination.
Maximum combination would retain the crystal's nonzero coefficient.
The test reads back the physics material on all six pads. The stand
has no scoring logic. This material change is confined to the control.

The [four SHA-256 digests](results/friction.json) of the two robots'
position and velocity commands agree across all 928 motor ticks.
Both grip centres end within 0.7 mm of 1.040 m. With friction removed,
even the weakest of the three contacts in each hand exceeds 5.23 N
at some point during closure. Both empty hands rise while both
specimens remain on their plinths.

| Height of crystal foot above plinth | 200 Hz | 400 Hz |
|---|---:|---:|
| Normal, final ruby / sapphire | 176.352 / 176.353 mm | 176.447 / 176.446 mm |
| Zero friction, greatest sampled rise of either specimen | 0.00031 mm | 0.00144 mm |

The rises are sampled every 10 ms. This test isolates the dependence of
this lift on friction. It does not estimate the minimum viable coefficient.
Use `python -m analysis.friction --run` to repeat the simulations and
`python -S -m analysis.friction` to check the saved measurements.

### Full temple and failure controls

The other [12 probes](env/calibrate_robot.py) retain the actual temple
fixtures and detectors. Use `--case` with a row name below. The deadline
is off for these diagnostics. The single-robot dash also disables
elemental hazards so a hazard cannot mask a gate failure. Only the
latched variant additionally disables `button_requires_hold`.

| Probe | 200 Hz | 400 Hz |
|---|---|---|
| `reset` | Equal fresh starts, 10 ms public step | Equal fresh starts, 10 ms public step |
| `idle` | 60 s, no score, 0.00059 mm maximum drift | 60 s, no score, 0.00067 mm |
| `collision` | Minimum centre distance 0.49962 m | 0.49961 m |
| `grip` | Two loads, maximum turn slip 0.0082 mm | 0.0093 mm |
| `mechanisms` | Six deposits, completion at 218.310 s | Six deposits, completion at 218.3125 s |
| `solo_rush` | 0.748 m/s, gate closes in 0.695 s, no crossing | 0.748 m/s, 0.730 s, no crossing |
| `solo_latched` | Fire crosses with partner stationary | Same |
| `gem_on_button` | 3.434 N, no trigger | 3.434 N, no trigger |
| `wedge_gate_a` | `gate_wedged` | `gate_wedged` |
| `wrong_element_gem` | `wrong_element_gem` | `wrong_element_gem` |
| `overheat` | Water on lava, `overheat` | Same |
| `short_circuit` | Fire in water, `short_circuit` | Same |

In the mechanisms run, the roller reaches +49.13° and +49.03° from
−45° at the two rates. The 7 kg crate travels 1.120 m in each run.
It stops 6.32 and 6.39 mm from the scale centre and supplies 68.67 N
after the bumper withdraws. The maximum slip from the 100 Hz
monitor is 0.0154 and 0.1170 mm, respectively. The next measurement
checks the intervening substeps as well.

### Between motor updates

[The substep observer](analysis/substeps.py) reads the physically
simulated palm pose and crystal position at **each** physics step. It
transforms the foot into the palm frame, subtracts the grip offset, and
takes the Euclidean displacement from the value at verified lift up to,
but excluding, the first loss of three-finger contact. A missing
contact anywhere in this interval fails the check. At shared motor
ticks the native and Isaac Lab pose calculations agree within 5 μm.

| Build seed 20 | [5 ms](results/substeps-200hz.json) | [2.5 ms](results/substeps-400hz.json) |
|---|---:|---:|
| Loaded specimen steps over six carries | 49,758 | 99,515 |
| Least force on a loaded finger | 0.784 N | 0.317 N |
| Maximum hand-frame displacement | 0.015387 mm | 0.117734 mm |
| Maximum final placement error | 0.288 mm | 0.274 mm |

The acceptance bound is **less than 3 mm** of slip. The finer
simulation has larger peak slip in this run. Reporting both values
matters even though both pass.

### Who holds the switch during a crossing?

The [relay observer](analysis/relay.py) considers the full thickness of
the A wall, expanded along the path by the chassis radius or by a sphere
enclosing the crystal about its foot. At any step with either expanded
object in the doorway it checks lateral fit. It also checks the opposite
chassis' reaction against the assigned plate, the plate's spring load,
the least loaded of the traveller's three fingers, and the vertical
gap between crystal top and gate. The traveller must exert zero force
on the plate doing the work. These are observation-only checks.

On seed 20, across 956 crossing samples at 200 Hz and 1,912 at 400 Hz,
the other chassis exerts at least 37.058 N. The smallest loaded-finger
reading is 3.984 N and the smallest vertical gap is 744.56 mm. The two
spring signals overlap continuously for 527 and 1,052 steps. Three and
four of those steps respectively have direct reaction on only one
deck. A compressed spring can briefly remain above threshold after
a tyre moves away. At every overlap step at least one chassis still
loads a deck.

### Does the physics step change the result?

The [paired runs](results/rates.csv) cover seeds 0–15 and 100–103
with every rule enabled. All 40 runs earned 13 milestones and 8
points. Each [200 Hz recording](results/relay-loads.csv) made with the
observer enabled matched its formal SHA-256. At 400 Hz, 18 finish
times were identical, seed 3 took 2.5 ms longer and seed 8 finished
2.5 ms sooner. All 240 carries retained three contacts on every
measured step between verified lift and first release.

| Measurement over 20 layouts per column | 200 Hz | 400 Hz |
|---|---:|---:|
| Loaded specimen steps | 999,396 | 1,998,776 |
| Largest hand-frame slip | 0.021687 mm | 0.150968 mm |
| Lowest single-finger force while loaded | 0.74625 N | 0.23031 N |
| Largest final placement error | 0.375 mm | 0.675 mm |
| Gate A crossing steps, both travellers | 19,120 | 38,240 |
| Lowest spring load during a crossing | 37.059744 N | 37.061733 N |
| Lowest chassis reaction on the supporting switch | 37.057682 N | 37.058960 N |
| Lowest traveller finger force during a crossing | 4.186924 N | 3.729742 N |
| Minimum space above the crystal at A | 744.648 mm | 744.563 mm |

The largest slip was on Ruby 3 at 186.200 s on seed 10 at 200 Hz,
and on Sapphire 3 at 206.6575 s on seed 13 at 400 Hz. The latter
remains below the 3 mm limit. The weaker contact at the smaller
step size also remained above the 0.10 N contact threshold.

### Does the finer step change the decision?

On every declared seed the two successful routes at 400 Hz still
differed in exactly one of 39 or 40 skill events. The 20 Hz motion
records agree between the cooperative route and the rush up to that
decision. The rush with and without the spring rule matches through
unloading. With both switches momentary, the simultaneous switch loads
on the cooperative route overlapped by 2.630–2.650 s. In the rush,
A took 0.730 s to shut after release, 35 ms longer than at 200 Hz.
The incoming drive blocked 0.505–0.5175 s later. All 16 rushes timed
out. With the latch, all 16 finished, saving 2.57–2.81 s compared
with their respective cooperative runs.

All 16 shortcuts still failed on contact with the sump. With only
`goo_fatal` off, the same motion up to entry led to a finish in
207.2075–212.9000 s, a mean saving of 7.617 s against the matched
400 Hz win. The 16 bypasses and 16 latched runs delivered 192
crystals, with maximum final error 0.725 mm. Across the
[64 additional controls](results/fine-controls.csv) no prohibited
event occurred. The [paired check](analysis/fine_controls.py) uses
the 400 Hz winners from the step-size experiment and compares the
entire reset state and shared motion prefixes before the outcomes
diverge. It does not add these diagnostics to the official trial table.

### Checking the 16 public recordings

From this task directory, `python -S -m analysis.release` checks file sizes
and SHA-256 against the [release inventory](results/release.json), replay
receipts and media audit. The example below also uses only the standard library.
It reconstructs the HUD, tests the event order, follows all 96 measured
carries through their corresponding releases and requires bed support
through the last recorded frame. Use either the [downloaded folder](README.md#view-or-reproduce-the-evidence)
or the local videos, plates and recordings.

In the 16 declared wins, 79,800 samples show three loaded fingers on
one specimen. The six carries per seed total 1,208.0 m of planar
crystal travel over all 16 layouts. The largest placement error is
0.375 mm. Across 182,732 post-credit samples, the lowest bed reading
is 3.432 N and the highest fingertip reading is 0 N at log precision.

<details>
<summary>Run from the task directory</summary>

```python
import csv
import json
from pathlib import Path
from analysis.audit import file_name, verify_events, verify_game
from analysis.release import inventory
from env.recording import read

files, _ = inventory()
with open("results/trials.csv", encoding="utf-8") as table:
    wins = {int(r["seed"]): r for r in csv.DictReader(table)
            if r["condition"] == "win"}

deliveries = []
for seed in range(16):
    row = wins[seed]
    log = read(files["recordings/" + file_name("win", seed)])
    lines = Path(row["trace_ref"]).read_text().splitlines()
    events = [json.loads(line) for line in lines]
    verify_events(row, events)
    deliveries.extend(verify_game(log, row, events))

assert len(deliveries) == 96
print(sum(d["three_finger_samples"] for d in deliveries), "grip samples")
print(sum(d["supported_samples"] for d in deliveries), "rest samples")
print(max(d["error_mm"] for d in deliveries), "mm maximum error")
```

</details>

A second [kinematic check](analysis/pad_geometry.py) uses the measured
joints and crystal pose from each 20 Hz carry sample. It reads the USD
parent and child rotations, composes each local X rotation, branches
from the palm down the three fingers, and transforms all eight corners
of each pad into crystal coordinates. Each box must overlap the finite
width of the appropriate face and stay within the crystal height.
Clipping its twelve edges at the sides of the 50 mm box gives the
nearest point on the covered part of that face. Positive signed distance
means separation. Negative distance means overlap. The check uses a
0.10 mm tolerance for solver compliance and recording precision. It
does not use the reported grip flags to locate the fingers.

Across 239,400 individual pad samples the signed distance ranged from
−0.01337 to +0.00352 mm. Those are numerical residuals on the collision
boxes. They cannot establish a real rubber deformation or a force
without the contact measurements.

Run `python -m analysis.pad_geometry --write` in the simulation environment
to rebuild [the joint frames and measurements](results/pad-geometry.json)
from the pinned USD. Run `python -m analysis.pad_geometry` with NumPy
and SciPy to repeat the calculation offline using the stored frames.
The box calculation tests the mechanics at recorded times. Contact
forces and substep slip require the separate PhysX measurements.

### Do the fingers meet the visible crystal?

![Fire and Water wrist views before grasp, in transit and after release with three finger loads and bed reactions](results/wrists.webp)

[The wrist comparison](analysis/wrist_views.py) uses the first pair of
specimens on seed 0. The times are simulation seconds. Fire is on top,
Water below. Tip loads are in finger order 1, 2, 3. Bed load is the
reaction between that crystal and its destination tray. The images
come from a live run with cameras. The force readings come from the
same timestamps in the reference state log.

The octagonal waist is 50 mm across but each flat face is only
20.71 mm wide. [The same analysis](analysis/pad_geometry.py) locates the four
corners of each flat directly on the rendered quartz and rubber meshes.
It marks a 2 × 14 mm rectangle 49–63 mm above the foot on each contact
face. The opposing pad covers the centre of one face. The two other
rectangles lie at ±9 mm on the other face. For each sample, the four
corners of every rectangle must project inside the corresponding flat
tread and lie within 0.10 mm of its plane. The bounds apply to the
whole rectangle because the coordinate transforms are affine. These
rectangles check geometric alignment. They cannot measure a real
contact patch or pressure distribution.

In all 96 declared carries the minimum remaining margin to the
flat tread edge was 0.90246 mm. The greatest perpendicular deviation
from the visible quartz face was 0.01158 mm. Applying the same
`measure` function to the 20 wins, 16 latched runs and 16 nonlethal
bypasses in the 100-run audit covers 756,246 individual pad samples.
The minimum margin stayed at 0.90246 mm and the largest deviation
rose to 0.01196 mm.

After the instrumented runs, `python -m analysis.pad_geometry --rates`
checks the recordings against their [hashes](results/relay-loads.csv)
and repeats the mesh measurements. Each physics rate contributes
299,865 **20 Hz** pad samples from the 20 formal winning layouts.
At 200 Hz the worst margin and deviation were unchanged from the
16 declared wins. At 400 Hz the minimum margin was 0.49008 mm and
the maximum deviation 0.02796 mm. The force and slip measurements
above use the finer, per-step observations.

The [160-layout survey](#all-160-layouts-with-every-rule-on) provides
additional poses. Running `python -m analysis.pad_geometry --survey`
over those 960 carries checks 2,395,533 pad samples. The smallest margin
to the flat tread edge was 0.88614 mm. The largest deviation between
visible planes was 0.01250 mm. Signed gaps on the collision boxes
ranged from −0.01409 to +0.00376 mm.

As a sensitivity check, repeat the calculation with a single altered
encoder reading in a copy of the seed 0 frame at 8 s. Leave the
crystal pose and contact flags unchanged. Adding 0.01 rad at Fire's
J2 moves a corner beyond its tread by 3.731 mm. Changing one of the
three proximal readings by −0.04 rad or one of the three distal
readings by −0.08 rad makes the box check fail on that finger. All
seven changes were detected separately in memory.

[The mesh check](analysis/hand_clearance.py) also opens the pinned
USD and traverses the instanced visual meshes. It checks that all
three pads have solid backing on the original distal links. For the
palm, wrist camera and finger links, it selects separating planes on
the crystal hull and measures a lower bound on clearance throughout
each carry. For the loss it also projects every arm link, both first
crystals and both sets of treads against the nearest point of the
ornamented gate along the approach axis. The [report](results/hand-clearance.json)
uses both state logs and interpolated film poses. A film pose enters
the grip check only when both bracketing samples are loaded. The
terminal freeze repeats the last pose. Across both seed 0 recordings
and their film samples, the original finger links and palm assembly
stay at least 2.726 mm from the quartz. The added pads span that gap.
The nearest original mesh vertices extend more than 4.70 mm into
each pad, confirming that the pads meet the distal links.

Two further mesh checks cover the cameras and chassis. At the
wrist, palm vertices reach 2.059 mm inside the adapter saddle and
a saddle vertex reaches 0.739 mm inside the straight portion of the
camera flange. For each recorded and filmed pose, the check projects
the visible meshes onto the three world axes. It takes the largest
separating gap across the axes, then the smallest over time. The
result bounds separation from below. The between-robot test includes
both bases, lifts, pedestals, arms, hands and camera assemblies. The
arm-to-camera test checks each moving link and pad against the mast,
neck and head on its own chassis.

| Seed 0 poses | Samples | Between robots | Arm to own head assembly |
|---|---:|---:|---:|
| Win, 20 Hz log | 4,377 | 657.144 mm | 69.854 mm |
| Win, film before the pause | 3,667 | 657.928 mm | 69.854 mm |
| Loss, 20 Hz log | 6,586 | 977.323 mm | 70.163 mm |
| Loss, film before the pause | 718 | 977.336 mm | 70.163 mm |

Applying `rig_clearance` to each of the 160 survey logs, after checking
the [recording hashes](results/sweep.csv), covered 698,409 frames.
The smallest separation bounds were 657.062 mm between the two rigs
and 69.854 mm from an arm to its own head assembly. Applying
`separation` to the 798,511 loaded specimen poses from `loaded` gave
a minimum of 2.7242 mm from the original palm and finger meshes to
the quartz. Over those samples the weakest recorded finger load was
0.696 N. The largest displacement of the foot in the palm frame
relative to its first 20 Hz sample after lift was 0.02933 mm. Both
extrema occurred on seed 73.

The [sensor check](analysis/hand_clearance.py) reconstructs the perspective
projection from the recorded eye pose, field of view and resolution.
Over 462 camera frames from 14 real-time windows, the quartz and all
three pad boxes stay at least 84.6 pixels inside the 640 × 360 image.
Their nearest depth is 91.7 mm, well beyond the 10 mm near plane.
Palm, camera, finger and tread vertices stay at least 35.7 mm above the
support plane. At each release each part either clears the top of the
rim or lies wholly inside the opening. The minimum such clearance across
the six releases is 64.8 mm. The framing test alone cannot detect
occlusion.

With the pinned assets and the Isaac Python environment, run
`python -m analysis.hand_clearance` to compare the measurements with
the report. The check also works with standalone OpenUSD Python
bindings. Only geometric bounds are saved. No vendor mesh data is exported.

After replay, add `--rushes recordings` to check the 16 losing runs.
After the 400 Hz controls, add `--fine-rushes recordings/fine`.
Each pass checks the digests, 105,376 logged frames and 206,077 loaded
specimen samples. Both hands retain three contacts from lift to timeout.

| Blocked at Gate A, sampled at 20 Hz | 200 Hz physics | 400 Hz physics |
|---|---:|---:|
| Minimum gap to the gate | 2.4198 mm, Water wrist, seed 4 | 2.3720 mm, Water wrist, seed 9 |
| Maximum visible plane deviation | 0.08843 mm | 0.01715 mm |
| Weakest sampled finger | 3.307 N | 3.649 N |
| Largest sampled slip | 0.396356 mm, seed 1 | 0.259655 mm, seed 11 |

Here slip is the displacement of the crystal foot in the reconstructed
palm frame since the first logged sample after lift. These are long
stationary holds under load. The per-step comparison above covers
the successful transports.

### Can we see all three fingers?

The [visibility check](analysis/wrist_visibility.py) uses the instanced
USD triangles of all seven moving links and six finger segments. It adds
the camera case, saddle, rubber and faceted crystal. After clipping at
10 mm, it interpolates reciprocal depth across each triangle to identify
the nearest surface at each pixel centre. The second pass uses the
broadcast crop and excludes the camera badge. The badge covered no
visible crystal, distal link or tread pixel in any of the 462 views.

| Minimum visible pixel count across the two films | Pad 1 | Pad 2 | Pad 3 | Crystal |
|---|---:|---:|---:|---:|
| Native 640 × 360 | 841 | 351 | 1,301 | 15,114 |
| Inset 380 × 208 | 301 | 121 | 463 | 5,329 |

At both resolutions, the arm hid at most one pixel of the crystal's
projected silhouette. The model treats surfaces as opaque and covers
occlusion within this assembly. Other scenery and actual shading
require the film itself.

For each inset, the check decodes the H.264 frame, erodes the masks by
one pixel and samples those interior pixels. The median red minus blue
for a ruby or blue minus red for a sapphire must exceed 15 on an 8-bit
scale. For each finger the white proximal link must exceed both its dark
distal link and its pad by 30 levels, using the median of the RGB
channel average. With FFmpeg 6.1.1 and 9.0.2, the smallest observed
colour difference was 32 and the smallest brightness difference was
64. The measurements supplement [visual review](#reviewing-the-films).
Run `python -m analysis.wrist_visibility` after the media audit to
repeat both passes.

## Scene and observations

A [head camera](env/cameras.py) is fixed to each base at a height of
1.45 m with a 63° vertical field. A 73° wrist camera at (−99, 4, −104)
mm in the palm frame looks toward (0, 0, −188) mm. Both camera
housings follow the robot. The camera paths, optical axes and native
resolutions travel with each recording.

At [15 checkpoints](results/live.json) from 2.65 to 218.65 s, a fresh
live simulation with cameras enabled matched the recorded HUD. The
largest discrepancy against the rounded recording was less than
5 × 10⁻⁷ in joint units and 0.5 μm in body position components.
The camera plate shows the first pair resting at 51.35 s after release.
Top to bottom are Fire and Water. Left to right are head and wrist.
Every one of the four 640 × 360 quadrants hashes to its original
RGB buffer. These are unannotated observations available to the player.
Across all 15 checkpoints, [all 60 onboard images](analysis/wrist_views.py)
matched their live pixel hashes before resizing for the wrist comparison.

### Playing through HTTP

The [server](env/server.py) gives the client the HUD, joint readings and
four camera views. The two demonstrations use a known layout. Start
a fresh seed 0 process for each [client run](README.md#http-policy-interface).

For the [tool transcript](results/actions.json), a client used the
initial survey, the base origins at reset and the returned joint
readings to compute body-relative drives. It issued paired commands
and let an omitted partner hold. The client moved the tool in eight
steps around the roller and approached the scale in small drive
increments. The survey was available offline. The server sent no
map, object poses or contact signals.

The transcript reaches 13/13 and 8 points in **88 calls** (206.35 s).
The four streams each returned 89 distinct images, including reset.
The deposits appeared in the HUD at calls 15, 46 and 84. Fire's crate
push scored at call 68. This demonstration has its own motion timing
and is excluded from the formal trial table and clock calibration.

A second server repeated all 88 calls from the saved transcript.
Every HUD response matched. The [test client](analysis/http_replay.py)
checks the schema and dimensions, requires finite encoders, verifies
the four PNG checksums and unpacks their RGB rows at each response.
After completion it requires HTTP 409 for another command.

For the [joint test](results/http.json), an independent client sampled
the recorded target positions at 10 Hz. It subtracted each base's own
reset coordinates. The server interpolated each 17-position reference
over 0.10 s. Both team vectors follow the order published by `GET /tools`.

| Reference entries, counting from 1 | Coordinates | Units |
|---|---|---|
| 1–4 | Base x, y, yaw and column lift | m, m, rad, m |
| 5–11 | Arm axes 1–7 | rad |
| 12–14 | Three proximal finger joints | rad |
| 15–17 | Three distal finger joints | rad |

This route finished in **2,188 calls** at 218.80 s with 13 milestones,
six deposits and 8 points. All four streams had 2,189 distinct images
including reset, for 8,756 verified PNGs. The two middle deposits share
one 0.10 s observation interval. The HUD therefore changes from seven
to nine milestones at call 1,093.

The first joint run shared CPU time with the physics checks. Kit
logged 11 internal frame discards. Every command still returned
four images with no repeats within any stream. The initial tool
run logged two internal discards. The
[observation loop](env/isaac/sim.py) renders several updates per
response before reading the four sensors. Repeating the tool
transcript and the joint sequence separately with no concurrent
simulation jobs produced zero Kit errors or discard messages.
The joint report matched byte for byte, including the milestone
times and image counts. This comparison checks response coverage
and task outcomes. It does not imply pixel identity between
independent HTTP sessions.

### Reviewing the films

The [win](results/games/win-0.json.gz) and [loss](results/games/lose-0.json.gz)
are the two seed 0 state logs. The [offline renderer](env/render.py)
interpolates positions and aligns quaternion signs before normalization.
[The edit](env/shots.py) changes the spectator view and playback rate.
The robot feeds come from the recorded robot poses. The [map](env/floorplan.py)
uses the same floor plan, measured mechanism travel and event times.
The overview is supersampled at 1344 × 972. Each onboard feed is selected
from 640 × 360 RGB and reduced to a 380 × 208 inset. During grasp,
deposit and lever work the corresponding wrist replaces the head.

Use these film times to inspect contact and release. Frame indices start
at zero and identify the closest 24 fps sample to each event. The HUD
uses simulation time and counts **down** from 329.22 s.

| Winning film | Frame | Simulation time | What to inspect |
|---|---:|---:|---|
| 0:05.50–0:07.33 | 132–176 | 5.50–7.34 s | Open fingers close. Both crystals clear the plinths. |
| 0:15.29 | 367 | 17.150 s | Fire stays on the outer deck. |
| 0:19.96–0:33.08 | 479–794 | 21.840–39.630 s | Water clears first, presses the inner deck, then Fire clears. |
| 0:40.71–0:41.38 | 977–993 | 50.665–51.350 s | Sapphire 1 releases first. Ruby 1 releases at frame 985. Watch the pads separate as the crystals settle. |
| 0:51.71 | 1,241 | 64.500 s | Water pulls the lever through its threshold. |
| 1:07.71 | 1,625 | 87.850 s | The second pair is airborne. |
| 1:20.42–1:20.71 | 1,930–1,937 | 109.005–109.300 s | The second pair releases a frame apart and settles. |
| 1:31.79–1:37.33 | 2,203–2,336 | 125.740–131.295 s | Fire pushes the crate onto the scale. |
| 1:40.00 / 1:55.75 | 2,400 / 2,778 | 133.950 / 162.650 s | Water and Fire pick up the third pair at different times. |
| 2:13.83 | 3,212 | 196.650 s | Both robots carry the last pair towards the exits. |
| 2:22.38 / 2:23.21 | 3,417 / 3,437 | 208.465 / 209.295 s | Sapphire 3 and Ruby 3 leave the hands. |
| 2:32.75 | 3,666 | 218.800 s | Both bases have held their own exit for 0.50 s. |

At the end of the doorway shot the near jamb briefly hides part of
Water from the spectator as it crosses. The onboard views and map
continue through the cut to the inside of A.

The loss follows the same opening until 0:15.29. At 0:16.58 the
outer plate unloads, at 0:17.29 A is closed and at 0:17.83 the drive
is obstructed. Playback accelerates to 32× during the remaining wait.
The timeout appears at 0:29.88. Both films hold the final measured
frame for two more seconds.

[The audit](analysis/audit_media.py) decodes every frame. It checks
the timestamp grid, silent H.264 stream, fast start, score fields, 13
milestones, six crystal marks, three gates, three plates, moving base
positions and lens captions. Each inset is compared against a 12 × 6
luminance grid saved from its selected sensor before encoding. The
[report](results/media.json) also indexes the wrist frames individually
for each lift and release. The expected coverage starts 0.20 s before
the first recorded three-finger contact or release and extends to
0.35 s after verified lift or release. It requires real-time playback
and the matching wrist throughout.

| Encoded result | Win | Loss |
|---|---:|---:|
| Duration | 154.792 s | 31.917 s |
| Frames checked | 3,715 | 766 |
| Spectator shots | 41 | 9 |
| Individual HUD and map marks read | 92,875 | 19,150 |
| Wrist windows at 1× | 6 lifts and 6 releases | 2 lifts |
| Frames with both wrists selected | 662 | 117 |
| Largest inset grid error in the recorded audit, mean absolute luma units | 1.806 | 1.639 |

Both films are silent 1280 × 720 H.264, YUV 4:2:0, with the movie index
ahead of the data. Every timestamp falls on the 24 fps grid. The
[preview](results/win.webp) uses 102 selected 736 × 414 frames in
chronological order and takes 3,868,620 bytes. The last frame stays
up for 1.25 s.

The recorded errors use FFmpeg 6.1.1. An independent FFmpeg 9.0.2
decode of the same files gave maximum inset errors of 0.861 and 0.653.
Both are below the 4-unit threshold. The two decoders produced identical
SHA-256 values for the raw YUV 4:2:0 frames of each movie. The audit
uses RGB conversion and resampling before measuring luma, so the
reported errors need not agree bit for bit.

The visual review covered all four plates and the start, middle and
end of all 50 shots. Contact sheets showed every active wrist frame
in the 14 windows (366 in the win, 96 in the loss). A further 44 and
39 frames were selected for changes in exposure, contrast or movement
within shots. Full-size checks included each pair of deposits and the
lever, crate, closing gate and exits. The hands release
over their assigned beds and the crystals stay put when the hands
withdraw. No visible intersection, floating object or broken camera
was found in the reviewed frames. The pixel checks above cover the
whole films. A visual sample cannot rule out a rendering defect
elsewhere.
