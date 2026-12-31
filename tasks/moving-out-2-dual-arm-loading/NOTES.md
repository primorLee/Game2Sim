# Notes for reproducing the shared loading bay

## The brief

[Proposal #17](https://github.com/primorLee/Game2Sim/issues/17) describes the initial three-object open-deck pilot. This task implements the five-object experiment. The question is how to schedule the same operations under a deadline. The cooperative lift is a common prefix. It is possible to move the rail using one central grasp.

## What the paired experiment says

Seeds 4101–4116 were run after fixing the 29 s deadline. The right arm either starts 2.8 s after the rail phase ends or immediately after the left arm finishes its second retreat. Both arms have an identical schedule in the rail phase. The same side always takes the same two cartons. The right arm waits in the same pose in both plans. There is no simulated planning delay.

| Measurement | Evidence |
|---|---|
| Mean staggered completion | 22.309 s, range 21.954–22.626 s |
| Mean serial completion without the deadline | 34.839 s, range 34.434–35.496 s |
| Paired time saved | Mean 12.530 s, sample SD 0.168 s, range 12.280–12.880 s |
| Relative time saved | 35.96% averaged within each pair, with uncensored serial time as denominator |

Recompute with [audit.py](audit.py) from the [trial table](results/trials.csv) and the traces. Time is simulated from the first command to the first qualifying tick. A 0.35 s reset settle is excluded. Serial deadline losses leave four delivered objects. The serial rule-off prefix matches the timed trace up to expiry. With the deadline off the administrative cap remains 40 s. Neither clock adds a pause to the other schedule.

## Mechanics and measurement

The public [Panda model](ASSETS.md) is instantiated twice at x = ±0.690 m. The controller uses a fixed downward wrist orientation. Joints follow a quintic Cartesian path through a Jacobian solve every 20 ms and cubic Hermite interpolation every 2 ms. The third joint stays at zero in the reference solution. Joint targets include velocity feedforward and a bias-force correction. Each parallel gripper uses a tendon position servo with gain 1350 N/m, damping 32 N s/m and ±64 N tendon force limits. Pad friction is 1.35. These numbers are simulator settings. No joint is welded to an object. No free-body state is set during the round.

| Quantity | Measured or designed comparison |
|---|---|
| Grip width | 76 mm open target. Handles are 42 mm wide, cartons 46 mm and the rail body 66 mm |
| Support | Nominal rail mass 0.33 kg, weight about 3.24 N. In all 48 staggered evaluations the left hand supplies 49.85–50.02% of the measured mean vertical support during translation. No deck contact in that interval |
| Payload sensitivity | 48 two-hand trials crossed 0.22, 0.66 and 1.00 kg with lengths 460 and 540 mm. All delivered the rail. This covers only the rail phase |
| Reach | [Geometric scan](results/layouts.csv) measures horizontal distance to initial and final grasp locations. It excludes intermediate waypoints. IK checks reference joint ranges and a conservative 2.175 rad/s reference speed bound on the full path |
| Passage | Physical gap 152 mm. Each carton is 82 mm across. At gap entry the carton centres were 93.8–93.9 mm above the table on the 48 staggered runs. The rail goes over the 105 mm divider |
| Timing | Lowering 0.64 s, closure 0.32 s, lifting 0.66 s, landing 0.68 s, opening 0.32 s and retraction 0.54 s. Translation times depend on distance. The caps and durations are our choices |
| Numerical checks | Peak measured arm joint speed 2.0082 rad/s and maximum computed penetration 0.755 mm over all 96 evaluation rows. No incidental contact flags. Incidental pairs exclude deck support, finger contacts with the rail and finger contacts with same-side cartons |

**Event semantics.** A command names an intended motion. `contact`, `clear`, `entered`, `gate`, `credit` and `revoke` are measured separately. The simulator step supplies the contact geometry and forces for the beginning of each interval. Velocities and displayed poses refer to that same instant. Support and robot touch use active contacts with normal force above 0.00001 N. A projected oriented bounding box is checked for each collision shape. A dwell needs 126 eligible samples spanning 125 intervals. The rail report uses a mean over the commanded horizontal transfer. `min_lift_mm` measures the change in centre height from rest, which is not the lowest corner of a tilted rail. `rail_settled` reports credit entering the end-of-retreat tick. The scorer always processes the current tick before deciding timeout.

**Policy interface.** The baseline receives a factory for a single scheduling request. The underlying skills have exact initial poses and slot targets and use no vision. An external policy may choose the same library of movements. It may instead return `robot(feedback=callable)`. The example `park` in [plans.py](policies/plans.py) uses only proprioception. The feedback dictionary contains `t`, `qpos`, `qvel` and `credit` from the previous observation. Each 18-vector consists of seven joints then two finger slides per arm. Joint and slide units are rad and m. The 16 control elements use mean slide displacement in [0, 0.04] m for each gripper. Joint bias compensation still applies. The low-level feedback interface has no object tracker or camera stream, so it has a different information budget than the scripted skills.

## Counterexamples and ablations

The [diagnostic table](results/diagnostics.csv) has 236 development rows. The [route table](results/routes.csv) adds 32. They are separate from the 96 evaluations in the README. Rail-only rows deliberately leave whole-round completion and score blank.

| Test on seeds 3020–3027 | Observation and implication |
|---|---|
| Start offsets of 0, 1.4, 2.8 and 4.2 s | Simultaneous use of the low passage produced interference and 0/8 wins. Each nonzero offset won 8/8. The 2.8 s reference gives margin. It is not the fastest setting |
| Carry the last carton in without letting go | 0/8 wins with the full detector, also 0/8 without the deadline. First-entry scoring admits 8/8 and produces `invalid_credit`. With the full detector the held carton never qualifies |
| Stand still | 0/8 wins and no points. The clock expires |
| Open one gripper but keep moving it | Rail delivery in 2/8 with the left open and 3/8 with the right open. Both moving arms can still contact the load |
| Hold one arm at its normal start | End-handle attempts delivered 0/8 per side. An idle hand can interfere physically |
| Park the unused wrist at 430 mm and grasp centrally | 8/8 deliveries per side. A preliminary end grasp followed by release and central regrasp also worked 8/8 per side. The short push moved the rail but delivered 0/8 per side. This is one push distance, not an upper bound on pushing |
| Lift the cartons above the walls | Simultaneous direct paths averaged 16.745 s. Serial direct paths averaged 29.175 s, with 2/8 inside 29 s. Both are legal. All route controls ran to completion with the deadline off, then their times were compared to the frozen limit |

The route control is deliberately different from the matched plans. The two timing strategies establish a result for one set of robot skills. Higher clearance can bypass the gap. The rail alone does not require two arms. A central pick includes an approach from the handle start, and the parked-arm control changes the unused wrist's height. Do not interpret timing differences between these grasp strategies as pure load sharing.

## Attempts that failed

- Unconstrained redundancy in the outer pickup produced a reference joint speed of 5.29 rad/s in one development layout. Holding the reference for joint 3 at zero removed the wrist swing.
- The first rail approach let the palms graze the divider on five of twelve calibration layouts, even though all items ended inside. Seed 3002 first touched at 0.504 s. Moving the rail pickup range away from the divider cleared those contacts. Changes to the interpolator were also made before final calibration.
- At zero offset, forcing both arms through the gap led to deep interpenetrations (up to 25.447 mm) and joint speeds above the reference limit. Some bad one-gripper runs also hit the divider. These are failed controls. Their contact forces after impact are unsuitable for hardware inference.
- In a first central-grasp probe the passive hand sat over a handle and supplied some of the load. Raising that wrist removed this confound. The alternative grasp has a different start and stays out of the paired evaluation.
- Direct server downloads timed out. Dependencies were installed from a local cache of the public PyPI wheels, and the public Menagerie files were checked against the pinned manifest. The evaluator uses the same versions and needs no graphics context. Public asset download was checked separately.

## Reproducing the extra checks

Use the environment and shell variables from the [README](README.md#run-it). These commands leave the official table intact. The layout scan replaces only the corresponding geometric scan.

```bash
python "$S/scan_layouts.py" "$T" --seeds 3200-3399
python "$S/run_trials.py" "$T" --try park --seeds 3000
python "$S/run_trials.py" "$T" --try shortcut --off deadline --seeds 3020
python "$S/run_trials.py" "$T" --try high_serial --off deadline --seeds 3023
python "$T/diagnostics.py" --workers 2
python "$T/route_check.py" --workers 2
```

The last two commands write to `recordings/`. For 20 Hz debug states and actions set `LOADING_RECORD=1` before replaying. The repository excludes these arrays. All 96 evaluation rows have committed event traces. Leave the recording option off when running the diagnostic sweep, since probes of the same plan share a filename. For optional video rendering install Pillow 12.3.0, FFmpeg with libx264, DejaVu fonts and OSMesa. The recorder reruns the named trial, samples its poses at 25 fps, then holds the terminal state for 1.6 s.

```bash
MUJOCO_GL=osmesa python "$T/film.py" win 4101 "$T/recordings/win.mp4"
MUJOCO_GL=osmesa python "$T/film.py" lose 4101 "$T/recordings/lose.mp4"
```

## Local reproduction

A new Linux checkout of the trial commit and a new Python 3.12 environment on the same host reproduced all 96 rows and their event traces with the official strict replay comparison. The idle control timed out after 29 simulated seconds with zero credit. The separate diagnostic and route scripts reproduced their respective CSV files byte for byte. This is a same-host test. Verification on a different processor and independent implementation review remain open.

## Open questions

Transfer to the commercial game, physical robots, genuinely different pickup distributions and policies with perception error remains untested. The task does not model damage, base movement, stacking, perception, controller latency or human communication. Scope confirmation and independent review are up to the maintainers.
