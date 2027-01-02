# Reproduction notes · Franka Emika Panda

## The brief

Soupception is a free-play achievement. One recipe creates a can, and the next must contain that same can. Both plans press the tap twice. Only one press schedule leaves the second pot full. [Proposal #162](https://github.com/primorLee/Game2Sim/issues/162) covers the scope. [RULES.md](RULES.md) separates the source mechanic from the benchmark choices.

## Measurements of the robot

The seven arm servos use the Menagerie limits of 87 Nm on joints 1–4 and 12 Nm on joints 5–7. The native Panda hand uses its coupled finger tendon. All food pieces and cans weigh 60 g each. They have a 34 mm grip width. The selector and burner are passive, with 64 mm and 1.24 rad of travel. Both fingers must touch each control beyond 55 mm or 1.04 rad for 30 ms. The tap needs over 6 mm of travel for 30 ms. The farthest crank waypoint is about 630 mm horizontally from the base. The pot is a fixed collider, and cooking exchanges the contents for a new rigid can. The gripper opens to 80 mm. Servo timing is specified in [Robot variants](RULES.md#robot-variants). Fixed bases require no navigation, turning clearance or floor pickups.

| Measurement | Seed-zero winning plan and layout constraints |
|---|---|
| Grip | Lowest median two-pad friction estimate over measured carries 2.192 N, compared with a maximum payload weight of 0.589 N (3.72×). |
| Push | The spring contributes 1.92 N at 6 mm travel (320 N/m), before gravity and damping. No base push. |
| Reach | 572.6 mm to the furthest part station. The pot pickup is 75 mm high. Approach at 178 mm. Table grasps at 45 mm. |
| Grip width | 34 mm grip width. Maximum width 40 mm. The fixed base never uses a doorway. |
| Speed | Peak sampled joint speed 1.526 rad/s during unloaded approach or retraction and 0.848 rad/s during transport. |
| Timing | Close for 0.55 s, lift for at least 1 s, place for at least 0.60 s, release over 0.45 s and press for at least 0.45 s. |

These measurements are from the working scene. They do not establish physical payload ratings. The command `python grip.py` samples the seed-zero win at 500 Hz. Friction estimates are Coulomb upper bounds from solved contact forces. Short reductions in grip force are possible. A median cannot guarantee a minimum. The saved 20 Hz states can miss faster motion.

```text
Franka Emika Panda
Task job-simulator-soupception
Simulation commit ed869085bb7dc8e8cad4231b0f93042bb530cff6
Runner fingerprint 67bea1f936

Verified 64 recordings and matching traces.
Peak joint speed (rad/s) 1.5902300997356207
Least peak switch travel (mm) 8.337734832698736
Deepest sampled contact (mm) -0.9810463525354862

Passed 33 additional checks

Omits one operation in the seed-zero plan. Each line gives the operation, remaining raw score and stop reason. All failed.
pull 2 release blocked above target
turn 3 release blocked above target
press 2 release blocked above target

Seed 0 force probe at 500 Hz
Item | steps | median weaker jaw N | median friction bound N | weight N | peak rad/s | min bound N | one-sided frames
tomato 525 0.8274 2.1916 0.5886 0.8484 0.2916 1
mushroom 525 0.8299 2.1935 0.5886 0.5167 0.291 1
soup 1200 0.8393 2.1949 0.5886 0.8173 2.0364 0
corn 525 0.8299 2.1916 0.5886 0.5851 0.2902 2
```

## Done

Simulator revision `ed869085bb7dc8e8cad4231b0f93042bb530cff6`, fingerprint `67bea1f936`. The replay compared every numeric result for all four conditions and all 16 seeds. It ran locally from a fresh export of the checked-in code and results on Linux x86-64, Python 3.13.7 and MuJoCo 3.3.7. The clock stops during policy computation. A seed-zero win took about 5.28 s wall time on a Ryzen 9 8945HX with other jobs running. Simulated time was 59.8 s.

[Seed-zero win](results/traces/win-0-0.jsonl) · [Matched loss](results/traces/lose-0-0.jsonl) · [Extra controls](results/diagnostics.csv) · [100 layouts](results/layouts.csv)

`pot_selected` 3.75 s → `heat_on` 9.47 s → `dispense` 14.1 s → `initial_fill` 14.1 s → `pot_tomato` 22.09 s → `pot_mushroom` 29.46 s → `heating` 29.46 s → `soup_made` 30.66 s → `can_removed` 36.17 s → `can_staged` 38.56 s → `dispense` 42.83 s → `refill` 42.83 s → `pot_corn` 50.99 s → `pot_soup` 58.6 s → `heating` 58.6 s → `nested_soup_made` 59.8 s → `success` 59.8 s.

For an independent check of this model’s 16 published wins, run from the task directory in the README environment. The checksum file covers all models. The filter selects only this folder’s winning records.

```bash
ROOT=https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/soupception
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

Rendering also needs Mesa EGL and FFmpeg with libx264 on PATH, or set `FFMPEG` to its absolute path. [Watch the complete recorded trial](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/soupception/panda/win.mp4). Playback switches to real time around key events. The final frame is held for 1.2 s. The model’s RGB views use the same MuJoCo scene. The player overlay is drawn separately.

## Failed, and why

With two early presses the second dose is wasted. Disabling water consumption lets the same plan win with 90 points, since there is no refill to score. A suspended can fails until containment is relaxed. `python omissions.py` removes one operation at a time from seed zero. The raw scores and stop reasons are above. `python diagnostics.py` repeats the extra controls. All official trials repeated locally.

An early crank alignment lost contact before heat came on. The first cook then failed and a later release was blocked. Changing the lever orientation made the end of travel reachable. A previous faucet crossed the carrying path. Its collision capsules now follow the lowered spout. The recipe is a discrete game event.

## Open

A sliding mode switch replaces appliance transformation. The pot stays visible. The educational food pieces are rigid and the reservoir is discrete. The input can becomes another sealed can via the recipe rule. No fluid or food deformation is claimed. The measured pass rates are for privileged scripts. Original game playback, real hardware, a learned policy, human verification and independent review are outstanding.
