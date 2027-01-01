# Notes

## The brief

One **Clearpath Ridgeback + Franka Emika Panda** must decide when to leave cover. A guard and a panning camera watch two gaps on independent cycles. Pull a real hinge, cross the open portal, make five friction carries and stop at the dock. The negative control changes just the waits. A second route makes a separate laser rule necessary. The native arm passed the reach and contact tests without a lifting column.

The branch has a screened dock at x = 0–4 m, a lobby and parallel service hall at 4–11.4 m and a steel vault at 11.4–15.8 m. The deposit tables are 0.65 m high. The lever pivot is at 0.692 m and the van deck at 0.60 m. The robot can move between all three without changing platforms. The lever switch requires contact and a sustained angle. The guard, door and pan motors use finite forces. Every bag falls under gravity. Only a reset sets a body pose in a live trial.

## Measurements of the robot

All values below come from data sheets, the official USD or **simulation**. The [empty-room test](env/calibrate_robot.py) uses the same drivers as the plans. It pulls the lever, lifts one 1.2 kg bag, translates while turning 90° six times, stops repeatedly, holds for six seconds and sets the bag down. It then measures reach and pushes a spare bag. The assessor samples the hand, bodies and contact forces at 100 Hz. No attachment joint, constraint to the bag, scripted load force or pose correction assists the grasp.

| Measure | Value | Compared with |
|---|---|---|
| Base model | The USD's `base_link` spans 0.9325 × 0.7932 m and has a mass of 165.304 kg. The arm mounts 0.300 m forward and 0.280 m up. | [Ridgeback specification](https://www.clearpathrobotics.com/wp-content/uploads/2015/05/Ridgeback.pdf) lists 0.932 × 0.793 m and 1.1 m/s. We reserve 0.96 × 0.80 m for the base. |
| Planar drives | 420 N per translation axis at up to 0.75 m/s, 150 N·m yaw at up to 1.2 rad/s | Simulation choices below the catalog speed. Only the asset's reference link is anchored. The native planar joints carry the chassis. |
| Arm | Joints 1–4 capped at 87 N·m and 2.175 rad/s, 5–7 at 12 N·m and 2.61 rad/s. Self-contact enabled. | [Franka manual](https://download.franka.de/Product-Manual-Franka-Emika-Robot_EN_10_2021.pdf#page=35) and [Panda data sheet](https://www.generationrobots.com/media/panda-franka-emika-datasheet.pdf). The 1.2 kg payload plus approximately 0.7 kg hand fits within 3 kg. The USD imposes tighter stops of −3 rad on joint 4 and +3 rad on joint 6. |
| Grip and width | Each finger has a 40 N effort cap. Each 28 × 28 × 3 mm pad uses friction 2.0 with maximum combination. Measured clear opening 74.0 mm. | 80 mm nominal opening minus two pads. The bag grip is 54 mm wide and the lever handle 42 mm in diameter. Peak finger speed 48.41 mm/s against 50 mm/s per finger. |
| Grip under load | 25.04–38.89 N per pad during nominal stress. A simple friction bound using the weakest reading gives 2 × 2 × 25.04 = 100.16 N. | The bag weighs 11.77 N. The friction estimate exceeds twice the weight. It assumes opposing normals and does not measure available torque. The slip test below is the direct check. |
| Push | Drive at 0.09 m/s against the spare bag. At the first 1 mm of movement the horizontal force was 14.10 N, the peak 31.20 N and travel 172.09 mm. | Well below the base drive limit. Impact peaks vary with the step. The powered shutter is released by the lever, never pushed by the chassis. |
| Reach | Tool centre reached 0.030–0.350 m heights at 0.900 m from the base origin and 0.550–0.960 m at 0.755 m. Largest residual over ten poses 0.105 mm. | 0.860 m pickup, 0.930 m carry, 0.810 m set-down and a lever grip rising to 0.853 m. Distances from the forward-mounted arm are shorter than those from the chassis. |
| Clearance | The 0.248 m wide bag stays inside the 0.7932 m chassis width when aligned. Its leading corners sweep a 1.906 m diameter in a full turn. | The tightest lobby lane is 1.443 m and the narrowest portal 1.621 m over 160 layouts. Turn in the vault or dock, travel straight through the portal. The route checks the load overhang at the service wall. |
| Speed | Free approach 0.743 m/s, loaded stress peak 0.750 m/s, peak yaw 0.930 rad/s, braking 2.09 m/s² and seven full stops | Ordinary lobby commands reach 0.72 m/s inbound and 0.67 m/s loaded. Guard cruise is 0.50 m/s. |
| Lever | −45.003° at rest to +50.003° after release. Peak sampled lever contact 45.20 N. | Crossed the +45° threshold. The over-centre hinge stays against its positive stop under gravity. Peak contact can exceed drive effort during impact. |
| Time | Lever 6.63 s, approach 4.55 s, grasp 1.77 s, stress route 27.51 s, placement 2.60 s | 43.06 s empty-room sequence, excluding the later reach and push probes. A bank trip adds docking, the actual crossing, cover waits and a separate clearance wait after pulling. |

### Heights and numerical sensitivity

The [calibration files](results/calibration) contain all forces, speeds, positions and unrounded errors. Motion is the greatest displacement from the first stress sample in the moving hand frame. The handle centre measures slip. The bottom centre also includes rocking. Placement is Euclidean error of the sole centre relative to the target on the deck.

| Table → deck (m) | Physics step (ms) | Handle (mm) | Bottom (mm) | Placement (mm) |
|---|---:|---:|---:|---:|
| 0.55 → 0.55 | 5 | 0.180 | 0.187 | 0.457 |
| 0.65 → 0.60 | 5 | 0.766 | 1.838 | 0.606 |
| 0.75 → 0.65 | 5 | 0.739 | 1.491 | 0.681 |
| 0.65 → 0.60 | 2.5 | 0.729 | 1.698 | 0.230 |

The finer step changed the push peak from 31.20 to 10.40 N. No success criterion uses that impact peak. The nominal 5 ms solver step and the 10 ms control period are independent. [Full-trial handling](results/handling.csv) uses 20 Hz review samples from lift until release. It measures the final error at episode end, so later movement on the deck counts too.

## Done

The [build trials](results/build_clock.csv) use seeds 20–35 with the added deadline disabled. All 16 finished. Mean 348.74 s, longest 354.54 s on seed 25. Rounding 1.5 × 354.54 = 531.81 s up to ten seconds gives 540 s. These seeds are separate from the declared and extra evaluations. The retail game provides no comparable single-robot deadline or travel-time measurement. No speed or time conversion from a human playthrough is assumed.

The public 21.56 s patrol loop and 10.8 s camera cycle drive both the schedule and the reference planner. The planner projects the next leg at 40 ms intervals, rejects five consecutive visible samples and searches departure delays in 0.10 s increments. A 40 s search bound makes a missing opening an error. The real detector evaluates the measured observer and base poses every physics step. It can still disagree with the prediction. After any glimpse without a full alarm, a single occluded substep clears the meter.

The [command check](results/commands.csv) exhausts both generators on each layout, including the tail after a trial would have ended. Every removed wait holds the prior target with zero velocity. Total cover waits ranged from 6.9 to 34.6 s. These are commanded durations. For the 16 declared seeds the tests also compare them with the observed intervals between skills and the measured completion times with the vision rule disabled.

Two contact probes run on seed 20. With vision disabled to isolate the contact rule, the obstruction trial ended at 11.685 s with 202.87 N on the guard and 11.1 mm patrol error. The contact branch of the detector fired. A release outside the van ended at 66.775 s after 55.8 mm unsupported travel. No bag scored. The earlier lever credit remained, for 0 extraction points and 10 benchmark points.

Across 20 cautious completions, 16 rush completions with vision disabled and 16 express completions with the curtain disabled, the audit found 260 completed deliveries. Maximum sampled handle motion was 0.150 mm, bottom motion 0.672 mm and final placement error 0.790 mm. These are review-sample maxima. The 100 Hz empty-room test above uses harder stops and a different measurement interval.

[Halving the integration step](results/timestep.csv) to 2.5 ms preserved the starts, event order, observers raising the alarm, scores and outcomes of all 64 declared trials. The controller still ran at 100 Hz. No event shifted by more than 2.5 ms. End times matched in 42 trials and moved by one finer step in 22. Across the 32 finer-step completions, maximum sampled grip motion was 0.178 mm and maximum placement error was 1.219 mm.

On seed 20, two fresh 60 s idle runs and the same run with live cameras produced identical hashes of 1,201 state samples. No joint or bag drift was visible at recording precision. The guard travelled over a 2.51 m span and the camera swept 2.41 rad. PhysX rays hit each pillar and passed through the gap. Standing behind the first pillar kept detection at zero for 22 s. Two exposed stops ended in separate alarms, after 9.195 s for the guard alone and 2.695 s for the camera alone. These intervals include the wait for the observer to turn.

The alarm comparisons include 11,629 matching pre-alarm samples for vision and 2,421 for the laser. All four conditions have identical start digests per seed. The only rushing run to secure a bag was seed 4. CCTV detected it at 83.11 s, leaving one extraction point and 25 benchmark points. A hard failure therefore need not have zero score.

Recasting the rays from rounded joint poses agreed with both visibility flags and the presence of a nonzero meter in all 261,994 samples across the 68 table rows. This uses the same geometry and visibility function as the simulation. The separate PhysX ray tests check the pillar colliders. All 16 rushes with the alarm disabled still filled the meter. All 16 express completions with the laser disabled stayed out of sight at every recorded sample.

### What the cameras and map measure

The 68 fresh state logs come from simulator commit `067e345` with runner code hash `bc07eccc95`. For a separate regression check against `a575f90`, we compared each log in memory after substituting only the previous revision string in its first event and recompressing with the original settings. All 68 matched the earlier file digests. This comparison left both sets of files untouched. The official replay uses the unmodified files and the current digests.

The [dressing list](env/dressing.py) gives each of the 60 placements a world-space bounding box. A mesh test fits every vertex to that bound on both mirrors. The [layout test](tests/test_dressing.py) checks the chassis, rotating load, straight approaches, laser plane and sight-line envelopes in all 160 layouts. The tables keep a free strip for the hand. Low loads at the dock sit beyond the floor boundary or deep inside the van. Upper racks leave the mast clear.

The [state audit](audit.py) checks each consecutive pair of chassis and bag poses against every prop box. It also casts the two measured observer-to-chassis segments through the full set of boxes, even when a wall already blocks the observer. The [clearance table](results/clearance.csv) reports the sample counts for each observer and the smallest separating gaps. The sweep extends 0.66 m around the base centre and 0.25 m around each bag centre in both horizontal axes, including turning allowance. Across the 68 episodes the tightest gaps were 28.786 mm for the base and 7.623 mm for a bag. These are lower bounds for the sampled sweeps. The separate 160-layout check covers the approach and turn corridors.

The [map test](tests/test_dashboard.py) compares the vectorised grid against the scalar detector at 143,360 world targets, including rays parallel to solid faces and three shutter positions. The media audit also intersects each ray with the six faces of every solid and checks whether the intersection falls within that face. It compares this result with the map at 198 targets per observer per frame, including the measured chassis centre. The grid shifts slightly between frames. Both films together cover 1,691,712 targets. The [map](env/minimap.py) represents the portion of each tilted 3D cone where a target at chassis height is visible. Faint rays connect the lens to the visible footprint across the blind area near each observer.

Every movie frame samples the two mounted cameras and the review view at the same simulation time. The recording retains 20 Hz states and substep events. Translation and joint interpolation, short-arc quaternion interpolation and an independent ray test at the interpolated pose fill the intervals between states. Only the external camera pass can hide the service facade. The map shows six seconds of measured travel, the van slots, five bag poses, the shutter and the laser line. The review graphics stay outside the [HTTP observation](env/server.py).

The sensor plate shows live observations at two moments of bilateral contact. The pads registered 20.614 and 31.406 N on the lever at 23.30 s and 27.523 and 27.522 N on the first bag at 40.20 s. [The capture script](env/eyes.py) checks the time, joint positions and velocities, loose bodies, security joints, finger forces and HUD against the recording before taking each pair. The live plate differs from the offline image by a mean absolute 7.150 levels per 8-bit RGB channel. Rendering history and sampling differ. RTX uses DLSS internally and raises its input size for the smaller cameras.

The [media audit](audit.py) decoded all 4,000 winning frames (166.67 s) and 272 losing frames (11.33 s) at 24 fps. Each film includes a two-second hold on its final state. In the win the guard saw the chassis in seven frames and the camera in eleven. The loss had fourteen guard exposures plus the 48 held alarm frames. These are counts of video frames. Use the state log for exposure durations. Across both films and two FFmpeg builds (6.1.1 and 9.0.2), the largest difference between an encoded HUD field and its reconstructed mask was 2.03% of their combined foreground pixels. The largest frame-wide mean absolute RGB error on the map was 2.152 levels out of 255.

### Reproducing the checks

Set `task` and `scripts` as in the [README](README.md#run-it). To verify a checkout, keep the reference tables and compare all 68 trials with their recorded traces and [checksums](results/recordings.sha256). The runner includes the extra seeds when no seed filter is set. A byte comparison depends on the code revision, processor, Python and compression library.

```bash
python "$scripts/run_trials.py" "$task" --replay
(cd "$task" && sha256sum -c results/recordings.sha256)
```

For a fresh table in a separate checkout, commit any simulator, policy and task changes first. With a previous table, `--again` replays rows whose code changed. With no table the first pass plays all declared trials. The explicit extra-seed command fills any missing winning rows. The seven trial groups are disjoint and may run serially. Finish all groups before merging. The replay reads the merged table, so it can use a different number of workers.

```bash
for part in $(seq 1 7); do
    python "$scripts/run_trials.py" "$task" --again --part "$part/7" &
done
wait
python "$scripts/run_trials.py" "$task" --merge
python "$scripts/run_trials.py" "$task" --only win --seeds 100-103
(cd "$task" && python -S audit.py archive baseline)
for part in $(seq 1 5); do
    python "$scripts/run_trials.py" "$task" --replay --part "$part/5" &
done
wait
(cd "$task" && sha256sum -c recordings/pre_replay.sha256 && python -S audit.py replay)
python "$scripts/run_trials.py" "$task" --try wait_in_cover_and_haul --off deadline --seeds 20-35
python "$scripts/run_trials.py" "$task" --try nothing --seeds 0-15
python "$scripts/run_trials.py" "$task" --try laser_express_bypass --off laser_alarm_active --seeds 0-15
python "$scripts/run_trials.py" "$task" --try block_guard_patrol --off stealth_detection --seeds 20
python "$scripts/run_trials.py" "$task" --try drop_outside_van --seeds 20
(cd "$task" && python audit.py build trials commands && python -S crossing.py)
```

Each `--try` leaves the official CSV alone. The environment saves a review log for the audit. The [audit](audit.py) checks the event stream against the table and traces. It compares every recorded pose, target, finger force and HUD sample strictly before the terminal frame between each alarm and its paired intervention. The terminal substep can lie between two samples in the continuing run. The archive step copies the seed-zero logs after comparing them with the recorded trials.

The baseline step checks and hashes every full log before `--replay` regenerates it. [Replay evidence](results/replay.csv) records both SHA-256 digests, frame counts, conditions, starts and times. The recording stores the last Git commit touching the simulator, policies or task settings.

From the task directory, reproduce the four empty-room probes and the integration check as follows.

```bash
for setup in '0.55 0.55 0.005' '0.65 0.60 0.005' '0.75 0.65 0.005' '0.65 0.60 0.0025'; do
    set -- $setup
    python -m env.calibrate_robot --table-z "$1" --deck-z "$2" --dt "$3" \
        --out "results/calibration/trial-$1-$3.json"
done
for s in $(seq 0 15); do
    for condition in win lose lose_rule_off shortcut; do
        set --
        case "$condition" in
            win) plan=wait_in_cover_and_haul ;;
            lose) plan=rush_in_sight ;;
            lose_rule_off) plan=rush_in_sight; set -- --off stealth_detection ;;
            shortcut) plan=laser_express_bypass ;;
        esac
        python -m env.play "$plan" --seed "$s" --dt 0.0025 "$@" \
            --out "recordings/half/$condition-$s.json.gz"
    done
done
python audit.py timestep extras
```

The [additional checksums](results/extra_recordings.sha256) cover the 16 clock trials, 16 idle runs, 16 trips with the curtain disabled, two contact probes and 64 finer-step runs. The audit checks the recorded code revision and step size before hashing. Use `sha256sum -c results/extra_recordings.sha256` to verify a full local reproduction.

## Open

A policy using RGB alone has to estimate when a gap is safe and align the hand. The reference planner knows the timetable and taught pick stations. Bag jitter around a taught station is only ±0.4 mm per axis. Testing larger errors would need feedback. A gripped strap occupies much of the wrist view. The head view provides context while carrying.

Wheel slip, tipping of the base, unassisted human balance, cloth deformation and glass breakage are outside the model. Gravity is compensated on the robot links and the guard moves on a powered guide. A single target inside the chassis determines exposure. The arm alone does not break the laser curtain. Stone and steel solids cast analytic occlusion rays, checked against PhysX pillar and gap rays. The security simulation does not infer visibility from light intensity.

The Ridgeback requests 32 position and 8 velocity iterations. This build of PhysX logs a TGS warning about version-dependent behaviour above four velocity iterations. The finer-step comparison tests sensitivity within this build. Repeat the calibration before transferring the setup to a different engine version.

The procedural trim, lettering, status lights, beam glow, clothing and decorative hardware are drawn. Simpler solid shapes handle contact. Offline review interpolates poses from the log, including the moving guard. The observer camera may look through the near facade, service divider and laser housing. No cutaway is present in live observations. The film HUD and speed label are added after rendering. The score and alarm times come from the physics episode.

## Failed, and why

- At 0.755 m from the base origin the first low reach would require joint 6 at about 3.249 rad. Moving to a 0.900 m standoff reached 30 mm without extending the USD's 3 rad stop.
- The original fingertip contact allowed 6.164 mm of bottom motion during braking. Flat contact patches and limited yaw acceleration reduced it below 2 mm. A separate pilot reached 95.9 mm/s on a finger. The quintic close now targets at most 47 mm/s with a 48 mm/s drive limit.
- The first service turn cleared the chassis but the forward edge of the bag overlapped the end of the divider by 58 mm. The state log showed the load twisting at about 52.1 s. The loaded route now stops 158 mm earlier and side-steps with 100 mm of nominal clearance. The divider, grasp forces, alarm and scoring thresholds stayed fixed. A regression test projects the whole bag through the turn on both mirrors. All reported trials were run again after this fix.
- In an earlier version a preflight started Kit outside the device namespace. Those diagnostics were discarded. The outer checker launches new interpreters, so this revision runs the entire checker and its children inside the same single-device namespace used for the trials and renders.
