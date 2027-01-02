# Reproduction notes · Kinova Gen3

## The brief

Two robots must get the same loose wrench from the workshop to a hiding place in the cell block. One keeps the lookout busy while the other lifts the tool. The pair drives 3 m, exchanges the wrench three times and passes two empty-hand checks. A final release counts only when the cistern hides the tool from the aisle. [Proposal #167](https://github.com/primorLee/Game2Sim/issues/167).

## Measurements of the robot

The seven-axis arm uses the Menagerie force bounds of 105 Nm on the first four axes and 52 Nm on the remaining three. Continuous joints use a ±4π software window. The joint gains are tuned for position tracking. The controller lengthens large joint moves and Cartesian transfers. The flange carries the Panda parallel hand. A 360 g bin slides against 0.55 N of dry friction. The shutter weighs 65 g and needs 235 mm of travel with both jaws touching the handle for 30 ms. The wrench weighs 42 g. Its two grips are 52 mm wide and 240 mm apart. The handover centres are 618 mm horizontally from each base at 149 mm height. The clearance, lift and 120 ms overlap predicates read actual contacts and poses. The gripper opens to 80 mm. Servo timing is specified in [Robot variants](RULES.md#robot-variants). Each carriage moves along one straight 3 m track with two commanded 4.5 s segments. Peak reference speed is 0.5 m/s. Each uses a 28 kg moving platform, a 2,200 N actuator limit and a 15 mm station tolerance. No free walking or floor pickup is involved.

The command `python forces.py` samples the seed-zero plan at 500 Hz. Friction estimates are diagnostics from simulation. No physical payload rating is inferred. The contact distance is signed and includes solver compliance. The state archive samples at 20 Hz and cannot rule out contacts between frames.

```text
Sampled trajectory checks , 20 Hz plus the terminal frame
Verified 64 recordings and matching traces.
Contiguous four-finger contact samples in successes 12.0 13.0
Peak arm speed (rad/s) 0.6656107770476704
Minimum contact distance (mm) -0.7632218766957521
Least peak bin travel (mm) 232.99409917907286

Seed 0 probe at 500 Hz
Tool weight in N 0.41202000000000005
push bin steps 380 median and peak N 2.159813209610226 6.440996615618981
offer steps 1092 median and peak N 3.3880677379988877 3.3891971733679633
pull through steps 1084 median and peak N 3.349900951206645 3.362763313439015
offer through bars steps 2278 median and peak N 3.395732906570055 3.4054565130925285
extract from bars steps 2208 median and peak N 3.343356491915741 3.3592362483671687

Omitted operations (raw marks)
clear 1 incomplete plan
open_grille 2 incomplete plan
divert 1 lookout saw the pickup
travel 5 crossing outside the current zone

Passed 97 additional checks
OK (2, 9) 10 0.1  (action shape, display length, time after one step)
```

## Done

Simulation revision `60c094c216858e8615b43ac3d6836c0b953fbebd`, runner fingerprint `d4aa5bbf52`. A fresh archive replay reproduced all 64 formal trials. The installed environment used CPython 3.13.7 on Linux x86-64 and MuJoCo 3.3.7. The public records were checked against their event traces.

[Seed-zero win](results/traces/win-0-0.jsonl) · [Matched loss](results/traces/lose-0-0.jsonl) · [Extra controls](results/diagnostics.csv) · [100 layouts](results/layouts.csv)

The seed-zero win passes these milestones in simulator time. Repeated event names are shown at first occurrence.

`bin_clear` 2.41 s → `grille_open` 10.38 s → `lookout_diverted` 17.39 s → `sender_lift` 20.6 s → `presented` 25.72 s → `shared_grip` 29.19 s → `receiver_carry` 34.01 s → `first_clear` 43.2 s → `bars_grip` 53.5 s → `return_carry` 58.57 s → `inspection_started` 58.57 s → `second_clear` 60.76 s → `cell_grip` 76.04 s → `cell_carry` 81.11 s → `delivered` 84.78 s → `success` 84.78 s

For an independent check of this model’s 16 published wins, run from the task directory in the README environment. The checksum file covers all models. The filter selects only this folder’s winning records.

```bash
ROOT=https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay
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

Rendering needs Mesa EGL or a GPU EGL context and FFmpeg with libx264 on PATH. You can also set `FFMPEG` to the encoder path. [Complete replay](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/gen3/win.mp4).

## Failed, and why

Disabling only the workshop scanner lets the detector route win. Releasing on the sill fails under the normal handover requirement. The extra runs include the relaxed handover, each arm acting alone, a missed inspection and a deliberate entry into the occupied cell.

In development the Gen3 pair let the wrench sag on long carries. A higher KUKA posture was out of reach. The grip pads now resist torsion, and the lift stays inside the measured workspace. In an earlier Panda comparison the fork clipped a post on 7 of 16 scanner-off trials. Four short approach segments keep the fork clear without relaxing the detector.

## Open

Linear tracks constrain motion. B starts on the supply side. Hand targets replace conversation and pat-downs. A status light represents the guard search. The five sightlines approximate one observer. The workshop, checkpoint and cell are separate stations with a repeated divider design. The available sources establish the activity and ordering. Geometry, material parameters and timings are engineering choices. A visual policy and a hardware run remain untested.
