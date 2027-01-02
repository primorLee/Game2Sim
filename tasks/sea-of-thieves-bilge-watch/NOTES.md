# Reproducing Bilge watch · Unitree G1

## What to run first

Run the [README commands](README.md#run-it) in a clean checkout. For a CPU-only audit, stop before the Isaac commands. The [18 state archives](results/states/) comprise 16 wins, a loss and its inflow-off counterpart. NumPy reads them without pickle. The [audit](audit.py) reconstructs hand-driven travel, release, catches, water, end condition and score from the recording. It also challenges the detector with altered evidence. It does not require inference or rendering.

Use a **writable data volume** for the checkout, Kit caches and recordings. For simulation, finish the README setup first. The examples below use Bash, repository root as the working directory, `I`, `S` and `T` from the README, and a separate Python 3.10 environment with NumPy 1.26.4 for analysis. The Isaac installation supplies its Python and NumPy. The G1 additionally uses ONNX Runtime 1.22.0. The pinned velocity weights are fetched and checked by [prepare.py](prepare.py). For an offline run stage the file in `downloads/policy.onnx` and verify with `--offline`.

```bash
T=tasks/sea-of-thieves-bilge-watch
S=skills/game2sim/scripts
I="$ISAAC_ROOT/python.sh"
mkdir -p "$PWD/$T/recordings"
OUT=$(mktemp -d "$PWD/$T/recordings/measure.XXXXXXXX")
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --try nothing --seeds 15100
python "$T/audit.py" --pair "$T/results/states/lose-40000.npz" "$T/results/states/lose-inflow-40000.npz"
python "$T/sweep.py" --save "$OUT/sweep.json"
cmp "$OUT/sweep.json" "$T/results/sweep.json"
```

With no intervention, 30 + 0.54 × 11.11 stays below the rim and the next step at 11.112 s sinks the boat. A single win on the first Intel rerun took 62.8 s wall time on a shared Xeon Platinum 8358P. Startup and load vary. The table records measurement commit `0a757d1` and trial hash `e7568c8ef6`.

## Repeat every scored trial

```bash
mkdir -p "$OUT/first" "$OUT/second"
G2S_RECORD="$OUT/first" "$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay
G2S_RECORD="$OUT/second" "$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay
python "$T/evidence.py" "$OUT/first" "$OUT/second" --out "$OUT/checked"
python "$T/audit.py" "$OUT/first/"*.npz --output "$OUT/audit.json"
```

- The four conditions are `win`, `lose`, `lose_rule_off` and `shortcut`. The third executes the losing plan with only `inflow` disabled. It does not stop the mechanism or the 64 s clock.
- For each seed, [prefix checks](results/prefix.csv) compare motor requests and recorded physical state up to common times and check the mechanism at every shared step. The complete inflow-off path must also reproduce the other assignment's reference path. The leak gauges and water are expected to differ.
- [Repeat](results/repeat.json) contains two file digests for each of 64 trials. All matched on the Intel Xeon Platinum 8358P. [Portability](results/portability.csv) adds 64 identical archive digests and a separate chart run on an AMD EPYC 9354. Both were Linux x86-64, Isaac Sim 4.5.0 and CPU PhysX. The authors ran both hosts. This is not an independent lab replication. Some development jobs ended with a Kit process error. Only missing work was resumed. Keep errors and check complete row coverage before interpreting a run.
- A CPU-only launch with CUDA hidden may log an unavailable CUDA context. The task uses the CPU scene. A valid replay must still complete the checker, match the end records and produce readable physical samples. Live RGB and movie capture require an RTX device.

## Controls outside the score

The [experiment runner](experiments.py) expands each row below without filtering outcomes. Run one suite at a time or use `--part 1/4` through `--part 4/4` in separate processes with a common output folder. Collect after every part has exited cleanly. A fresh output folder prevents reuse of earlier states.

```bash
for suite in bench build guard alternatives dynamics reserve routes boundary portability
do
  "$I" "$PWD/$T/experiments.py" "$OUT" "$suite"
  python "$T/experiments.py" "$OUT" "$suite" --collect "$OUT/$suite.csv"
  python "$T/audit.py" "$OUT/$suite/"*.npz --output "$OUT/$suite-audit.json"
done
python "$T/audit.py" --bins "$OUT/bench" --csv "$OUT/bins.csv"
```

| Suite | Seeds and count | What to compare |
|---|---|---|
| [bench](results/bench.csv) | 15100–15107 · 48 | One board or bucket, short approaches, no action and a displaced catcher. These are station tests. The ordinary bucket retained nine balls on all eight trials. No short approach earned its intended event. The displaced bin retained none. [Bin check](results/bins.csv) |
| [build](results/build.csv) | 16000–16015 · 64 | Calibration with a 90 s limit for the reference, reversed choice and inflow-off runs. All three reference controllers finished before 59.025 s. Backtracking uses 64 s |
| [guard](results/guard.csv) | 16000–16015 · 32 | Coarse chart, idle and late checks, plus eight detours. These reuse development layouts |
| [alternatives](results/alternatives.csv) | 40000–40015 · 80 | Four other orders and the skipped patch with only the two-patch requirement waived. All 16 waived trials succeeded |
| [dynamics](results/dynamics.csv) | 40000–40015 · 64 | ±30% return loads and 1 ms integration. At 1 ms all 16 references succeeded and all 16 reversed choices failed. Lighter loads gave 14/16, heavier loads 16/16 |
| [reserve](results/reserve.csv) | 41000–41119 · 120 | The frozen reference on 60 additional pairs that swap inlet rates. 118 rescues. These layouts also appear in the route follow-up |
| [routes](results/routes.csv) | 41000–41119 · 240 | Run both fixed orders on both inlet assignments of every reserve layout. Report all outcomes, including any body strikes. The follow-up was chosen after seeing the original 16 seeds |
| [boundary](results/boundary.csv) | 41110–41111 · 4 | Repeat `BNBBBF` at 2 and 1 ms on the pair where the two mobile arms disagreed. A post hoc sensitivity test. Both 2 ms archives match the route panel bit for bit |
| [portability](results/portability.csv) | 40000–40015 and 16000 · 65 | Four conditions and a chart control. Run this suite on the second machine for a hardware comparison |

The 160 rows in [layouts](results/layouts.csv) scan geometry and reset parameters. They are not additional episodes. The published 16 seeds represent eight layouts with both inlet assignments. Treat each layout as one pair. The 60 reserve layouts extend geometry within the same generator.

G1 hit a fixture with its body on reserve seeds 41070 and 41119 at 32.708 s and 17.060 s. The measured body impulses were 0.1152 and 0.7900 N·s. The lighter fixtures also triggered body failures on 40003 and 40011. Two displaced-bin and two short-bucket attempts ended on a body strike. All four retained zero.

## What the recordings mean

[Motion](results/motion.csv) and [work](results/actions.csv) cover the 16 reference wins. Median travel was 13.99 m and median finish time was 52.120 s. Median time on one foot was 27.904 s. Each win has two plank contacts, four bucket contacts and six retreats. No other body contact contributed to these strokes. Across all 96 actions, the smallest measured retreat was 481.7 mm. The two velocity columns average the 120 ms before contact and 60–180 ms after contact. They are descriptive because commands can change between windows.

Positions and ball centres in playback are rounded to 0.2 mm. The code samples rack travel every step and logs the impulse-bearing links. Motion footage uses the recorded 25 Hz poses. A successful release can occur between rendered frames. The [water sweep](results/sweep.json) holds event times fixed and recomputes the integer balance at 541 allocations per pair. It includes hypothetical rates outside the generator and does not rerun physics. No claim of a unique optimal plan follows from that calculation.

## Rendering the same poses

The [camera client](demo.py) samples the head at reset and once every 50 control ticks. A separate Kit process renders the current state in RTX RaytracedLighting. The controller takes instrument readings and a chart rounded to 5 cm. It does not infer actions from the image. The [recorded client run](results/online.json) on 16000 ended at 58.256 s with 5.93040 units. Its [digest](results/online.sha256) matches the headless chart run. The [image](results/media/online.jpg) is a camera example. The numerical check makes no claim of pixel equality on different GPUs.

For the silent replay, use Isaac Sim 4.5 with RTX, Pillow, DejaVu Sans and FFmpeg with libx264. This run used an RTX 4090 with driver 570.133.07. Run in the shell above. Each insert uses its original frame index. The last image is held for two seconds. The submission copies are compressed for web playback. Compare event times and state records, not compressed video bytes.

```bash
STATE="$PWD/$T/results/states"
"$I" "$PWD/$T/capture.py" "$STATE/win-40000.npz" --out "$OUT/view" --movie --cameras player service head --samples 5
"$I" "$PWD/$T/capture.py" "$STATE/win-40000.npz" --out "$OUT/tips" --movie --inserts --cameras pour --samples 6
python "$T/movie.py" "$STATE/win-40000.npz" "$OUT/view/win-40000" "$OUT/win.mp4" --inserts "$OUT/tips/win-40000" --crf 19
```

For the loss, repeat the first and third commands with `lose-40000` and omit `--inserts`. After the supplementary suites, these pairs show an illegal hip strike and a displaced collector. The first uses the reference file and the light fixture on seed 40003. The second uses the same actor and disables ingress on both sides. The 0.69 m collector shift leaves the bucket mechanism active.

```bash
LITE="$OUT/dynamics/light-40003.npz"
"$I" "$PWD/$T/capture.py" "$STATE/win-40003.npz" "$LITE" --out "$OUT/flex" --movie --cameras side motor hand --samples 7 --window 29.10 34.46 --size 1152 648 --small 1008 567
python "$T/resistance.py" "$STATE/win-40003.npz" "$LITE" "$OUT/flex" "$OUT/contact.mp4"
"$I" "$PWD/$T/capture.py" "$OUT/bench/bail-15100.npz" "$OUT/bench/spill-15100.npz" --out "$OUT/catch" --movie --cameras spill service head pour glass --samples 6 --window 6 10.87
python "$T/catch_test.py" "$OUT/bench" "$OUT/catch" "$OUT/catch.mp4"
```

[compare.py](compare.py) accepts three recordings of one plan and three corresponding `capture.py --movie --cameras service head` folders in G1, Panda, Gen3 order. For the two synchronized examples use `build/backtrack-16011.npz` with `--plan BNBBBF` and `alternatives/detour-40005.npz` with `--plan BFNBBB`. It checks the initial scenes and the observed prefix of the order before aligning clips by simulation time.

## Deck contact in playback

[Probe](tests/ground_probe.py) · [Recorded bounds and input digest](results/ground.json)

At each recorded pose the probe takes the lowest vertex of the visible ankle and sole meshes on both feet. It also checks the support with the largest normal load in the 20 ms sample whenever that load reaches 100 N. Heights refer to the nominal deck plane at z = 0.

| Sample | Poses | Minimum mm | Median mm | Maximum mm |
|---|---:|---:|---:|---:|
| Lowest visible point | 22,270 | -6.52 | -0.41 | 1.59 |
| Most loaded support, ≥100 N | 22,233 | -4.59 | -0.41 | -0.31 |

Across 18 recordings, no sampled pose had every support more than 5 mm above the deck. Negative heights mean the display mesh crosses the deck. The deepest overlap occurred during lose-inflow-40000 at 20.76 s. The other foot carried the larger load then. The 38 samples below −5 mm count in the minimum. This visual check samples the recorded stream. Contact impulses come from the solver. It cannot establish continuous support between frames.

To recompute the table run `python tests/ground_probe.py` in this directory with Python 3.10, NumPy 1.26.4, SciPy 1.15.3 and usd-core 24.11. The two extreme rows list minimum height, height of the most loaded support, its load in N, seconds, file stem and zero-based frame number. Compare rounded heights. Hashes identify the USD mesh file and 18 archives.
