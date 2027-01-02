# Reproduction notes

## Inputs and machine

The [manifest](task.json) declares the test starts and the four plan conditions. Use the checker and trial runner from the same Game2Sim tree. The initial upstream snapshot was 7e4c65915d9cf8a7d69742b6f947510bdb56b7f4. The measured controller and scoring revision for this team was 7133100. The final review also used the upstream scripts at dbc1ed0b96bc7563e591c13424ab4820d08b7316. Subsequent work added proof, pictures, display fixes, optional rebuild tooling and tests. The upstream checker recomputes the measured code digest.

Measurements ran on Linux x86-64, Ubuntu 22.04, Intel Xeon Platinum 8358P and Isaac Sim 4.5.0. The tensor extension loads the NVIDIA driver even in CPU mode. Use the official NVIDIA environment under its licence. Camera tests also need an RTX device. Reference pictures ran on an RTX 4090 with the same release. Keep any third-party USD package in a separate interpreter from Isaac. A local audit only needs Python 3.10+ and NumPy. To rebuild images use Pillow 11.3, DejaVu Sans and FFmpeg with libx264. See [ASSETS.md](ASSETS.md) for optional conversions. The supplied assets make network access unnecessary during the trial.

## Inspect first

Run at the repository root. Point ISAAC_ROOT to the root of your installed simulator and use a writable data volume for the checkout and scratch directory. Use one Isaac process per arm and tool. Python caches and the working directory should be separate from any measured input.

~~~bash
ROOT="$PWD"
T="$ROOT/tasks/chariot-twin-hoist"
S="$ROOT/skills/game2sim/scripts"
I="$ISAAC_ROOT/python.sh"
OUT="$T/recordings/replication"
mkdir -p "$OUT/states" "$OUT/tmp"
export TMPDIR="$OUT/tmp" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python3 "$S/check_task.py" "$T" --strict
(cd "$T" && python3 -m unittest discover -s tests && python3 audit.py)
~~~

The tests check pairing, the generator, thresholds, ending precedence, input limits, archive coverage, expected failures, replay hashes, readouts and modified ledgers. [audit.py](audit.py) independently rebuilds events from every 2 ms sample, checks starts, compares requests and reprojects poses onto the score geometry. It fails on missing files. It does not infer sub-frame contacts from the pictures. To verify printed mounting tolerances from the USD files, run `python3 "$T/tests/mount_probe.py"` in a separate NumPy and usd-core 24.11 environment.

## Run physics

Use the one-seed line for a smoke test. The second command covers every official start, storing new numeric captures under recordings/. Use a fresh destination for each repeat. The runner compares against the shipped traces and table without rewriting either. The entire set writes 64 archives. On a different processor, the upstream --endings flag allows event details to vary. Preserve the numerical comparison as well.

~~~bash
"$I" "$S/run_trials.py" "$T" --replay --seeds 52000
G2S_RECORD="$OUT/states" "$I" "$S/run_trials.py" "$T" --replay
python3 "$T/audit.py" --states "$OUT/states"
~~~

For a separate machine use `G2S_RECORD="$OUT/second" "$I" "$S/run_trials.py" "$T" --replay --endings` with a fresh destination. The exact archive comparison is a stricter same-machine test. The official naming pattern uses win, lose, lose-unequal_lines or shortcut followed by the seed. A fresh same-host run compared byte-for-byte with all 64 [recordings](results/states), as recorded in [replay.csv](results/replay.csv). A first repeat worker exited after 52001 in shard 5/8. Its entire eight-run shard was repeated in a fresh process and checked. The retry appears in the attempt column.

### Repeatability and exceptions

The initial recorded revision for this model was c931d34. The final code adds the public name `nothing` for the existing 90 s idle script. The formal matrix was repeated in a new checkout after that change. The scripts used by the four measured conditions stayed the same. All 64 regenerated archives matched the initial recordings byte-for-byte. [replay.csv](results/replay.csv) identifies the earlier independent same-host repeat and [nothing.npz](results/nothing.npz) is the new stationary probe.

An independent replay on an AMD EPYC 9354, also using Isaac Sim 4.5.0 CPU PhysX, ran from the pre-alias controller. The new main-machine matrix matched the exact recordings it was compared against. Host software and processor both changed. The first launch lacked the CUDA driver library required by the tensor plugin. It never produced a physics step and was repeated with the driver available. The [audit on the other host](results/cross_host.csv) contains 64 runs with 1,476,934 newly adjudicated ticks. Outcomes, scores and bin selection matched in every case. 23 event lists including timestamps and all event fields matched exactly, 48 end times matched and no whole archives matched. Maximum absolute shifts were 2 ms in finish time, 14 ms at a common gate opening and 8.400 mm in cart-centre position at a common recorded time. The last value is a Euclidean difference after export quantization. A different order of two catches can change the event list while leaving the total unchanged.

Use [compare_runs.py](compare_runs.py) for a disjoint set of new archives from each run. It checks the original hashes and coverage, independently scores each repeat and separates outcomes, scores, event equality and binary equality. Use a new CSV path each time.

~~~bash
python3 "$T/compare_runs.py" "$OUT/states" --exact --out "$OUT/same-host.csv"
python3 "$T/compare_runs.py" "$OUT/second" --out "$OUT/cross-host.csv"
"$I" "$S/run_trials.py" "$T" --try nothing --seeds 52000
~~~

### Additional trials

The tests below are outside the official table. A standard run leaves each extra trajectory under OUT. The optional --merge form overwrites that suite's summary in results/ and checks exact case coverage, so use it in a separate working copy. For parallel execution append `--part 1/4` through `--part 4/4` to the run command and merge once.

~~~bash
for suite in holdout stress; do
  "$I" "$T/experiments.py" "$suite" --out "$OUT"
done
~~~

The extra reference series 53000–53015 delivered 16/16. Two selected official starts passed at 1 ms. Passing the bins without a stop succeeded on both after replacing the 600 ms dwell by one valid tick. Idle ran out the 90 s clock. Both solo starts, both single-actor transfer orders, one parked handle, one weak grip and one open grip each failed. Reversing the height split delivered an empty cart. These are paired probes on two starts. They cannot establish that every solo approach must fail.

## Read controls and observations

Run this small online probe on an RTX host. [live.py](live.py) checks distinct, changing left/right images during initial approach, hover, grip and lift. It compares proprioception before and after each read. It finishes after lifting, so it reports stopped. The official scripted runs use the signs and feedback and require no RGB round-trip.

~~~bash
"$I" "$T/live.py" --seed 0 --out "$OUT/eyes"
"$I" "$T/live.py" --seed 52000 --full --out "$OUT/online"
~~~

The second probe uses the original controller and reads two cameras at reset and after each pause. Its 10 [scoreboard snapshots](results/readout.json) give clock, retained count, two hold timers, exit supports, centre travel and end heights. On the EPYC host, the complete trajectory with those observations and the corresponding run without observations had the [same archive hash](results/observation.json). This exercise checks observation timing. The reference controller does not act on image content.

To try an agent, follow the callback in live.py and pass it to `capture.play_agent(agent, seed, record)`. The local renderer and physics process exchange requests through a private socket pair. The callback receives an observation function and a two-actor command interface. This is a local trusted interface. Isolate third-party agents separately.

| Action | Input and behaviour |
|---|---|
| move | Two XYZ targets in metres relative to the mounting surfaces and a duration. A vertical IK solution generates velocity-limited seven-joint drive targets. |
| grip | Per-robot opening 0–80 mm, effort limit and duration. The controllers retain the command under load. A larger aperture releases the grip. |
| wheels | Signed m/s per actor, duration and acceleration limit. Both free bases roll through contact. |
| wait | Advance the same world for a specified duration with the previous motor targets. |
| drive | Feedback helper to reach two signed base coordinates. The wheel reference is the weighted sum of three profiles delayed by 0, 0.5 and 1 s. It preserves motor rate limits. |

Carry, stop under a gate, catch, dock and release are compositions. No catch, teleport or attachment action exists. The controller uses base y reported by the simulator as ideal odometry. The arm path and grip sequence are scripted. Position servoing and braking use feedback. The observation includes joint state, signed base position and speed, timestamps, two RGB images and a legible sign transcript. A live RGB call is optional. The reference never reads gem poses, hold clocks or scoring state.

## Rebuild a movie from the archive

The cameras render the stored geometry at 20 Hz using Isaac RTX. The extra pass below can render every frame for convenience. Only the pickup and two discharge windows are cut in. On-screen values come from the measured archive. Video encoding, HUD and camera selection never enter scoring.

~~~bash
SRC="$T/results/states/win-52000.npz"
"$I" "$T/capture.py" "$SRC" --out "$OUT/main" --cameras player hero left --small 512 288 --samples 5
"$I" "$T/capture.py" "$SRC" --out "$OUT/cuts" --cameras detail pour --samples 5
python3 "$T/movie.py" "$SRC" "$OUT/main" "$OUT/win.mp4" --team "Panda pair" --cuts "$OUT/cuts" --crf 24.2
~~~

For the other three movies use the bundled counterfactual and open-hand probe. Here the same camera passes are shared across edits.

~~~bash
L="$T/results/states/lose-52000.npz"
"$I" "$T/capture.py" "$L" --out "$OUT/ep" --cameras player left --small 512 288 --samples 5
python3 "$T/movie.py" "$L" "$OUT/ep" "$OUT/lose.mp4" --team "Panda pair" --mode "Raise both handles to the mean height" --crf 24.8
ln -s main "$OUT/fp"
ln -s cuts "$OUT/seqp"
"$I" "$T/capture.py" "$L" --out "$OUT/altp" --cameras pour --samples 5
python3 "$T/compare.py" "$T/results/states" "$OUT" "$OUT/paired.mp4"
"$I" "$T/capture.py" "$T/results/single.npz" --out "$OUT/loss" --cameras player hero right --small 512 288 --samples 5
python3 "$T/drop_movie.py" "$T/results/single.npz" "$OUT/loss" "$OUT/drop.mp4"
~~~

## Files and limits

Use [playback.read](playback.py) with pickle disabled. step indexes the 500 Hz ledger. Recorded bodies and items carry xyz plus scalar-first quaternions, compressed as int16 deltas with position unit 0.2 mm and quaternion unit 1/32000. Joint angles and targets use float32 deltas. Velocities and interval contact loads use float16. The final interval may be shorter than 50 ms. The record also contains actions, names, active rules, signs, events and the final report.

In [audit.csv](results/audit.csv), carry samples have both ends above 270 mm and no external cart support. The two-sided grip check uses opposing contact loads above 0.10 N in saved samples. This is a sampled check, and brief separations inside an interval can occur. A small wheel may unload momentarily. The support check uses all four wheels on each base. The first display mesh had a small tyre-radius error. It was rebuilt on the physical 75.9 mm rolling radius and checked again using the final mesh and arm seats.

No one should extrapolate grip limits, contact forces or drive stability to hardware without additional calibration. Cylinder wheels, rigid fingers with contact pads, straight travel, the massless cable and spherical stone contacts are deliberate simplifications.
