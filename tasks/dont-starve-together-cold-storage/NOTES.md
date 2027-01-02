# Checking contact and allocation

## Reproduction

Begin with the Linux setup in [the README](README.md#run-it). One warm win including process launch took 26.35 wall seconds on the Xeon host. Concurrent work can affect this time. Use a fresh directory on a writable volume.

```bash
OUT="$PWD/$T/recordings/check"
mkdir -p "$OUT"
python "$S/scan_layouts.py" "$T" --seeds 0-159
G2S_RECORD="$OUT/first" "$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay
G2S_RECORD="$OUT/second" "$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay
python "$T/audit.py" --folder "$OUT/first" --all
python "$T/repeat.py" "$OUT/first" "$OUT/second"
"$I" "$PWD/$T/stress.py" --out "$OUT/stress" --start 100 --count 2
"$I" "$PWD/$T/extras.py" "$OUT/extra"
python "$T/extras.py" "$OUT/extra" --collect "$OUT/robustness.csv"
```

[Audit](results/audit.json) stores hashes for the 64 official recordings plus minima, medians and maxima across the wins. The smaller [shipped subset](results/states/) contains all 16 wins, the seed 12000 loss and matched control, and an independent slip recording. The default audit checks the 18 formal files. With `--all` it also reconstructs all plate assignments, recomputes the food clock and verifies equal physical measurements across all loss and rate-control pairs. The [repeat report](results/repeat.json) uses two passes on the same build and host. An exact digest is more restrictive than a matching verdict. Retain any discrepancies on another machine.

## Movement and evidence

[Motion](env/skills.py) uses a downward tool with opposing pads along y. `move_to(xyz, speed=.48, stop_n=None)` uses a quintic path with joint and Cartesian limits. Supply metres and m/s, with an optional summed fingertip guard in newtons. The controller checks inverse kinematics at waypoints. `grip(width, force=6, duration=.32)` requests 0–80 mm in metres with a force limit per finger up to 10 N. Zero width requests closure. `wait(seconds)` holds the joint targets. Joint torque caps from base to wrist are 87, 87, 87, 87, 12, 12, 12 N·m. Self-contact is enabled. The fixed gains, mounts and force thresholds are engineering assumptions.

The station and mount frames coincide. The seven joints follow gravity-compensated drive targets. The fixed flange and counter cannot tip.

A pick approaches the rack, descends, closes and lifts. A place approaches, lowers, opens, retracts and waits for settling. A press uses a 3.4 N guard and retracts. Opening requires opposing contact on the lid. The return pushes its handle with closed fingers and slows near the seat. The controller uses the public inventory, nominal cell centres and proprioception. Only the detector reads item positions and assigns events. The reference plan never snaps an object into place.

Each case weighs about 0.441 N. At a conservative assumed coefficient of 1.0, a static two-pad estimate with the 6 N limit gives 12 N of friction capacity before acceleration and torque effects. Contact is solved, so that estimate is only a bound. Pad, case, bench and lid coefficients are 1.1, 1.0, 0.64 and 0.92. The 20 g departure cap has a 400 N/m spring, 2 N·s/m damping, 52 mm diameter and 12 mm travel. The contact sensor sums norms of normal impulses divided by the physics step. The 32 mm handle and 38 mm cases fit between the same 80 mm open pads.

For `numpy.load(path, allow_pickle=False)`, multiply `step` and `sample_step` by `dt_s`. `links`, `joints`, `velocity`, `target`, `food`, `motion`, `touch`, `support`, `stroke`, score and action index are sampled at 20 Hz and key events. Quaternions are xyzw. `samples` contains per-item xyz, upright cosine, speed, spin, three support loads and two finger loads at 100 Hz and switch edges. At the physics rate `button` gives stroke and force and `rail` gives displacement, both pad loads and width. Row zero follows the first substep. Poses are in metres and loads in N. `commands`, `report` and `disabled` are JSON.

## Negative controls

- At normal force a lift holds. Starting at 0.10 N per finger fails. Lowering the limit to 0.06 N after acquisition drops a case without an opening request. See [stress results](results/stress.json), seeds 100 and 101.
- A 58 mm offset misses the switch. A central press without opening and a press after opening without resealing both fail. An idle arm reaches the 75 s watchdog.
- [Extra trials](results/robustness.csv) use seeds 13000–13119 for 120 new inventories, plus 16 swaps of percentages only, 16 omitted-load ablations and 32 repetitions of both allocation policies at a 1 ms step. The new inventories form 60 pairs. The 160 scanned layouts are a separate geometric and combinatorial check. The packed count tracks stable items and removes withdrawn credits. The revocations column counts each lost credit, even if an item settles again. Seed 13070 lost credit for meat at 33.110 s, 30 ms after first settling in cell 1 (zero-based). It qualified again at 33.300 s. Five items remained at departure.
- Early closing motions hit the guide hard. We now slow the final approach and check loaded travel separately in each direction. On a previous build a final score could appear one frame late if release coincided with periodic capture. The fix replaces that sample on the same tick. Across the three robots 12 of 192 previous endings were affected. Regeneration preserved every event log and table outcome. During concurrent batches Kit can abort with a thread-local storage error. We resumed unfinished entries on the original seed schedule. CPU mode can log graphics or CUDA initialization warnings.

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

## Floor and mounting plate

The Panda root is fixed to the world. Its flange plane is at z = 0 and the floor is at −775 mm. The 300 mm square foot, 224 mm square column and 300 mm square top plate touch face to face. [One set of dimensions](env/mount.py) drives both the static PhysX boxes and [the RTX support](dressing.py). The pedestal is independent of the table. Bolts, door, trim and vents are visual details. Neither anchor pull-out nor pedestal flex is modelled.

The [mesh check](results/mount.json) transforms the lowest 2 mm of the actual base mesh at the measured pose, compares the three rendered boxes with their collider dimensions and checks the floor under the centre. The shortest horizontal clearance to an edge is **35.91 mm**. It also checks the root throughout the 19 included recordings. Run in a Python environment with NumPy and USD Python bindings. `python -S -m unittest` exercises the saved bounds and rejects a 205 mm plate and a 1 mm gap.

```bash
python "$T/tests/mount_probe.py" > "$OUT/mount.json"
diff -u "$T/results/mount.json" "$OUT/mount.json"
```

## Cameras and film

Both [live interaction](demo.py) and [replay](capture.py) use the same Isaac RTX cameras, materials and poses in a separate display stage. Live observation was tested on seed 12000 with a 0.10 s extra wait. The run completed in 45.966 simulated seconds. The online callback is ordinary Python without process isolation. The main films open on the floor mount and cut between a bench view and an inventory view with wrist inset at 20 fps, 1280×720. Each cut uses the same recorded clock. The encoder holds the last state three seconds. Use Pillow in the simulator and NumPy, Pillow, system DejaVu fonts and FFmpeg with libx264 for the encoder.

```bash
for TAKE in win-12000 lose-12000 slip-100; do
  LOG="$PWD/$T/results/states/$TAKE.npz"
  "$I" "$PWD/$T/capture.py" "$LOG" --out "$OUT/frames" --movie --samples 3 --cameras wide bench player wrist
  python "$T/movie.py" "$LOG" "$OUT/frames/$TAKE" "$OUT/$TAKE.mp4" --crf 23
done
```

Press and slip are distinct tests. The food cases, switch and lid are rigid. Only the assembly pose is recorded for the lid. There is no wear, spoilage chemistry or refrigeration model.
