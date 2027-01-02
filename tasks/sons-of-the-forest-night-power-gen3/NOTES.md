# Reproduction notes · Kinova Gen3

## The brief

Deploy the solar panels, follow the wire to the active branch and fit a battery and five lamp modules. The lights dim under eight loads. Shed three work lights before the breaker trips. When the sun sets, keep the camp lit for five uninterrupted seconds. A wrong connection can still be repaired in the dark. [Proposal #160](https://github.com/primorLee/Game2Sim/issues/160).

## Measurements of the robot

The seven-axis arm uses the Menagerie force bounds of 105 Nm on the first four axes and 52 Nm on the remaining three. Continuous joints use a ±4π software window. The joint gains are tuned for position tracking. The controller lengthens large joint moves and Cartesian transfers. The flange carries the Panda parallel hand. The 100 g battery is the heaviest load. Each 60 g bulb and the pack have a 34 mm grip width. The sockets require 150 ms of released, supported contact. A 64 mm rail and 1.24 rad crank require bilateral jaw contact for 30 ms beyond 55 mm and 1.04 rad respectively. The switch needs 6 mm of travel for 30 ms. The most distant crank waypoint is about 643 mm horizontally from the base. The gripper opens to 80 mm. Servo timing is specified in [Robot variants](RULES.md#robot-variants). Fixed bases require no navigation, turning clearance or floor pickups. Both 240 g arrays must rotate by at least 0.48 rad. The coupling targets nine radians per metre of connector travel.

The command `python grip.py` samples the seed-zero plan at 500 Hz. Friction estimates are diagnostics from simulation. No physical payload rating is inferred. The contact distance is signed and includes solver compliance. The state archive samples at 20 Hz and cannot rule out contacts between frames.

```text
Sampled trajectory checks , 20 Hz plus the terminal frame
Verified 64 recordings and matching traces.
Peak joint speed (rad/s) 0.6664663455830303
Least peak switch travel (mm) 8.35188784824987
Deepest sampled contact (mm) -0.9694148320704699

Seed 0 probe at 500 Hz
Item | steps | median weaker jaw N | median friction bound N | weight N | peak rad/s | min bound N | one-sided frames
battery 2142 0.8418 2.2051 0.981 0.6663 2.1866 0
bulb1 557 0.8364 2.2039 0.5886 0.6598 2.1698 0
bulb2 581 0.8375 2.2042 0.5886 0.6612 2.1865 0
bulb3 589 0.8377 2.2042 0.5886 0.6614 2.1726 0
bulb4 616 0.8382 2.2045 0.5886 0.6611 2.1933 0
bulb5 572 0.8369 2.204 0.5886 0.66 2.1901 0

Omitted operations (raw marks)
pull 0 lamp lead disconnected
turn 0 auxiliary load tripped the grid
press 7 incomplete plan

Passed 65 additional checks
OK (8,) 24 0.1  (action shape, display length, time after one step)
```

## Done

Simulation revision `2aae820e50e4ef5fa894af19f6f8ba4a64551d71`, runner fingerprint `5d816acfa1`. A fresh archive replay reproduced all 64 formal trials. The installed environment used CPython 3.13.7 on Linux x86-64 and MuJoCo 3.3.7. The public records were checked against their event traces.

[Seed-zero win](results/traces/win-0-0.jsonl) · [Matched loss](results/traces/lose-0-0.jsonl) · [Extra controls](results/diagnostics.csv) · [100 layouts](results/layouts.csv)

The seed-zero win passes these milestones in simulator time. Repeated event names are shown at first occurrence.

`lead_connected` 4.53 s → `battery_connection` 16.68 s → `socket_seated` 27.26 s → `switch_closed` 65.94 s → `lights_dimmed` 65.94 s → `lamp_on` 65.94 s → `isolator_closed` 72.46 s → `load_restored` 72.46 s → `sunset` 77.94 s → `night_watch` 77.94 s → `success` 82.94 s

For an independent check of this model’s 16 published wins, run from the task directory in the README environment. The checksum file covers all models. The filter selects only this folder’s winning records.

```bash
ROOT=https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power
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

Rendering needs Mesa EGL or a GPU EGL context and FFmpeg with libx264 on PATH. You can also set `FFMPEG` to the encoder path. [Complete replay](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/gen3/win.mp4).

## Failed, and why

Only the connected branch can supply the lamps at night. Retaining daylight generation rescues the wrong-dock plan. The near miss fails unless terminal contact is relaxed. Extra runs include overload and repair. A calibrated overhead RGB rule chose the correct branch on seeds 16–19. Other pick positions remain surveyed.

Earlier prototypes could show 100 while the sun was still up, and a wrong connection ended the run before the player could correct it. The last mark now requires a complete watch. The repair plan moves the same free battery after a blackout and restarts the full timer.

## Open

The job begins at an existing camp. It omits collecting parts, building a cabin and placing roof supports. The plug drives the panels through a mechanical linkage. The bulbs use push-in modules with a ribbed base and require no screw motion. Cables are fixed and the electrical model uses discrete loads. The available sources establish the activity and ordering. Geometry, material parameters and timings are engineering choices. A visual policy and a hardware run remain untested.
