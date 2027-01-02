# Reproduction notes · Franka Emika Panda

## The brief

The workshop exchange starts with a partner on each side of the divider. A handoff and a drop on the sill can produce the same final pose. Only the first contains a period of simultaneous support. [Proposal #167](https://github.com/primorLee/Game2Sim/issues/167) covers the scope. [RULES.md](RULES.md) separates the source mechanic from the benchmark choices.

## Measurements of the robot

The seven arm servos use the Menagerie limits of 87 Nm on joints 1–4 and 12 Nm on joints 5–7. The native Panda hand uses its coupled finger tendon. A 360 g bin slides against 0.55 N of dry friction. The shutter weighs 65 g and needs 235 mm of travel with both jaws touching the handle for 30 ms. The wrench weighs 42 g. Its two grips are 52 mm wide and 240 mm apart. The handover centres are 618 mm horizontally from each base at 149 mm height. The clearance, lift and 120 ms overlap predicates read actual contacts and poses. The gripper opens to 80 mm. Servo timing is specified in [Robot variants](RULES.md#robot-variants). Fixed bases require no navigation, turning clearance or floor pickups.

| Measurement | Seed-zero winning plan and layout constraints |
|---|---|
| Grip | Lowest median two-pad friction estimate over measured carries 3.353 N, compared with a maximum payload weight of 0.412 N (8.14×). |
| Push | Bin normal force median 2.07 N, peak 9.46 N against 0.55 N of dry friction plus damping. |
| Reach | Handoff centres are 617.6 mm away, 149 mm high. Pickup and delivery targets are at 35 and 44 mm. |
| Grip width | 52 mm grips on a 400 mm tool. It passes the grille lengthwise. The fixed bases never use a doorway. |
| Speed | Peak sampled joint speed 0.931 rad/s during unloaded approach or retraction and 0.915 rad/s during transport. |
| Timing | Sender closes for 0.55 s. Receiver closes for 0.60 s, places for at least 1 s and releases over 0.50 s. |

These measurements are from the working scene. They do not establish physical payload ratings. The command `python forces.py` samples the seed-zero win at 500 Hz. Friction estimates are Coulomb upper bounds from solved contact forces. Short reductions in grip force are possible. A median cannot guarantee a minimum. The saved 20 Hz states can miss faster motion.

```text
Franka Emika Panda
Task a-way-out-wrench-relay
Simulation commit e47d2b821a01cc25eccb1b059f142879d9467b9f
Runner fingerprint f808288828

Verified 64 recordings and matching traces.
Contiguous four-finger contact samples in successes 11.0 11.0
Peak arm speed (rad/s) 0.9313164353322134
Minimum contact distance (mm) -0.5299379117786884
Least peak bin travel (mm) 231.5687394643751

Passed 65 additional checks

Omits one operation in the seed-zero plan. Each line gives the operation, remaining raw score and stop reason. All failed.
open_grille 2 incomplete plan

Seed 0 force probe at 500 Hz
Tool weight in N 0.41202000000000005
push bin steps 373 median and peak N 2.0651624158517663 9.455446873218662
offer steps 699 median and peak N 3.4104483041155436 3.4219070409796775
pull through steps 699 median and peak N 3.352660799202349 3.371650329976172
```

## Done

Simulator revision `e47d2b821a01cc25eccb1b059f142879d9467b9f`, fingerprint `f808288828`. The replay compared every numeric result for all four conditions and all 16 seeds. It ran locally from a fresh export of the checked-in code and results on Linux x86-64, Python 3.13.7 and MuJoCo 3.3.7. The clock stops during policy computation. A seed-zero win took about 2.8 s wall time on a Ryzen 9 8945HX with other jobs running. Simulated time was 30.54 s.

[Seed-zero win](results/traces/win-0-0.jsonl) · [Matched loss](results/traces/lose-0-0.jsonl) · [Extra controls](results/diagnostics.csv) · [100 layouts](results/layouts.csv)

`bin_clear` 2.44 s → `grille_open` 10.2 s → `sender_lift` 17.53 s → `presented` 20.47 s → `shared_grip` 23.46 s → `receiver_carry` 27.29 s → `delivered` 30.54 s → `success` 30.54 s.

For an independent check of this model’s 16 published wins, run from the task directory in the README environment. The checksum file covers all models. The filter selects only this folder’s winning records.

```bash
ROOT=https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/wrench-relay
MODEL=panda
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

Rendering also needs Mesa EGL and FFmpeg with libx264 on PATH, or set `FFMPEG` to its absolute path. [Watch the complete recorded trial](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/wrench-relay/panda/win.mp4). Playback switches to real time around key events. The final frame is held for 1.2 s. The model’s RGB views use the same MuJoCo scene. The player overlay is drawn separately.

## Failed, and why

With the scanner active the yellow route fails. Removing just the alarm lets the same trajectory complete. A sequential pickup reaches the tray but fails the shared-grip rule. Disabling that rule alone lets the shortcut complete. Each single-arm control fails 16/16. `python omissions.py` removes one operation at a time from seed zero. The raw scores and stop reasons are above. `python diagnostics.py` repeats the extra controls. All official trials repeated locally.

An early vertical grille blocked the sender’s palm and could slip into the handoff path. A horizontal shutter parks outside the aperture. A short settling interval caused the iiwa to release the handle before the two-jaw dwell. The controller now waits before letting go. Earlier pilots also exposed sill and lintel collisions. The resting shortcut still fails even after reaching the correct tray.

## Open

The two stations replace locomotion and guards. An amber aperture stands in for the metal detector. A side-sliding grille replaces kicking the vent open. The padded wrench and precise overlap threshold are benchmark choices. The measured pass rates are for privileged scripts. Original game playback, real hardware, a learned policy, human verification and independent review are outstanding.
