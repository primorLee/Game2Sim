# Reproduction notes · Kinova Gen3

## The brief

Five camp lamps must stay on across dusk. The pack can sit on either of two grids. Only the red lead feeds the sockets. The choice is invisible in the initial daylight result. [Proposal #160](https://github.com/primorLee/Game2Sim/issues/160) covers the scope. [RULES.md](RULES.md) separates the source mechanic from the benchmark choices.

## Measurements of the robot

The seven-axis arm uses the Menagerie force bounds of 105 Nm on the first four axes and 52 Nm on the remaining three. Continuous joints use a ±4π software window. The joint gains are tuned for position tracking. The controller lengthens large joint moves and Cartesian transfers. The flange carries the Panda parallel hand. The 100 g battery is the heaviest load. Each 60 g bulb and the pack have a 34 mm grip width. The sockets require 150 ms of released, supported contact. A 64 mm rail and 1.24 rad crank require bilateral jaw contact for 30 ms beyond 55 mm and 1.04 rad respectively. The switch needs 6 mm of travel for 30 ms. The most distant crank waypoint is about 643 mm horizontally from the base. The gripper opens to 80 mm. Servo timing is specified in [Robot variants](RULES.md#robot-variants). Fixed bases require no navigation, turning clearance or floor pickups.

| Measurement | Seed-zero winning plan and layout constraints |
|---|---|
| Grip | Lowest median two-pad friction estimate over measured carries 2.204 N, compared with a maximum payload weight of 0.981 N (2.25×). |
| Push | The spring contributes 1.92 N at 6 mm travel (320 N/m), before gravity and damping. No base push. |
| Reach | 590.1 mm to the furthest part station. Approach at 178 mm. Table grasps at 45 mm. |
| Grip width | 34 mm grip width. Maximum width 64 mm. The fixed base never uses a doorway. |
| Speed | Peak sampled joint speed 0.666 rad/s during unloaded approach or retraction and 0.666 rad/s during transport. |
| Timing | Close for 0.55 s, lift for at least 1 s, place for at least 0.60 s, release over 0.45 s and press for at least 0.45 s. |

These measurements are from the working scene. They do not establish physical payload ratings. The command `python grip.py` samples the seed-zero win at 500 Hz. Friction estimates are Coulomb upper bounds from solved contact forces. Short reductions in grip force are possible. A median cannot guarantee a minimum. The saved 20 Hz states can miss faster motion.

```text
Kinova Gen3
Task sons-of-the-forest-night-power-gen3
Simulation commit 1bf065a31a96c93fd76aa99f7dd0b989625ecad0
Runner fingerprint 7914f8a6c2

Verified 64 recordings and matching traces.
Peak joint speed (rad/s) 0.6664663455830283
Least peak switch travel (mm) 8.352125145287715
Deepest sampled contact (mm) -0.9754823986440897

Passed 33 additional checks

Omits one operation in the seed-zero plan. Each line gives the operation, remaining raw score and stop reason. All failed.
pull 0 open circuit at the plug or isolator
turn 0 open circuit at the plug or isolator
press 0 incomplete plan

Seed 0 force probe at 500 Hz
Item | steps | median weaker jaw N | median friction bound N | weight N | peak rad/s | min bound N | one-sided frames
battery 2142 0.8418 2.2051 0.981 0.6663 2.1866 0
bulb1 557 0.8364 2.2039 0.5886 0.6598 2.1698 0
bulb2 581 0.8375 2.2042 0.5886 0.6612 2.1865 0
bulb3 589 0.8377 2.2042 0.5886 0.6614 2.1726 0
bulb4 616 0.8382 2.2045 0.5886 0.6611 2.1933 0
bulb5 572 0.8369 2.204 0.5886 0.66 2.1901 0
```

## Done

Simulator revision `1bf065a31a96c93fd76aa99f7dd0b989625ecad0`, fingerprint `7914f8a6c2`. The replay compared every numeric result for all four conditions and all 16 seeds. It ran locally from a fresh export of the checked-in code and results on Linux x86-64, Python 3.13.7 and MuJoCo 3.3.7. The clock stops during policy computation. A seed-zero win took about 7.16 s wall time on a Ryzen 9 8945HX with other jobs running. Simulated time was 79.28 s.

[Seed-zero win](results/traces/win-0-0.jsonl) · [Matched loss](results/traces/lose-0-0.jsonl) · [Extra controls](results/diagnostics.csv) · [100 layouts](results/layouts.csv)

`lead_connected` 4.53 s → `battery_connection` 16.68 s → `socket_seated` 27.26 s → `socket_seated` 35.95 s → `socket_seated` 44.59 s → `socket_seated` 53.07 s → `socket_seated` 61.02 s → `isolator_closed` 66.34 s → `switch_closed` 71.28 s → `sunset` 74.28 s → `success` 79.28 s.

For an independent check of this model’s 16 published wins, run from the task directory in the README environment. The checksum file covers all models. The filter selects only this folder’s winning records.

```bash
ROOT=https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/night-power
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

Rendering also needs Mesa EGL and FFmpeg with libx264 on PATH, or set `FFMPEG` to its absolute path. [Watch the complete recorded trial](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/night-power/gen3/win.mp4). Playback switches to real time around key events. The final frame is held for 1.2 s. The model’s RGB views use the same MuJoCo scene. The player overlay is drawn separately.

## Failed, and why

Dusk exposes a wiring error. Fitting storage to the spare circuit leaves five lit lamps before sunset and zero afterwards. Keeping solar output on makes that same plan win. A pack beside the pad fails until the terminal test is relaxed. `python omissions.py` removes one operation at a time from seed zero. The raw scores and stop reasons are above. `python diagnostics.py` repeats the extra controls. All official trials repeated locally.

An early control lost a finger on the curved crank path. Changing the start angle kept the final arc accessible. A lightly damped iiwa wrist let the battery tilt into the dock rim. Joint armature and damping fixed that instability. Earlier pilots exposed mesh seams, a cached bright sky after sunset and low grip margin with a 130 g battery. The current pack weighs 100 g.

## Open

A compact terminal board stands in for a wired camp structure. The lamp bases sit in shallow rectangular collars. No flexible wire is grasped. Load limits, gradual discharge, panel placement and foraging remain outside this test. The measured pass rates are for privileged scripts. Original game playback, real hardware, a learned policy, human verification and independent review are outstanding.
