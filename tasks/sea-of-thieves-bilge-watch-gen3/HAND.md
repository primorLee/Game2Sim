# Same mobile arm, two end effectors

[Watch the paired excerpts](results/media/hand.mp4) · [Full table](results/dexterity.csv) · [Control runs](results/hand_controls.csv) · [Raw example](results/hand/paired-win-40000.npz)

The official entry uses a Franka Hand. The supplementary runs exchange it for a right Unitree Dex3-1 at the wrist of the same Kinova Gen3. The robot, level, seed, plan, time budget, decision rule and scoring code otherwise stay the same. The controller accounts for the changed tool. This tests a mechanical substitution and its calibration. There is no fourth embodiment or additional official score.

## What changed in the trial

The [build script](assets/build_dex3.py) imports the seven right-hand joints, masses, limits and inertia tensors. A custom adapter and three pad blocks bring the assembly to 0.796546 kg. A nominal tool centre 141.04 mm from the flange, the moving pad centres and the individual joint limits are specified in [hand.py](env/hand.py). Pad faces remain rigid. A convex approximation at the thumb knuckle overlaps the palm. PhysX excludes the single `right_hand_thumb_1_link`–palm pair. The external contacts are active. There are no welds to a task object.

The policy calls `grip(width)` or can command all seven angles through `fingers(positions)`. The first maps a 0–80 mm request to a coordinated closure. The encoder estimate differs by up to 1.92 mm near full closure in a 1 mm grid test. A zero request leaves a nominal 1.91 mm separation. The drive torque limits use nominal moment arms. The plotted loads come from the solver's impulses.

The paired controller turns the wrist by −π/2 and lowers the arm target by 36 mm, subject to a 73 mm lower bound. An early yaw-only setup caught on a peg. The paired command puts the index and middle fingers across the peg. Both fingers make contact and the thumb carries no fixture impulse. This comparison changes two settings at once. It cannot identify their individual effects.

Both the calibrated and the side-on command completed 12 of 12 probes. The median peak on one finger fell from 164.46 to 48.03 N. The median peak of total load averaged over 40 ms fell from 17.43 to 10.49 N. All twelve pairs had a lower single-finger peak after calibration.

There are two changed failures among the formal layouts. On seeds 40001 and 40004 the losing plan sinks with the parallel gripper (30 points). With the three-finger hand it survives until the bell with too much water (80 points). Both outcomes fail. The other 62 recorded verdicts and scores agree.

## Paired evidence

The 16 formal seeds run with each of the four conditions. The hand completed 16/16 reference runs, 0/16 losing runs, 16/16 with the tested rule disabled on the losing plan and 0/16 shortcuts. Median reference times were 52.846 s with the parallel gripper and 52.844 s with Dex3-1. Each alternate recording matched its independent same-host repeat byte for byte. Calibration uses a separate 12 pairs on seeds 16000–16011. No learning or model inference selects a motion.

The collector checks the reset against the seeded layout and rule mask, joins the original trial by its start identifier and checks both file digests. `peak_finger_N` is the largest magnitude sum at one finger over a 2 ms step divided by 0.002 s. `peak_40ms_N` is the maximum total impulse across the measured links in any 20 consecutive steps divided by 0.040 s. These are scalar contact loads. The measurements do not establish hardware limits. The hand traces use recorded contacts with the operating mechanisms.

## Reproduce

Use the [task setup](README.md). Set `T` to this folder, `I` to Isaac Sim 4.5's Python launcher and `OUT` to an empty absolute output directory. Each simulation invocation uses a new interpreter. Each matrix can be split with `--part i/n` over disjoint jobs before collection. On an interrupted launch, keep completed files and run outstanding jobs in a new folder or select the missing job with `--part i/64`.

```bash
for PASS in a b; do
  "$I" "$PWD/$T/dexterity.py" "$OUT/$PASS" --suite matrix
done
python "$T/dexterity.py" "$OUT/a" --compare "$OUT/b" --collect "$OUT/dexterity.csv"
"$I" "$PWD/$T/dexterity.py" "$OUT/control" --suite probe
python "$T/dexterity.py" "$OUT/control" --suite probe --collect "$OUT/hand_controls.csv"
```

The comparison uses two independent renders and the same simulation clock. Each cut identifies its time interval. The curves show a trailing 40 ms mean per finger. All excerpts play at 1×. To render the included pair, follow the RTX instructions in [NOTES.md](NOTES.md) with these arguments.

```bash
CAM=(--movie --cameras player service head --samples 5)
"$I" "$PWD/$T/capture.py" "$PWD/$T/results/states/win-40000.npz" --out "$OUT/rgb" "${CAM[@]}"
"$I" "$PWD/$T/capture.py" --dex3 "$PWD/$T/results/hand/paired-win-40000.npz" --out "$OUT/rgb" "${CAM[@]}"
python "$T/hand_movie.py" "$OUT/rgb/win-40000" "$OUT/rgb/paired-win-40000" "$OUT/hand.mp4"
```

## Rebuild the hand

The simulator reads the included model and render layer offline. To regenerate them in a development copy, use the [pinned Unitree source](https://github.com/unitreerobotics/unitree_ros/tree/247d4bb35c692b82bd83e39a9ef710d6747c9c53), NumPy, SciPy, fast-simplification and the USD Python bindings. Set `SRC` to the root of that source tree at commit `247d4bb35c692b82bd83e39a9ef710d6747c9c53`. The conversion reads only the right-hand STL files named in the URDF. The source notice travels with both derived files.

```bash
mkdir -p "$OUT/dex/meshes"
cp "$SRC/robots/g1_description/g1_29dof_with_hand_rev_1_0.urdf" "$OUT/dex/dex.urdf"
cp "$SRC/robots/g1_description/meshes"/right_hand_*.STL "$OUT/dex/meshes/"
cp "$SRC/LICENSE" "$OUT/dex/LICENSE"
python "$T/assets/build_dex3.py" "$OUT/dex"
```
