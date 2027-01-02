# Repeating the task and reviewing the film

This folder is self-contained. Each robot folder ships a copy so Game2Sim can install and replay any one of them in isolation. The reusable core consists of [the control and sensor modules](env/pipeline/), the [paired-camera editor](video/README.md), and the measurement and verification scripts. The editor also has a [standalone distribution](https://github.com/ZSHYC/Game2Sim/tree/7c96f5df254064cb9d7c5da447c3b6fa284635f1) with a five-second example and regression tests. It reads two timestamped frame streams without importing MuJoCo.

## From a rule to an observable event

1. Fix the inventory and score in [RULES.md](RULES.md). Choose a wrong decision with a visible consequence, a way to remove just that rule and a plausible shortcut. Keep the physics and random seed fixed.
2. Build and measure a single worktop and the interface to each robot. [hardware.py](env/pipeline/hardware.py) loads the actual robot and joints. [stage.py](env/pipeline/stage.py) builds shared fixtures. [drive.py](env/pipeline/drive.py) converts tool paths to actuator targets. [bench_check.py](bench_check.py) isolates load handling from any score.
3. Bind [task contacts](env/detect.py) to the [rule ledger](env/rules.py). [session.py](env/pipeline/session.py) integrates actuators and samples contacts. The reference [plans](policies/plans.py) move the robot. The ledger alone commits game transitions. The fire needs measured drawer travel, a carried log, a finger push and a spring stroke. A cut only heats on an uncontested, lit bay.
4. Feed [the public interface](env/pipeline/agent.py) only observations and admissible controls. Give the script a separate state channel. Match start hashes across the three models and four conditions. Run the comparison seeds first, then the new resets with the same version.
5. Bind [original procedural models](env/workshop.py) to the physical poses and add materials, lights and robot cameras in [the live renderer](env/pipeline/camera.py). Run the live versus replay camera check before treating an inset as evidence.
6. Encode from [the trial](env/pipeline/tape.py), then compare the decoded film with the event stream. The [story adapter](video/story.py) supplies framing, task counters and captions. The [editor](video/pairview/) handles time, aspect ratios, overlays, encoding and inspection.

When porting the pipeline, replace the layout, rules, contact decoder, task plans, artwork and story adapter together. Keep one simulation clock. A different worktop or robot needs new measured skills, force limits and collision tests. The video editor can be used independently.

## Reproduce measurements

Run the [quick start](README.md#run-it) first. The rest of these commands run **inside** `tasks/valheim-iron-rack-mixed-batch` with the same environment. Preserve the defaults for recording. `TRIAL_RECORDINGS` can direct local trials to another folder. Setting it to an empty string disables recording for development only.

```sh
python bench_check.py
python measure.py
python -m pip install -r env/visuals.txt -r video/requirements.txt
python fetch_assets.py
python fetch_recordings.py --folder recordings --only win-0.npz
python camera_check.py
(cd video && python -S -m unittest test_pairview)
```

A cached recording must match its published digest. For a new run on another platform use a fresh destination for the published states. `camera_check.py` replays a live win, observes both cameras at the start and end, each grip and both sides of changes in drawer, fuel, fire, cooking state, plating or source score, checks the event list and writes [per-frame RGB errors](results/cameras.json). It fails on a mean absolute channel difference of 3 or more out of 255. Graphics drivers can move that number.

### Extra diagnostics for the iron station

Inside the task folder, with the dependencies above, run the following after a full replay. The paired check uses all 16 matched losses. For a smaller test, download the 35 recordings with `python fetch_recordings.py` and run `python paired_check.py downloads/trials` for seed 0.

```sh
python paired_check.py --all
python soft_check.py
python surface_check.py
python timing_probe.py --jobs 2
python stress_check.py --jobs 2
python carry_check.py --all
python pinch_check.py --frames evidence-repeated
```

- [Paired motions](results/pairs.json) require equality of all 15 sampled physical and timing channels in the two delayed conditions. The check excludes the changed rule, scores, food states and exposure readout.
- [Soft load test](results/soft.json) measures the unsupported transport, compression and release of each species.
- [Radial offsets](results/surfaces.json) use the nominal meshes and the first carry frame from the win. The carry section requires `recordings/win-0.npz`.
- [Hold tests](results/timing.json) run 12 full attempts with state recording disabled. They do not modify the formal trial table.
- [Lox and full rack tests](results/stress.json) run five more schedules including two adjacent removal times and two cold starts with all five bays loaded.
- [Contact sequence](results/pinch.json) measures L1 before, during and after pickup. Omit `--frames evidence-repeated` to measure without rendering.
- [Transport check](results/roll.json) estimates the orientation of every carried cut using the 32 win recordings.
- To measure the effect of grouping, run `TRIAL_RECORDINGS=recordings-alt python ../../skills/game2sim/scripts/run_trials.py . --replay` after the normal replay. Run `python repeat_check.py recordings-alt` to compare the two folders. To reproduce the original grouping, use `--part i/n` for each worker number i from 1 to n, first with `--seeds 0-15` and then in new processes with `--only win --seeds 944-959`. Use n = 8 for Stretch and n = 4 for each arm. The regrouped replay uses the same n without splitting by seed range. Compare game outcomes before comparing recorded arrays. See [repeatability](NOTES.md#repeatability).

In the Stretch 3 folder, run `python fetch_recordings.py --folder recordings --only lose-0.npz`, then `python camera_check.py --plan lose` and `python heat_views.py` for the two frames around the burn.

## Rebuild one film

Use a fresh output directory. A full recording can need several GB for its temporary lossless master. The finished film alone is much smaller. Set `plan=lose` in the Stretch folder for the negative demonstration.

```sh
plan=win
python fetch_recordings.py --folder recordings --only "${plan}-0.npz"
output="$PWD/downloads/film-$plan"
python video/make.py "$output" --plan "$plan"
(cd video && python -S -m pairview check "$output/trial.json" "$output/player.jsonl" "$output/robot.jsonl" --selected)
(cd video && python -m pairview encode "$output" --mb 28.8 --preset slow)
python video/verify.py "$output"
python video/make.py "$output/stills" --plan win --stills
```

The frames come from the same simulation states, lights and camera code used by the live controller. The presentation camera can move to keep an interaction in view. It supplies no policy observations. Every selected source frame pairs one observer and one actual robot view. Captions and meters are drawn on the film, outside the sensor data. The policy gets the corresponding counters separately.

`verify.py` reads the table and the state file, checks the film's source hash, run identity, tick sequence, HUD, actions and terminal result, then checks every decoded frame. It creates `verified.json` and the two sample sheets. For an existing published movie, place the files from its [movie directory](https://github.com/ZSHYC/Game2Sim/tree/b79c758a067041943b4cab4b73e98843b7da91db/movies/stretch-win) together in a writable directory, fetch its NPZ as above and point `python video/verify.py` at that directory. The encoder's temporary master is unnecessary. The optional `--reuse-audit` uses an existing matching decode report.

### Read the numbers back from the MP4

After verification, run `python video/readback.py "$output"`. This check uses the known positions and font of this scoreboard. It decodes every frame of the compressed film. It reads the serving count, the benchmark points and all six digits of the countdown by normalized correlation against glyphs, then compares them to the manifest. It rejects ambiguous readings and missing or extra frames. The smallest margin is the difference between the best and second-best match. Font files or rasterization differences can affect this diagnostic. It is specific to the layout and does not transcribe the captions or per-cut clocks.

[All 3,282 frames of this win](results/readback-win.json) matched. [All 3,385 frames of the loss](results/readback-lose.json) also matched.

## Evidence contract

- Each compressed NPZ contains a UTF-8 JSON header, a HUD sequence and numeric arrays. Open with `Tape(path)` from [tape.py](env/pipeline/tape.py). The header records robot, seed, plan, rule switches, model version, body and joint order, actuator limits, cameras, pad geoms and events. The `vertices` array contains all five deformed meshes in contact-vertex order and `flex` links the contacts to flex, element and vertex identifiers. No pickle is involved.
- Time is measured in 10 ms ticks. The first state and every fifth tick are saved, plus the exact terminal step. `data(name, index)` reverses the 10⁶ quantization. The simulator retains full precision. Collision poses belong to the last contact solve, just before the final 2 ms integration. Restoring the saved poses for inspection never advances the solver.
- [audit.py](audit.py) compares saved states with [the reported table](results/trials.csv), event traces, action ordering, contacts on both sides, the terminal score and coverage. For all 80 trials use `--all` after replay. For the archive use `python audit.py downloads/trials`.
- Films are silent 1600 × 900 at 20 frames per second. Normal speed is protected for at least two seconds before key interactions where footage exists. Only quiet intervals can accelerate. The labeled end hold adds 48 frames. The decoded sheets have 24 evenly spaced images and a separate set for every grasp and ten-second interval.
- The sheet and color checks catch missing evidence and large disagreements. They cannot certify the realism of a grasp or identify a consistently mislabeled camera. Inspect the source contacts, the decoded frames and the hand in the inset together.
