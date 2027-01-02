# Repeating the task and reviewing the film

This folder is self-contained. Each robot folder ships a copy so Game2Sim can install and replay any one of them in isolation. The reusable core consists of [the control and sensor modules](env/pipeline/), the [paired-camera editor](video/README.md), and the measurement and verification scripts. The editor also has a [standalone distribution](https://github.com/ZSHYC/Game2Sim/tree/7c96f5df254064cb9d7c5da447c3b6fa284635f1) with a five-second example and regression tests. It reads two timestamped frame streams without importing MuJoCo.

## From a rule to an observable event

1. Fix the inventory and score in [RULES.md](RULES.md). Choose a wrong decision with a visible consequence, a way to remove just that rule and a plausible shortcut. Keep the physics and random seed fixed.
2. Build and measure a single worktop and the interface to each robot. [hardware.py](env/pipeline/hardware.py) loads the actual robot and joints. [stage.py](env/pipeline/stage.py) builds shared fixtures. [drive.py](env/pipeline/drive.py) converts tool paths to actuator targets. [bench_check.py](bench_check.py) isolates load handling from any score.
3. Bind [task contacts](env/detect.py) to the [rule ledger](env/rules.py). [session.py](env/pipeline/session.py) integrates actuators and samples contacts. The reference [plans](policies/plans.py) move the robot. The ledger alone commits game transitions. For example, the furnace accepts a settled tray only after the detector observes finger contact and feed travel. An object already at the target cannot make the recipe by proximity alone.
4. Feed [the public interface](env/pipeline/agent.py) only observations and admissible controls. Give the script a separate state channel. Match start hashes across the three models and four conditions. Run the comparison seeds first, then the new resets with the same version.
5. Bind [original procedural models](env/workshop.py) to the physical poses and add materials, lights and robot cameras in [the live renderer](env/pipeline/camera.py). Run the live versus replay camera check before treating an inset as evidence.
6. Encode from [the trial](env/pipeline/tape.py), then compare the decoded film with the event stream. The [story adapter](video/story.py) supplies framing, task counters and captions. The [editor](video/pairview/) handles time, aspect ratios, overlays, encoding and inspection.

When porting the pipeline, replace the layout, rules, contact decoder, task plans, artwork and story adapter together. Keep one simulation clock. A different worktop or robot needs new measured skills, force limits and collision tests. The video editor can be used independently.

## Reproduce measurements

Run the [quick start](README.md#run-it) first. The rest of these commands run **inside** `tasks/terraria-chest-and-anvil-xarm7` with the same environment. Preserve the defaults for recording. `TRIAL_RECORDINGS` can direct local trials to another folder. Setting it to an empty string disables recording for development only.

```sh
python bench_check.py
python measure.py
python -m pip install -r env/visuals.txt -r video/requirements.txt
python fetch_assets.py
python fetch_recordings.py --folder recordings --only win-0.npz
python camera_check.py
(cd video && python -S -m unittest test_pairview)
```

A cached recording must match its published digest. For a new run on another platform use a fresh destination for the published states. `camera_check.py` replays a live win, observes both cameras at the start and end, each grip and each change of source score, checks the event list and writes [per-frame RGB errors](results/cameras.json). It fails on a mean absolute channel difference of 3 or more out of 255. Graphics drivers can move that number.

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

`verify.py` reads the table and the state file, checks the film's source hash, run identity, tick sequence, HUD, actions and terminal result, then checks every decoded frame. It creates `verified.json` and the two sample sheets. For an existing published movie, place the files from its [movie directory](https://github.com/ZSHYC/Game2Sim/tree/b204aa4688b53101e7a3ddecb6d06a849623a7c1/movies/xarm7-win) together in a writable directory, fetch its NPZ as above and point `python video/verify.py` at that directory. The encoder's temporary master is unnecessary. The optional `--reuse-audit` uses an existing matching decode report.

## Evidence contract

- Each compressed NPZ contains a UTF-8 JSON header, a HUD sequence and numeric arrays. Open with `Tape(path)` from [tape.py](env/pipeline/tape.py). The header records robot, seed, plan, rule switches, model version, body and joint order, actuator limits, cameras, pad geoms and events. No pickle is involved.
- Time is measured in 10 ms ticks. The first state and every fifth tick are saved, plus the exact terminal step. `data(name, index)` reverses the 10⁶ quantization. The simulator retains full precision. Collision poses belong to the last contact solve, just before the final 2 ms integration. Restoring the saved poses for inspection never advances the solver.
- [audit.py](audit.py) compares saved states with [the reported table](results/trials.csv), event traces, action ordering, contacts on both sides, the terminal score and coverage. For all 80 trials use `--all` after replay. For the archive use `python audit.py downloads/trials`.
- Films are silent 1600 × 900 at 20 frames per second. Normal speed is protected for at least two seconds before key interactions where footage exists. Only quiet intervals can accelerate. The labeled end hold adds 48 frames. The decoded sheets have 24 evenly spaced images and a separate set for every grasp and ten-second interval.
- The sheet and color checks catch missing evidence and large disagreements. They cannot certify the realism of a grasp or identify a consistently mislabeled camera. Inspect the source contacts, the decoded frames and the hand in the inset together.
