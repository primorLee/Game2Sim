# Examining the cold-storage task

## Reproduction

Use the variables and installation in [the quick start](README.md#run-it). Run from the repository root. The trial program uses Isaac's AppFramework with its own PhysX and tensor extensions. The renderer runs in SimulationApp. The online client and offline replay both use the same supplied geometry. A renderer never supplies body poses to the dynamics solver.

The recorded host used an AMD EPYC 9354. A fresh Kit process took about 11 wall seconds for seed 0 of `win` in a prepared installation with warm caches. That includes startup and excludes setup, rendering and encoding. The durations in the score table are simulated seconds. With `on_github` set to null a reviewer runs the full simulation manually. The rules and evidence tests run without Kit on plain Python 3.9 and 3.13.

```bash
OUT="$PWD/$T/recordings/check"
mkdir -p "$OUT"
G2S_RECORD="$OUT/official" "$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay
python "$T/audit.py" --all --folder "$OUT/official"
"$I" "$PWD/$T/play.py" win lose lose:ice_penalty shortcut --seed 0 --verbose
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --try shortcut --off full_load --seeds 0-15
"$I" "$PWD/$T/extras.py" run --folder "$OUT/extra"
python "$T/extras.py" summarize --folder "$OUT/extra" --csv "$OUT/robustness.csv"
"$I" "$PWD/$T/stress.py" --out "$OUT/stress" --start 100 --count 3
```

Use an empty output directory. The included [state files](results/states/) cover all 16 winning episodes and all three other seed-0 conditions plus a separate slip test. Run `python "$T/audit.py"` with NumPy 1.26.4 to verify the embedded official trials. The complete [manifest](results/audit.json) covers all 64 primary episodes. The audit checks event values, trajectory evidence, metrics and bytes. To write fresh hashes after the numerical checks, add `--write "$OUT/audit.json"`. The checks still compare with the trial table and events. On a different platform report discrepancies, including the first divergent seed. The upstream `--replay --endings` option checks only outcomes when diagnosing drift.

## Cameras and video

Use [demo.py](demo.py) as a complete client. Observation calls do not advance the simulation. The seed-0 online smoke test captured mast and wrist RGB at the same instant after homing, waited 0.1 s, read again and completed in 28.954 simulated seconds. That episode includes extra actions and is separate from the official trial. Players may react to each new observation. Treat arbitrary Python policies as trusted code or isolate them in a separate process. The callback provides no process isolation.

To rebuild a film, use Isaac's Python for capture and a separate environment with NumPy 1.26.4, Pillow 11.3.0, FFmpeg with libx264 and system DejaVu Sans and Mono for encoding. The camera scripts also use Pillow. Install it into the Isaac Python environment if absent. The included 1280×720 video samples measured states at 20 fps, with the terminal picture held for three seconds. The inset shows the wrist perspective. Frames are rendered from measured states after the run, without motion interpolation. Rendering and font rasterization can vary between machines.

```bash
LOG="$PWD/$T/results/states/win-0.npz"
"$I" "$PWD/$T/capture.py" "$LOG" --out "$OUT/frames" --movie --samples 4
python "$T/movie.py" "$LOG" "$OUT/frames/win-0" "$OUT/win.mp4" --crf 21
```

## What the controller can do

[Motion](env/skills.py) accepts Cartesian targets in metres in the base frame. The tool points down with its fingers opposing along world y. `move_to(xyz, speed=.48, stop_n=None)` uses a quintic path and a constrained inverse-kinematics branch. Its optional guard stops on summed fingertip force and reports residual error. Targets outside the permitted workspace or joint limits raise an error. `grip(width, force=6, duration=.32)` requests a gap of 0–80 mm, with a positive limit up to 10 N per finger. Zero width requests closure. `wait(seconds)` maintains the drive targets. The four proximal joints are limited to 87 N·m, the other three to 12 N·m. Self-collision is enabled.

A pick approaches, descends, closes and lifts. A place approaches, lowers, opens, retracts and waits for settling. A press closes the hand, descends slowly with a 3.4 N guard and retracts. Neither opening the jaws nor invoking a macro earns credit. The detector checks lift, support, movement, stroke and release independently. The scripts know the nominal rack and tray centres, but receive only the inventory panel and the same motion API. No item pose is written during an episode.

Use `numpy.load(path, allow_pickle=False)`. Multiply `step` and `sample_step` by 0.002 to obtain seconds. `links`, `joints`, `velocity`, `target`, `food`, `motion`, `touch`, `support`, `stroke` and the index into `commands` are sampled at 20 Hz and at detector events. Quaternions are xyzw. `samples` contains per-item xyz, upright cosine, speed, spin, three support forces and two fingertip forces at 100 Hz and switch checks. `button` stores stroke in metres and contact in N at 500 Hz, starting at the end of step one. `report` and `disabled` are JSON.

## Additional checks

- Run `python "$S/scan_layouts.py" "$T" --seeds 0-511` to regenerate [the layout scan](results/layouts.csv). It enumerates all ten choices of two salt positions. The tested layouts each have one viable pair at the watchdog time, with at least 0.1219 days to spare. This scan checks inventory and initial spacing. It makes no reachability claim. The 64 additional physical runs use the same generator.
- [Stress tests](results/stress.json) on seeds 100–102 separate acquisition and retention. At 6 N per finger the case remains near 165 mm. Starting at 0.10 N fails to lift. Reducing the limit to 0.06 N after a good lift makes the case drop to 34 mm even with target width zero. A 58 mm offset misses the button. Pressing correctly with an empty tray is rejected. The `nothing` policy reaches the 75 s limit.
- An early unguarded press bottomed out with a force spike. The final approach runs at 0.045 m/s with force feedback. The 16 wins show peak forces of 3.418–3.442 N, peak strokes of 9.035–9.094 mm and worst placement error of 3.94 mm. The [audit](audit.py) checks the switch trace and reconstructs the final assignment and game outcome.
- The reference agent has a fixed fixture and text inventory. This benchmark does not establish food recognition, transport of soft objects, grasping of arbitrary shapes or transfer to physical hardware. No independent original-game or external reviewer result is claimed.

## Independent contact probe

A second solver checks an isolated box, without driving the arm or changing task scores. Run the PhysX probe with Isaac and the Newton probe in a separate Python 3.10 environment with `newton==1.8.0` and `warp-lang==1.19.0`.

```bash
"$I" "$PWD/$T/tests/contact_probe.py" physx "$OUT/physx.json"
python "$T/tests/contact_probe.py" newton "$OUT/newton.json"
```

| Test at 2 ms | [PhysX TGS](results/physx.json) | [Newton XPBD](results/newton.json) |
|---|---:|---:|
| Fall over 100 ms | 50.031 mm | 50.031 mm |
| 20° incline, friction 0.2, travel in 0.5 s | 189.698 mm | 189.704 mm |
| 20° incline, friction 1.0, absolute creep in 0.5 s | 0.00012 mm | 1.788 mm |

Both solvers repeat each condition twice at 2 ms and 1 ms. Newton's high-friction creep falls to 0.893 mm at 1 ms. The low-friction analytical result is 188.943 mm. The discrepancy in static contact is a reason to retain separate reports. Only PhysX runs a scored episode.
