# Reproduction notes · Kinova Gen3

## The brief

Make a can of soup, set it aside, refill the empty pot and cook the first can into a second one. Each refill takes two operations. Press the tap with the pitcher underneath, then guide the full pitcher along its rack until it tips into the pot. Returning the first can alone is also a valid recipe. [Proposal #162](https://github.com/primorLee/Game2Sim/issues/162).

## Measurements of the robot

The seven-axis arm uses the Menagerie force bounds of 105 Nm on the first four axes and 52 Nm on the remaining three. Continuous joints use a ±4π software window. The joint gains are tuned for position tracking. The controller lengthens large joint moves and Cartesian transfers. The flange carries the Panda parallel hand. All food pieces and cans weigh 60 g each. They have a 34 mm grip width. The selector and burner are passive, with 64 mm and 1.24 rad of travel. Both fingers must touch each control beyond 55 mm or 1.04 rad for 30 ms. The tap needs over 6 mm of travel for 30 ms. The farthest crank waypoint is about 630 mm horizontally from the base. The pot is a fixed collider, and cooking exchanges the contents for a new rigid can. The gripper opens to 80 mm. Servo timing is specified in [Robot variants](RULES.md#robot-variants). Fixed bases require no navigation, turning clearance or floor pickups. The tap also requires the empty carrier position within 9 mm of home. A pour requires both fingers beyond 122 mm travel and 1.40 rad tilt for three consecutive 100 Hz samples.

The command `python grip.py` samples the seed-zero plan at 500 Hz. Friction estimates are diagnostics from simulation. No physical payload rating is inferred. The contact distance is signed and includes solver compliance. The state archive samples at 20 Hz and cannot rule out contacts between frames.

```text
Sampled trajectory checks , 20 Hz plus the terminal frame
Verified 64 recordings and matching traces.
Peak joint speed (rad/s) 0.6661133487860907
Least peak switch travel (mm) 8.369293081306502
Deepest sampled contact (mm) -0.9695197222754359

Seed 0 probe at 500 Hz
Item | steps | median weaker jaw N | median friction bound N | weight N | peak rad/s | min bound N | one-sided frames
tomato 896 0.841 2.203 0.5886 0.664 2.1992 0
mushroom 600 0.8359 2.2028 0.5886 0.661 2.1904 0
soup 1259 0.8398 2.1968 0.5886 0.6621 2.1747 0
corn 525 0.834 2.2032 0.5886 0.6236 0.2843 1

Omitted operations (raw marks)
pull 2 release blocked above target
turn 3 release blocked above target
press 2 release blocked above target

Passed 49 additional checks
OK (8,) 13 0.1  (action shape, display length, time after one step)
```

## Done

Simulation revision `9199ad09a5ebadba1c85ee3efc0c2954d0d07b00`, runner fingerprint `e1a9d9b4d5`. A fresh archive replay reproduced all 64 formal trials. The installed environment used CPython 3.13.7 on Linux x86-64 and MuJoCo 3.3.7. The public records were checked against their event traces.

[Seed-zero win](results/traces/win-0-0.jsonl) · [Matched loss](results/traces/lose-0-0.jsonl) · [Extra controls](results/diagnostics.csv) · [100 layouts](results/layouts.csv)

The seed-zero win passes these milestones in simulator time. Repeated event names are shown at first occurrence.

`pot_selected` 3.7 s → `heat_on` 10.35 s → `pitcher_filled` 15.67 s → `dispense` 22.42 s → `initial_fill` 22.42 s → `pot_tomato` 36.75 s → `pot_mushroom` 45.57 s → `heating` 45.57 s → `soup_made` 46.77 s → `can_removed` 52.25 s → `can_staged` 54.84 s → `refill` 68.38 s → `pot_corn` 81.76 s → `pot_soup` 90.34 s → `nested_soup_made` 91.54 s → `success` 91.54 s

For an independent check of this model’s 16 published wins, run from the task directory in the README environment. The checksum file covers all models. The filter selects only this folder’s winning records.

```bash
ROOT=https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception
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

Rendering needs Mesa EGL or a GPU EGL context and FFmpeg with libx264 on PATH. You can also set `FFMPEG` to the encoder path. [Complete replay](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/gen3/win.mp4).

## Failed, and why

The same two pours made too early leave the second batch dry. Turning off water consumption rescues that plan. The suspended can fails unless containment is relaxed. Extra runs cover the recovered can alone and an idle timeout.

In the first can-only test, Panda missed the can on four layouts and Gen3 on three. The open hand caught the tap on the path from the pitcher to the plate. A separate contact audit found brushes on ordinary routes as well. The revised path moves inboard before crossing the counter. The water and recipe rules are unchanged by this path fix.

## Open

The stove stays visible when changing modes. A rack guides the pitcher. Rigid toy food and cans stand in for ingredients. Cooking replaces the consumed objects at the recipe event. The dose uses seven ballistic samples at the lower lip and a catch test at the pot rim. A boil or stream is a visual cue. There is no fluid mass, slosh or thermal solver. A plate-edge graze no longer counts as staging. The can must stay upright, released and supported within the plate for 150 ms. The available sources establish the activity and ordering. Geometry, material parameters and timings are engineering choices. A visual policy and a hardware run remain untested.
