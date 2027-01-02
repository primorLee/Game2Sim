# Reproduction notes · Franka Emika Panda

## The brief

Make a can of soup, set it aside, refill the empty pot and cook the first can into a second one. Each refill takes two operations. Press the tap with the pitcher underneath, then guide the full pitcher along its rack until it tips into the pot. Returning the first can alone is also a valid recipe. [Proposal #162](https://github.com/primorLee/Game2Sim/issues/162).

## Measurements of the robot

The seven arm servos use the Menagerie limits of 87 Nm on joints 1–4 and 12 Nm on joints 5–7. The native Panda hand uses its coupled finger tendon. All food pieces and cans weigh 60 g each. They have a 34 mm grip width. The selector and burner are passive, with 64 mm and 1.24 rad of travel. Both fingers must touch each control beyond 55 mm or 1.04 rad for 30 ms. The tap needs over 6 mm of travel for 30 ms. The farthest crank waypoint is about 630 mm horizontally from the base. The pot is a fixed collider, and cooking exchanges the contents for a new rigid can. The gripper opens to 80 mm. Servo timing is specified in [Robot variants](RULES.md#robot-variants). Fixed bases require no navigation, turning clearance or floor pickups. The tap also requires the empty carrier position within 9 mm of home. A pour requires both fingers beyond 122 mm travel and 1.40 rad tilt for three consecutive 100 Hz samples.

The command `python grip.py` samples the seed-zero plan at 500 Hz. Friction estimates are diagnostics from simulation. No physical payload rating is inferred. The contact distance is signed and includes solver compliance. The state archive samples at 20 Hz and cannot rule out contacts between frames.

```text
Sampled trajectory checks , 20 Hz plus the terminal frame
Verified 64 recordings and matching traces.
Peak joint speed (rad/s) 1.59012518128341
Least peak switch travel (mm) 8.337734832698734
Deepest sampled contact (mm) -0.9810463525354862

Seed 0 probe at 500 Hz
Item | steps | median weaker jaw N | median friction bound N | weight N | peak rad/s | min bound N | one-sided frames
tomato 525 0.8274 2.1916 0.5886 0.8484 0.2916 1
mushroom 525 0.8299 2.1935 0.5886 0.5167 0.291 1
soup 1200 0.8392 2.1949 0.5886 0.8173 0.2563 1
corn 525 0.8299 2.1916 0.5886 0.5851 0.2902 2

Omitted operations (raw marks)
pull 2 release blocked above target
turn 3 release blocked above target
press 2 release blocked above target

Passed 49 additional checks
OK (8,) 13 0.1  (action shape, display length, time after one step)
```

## Done

Simulation revision `9199ad09a5ebadba1c85ee3efc0c2954d0d07b00`, runner fingerprint `c7a7e8ef32`. A fresh archive replay reproduced all 64 formal trials. The installed environment used CPython 3.13.7 on Linux x86-64 and MuJoCo 3.3.7. The public records were checked against their event traces.

[Seed-zero win](results/traces/win-0-0.jsonl) · [Matched loss](results/traces/lose-0-0.jsonl) · [Extra controls](results/diagnostics.csv) · [100 layouts](results/layouts.csv)

The seed-zero win passes these milestones in simulator time. Repeated event names are shown at first occurrence.

`pot_selected` 3.75 s → `heat_on` 9.47 s → `pitcher_filled` 14.1 s → `dispense` 20.54 s → `initial_fill` 20.54 s → `pot_tomato` 31.64 s → `pot_mushroom` 39.01 s → `heating` 39.01 s → `soup_made` 40.21 s → `can_removed` 45.72 s → `can_staged` 48.25 s → `refill` 61.01 s → `pot_corn` 72.1 s → `pot_soup` 79.72 s → `nested_soup_made` 80.92 s → `success` 80.92 s

For an independent check of this model’s 16 published wins, run from the task directory in the README environment. The checksum file covers all models. The filter selects only this folder’s winning records.

```bash
ROOT=https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception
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

Rendering needs Mesa EGL or a GPU EGL context and FFmpeg with libx264 on PATH. You can also set `FFMPEG` to the encoder path. [Complete replay](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/panda/win.mp4).

## Failed, and why

The same two pours made too early leave the second batch dry. Turning off water consumption rescues that plan. The suspended can fails unless containment is relaxed. Extra runs cover the recovered can alone and an idle timeout.

In the first can-only test, Panda missed the can on four layouts and Gen3 on three. The open hand caught the tap on the path from the pitcher to the plate. A separate contact audit found brushes on ordinary routes as well. The revised path moves inboard before crossing the counter. The water and recipe rules are unchanged by this path fix.

## Open

The stove stays visible when changing modes. A rack guides the pitcher. Rigid toy food and cans stand in for ingredients. Cooking replaces the consumed objects at the recipe event. The dose uses seven ballistic samples at the lower lip and a catch test at the pot rim. A boil or stream is a visual cue. There is no fluid mass, slosh or thermal solver. A plate-edge graze no longer counts as staging. The can must stay upright, released and supported within the plate for 150 ms. The available sources establish the activity and ordering. Geometry, material parameters and timings are engineering choices. A visual policy and a hardware run remain untested.
