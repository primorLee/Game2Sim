# Reproduction and physical controls

## Repeat the measurements

Follow [setup](README.md#run-it) first. The warm one-seed win took 14.39 wall seconds on the machine above, including process startup. This is one observation on that setup. Use a fresh output folder for each pass. The packaged 18 recordings cover 16 wins, a loss and the matching rule-off run. The full audit inspects all 64. The CSV records the code version used for measurements. Only the environment, policies and relevant task settings enter the runner’s code digest.

```bash
OUT="$PWD/$T/recordings/check"
mkdir -p "$OUT"
G2S_RECORD="$OUT/official" "$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay
python "$T/audit.py" --all --folder "$OUT/official"
python "$S/scan_layouts.py" "$T" --seeds 0-159
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --try shortcut --off second_plate --seeds 12000-12015
"$I" "$PWD/$T/extras.py" run --folder "$OUT/extra"
python "$T/extras.py" summarize --folder "$OUT/extra" --csv "$OUT/robustness.csv"
"$I" "$PWD/$T/response.py" --records "$OUT/official" --extra "$OUT/extra" --profiles nominal light heavy --count 16 --out "$OUT/pairs"
python "$T/response.py" --summarize --out "$OUT/pairs"
"$I" "$PWD/$T/choice.py" "$OUT/budget"
python "$T/choice.py" "$OUT/budget" --collect "$OUT/choice.csv"
```

For a second pass, change the recording directory to `$OUT/repeat` when replaying. Compare with `python "$T/repeat.py" "$OUT/official" "$OUT/repeat"`.

The default audit requires NumPy and verifies the shipped subset. It reconstructs the detector outcomes, clock and stop from physical samples, and checks each recording against its trace and digest. Full mode expects this build for byte comparison. Keep any new-platform mismatch, then compare the endpoint and contact logs before interpreting it. We repeated the complete official table in independent processes on the same host. See [the comparison](results/repeat.json). This is one software and CPU stack.

## What does the barrier change?

The controller itself slows to 0.12 m/s for up to five ticks when hand load first exceeds 0.3 N. Velocity before contact and velocity after it would mix commanded braking with resistance.

[response.py](response.py) replays the same 50 Hz chassis requests, seven arm targets and gripper opening. At the last control boundary before the first reported contact pair, collision with the selected beam and face alone is disabled in the comparison run. The previous gate remains live. Gravity, ground contact and wheel and joint feedback stay active. Commands are matched, realized torques may differ. Each pre-intervention pose, velocity and joint sample must agree exactly. A contact on the disabled obstacle or earlier divergence aborts the comparison. No paired diagnostic scores a trial.

[Raw samples](results/response_samples.csv) cover 36 frames per pair. Average the five samples 40–140 ms after first loaded touch, excluding 140 ms. Report the median across two gates on each of 16 seeds at each wall thickness. Positive x is forward. Negative `mean_dv` means slower with contact. `dx_200_ms` measures the lag at the first 50 Hz tick at or after 200 ms. A pair can enter the collision manifold before it carries a positive load. Flag differences above 0.0001 m/s or 0.01 mm in the ten preceding samples and retain all pairs. See [all 96 comparisons](results/response.csv) and [the three-model analysis](../dying-light-2-uv-crossing/REVIEW.md). The two gates of a run are paired observations.

## Controller and state

The [Rover](env/walk.py) command uses planar velocity (norm ≤ 1.21 m/s) and yaw rate (±1 rad/s). `arm` sets a point in the mount frame with the fingers down. `grip` accepts 0–80 mm in metres. Neither consumes time. `wait` asks for zero chassis velocity for 0–46 seconds, rounded up to ticks. `read` supplies ideal state feedback. The [drive loop](env/body.py) projects requested motion onto four wheel directions, limits their targets to 17 rad/s and sends torques of 1.40 times the speed error, clipped at 11.5 N·m. Opposite torque goes to the chassis. Ground reaction propels the robot.

The [Ridgeback](https://clearpathrobotics.com/ridgeback-indoor-robot-platform/) reduction uses a 185.838 kg body and four 2.3 kg contact bodies with 75.9 mm radius. Wheel stations are ±319 mm in x and ±275.5 mm in y. The driven axis is effective, with free orthogonal rolling ([wheel kinematics](https://modernrobotics.northwestern.edu/nu-gm-book-resource/13-2-omnidirectional-wheeled-mobile-robots-part-1-of-2/)). Tire and roller detail is cosmetic. The mount height is 677 mm. All Gen3 increments share one scale factor. The first four target rates are limited to 1.38 rad/s and the last three to 1.72 rad/s. An analytical IK controller moves the hand to the common push height. The reduced rig is an engineering model without manufacturer validation.

The live [example](demo.py) samples RGB twice, moves the fingers and completes the detour. It took 21.42 simulated seconds on seed 12000 including the extra commands. The callback is ordinary Python with no process isolation. Run unfamiliar code in isolation.

Load recordings with `numpy.load(path, allow_pickle=False)`. Metres, seconds, newtons, radians and xyzw quaternions are used unless the key states another unit. At 50 Hz record root state, joints, commands, meters, benchmark score, hand signal, support loads and six fixtures (tread 1, beam 1, tread 2, beam 2, face 1, face 2). `links` is sampled at 25 Hz plus the final state. `link_index` indexes the 50 Hz trace. Contacts report the physical step, fixture index, robot link, impulse magnitude per second and travel in mm or degrees. `report` contains JSON events and the verdict. The eleven commands are three velocities, seven angles and opening. `actions` records the four wheel torques. `rotor`, `spin`, `requested_speed` and `hub_velocity` describe wheel response.

## Decisions and limitations

The formal schedule fixes the charge to isolate a same-dwell choice. The matched direct plan therefore pays for a wait outside UV. That design alone cannot show whether a faster direct trip could win. The 280 additional trials include a no-wait sprint, a body strike, a waived-plate control, reflected bays, thin and thick beams and four 1 ms repeats. Treat the 60 new layouts and their reflections as 60 pairs. Seeds 0–159 are for development scans. Seeds 12000–12015 are the public table and 13000–13059 test new geometry. The daylight cycle, boosting items, crowding and adversaries are omitted. We did not optimize a real game's fastest route.

[choice.py](choice.py) separately pairs the UV route with a direct sprint. Rank a survival above any failure, then prefer the faster survival. This additional objective is explicitly local. The initial comparison uses 13.4, 18 and 26 s of immunity on the declared seeds. After looking at sprint durations, we added an exploratory 16 s setting on new seeds 13060–13075. The optional launcher sets only the initial charge and refill ceiling before reset, restores both after each run and never disables darkness loss. It runs one stage at a time. The collector reconstructs the game meters from the full paths. Unlike the formal causal comparison, this practical baseline also changes the pace and dwell.

Early trials used inconsistent joint speed units, and link 6 could strike first as the elbow lagged. The corrected controller uses synchronized increments. The detector still rejects a body strike.

The Isaac AppFramework sometimes aborted with a thread-local storage error during concurrent batches. The CPU-only process can also emit graphics and CUDA initialization warnings. We resumed missing trials on the same seeds, retained their originals where complete and checked the merged table. The GPU renderer ran separately.

## Cameras and video

Live and recorded modes share the Isaac RTX scene. Blender made meshes only. With Pillow available to Isaac and NumPy, Pillow, DejaVu fonts and FFmpeg with libx264 for the encoder, run the following.

```bash
for PLAN in win; do
  LOG="$PWD/$T/results/states/$PLAN-12000.npz"
  "$I" "$PWD/$T/capture.py" "$LOG" --out "$OUT/frames" --movie --samples 4
  python "$T/movie.py" "$LOG" "$OUT/frames/$PLAN-12000" "$OUT/$PLAN.mp4" --crf 23
done
```

The player view includes an onboard wrist inset and external view. Films are silent H.264 at 1280×720 and 25 fps. The last pose is held for three seconds so the verdict is readable. The encoder and exposure can change pixels across machines.

## Arm attachment

[Close view](results/media/mount.jpg) · [Whole vehicle](results/media/robot.jpg) · [Measured fit](results/mount.json)

The 190 mm diameter top disk meets the arm at the top of the riser. The PhysX proxy is a 195 mm square column with the same height. It overestimates the corners of the circular cap. A fixed joint connects the arm to the rolling chassis at x = 103 mm, z = 601.1 mm in chassis coordinates. It transfers loads to the base. The fasteners have no separate mechanics.

The [probe](tests/mount_probe.py) takes the lowest 2 mm of the rendered arm root and checks it against the convex perimeter of the flat plate. It excludes fasteners. It subtracts the worst translation and a bound on rotation of the footprint over 9,374 recorded poses in 18 archives. At least 40.41 mm remains to the edge. The 0.01 mm vertical limit covers float roundoff in the archived rigid transforms. This checks the assembled mesh and recorded pose. It does not measure stress in the flange.

To repeat from this task directory in a separate Python 3.10 environment, install NumPy 1.26.4, SciPy 1.15.3 and usd-core 24.11. Run `python tests/mount_probe.py` and compare the output with `results/mount.json`. The standard-library tests check the input digest, reject a 1 mm lift and reject inadequate edge coverage.
