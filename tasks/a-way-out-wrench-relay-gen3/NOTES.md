# Reproduction notes · Kinova Gen3

## The brief

The goal is to get one loose wrench past the workshop detector and two inspections. The partners pass it through the vent, back through the bars and into the unguarded cell before securing it. [Proposal #167](https://github.com/primorLee/Game2Sim/issues/167) describes the scope. [RULES.md](RULES.md) maps the source to the simulation.

## Measurements of the robot

The seven-axis arm uses the Menagerie force bounds of 105 Nm on the first four axes and 52 Nm on the remaining three. Continuous joints use a ±4π software window. The joint gains are tuned for position tracking. The controller lengthens large joint moves and Cartesian transfers. The flange carries the Panda parallel hand. A 360 g bin slides against 0.55 N of dry friction. The shutter weighs 65 g and needs 235 mm of travel with both jaws touching the handle for 30 ms. The wrench weighs 42 g. Its two grips are 52 mm wide and 240 mm apart. The handover centres are 618 mm horizontally from each base at 149 mm height. The clearance, lift and 120 ms overlap predicates read actual contacts and poses. The gripper opens to 80 mm. Servo timing is specified in [Robot variants](RULES.md#robot-variants). Fixed bases require no navigation, turning clearance or floor pickups.

| Measurement | Seed-zero winning plan and layout constraints |
|---|---|
| Grip | Lowest median two-pad friction estimate over measured carries 3.364 N, compared with a maximum payload weight of 0.412 N (8.16×). |
| Push | Bin normal force median 2.10 N, peak 6.38 N against 0.55 N of dry friction plus damping. |
| Reach | Handoff centres are 617.6 mm away, 149 mm high. Pickup and delivery targets are at 35 and 44 mm. |
| Grip width | 52 mm grips on a 400 mm tool. It passes the grille lengthwise. The fixed bases never use a doorway. |
| Speed | Peak sampled joint speed 0.666 rad/s during unloaded approach or retraction and 0.665 rad/s during transport. |
| Timing | Sender closes for 0.55 s. Receiver closes for 0.60 s on the first pass and 0.65 s on subsequent passes, places for at least 1 s and releases over 0.50 s. |

These measurements are from the working scene. They do not establish physical payload ratings. The command `python forces.py` samples the seed-zero win at 500 Hz. Friction estimates are Coulomb upper bounds from solved contact forces. Short reductions in grip force are possible. A median cannot guarantee a minimum. The saved 20 Hz states can miss faster motion.

```text
Kinova Gen3
Task a-way-out-wrench-relay-gen3
Simulation commit 18cac26c310f697e12a3d1d33ad8ed08e85d950d
Runner fingerprint b64c33039d

Verified 64 recordings and matching traces.
Contiguous four-finger contact samples in successes 11.0 13.0
Peak arm speed (rad/s) 0.665611006650362
Minimum contact distance (mm) -0.830332690384239
Least peak bin travel (mm) 232.9885766058109

Passed 97 additional checks

Omits one operation in the seed-zero plan. Each line gives the operation, remaining raw score and stop reason. All failed.
open_grille 2 incomplete plan

Seed 0 force probe at 500 Hz
Tool weight in N 0.41202000000000005
push bin steps 383 median and peak N 2.09913708378398 6.3762310768937684
offer steps 1092 median and peak N 3.4062550197446693 3.4118415216750124
pull through steps 1078 median and peak N 3.3637222833828804 3.3801639312165888
offer through bars steps 2278 median and peak N 3.4544124462882406 3.4790668783110967
extract from bars steps 2186 median and peak N 3.3789181858484163 3.3930598085877004
```

## Done

Simulator revision `18cac26c310f697e12a3d1d33ad8ed08e85d950d`, fingerprint `b64c33039d`. A clean checkout reproduced all numeric results for 16 seeds in four conditions on Linux x86-64 with Python 3.13.7 and MuJoCo 3.3.7. The clock pauses during policy computation. The first win ran in 7.63 s of wall time with other jobs on a Ryzen 9 8945HX. Simulated time was 69.48 s.

[Seed-zero win](results/traces/win-0-0.jsonl) · [Matched loss](results/traces/lose-0-0.jsonl) · [Extra controls](results/diagnostics.csv) · [100 layouts](results/layouts.csv)

`bin_clear` 2.41 s → `grille_open` 10.38 s → `shared_grip` 26.0 s → `receiver_carry` 30.81 s → `first_clear` 32.95 s → `bars_grip` 43.29 s → `return_carry` 48.3 s → `second_clear` 50.49 s → `cell_grip` 60.86 s → `cell_carry` 65.87 s → `delivered` 69.48 s → `success` 69.48 s.

For an independent check of this model’s 16 published wins, run from the task directory in the README environment. The checksum file covers all models. The filter selects only this folder’s winning records.

```bash
ROOT=https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/870b2901372f8bc4091604e40f9461de1d586ac3/v3/wrench-relay
MODEL=gen3
SAMPLE=$(mktemp -d)
mkdir -p "$SAMPLE/$MODEL/records"
curl -fsSL "$ROOT/SHA256SUMS" -o "$SAMPLE/SHA256SUMS"
for i in $(seq 0 15); do
  rel="$MODEL/records/win-$i.npz"
  curl -fsSL "$ROOT/$rel" -o "$SAMPLE/$rel" || exit 1
done
(cd "$SAMPLE" && grep "  $MODEL/records/win-" SHA256SUMS | sha256sum -c -)
python audit.py --archive "$SAMPLE/$MODEL/records"
MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python render.py "$SAMPLE/$MODEL/records/win-0.npz" "$SAMPLE/win.mp4"
```

Rendering also needs Mesa EGL and FFmpeg with libx264 on PATH, or set `FFMPEG` to its absolute path. [Watch the complete recorded trial](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/870b2901372f8bc4091604e40f9461de1d586ac3/v3/wrench-relay/gen3/win.mp4). Playback switches to real time around key events. The final frame is held for 1.2 s. The model’s RGB views use the same MuJoCo scene. The player overlay is drawn separately.

## Failed, and why

The scanner stops the wrong first pass. The sill shortcut fails at the first extraction with 25 points. Relaxing only the initial handover rule lets the pair finish with 91.67. Each single-arm control, a skipped inspection and an occupied cell all fail on all 16 layouts per model. `python omissions.py` removes one operation at a time from the first layout. The raw counts and failure reasons are above. `python diagnostics.py` repeats all extra trials. The official runs repeated locally.

Early trials lost the wrench on the third pass. Lowering the receiving fingers to account for sag and measuring drift before delivery fixed the winning path. The relaxed sill pickup still failed on four Panda layouts at 87 mm and on one at 83 mm. The final pickup uses 82.5 mm on all models. Correcting drift without a payload had also produced an unreachable iiwa target in negative controls. The correction now requires a B grip.

## Open

Two fixed stations and a shared divider represent three locations. Hand symbols stand in for pat-downs, coloured strips for cell occupancy and a tray for hiding the tool. Walking, distracting guards and throwing the wrench behind the toilet are omitted. Results use privileged baseline scripts. Original game playback, hardware trials, a learned policy and independent review remain open.
