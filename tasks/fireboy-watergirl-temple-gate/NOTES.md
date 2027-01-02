# Temple Gate · experimental record

## What the handover changes

Both robots already have a crystal in hand when the plans diverge. The
outer switch is a spring. It cannot remember a visit. To reach the other
side without wedging the door, one robot must make the route available
for its partner and then trust the partner to do the same.

The [paired scripts](policies/plans.py) share the pickup, drive, press,
lever, push and deposit generators. The `hold` argument changes whether
departure starts alongside the partner's approach or waits for its
return press. The receiver takes the same route either way. Each stream
holds its last target at a synchronization point. A blocked drive waits on
encoder error. The failing script has no loss action or deliberate sleep
to the deadline.

The [audit](analysis/audit.py) checks three aspects of the decision on
the [16 matched layouts](results/counterfactuals.csv).

- **Before departure**, cooperation and rush agree on all 4,783 paired
  samples of targets, state, contacts and HUD up to the decision. The
  two versions of rush agree on all 5,196 paired samples through the
  outer release. These comparisons use the complete 20 Hz recordings.
- **Through the finish**, compare cooperation with the successful rush
  under the latched rule. Each pair has 39 or 40 skill events. Exactly
  one label changes, on the same robot at the same instant. An outside
  hold becomes a drive. After the exchange the remaining skills run
  2.57–2.81 s earlier by a constant offset within each pair. This
  comparison also runs on the public event traces alone.
- **Beyond the blockage**, a separate [route test](tests/test_transport.py)
  expands both generators on all 160 layouts, including portions the
  blocked driver never reaches. Removing waits leaves identical ordered
  motion requests for each robot.

| Seed 0 event | Cooperate | Rush |
|---|---:|---:|
| Fire loads the outer plate | 11.645 s | 11.645 s |
| Gate A reaches the open stop | 12.340 s | 12.340 s |
| First differing action | Wait at 15.130 s | Depart at 15.130 s |
| Water clears the far jamb | 19.820 s | Blocked at 17.940 s |
| Water loads the return plate | 26.045 s | Never |
| Outer plate unloads | 28.685 s | 16.435 s |
| Fire clears the far jamb | 37.610 s | Never |
| Return plate unloads | 41.865 s | Never |
| Gate A reaches the closed stop | 42.560 s | 17.130 s |
| End | Joint exit at 199.260 s | Timeout at 300.000 s |

![Gate commands, loads and measured travel](results/relay.svg)

The plate loads overlap for 2.630–2.645 s in the 16 cooperative runs.
Every declared rush loses the opening 0.695 s after unloading the first
plate. Switching off `button_requires_hold` preserves the first raise
command after release. This alone makes the same rush succeed on every
matched layout. Disabling `goo_fatal` instead in the bypass plan tests a
different question — whether the service route is a real shortcut.

## Apparatus and limits

The simulation code is `8c6ec6d`, Game2Sim digest `5d8dc14df0`, based
on `fdf1b14`. The [recording revision](env/recording.py) follows changes
to `env`, `policies` and `task.json`. Evidence, analysis and documentation
follow the code commit. The [reproduction instructions](README.md#run-it)
use one new simulator process per trial.

The Linux run used Python 3.11.17, Isaac Sim 5.1.0, Isaac Lab 2.3.2,
torch 2.7.0+cu128, warp-lang 1.20.1, NumPy 1.26.0, SciPy 1.15.3,
Pillow 11.3.0 and Matplotlib 3.10.3. FFmpeg 6.1.1 encoded the films.
CPU PhysX ran with enhanced determinism and cameras disabled. The 11
comparison workers had no GPU device nodes. Rendering used an isolated
RTX PRO 6000 GPU, checked by bus identity and enumerated as device 0
inside the process. Multi-GPU was disabled. Temporary files, data, cache,
shaders and logs used the shared filesystem. Display and CUDA visibility
overrides were unset.

The standard-library suite ran 65 tests on macOS and skipped 11 that
require the simulator. All 76 passed with Isaac and RGB enabled on Linux.

The [articulations](env/isaac/robot.py) reference the official
`panda_instanceable.usd`. Self-collision and inter-robot collision are
enabled. Four tyre contact shapes load the sloped decks. The planar guide
supports the chassis. A fixed mount connects the Panda to the lift. The
arm and base use gravity compensation. The six crystals and crate are
independent dynamic bodies. No joint connects a hand to an object. The
only pose reconstruction takes place when displaying an offline recording
with physics stopped.

| Actuator | Effort limit | Speed limit |
|---|---:|---:|
| Planar drive, radial budget | 150 N | 0.75 m/s |
| Yaw | 120 N·m | 1.6 rad/s |
| 0.30 m lift | 900 N | 0.30 m/s |
| Arm joints 1–4 | 87 N·m | 2.175 rad/s |
| Arm joints 5–7 | 12 N·m | 2.61 rad/s |
| Each finger | 40 N | 0.20 m/s |

The [published Panda actuator configuration](https://github.com/isaac-sim/IsaacLab/blob/v2.3.2/source/isaaclab_assets/isaaclab_assets/robots/franka.py)
supplies the arm reference. The hand has a lower effort cap here. The
rubber pad friction coefficient is 2.0 with maximum combination. A
50 mm specimen waist leaves 15 mm on either side at full opening. The
[downward IK](env/robot.py) uses 0.552 m reach. The pickup grip centre
is at 0.863 m, the carry target at 1.095 m and the ordinary release target
at 0.786 m. The latter requests a 3 mm bottom gap. Servo compliance and
contact motion determine the measured gap when the fingers separate.

The two 1,250 N/m spring decks switch at 28 mm. The 30 mm mechanical
stop supports load beyond the spring range. Each 32 kg gate travels
1.82 m with a 2.55 m/s speed cap. Gate B follows the measured lever
angle and detent. Gate C requires live scale compression **and** direct
crate contact. Its 2,450 N/m spring deflects about 28 mm under the
68.67 N static weight. A 65 N acceptance threshold tolerates solver
variation. The 0.25 s dwell also checks position and speed.

## Contact calibration

[Independent probes](results/calibration.json) use build seed 20. The
motor interval stays at 10 ms while the PhysX step halves from 5 to
2.5 ms. The detectors and peak contact accumulators run on every physics
step. A separate 100 Hz monitor transforms each crystal origin into the
moving hand frame and measures displacement from its initial local
position. This avoids counting chassis travel or rotation as grip slip.

| Measurement | 5 ms | 2.5 ms |
|---|---:|---:|
| Lowest lift during six turns and stops, Fire / Water | 228.48 / 228.45 mm | 228.49 / 228.47 mm |
| Maximum slip in that test, Fire / Water | 0.0344 / 0.1564 mm | 0.0731 / 0.0414 mm |
| Minimum force on either pad in that test | 29.06 N | 29.52 N |
| Peak loaded speed, Fire / Water | 0.730 / 0.729 m/s | 0.732 / 0.731 m/s |
| Largest moving-frame slip over six full carries | 0.0809 mm | 0.3194 mm |
| Largest deposit centre error in that run | 0.468 mm | 0.793 mm |
| Outer / inner / scale peak stroke, 20 Hz samples | 29.797 / 29.648 / 29.956 mm | 29.707 / 29.650 / 29.973 mm |
| Crystal alone on outer switch | 2.747 mm, 3.433 N | 2.747 mm, 3.433 N |
| Lever travel | −45° to 49.03° | −45° to 49.01° |
| Peak single-pad contact with lever roller | 17.79 N | 44.25 N |
| Peak bumper contact with crate | 75.70 N | 143.19 N |
| Crate displacement / final centre error | 1.121 m / 6.94 mm | 1.121 m / 7.02 mm |
| Scale contact supporting crate | 68.670 N | 68.669 N |
| Solo rush peak speed / closing time | 0.748 m/s / 0.695 s | 0.748 m/s / 0.730 s |
| Complete cooperative run | 198.7700 s | 198.7725 s |

The peak contact forces are step-sensitive. They measure short solver
impulses divided by the step duration and should not be interpreted as
steady actuator forces. Deposit outcomes, scale support, the solo failure
and the 3 mm slip margin survive the timing change.

### A second measurement at every solver step

The [substep observer](analysis/substeps.py) reads the native PhysX link
tensor after every integration. It uses the known hand-to-grip offset
and the measured object origin. The complete carry windows run from the
lift event up to, but excluding, the loss of bilateral grip. The observer
requires both pads on every step in each window. The sum counts two
samples when both robots carry at the same time.

| Readout | [200 Hz](results/substeps-200hz.json) | [400 Hz](results/substeps-400hz.json) |
|---|---:|---:|
| Physics steps in episode | 39,754 | 79,509 |
| Bilateral specimen samples over six carries | 47,742 | 95,478 |
| Weakest pad before release | 2.706 N | 2.376 N |
| Maximum moving-frame displacement | 0.082262 mm | 0.319435 mm |

At each rate the independent frame transform agrees with the regular
hand transform to within 2 × 10⁻¹⁵ m over 24,492 shared motor samples
with bilateral contact. The finish time and all six logged placement
errors match the corresponding calibration run.

### All twenty formal winning layouts

The [paired study](results/rates.csv) applies the same native observation
to all six carries on seeds 0–15 and 100–103 with every rule enabled.
The [validator](analysis/rates.py) matches the 200 Hz start, release,
deposit, placement error and finish time against the comparison. Each
frequency contributes 120 carries. The two finish times for a given
layout differ by at most 0.0025 s.

| Physics rate | Bilateral samples | Peak slip | Largest placement error |
|---|---:|---:|---:|
| 200 Hz | 959,076 | 0.177035 mm | 0.628 mm |
| 400 Hz | 1,918,032 | 0.283615 mm | 0.840 mm |

### Does the rule comparison survive at 400 Hz?

The [additional 64 controls](results/fine-controls.csv) repeat both rush
conditions and both bypass conditions on the 16 declared layouts. The
outcomes and scores agree with the 200 Hz comparison for every row.
Within each seed the four 400 Hz reset snapshots are identical. Across
rates, the layout, translations and robot joints agree at log precision.
After passive settling, the x component of the lever quaternion rounds
to 0.3826 at 200 Hz and 0.3827 at 400 Hz. The reset hashes therefore
differ across rates.

| Condition at 400 Hz | Completed | Mean seconds | Observed end |
|---|---:|---:|---|
| Rush | 0/16 | 300.000 | Gate A shuts 0.730 s after release. Both robots time out. |
| Rush, outer latch enabled | 16/16 | 195.958 | All six deposits and both exits |
| Sump bypass | 0/16 | 19.223 | Toxic contact |
| Sump bypass, toxicity disabled | 16/16 | 191.041 | All six deposits and both exits |

These runs use the unchanged 100 Hz controller. The 192 successful
deliveries pass the same grip, passage and sustained support checks.
The largest centre error is 0.817 mm. The nonlethal bypass again saves
7.160–7.850 s against each matched cooperative run at the same rate.
The 64 runs have zero prohibited events. Their hashes refer to separate
recordings outside the 68-row comparison table. Recreate an individual
recording with the row's plan and seed. For example, run the following
in the task directory.

```bash
python -m env.play rush_without_holding --seed 0 --dt 0.0025 \
  --off button_requires_hold --out recordings/fine/lose_rule_off-0.json.gz
```

Use the row's `rule_off` for `--off` and omit this option for a blank
entry. The [event and carry checks](analysis/audit.py) use the same
measurement units at both frequencies. To repeat all 64 in sequence
and verify each recording against the published hash, use this script
in the same environment.

```python
import csv
import hashlib
from pathlib import Path
import subprocess
import sys

with open("results/fine-controls.csv", encoding="utf-8") as table:
    for row in csv.DictReader(table):
        name = f"{row['condition']}-{row['seed']}.json.gz"
        dest = Path("recordings/fine") / name
        cmd = [sys.executable, "-m", "env.play", row["plan"],
               "--seed", row["seed"], "--dt", row["physics_dt"],
               "--out", str(dest)]
        if row["rule_off"]:
            cmd += ["--off", row["rule_off"]]
        subprocess.run(cmd, check=True)
        if hashlib.sha256(dest.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError(f"Recording differs at {name}")
```

### Failure controls

- **Solo drive.** With elemental hazards disabled, the lone driver reached
  x = 5.984 m with Gate A at x = 6.641 m. The other base moved less than
  one micrometre. Latching the outer switch let the driver cross to
  x = 7.444 m. A single crystal loaded the switch by only 3.43 N.
- **Speed bound.** Across both decks of all 160 layouts, subtract the
  plate half-diagonal, two chassis radii and wall half-thickness from
  the distance to the nearest point in the opening. At the speed cap,
  even the shortest such trip takes 1.824 s. The bound assumes a base
  loading the plate on its own.
- **Integrity.** Gripping the wrong specimen to height triggered
  `wrong_element_gem` at 12.615 s. Parking a receiver under the descending
  bars gave `gate_wedged` at 15.560 s. Incompatible entry grates gave
  `short_circuit` at 5.705 s and `overheat` at 5.685 s.
- **Collision and reset.** Driving the robots together gave a minimum
  centre distance of 0.49962 m for 0.50 m hulls. During 60 s of rest,
  maximum sampled translational drift of a moving body was 0.000589 mm
  or less. Two fresh processes returned identical initial surveys, body
  poses and joint states at log precision. A public control step advanced
  the clock by 0.010 s.

The [main calibration](results/calibration.json) includes all 12 cases
at 200 Hz and four repeated at 400 Hz. The [other eight measurements](results/fine-probes.json)
complete the same 12 cases at 400 Hz. All passed. The wrong-hand and
wedge detections occurred at 12.6125 and 15.550 s at the finer step.
The minimum base separation was 0.49961 m. Peak idle drift was below
0.000670 mm. At this rate, two fresh resets matched each other and the
initial state of the idle probe.

<details>
<summary>Repeat the eight additional 400 Hz checks</summary>

Run each case in its own simulator process. For the reset comparison,
compare the full `start` fields of the two reset files and the idle
file. The summary retains the equality result in place of the arrays.

```bash
for case in collision idle overheat reset short_circuit solo_latched wedge_gate_a wrong_element_gem; do
    python -m env.calibrate_robot --case "$case" --seed 20 --dt 0.0025 \
        --out "recordings/check-400-$case.json"
done
python -m env.calibrate_robot --case reset --seed 20 --dt 0.0025 \
    --out recordings/check-400-repeat.json
```

</details>

### Can a crystal score without a proper delivery?

The [additional motor-only experiment](analysis/deposit_controls.py)
uses the same two hands and the first two specimens throughout. It runs
on build seed 20 with all rules on. At each checkpoint the arms hold
for 0.55 s. The test inspects the last 0.40 s of logged samples. No
measured object state enters a motor command.

| Intervention | Credited specimens at [200 Hz](results/deposit-controls-200hz.json) and [400 Hz](results/deposit-controls-400hz.json) |
|---|---|
| Lift both and put them back on the original plinths | None |
| Carry through A and suspend over the correct beds | None |
| Lower ruby gently, drop sapphire from above the rim | Ruby only, even with both trays supporting settled crystals |
| Grip and lift both again | None. The previous ruby credit is revoked. |
| Cross the loads and set them down in the opposite trays | None |
| Retrieve both and return them to their own trays | Ruby and sapphire |

At the first sampled loss of bilateral contact, the ruby foot was
0.220 / 0.206 mm above the bed and the sapphire 77.213 / 77.195 mm
above it. Both came to rest within 1 mm of their correct centres.
This tests the release condition independently of the final pose.

## Survey, clock and comparison

The temple measures 24.8 × 11.6 × 3.8 m. Handedness alternates
with seed parity. The first holder changes every two seeds, giving eight
starts in each role on 0–15. The [generator](env/layout.py) perturbs
the boundaries and throat widths, both switch centres, each transfer
station and the exit poses. The lever side and crate lane vary separately.
The asymmetric guarded openings admit only the corresponding role under
the normal rules.

The [geometric scan](results/layouts.csv) covers 160 distinct layouts
without a reported fault. A 100 mm flood-fill grid checks required work
stands under four successive gate configurations, allowing 35 mm beyond
the base radius. Separate tests cover overlap, jambs, switch distances,
push clearance and full-width hazard coverage. Vault length varies from
3.717 to 4.214 m, required ballast travel from 1.053 to 1.303 m, and the
nearer switch is at least 2.994 m from the centre of A.

[Build seeds 20–35](results/build.csv) all completed with the deadline
disabled, averaging 198.538 s. Seed 31 took 199.940 s. The clock is
`5 × ceil(1.5 × 199.940 / 5) = 300` s. This split is disjoint from the
declared comparison and seeds 100–103. The additional physical sweep
includes the build layouts and measures coverage. The four extra seeds
provide the separate comparison.

The [all-rules physical sweep](results/sweep.csv) reused the 20 formal
winning records and ran 140 additional episodes. All 160 finished with
13 milestones and 8 source points. Mean duration was 198.644 s, from
194.720 s on seed 83 to 201.740 s on seed 87. Across these 960 deposits,
the largest centre error was 0.668 mm. The 12,110.437 m total measures
the specimens' combined horizontal travel. The original comparison table
and its replay receipts were unchanged. The 20 formal wins appear in
both the sweep and the separate comparison below.

| Condition | Completed | Mean simulated seconds | Outcome |
|---|---:|---:|---|
| Cooperate | 16/16 | 198.658 | 13 milestones |
| Rush | 0/16 | 300.000 | `timed_out` with the outer press only |
| Rush, `button_requires_hold` off | 16/16 | 195.958 | 13 milestones |
| Sump bypass | 0/16 | 19.226 | `goo_contact` before any deposit |
| Sump bypass, `goo_fatal` off | 16/16 | 191.041 | 9 milestones |
| Idle | 0/16 | 300.000 | `timed_out` at zero score |
| Cooperate, additional seeds 100–103 | 4/4 | 200.560 | 13 milestones |

The [formal table](results/trials.csv) has 64 declared rows and four
extra wins. With `--replay` all 68 rows and event streams matched.
[SHA-256 receipts](results/replay.csv) compare fresh gzip files with the
original recordings. Each file had to be rewritten and retain its exact
bytes. This is a repeatability observation on this software and hardware
configuration. Different processors or solver versions may vary.

A separate regression check compared revisions `12e1329` and `8c6ec6d`
across 256 complete recordings. These cover 160 cooperative runs, 48
other declared runs, 32 controls and 16 build runs. After decompression,
the only changed bytes were the recorded Git revision. This check
isolates the effect of the later scenery and command validation fixes
on the scripted plans. The 68 formal replays above compare the full
compressed files from the same revision, including the revision field.

The [32 additional runs](results/controls.jsonl) use the same starts as
their paired wins. The nonlethal shortcut saves 7.160–7.850 s, mean
7.617 s, in the [paired comparison](results/counterfactuals.csv).
Both robots cross the sump with a load, skip both switch presses and
both A crossings, and deliver all six crystals. No prohibited event
occurred in the 100 runs. The calibration tests deliberately exercise
such failures separately.

## Transport evidence

The [independent audit](analysis/audit.py) checks event order, scores,
terminal times, matching resets and the 20 Hz sample grid. It traces
each crystal from qualified lift to release, checks bilateral contact
with the right robot throughout that interval and locates its passage
through the required opening. From deposit to the final sample, it checks
bed reaction, finger clearance, position, orientation and speed on every
recorded frame. The solver's substep detector runs between recorded samples.

For an independent clearance estimate, enclose the whole crystal
collision box in a sphere centred at its foot. The radius is
`sqrt(25² + 25² + 97²) ≈ 103.24` mm. Project that sphere
onto the opening while the centre is within its radius of the wall or
guide. Compare the sides with the jambs and the top with the measured
bottom of the moving gate. At the wing crossing the normal axis switches
from x to y. This conservative test covers the crystal alone at logged
times. Robot collision is resolved separately by PhysX.

Across the [160 cooperative runs](results/sweep.csv), the smallest
sampled clearance by this bound was 0.366 m. After credit, 1,669,858
specimen samples retained support, with a minimum bed reaction of
3.428 N. No finger force registered at the log's 0.001 N resolution
in any of those samples.

| Pair | Crossing while loaded | Measured horizontal path per crystal |
|---|---|---:|
| 1 | Gate A or the legal control bypass | 10.552–13.899 m |
| 2 | Out of the guarded wing | 6.942–7.760 m |
| 3 | Through the vault and Gate C | 18.346–20.084 m |

The [delivery ledger](results/deliveries.csv) covers 52 completed runs
across the table and controls. Its 312 carries contain 241,592 bilateral
samples and 3,980.526 m of summed horizontal travel. Centre error at
credit averaged 0.3485 mm and peaked at 0.628 mm. All four finger
readings were zero at logged precision. Bed support ranged from
3.4316 to 3.4383 N. The maximum speed at credit was 0.9271 mm/s.

Seed 0 alone includes 75.344 m of loaded travel. The first two deposits
score at 47.660 and 48.000 s. Water flips the lever at 56.735 s. The
second pair settles at 96.330 and 96.360 s. The scale qualifies at
116.650 s, opening C by 117.345 s. The last two settle at 190.860
and 191.680 s. The final 100 qualifying 5 ms intervals end at 199.260 s.
The first such sample is stamped at the end of its interval.

![Grip, release, support, lever and scale traces](results/contacts.svg)

### Cross-checking the contact logs

A separate offline calculation used the seven revolute joint frames
and fixed hand frame in the [original USD](ASSETS.md#rebuild-the-local-cache).
For each recorded arm pose, start at the measured base translation,
yaw and lift, add the 350 mm mount height, then compose each parent
joint frame, rotate about its local x axis by the measured joint
angle and apply the inverse child frame. Transform the measured crystal
origin into this hand frame. Measure displacement from the first
sample at or after the qualified lift until just before release.

Across all 960 cooperative carries, the largest displacement among
766,264 sampled poses was 0.195 mm, for Sapphire 3 on seed 24. The
20 formal wins alone gave 0.177 mm. Both figures use **20 Hz** logs
rounded to six decimal places. They can miss brief peaks. The earlier
[solver measurements](#all-twenty-formal-winning-layouts) use full
link poses at every integration step.

The same recordings allow a check of the route and ballast. Subtracting
the 250 mm base radius from the planar distance to each fixed tray
rectangle gave a minimum clearance of 88.4 mm. From the first scale
credit to the finish, all 261,425 sampled crate reactions exceeded
65 N. The weakest was 66.935 N. The lowest spring reading, obtained
independently from recorded deck travel, was 66.780 N.

### Who holds the switch during a crossing?

For each of the 160 cooperative runs, take the samples where either
the moving base disk or its crystal's bounding sphere intersects the
290 mm thick divider at A. Use the base joints and the crystal origin
to select those times independently of the crossing events. Read the
other robot's contact with the corresponding deck, the height of the
bars and both pad forces on the moving load.

All 15,307 such samples showed direct contact between the partner and
the deck. The minimum contact force was 37.055 N. Each carrying finger
retained at least 28.997 N. The distance from the top of the crystal
to the bars stayed above 0.691 m. Fire held first on 80 layouts and
Water on 80.

The map gauges show spring force calculated from compression. Wheel
reaction is measured separately. During the handover there were 8,435
samples with both springs above threshold. In 41 of these, one deck
had zero instantaneous wheel reaction. On seed 5 at 25.90 s, for
example, the return deck was still compressed by 29.86 mm. Its
measured wheel force went from 38.747 N at 25.85 s to zero and back
to 37.057 N at 25.95 s. The outer deck remained loaded throughout.

The [substep measurements](results/relay-loads.csv) use the same
geometric test at 200 and 400 Hz for the first 49 s of each formal
winning layout. Each row gives the minima of spring force, direct
contact force on the partner's deck, pad force on the moving crystal
and vertical clearance above it during passage. `overlap_steps` counts
intervals with both springs at or above 35 N. `single_contact_steps`
counts those intervals with direct wheel contact on only one deck.
The last force column is the minimum of the larger of the two contact
forces during overlap.

| Rate | Steps in the passage | Lowest partner contact | Both springs compressed | Only one deck with wheel contact during overlap |
|---|---:|---:|---:|---:|
| 200 Hz | 19,120 | 37.057 N | 10,551 steps | 62 steps |
| 400 Hz | 38,240 | 37.059 N | 21,113 steps | 98 steps |

On every step in the passage, the partner's wheels were in contact
with the deck that held A open. The longest interruption on a single
deck during overlap was 10 ms at 200 Hz and 5 ms at 400 Hz. The other
deck still had at least 37.058 N of direct contact. All 20 new 200 Hz
recordings matched their original bytes. Both rates reproduced the six
lift, release and deposit times for each run in the [paired study](results/rates.csv).

<details>
<summary>Reproduce a row of the gate measurements</summary>

Run from the task directory with Isaac. Choose one seed and rate for
each new process. The observer wraps the detector, passes its decision
through and lets the episode run to completion. The checks compare the
full 20 Hz archive with the row's SHA-256 and recompute the contact
measurements.

```python
import csv
import hashlib
from math import sqrt
from pathlib import Path
from env.fixtures import INDEX
from env.recording import save
from env.temple_env import TempleEnv
from policies.plans import cooperate_and_hold

seed, hz = 5, 200
env = TempleEnv(seed, dt=1 / hz)
world = env._world
advance = world.step
gate_x = env.survey["doors"]["gate_a"][0]
first = env.survey["holder"]
decks = (INDEX["hold_button_a"], INDEX["hold_button_b"])
radius = sqrt(0.097**2 + 2 * 0.025**2)
transit, overlap = [], []

def measured_step(detector):
    def sample(w):
        stop = detector(w)
        if w.steps > 49 * hz:
            return stop
        load = [-1250 * w.poses[k, 2] for k in decks]
        wheel = [w.forces[k, 4 + j]
                 for k, j in zip(decks, (first, 1 - first))]
        if min(load) >= 35:
            overlap.append(wheel)
        for i, robot in enumerate(w.robots):
            base = abs(robot.base_xy()[0] - gate_x) < 0.145 + 0.25
            gem = abs(w.poses[i, 0] - gate_x) < 0.145 + radius
            if base or gem:
                k = int(i == first)
                pad = min(w.forces[i, 2*i:2*i+2])
                gap = w.poses[INDEX["gate_a"], 2] - w.poses[i, 2] - 0.097
                transit.append((load[k], wheel[k], pad, gap))
        return stop
    advance(sample)

world.step = measured_step
cooperate_and_hold(env)
record = env.record("cooperate_and_hold", seed)
path = Path(f"recordings/relay-check-{seed}-{hz}.json.gz")
save(path, record)
with open("results/relay-loads.csv", encoding="utf-8") as table:
    row = next(r for r in csv.DictReader(table)
               if (int(r["seed"]), int(r["hz"])) == (seed, hz))
assert hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"]
assert len(transit) == int(row["transit_steps"])
assert len(overlap) == int(row["overlap_steps"])
assert sum(min(w) == 0 for w in overlap) == int(row["single_contact_steps"])
assert all(max(w) > 0 for w in overlap)
keys = ("spring_N", "reaction_N", "grip_N", "clearance_m")
for key, column in zip(keys, zip(*transit)):
    assert round(float(min(column)), 6) == float(row[key])
print("Checked", seed, hz, len(transit), "occupied steps")
```

</details>

### Checking the 16 public recordings

The v2 download contains the declared cooperative runs. Their 96
deposits account for 76,564 bilateral grip samples and 167,051 supported
samples after credit. The largest placement error in this subset is
0.628 mm. The following check requires only Python's standard library.
Run it from the task directory after the [download](README.md#view-or-reproduce-the-evidence).
The code verifies the file hashes, reconstructs the sampled HUD, checks
the physical sequences against the public event traces and measures
each crossing and deposit.

<details>
<summary>Run the offline check without the simulator</summary>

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

print(len(deliveries), "deposits")
print(sum(d["bilateral_samples"] for d in deliveries), "grip samples")
print(sum(d["supported_samples"] for d in deliveries), "rest samples")
print(max(d["error_mm"] for d in deliveries), "mm maximum error")
```

</details>

## Scene and observations

The [asset audit](ASSETS.md) verifies all 209 source files by size and MD5.
The [placement test](analysis/catalog.py) transforms the actual vertices,
checks that each object fits its assigned support and compares all 2,346
pairs of bounding boxes. The 69 scans clear the playable region by at
least 55 mm. For each of 160 layouts the architecture test passed
all 69 scan placements against the actual fixed meshes, for 11,040
support and clearance checks in total. The scans have no dynamic or
collision role. The masonry, lever, gates, scale, crate and six tray beds
have separate physical shapes.

The faceted OmniGlass visual meshes use simple box contact envelopes at
the grippable waist. Each tray has four solid lips. Its own bed is the
only shape whose contact can satisfy the support test.

A [live camera run](results/live.json) checked 15 points from approach to
exit. The HUD agreed with the archived run each time. The largest absolute
joint difference was below 0.0000005 in the corresponding SI unit and
the largest translation difference was below 0.0000005 m, consistent
with rounding to six decimals. The fourth still tiles four native
640 × 360 arrays from the same observation at 47.30 s. The pixel hashes
are checked independently after reading the saved PNG.

The [film renderer](env/film.py) uses the 20 Hz pose log, including the
final fractional sample. It interpolates positions and normalises
shortest-arc quaternion blends. HUD changes use substep timestamps. The
right column uses the two robots' calibrated head and wrist mounts.
[The plan view](env/floorplan.py) uses the surveyed wall and hazard
rectangles, measured gate heights, spring travel, moving crystals and
crate, hinged lever, robot positions, heading arrows and seven seconds
of path history. The map and the overhead view are spectator aids.
Neither is sent through the HTTP interface.

### Playing through HTTP

The [server](env/server.py) and [test client](analysis/http_replay.py)
ran in separate processes on loopback. Each response from `/start` or
`/call` contained four 640 × 360 RGB PNGs and a seven-field HUD, plus
13 joint positions and 13 velocities for each robot. The client checks
field names, numeric values, PNG chunks and every decoded scanline.
It also checks the end summary and rejection of further commands.

The [high-level transcript](results/actions.json) uses 87 `act` calls,
each controlling one or both robots. The client used the published
seed 0 starting survey and the relative base encoders to compute
displacements in each robot's frame.
The team made all six deposits and reached 13 milestones at 187.08 s.
Each camera supplied 88 distinct frames, including the initial view.
A fresh server replayed the transcript with the
[public client](analysis/http_replay.py). All 87 HUD responses
matched and all 352 PNGs decoded.

The [joint replay](results/http.json) sent 10 Hz motor references
sampled from the seed 0 recording. The team reached both airlocks with
six deposits, 13 milestones and eight source points in 199.260 s after
1,993 calls. All 7,976 PNGs decoded. Each camera returned 1,994 distinct
images, including the initial view. Both clients used known commands
on a surveyed layout. These runs measure the interface and dynamics.
They do not test a learned visual policy.

### Reviewing the films

| Film | Simulated seconds | Viewing seconds | Shots | Decoded frames | Individual marks checked |
|---|---:|---:|---:|---:|---:|
| Cooperation | 199.260 | 134.375 | 41 | 3,225 | 80,625 |
| Early departure | 300.000 | 29.042 | 9 | 697 | 17,425 |

Both [films](results/media.json) have one silent H.264 video stream at
1280 × 720 and 24 fps. The edit shows pickups, handover, lever contact,
ballast loading and releases at 1×. Transit runs at 2× or 3×. The loss
shows the closure at 1× and the prolonged obstruction at 32×. Both
films hold the last frame for two seconds. Each displayed clock rounds
up to tenths independently. The frame audit uses the underlying time.

To compare the decision, start both players at **0:13.29**. Fire begins
to leave in the loss. At **0:16.50** the two views show Water carrying
the same sapphire up to Gate A. Check the outer load and the gate colour.
In the win, continue to the following times on the video player.

| Seek to | What to check |
|---|---|
| 0:22.92 | Both switches carry a load. Water has cleared A with its sapphire. |
| 0:37.46 | The wrists show the first release. The HUD still reads zero deposits. |
| 0:44.38 | The lever passes the detent and Gate B starts to rise. |
| 1:08.13 | Both grippers are open over the second pair. The two dwell timers finish 30 ms apart. |
| 1:23.17 | Gate C starts to move as the crate settles. Water is picking up Sapphire 3. |
| 1:56.38 | Both robots carry the third pair through C while the scale holds about 69 N. |
| 2:04.75 | All six deposits count. The final joint exit is still outstanding. |
| 2:12.50 | Both airlocks qualify. The last milestone brings the score to 100. |

The [decoder](analysis/audit_media.py) checks every presentation timestamp.
It reads the 13 milestone segments, six specimen icons, three gate states
and three spring gauges back from the decoded pixels. It compares the
HUD fields, ticker, camera labels, map and heading regions to the log.
A separate pair of 12 × 6 brightness grids sampled from the original
camera images before composition checks the two video panels. H.264
encoding, colour conversion and font rasterisation can change individual
pixels. The report gives the largest mean absolute luma errors from
FFmpeg 9.0.2 on macOS. A second pass on Linux with FFmpeg 6.1.1 passed
the same checks. Across both decoders and all 3,922 frames, the largest
map error was 1.863 and the largest camera grid error was 1.861 on an
8-bit scale. The native camera plate uses exact pixel hashes.

A second map check projected the raw joint and specimen trajectories
onto the 360 px floor width, without calling the map renderer. It found
the correct centre, coloured ring and forward arrow on both robots.
Every frame showed all five hazards in the right place and each of the
six crystals as either a moving diamond or a deposit mark.

The visual review covered the four plates, midpoints of all 50 shots,
the switch exchange, falling gate, lever sweep, grip and deposit
transitions, loaded crate, final pair through C and joint exit.
The [preview](results/win.webp) contains 110 frames from 13 chronological
excerpts. All 110 decoded images were compared with their source frames.

## Changes prompted by measurement

- At 280 mm reach, a straight descent from 650 to 350 mm would take
  joint 4 to −3.098 rad at 500 mm, beyond the −3.0718 rad limit. Both
  endpoints pass inverse kinematics. A paired command used to advance
  43 motor ticks before returning an error. The [planner](env/skills.py)
  now solves every commanded sample before moving either arm. The
  [controller tests](tests/test_control.py) check the clock, mode and
  both command streams after rejection. The [live check](tests/test_rgb.py)
  sends a follow-up hold to expose any hidden time advance.
- Early clearances were too tight at several basin approaches. Reducing
  the basin half-width from 218 to 210 mm retained a 368 mm clear opening.
  The path planner now retreats into the gallery lane before pushing or
  fetching the third load. Both geometry and motor trajectories were
  checked again.
- Position alone cannot distinguish a hovering crystal, a rim strike and
  a supported load. The six tray beds now have separate contact filters.
  The carrier has to keep the grip to the release zone. Tests include
  loss of contact followed by regrasp, wrong trays, residual pad contact
  and revocation.
- On [seed 101](results/traces/win-101-0.jsonl) Water touches the inside
  switch twice again on the way to the lever, at 53.240 and 53.575 s.
  Both crossings were complete by 37.740 s and A had shut at 42.685 s.
  These later presses physically command the gate but leave the score
  unchanged. The audit checks the exact two-press exchange through both
  crossings, then counts distinct switches just as the scorer does.
- The first placement test compared the scanned models with each other.
  A [second test](analysis/clearance.py) assembled the fixed architecture
  and checked the supporting triangles and surrounding fittings as well.
  It located an intersection between the back of a south gallery barrel
  and a valve wheel. Moving the barrel 120 mm along its ledge cleared
  the wheel. The 55 mm minimum clearance to the playable area is unchanged.
- Inspection of the entrance revealed a decorative strip crossing the
  outer spring deck. Removing the far strip left the moving surface clear.
  The camera pass checks the frames on both sides of cuts. Fixed Roboto
  faces and basic text layout keep glyph positions consistent across hosts.

The [rulebook](RULES.md) specifies which effects are simulated and which
are scoring rules. The measurements support this comparison of scripted
plans on the stated simulator. They give no estimate of real hardware
performance or visual-policy generalisation.
