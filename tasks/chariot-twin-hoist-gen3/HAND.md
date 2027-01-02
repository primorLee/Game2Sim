# The same arm wins on different layouts with different hands

[Two reversals, 13.7 s](results/media/hand.mp4) · [Dex3-1 runs](results/hand.csv) · [Franka Hand runs](results/hand_parallel.csv) · [Thumb probe](results/thumb.csv)

Two Kinova Gen3 arms carry one suspended cart. Each receives the same nominal tool path and speed program in both configurations. The paired rigs carry either two Franka Hands or two right Unitree Dex3-1 hands. Both are joint-driven. The fixtures, tool centre offsets, contact geometries, mass, inertia and actuator limits change with the tool. This comparison measures the whole assembly. Finger count alone has no isolated causal interpretation.

## A result hidden by the average

| Input to the drive | Two-finger hand | Three-finger hand |
|---|---|---|
| Original acceleration profile without the delayed copies | 4/16, seeds 52004, 52005, 52010, 52011 | 4/16, seeds 52002, 52003, 52006, 52007 |
| Three time-shifted references | 16/16 | 16/16 |

The unfiltered success sets have zero overlap. Both tools lose on the remaining eight starts. There are **eight** paired layouts, each repeated with the left and right line lengths exchanged. Do not interpret sixteen starts as independent samples. The two video examples were selected after measuring the full matrix to show both directions of the effect.

| Layout | Tool | A best hold | B best hold | A swing RMS | B swing RMS | Final outcome |
|---|---|---:|---:|---:|---:|---|
| 52002 | Franka | 266 ms | 228 ms | 23.79 mm | 29.70 mm | Script ended without docking |
| 52002 | Dex3-1 | 600 ms | 600 ms | 7.15 mm | 10.46 mm | 7/7 |
| 52004 | Franka | 600 ms | 600 ms | 2.83 mm | 8.26 mm | 7/7 |
| 52004 | Dex3-1 | 380 ms | 136 ms | 18.33 mm | 36.43 mm | Script ended without docking |

Timing is continuous and stops increasing at 600 ms. RMS is the root mean square displacement along the lane of the cart centre relative to the handle midpoint, sampled when that midpoint is within 6 mm of a station. It is a motion diagnostic. The gate tests the absolute centre and both axle ends. Across 32 station visits, the median RMS drops from 21.95 to 1.32 mm for the parallel hand and from 25.10 to 1.62 mm for Dex3-1.

## Control

[Pair.drive](env/skills.py) blends references at 0, 0.50 and 1.00 s with weights 1/4, 1/2 and 1/4. A simple pendulum with a 245 mm line has a period near one second. The two-line system has more modes. This fixed timing is a useful design guess, tested on actual motion. The command acts on the rolling motors only. Blending adds one second per travel segment, about three seconds per complete script, and changes the acceleration history. The dwell request after a stop stays at 2.94 s. Win rates cannot isolate damping from the extra travel time.

[Hand mapping](env/hand.py) accepts a nominal aperture between 0 and 80 mm or seven commanded angles in thumb, middle, index order. The position controller compensates for flange-to-tool offset and the varying pad projection when fingers curl. A value of 8 for effort specifies the nominal force used to set torque limits. Recorded forces come from the contact solver.

## Why an open thumb command still worked

At 4.10 s on 52000 the reference put the handle 0.2 mm along the measured wrist-relative axis. With the right thumb commanded open, the other two fingers moved the loose handle to −20.0 mm. It still pressed the thumb with a measured 4.617 N over that recording interval. At 1 rad of thumb rotation it also maintained contact. Both interventions delivered on 52000 and 52001. Neither establishes a grasp without opposition. Leaving the entire right hand open dropped the cart on both starts. See [the probe](thumb_probe.py) and [the stress results](results/stress.csv).

## Repeat

Use the [run setup](NOTES.md) and a disposable copy when refreshing CSVs. Keep both tool configurations in separate processes. The formal Dex3-1 baseline is the win condition in [trials.csv](results/trials.csv).

~~~bash
"$I" "$T/experiments.py" hand --out "$OUT"
"$I" "$T/experiments.py" hand --parallel-hand --out "$OUT"
"$I" "$T/experiments.py" hand --out "$OUT" --merge
"$I" "$T/experiments.py" hand --parallel-hand --out "$OUT" --merge
mkdir -p "$T/results/thumb"
cp "$OUT/hand"/open_thumb-5200[01].npz "$T/results/thumb/"
"$I" "$T/thumb_probe.py" --out "$T/results/thumb"
"$I" "$T/thumb_probe.py" --summary
~~~

To remake the comparison from the four supplied archives, the following full camera passes also render unused frames. The editor joins two time windows from each layout. Each panel shows the simulation clock for the selected window.

~~~bash
for seed in 52002 52004; do
  for tool in parallel dex; do
    key=g
    if [ "$tool" = dex ]; then key=d; fi
    "$I" "$T/capture.py" "$T/results/$tool/unfiltered-$seed.npz" \
      --out "$OUT/joint$key$seed" --cameras detail player --size 960 540 --samples 5
  done
done
python3 "$T/hand_movie.py" "$T/results/parallel" "$T/results/dex" "$OUT" "$OUT/hand.mp4"
~~~
