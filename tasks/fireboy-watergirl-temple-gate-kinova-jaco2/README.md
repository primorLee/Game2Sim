# Temple Gate · two Jaco2s at the spring gate

At **17.15 s** on seed 0, Fire grips a ruby in three fingers while its
wheels hold down the plate that opens the gate for Water. If Fire drives
off now, the gate closes before Water can carry its sapphire through.
To win, the two Jaco2s must take turns holding the gate open, deliver
**six crystals** to matching trays and reach their exits together.

[Watch the handover](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/win.mp4) ·
[Watch the early departure](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/lose.mp4) ·
[Explore the chambers](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/issue_01_whole_scene.png) ·
[Inspect both wrists](results/wrists.webp) ·
[Find an event in the films](NOTES.md#reviewing-the-films) ·
[Read the rules](RULES.md)

[![Seed 0, excerpts from the Jaco2 winning run](results/win.webp)](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/win.mp4)

## Task

This **Cooperation** task adapts the switches, lever and elemental roles in
*Fireboy and Watergirl* to a hydraulic temple. Both manipulators in
[the original benchmark](../fireboy-watergirl-temple-gate/) are replaced
with **Kinova Jaco2 J2N7S300** arms and three-finger hands. This is
the second robot model for the same six chambers. See
[Kept, changed, left out](RULES.md#kept-changed-left-out) for the counts.
On the 16 declared layouts each robot takes the first switch eight times.
The [two plans](policies/plans.py) in [Proposal 31](https://github.com/primorLee/Game2Sim/issues/31)
use the same route and skills. One choice separates them. Should the
first robot keep pressing until its partner takes over?

There are **4 non-grasp/non-place physical action kinds**.

| Action | What moves | How to tell it worked |
|---|---|---|
| `drive` | Each 0.50 m base rolls between the chambers | Both disks fit in their own airlocks for 0.50 s together |
| `press & hold` | Wheel load compresses the two independent spring decks | A 35 N load keeps Gate A raised while the partner crosses |
| `pull lever` | Finger contact sweeps a hinged roller from −45° through +45° | The detent keeps B open |
| `push crate` | The bumper pushes a 7 kg counterweight onto the scale | The settled load holds C open |

**Grasp and place are additional actions.** All three pads must hold a
50 mm crystal as it rises and travels. Release it inside its numbered
tray. The tray must support it for 0.25 s with both hands clear. A lift
earns no points. Displace a scored crystal and the team loses its credit.
The [13 milestones](RULES.md#scoring-start-and-end) have equal weight.
The separate game score awards one point per deposit and two for finishing.

![Seed 0 switch loads and gate height after staying or leaving](results/relay.svg)

## Environment

| Property | Implementation |
|---|---|
| Runtime | Isaac Sim 5.1.0, Isaac Lab 2.3.2, Python 3.11 on Linux. Each run starts a fresh process. CPU PhysX at 200 Hz, motor references at 100 Hz, state logs at 20 Hz with events timed at the physics step. |
| Team | Two [official NVIDIA assemblies](ASSETS.md#rebuild-the-local-cache), each with seven arm axes and three articulated fingers on a wheeled omni base with 0.30 m lift. Fire (`jaco_fire`) wears copper and handles ruby. Water (`jaco_water`) wears slate blue and handles sapphire. |
| Facility | Six chambers in 24.8 × 11.6 × 3.8 m. The [generator](env/layout.py) varies handedness, starting holder, room spans, doorways, stations, lever, ramp travel and exits. The [survey](results/layouts.csv) covers 160 layouts. |
| Scene | 26 CC0 Poly Haven models in [69 placements](results/placements.csv), 17 PBR surfaces and a sky. The render uses RTX RealTimePathTracing. |
| Timing | A uniform [1.0974× deadline factor](RULES.md#uniform-time-factor) sets 329.22 s from build seeds 20–35. Dwell times and mechanism responses are unchanged. |
| Policy | The scripted team uses the initial survey and encoder feedback. It cannot read moving objects, switch states or contact flags. External agents can play from four onboard cameras, encoders and the HUD. |

Self-collision and contact between robots are enabled. Crystals move by
contact and gravity throughout play. No weld, attachment joint, deletion
or live pose write transports them. [Drive limits and measurements](NOTES.md#apparatus-and-limits)
describe the simplified model. The force-limited planar base cannot tip.
Its tyres contact the floor but do not model independent wheel slip.
The arms use gravity compensation. The grates have continuous supports
and liquid hazards use footprints. Ripples, indicator lights and the
minimap are visual feedback. The experiments evaluate scripted controllers
in simulation. They do not test a learned policy, validate hardware
performance or compare difficulty with the original game.

### HTTP policy interface

Run `python -m env.server --seed 0 --port 8770` inside this task after
the [setup](#run-it) below. The [server](env/server.py) uses the Python
standard library and binds to localhost by default. It serves one team
episode per process. Start a fresh process for a new layout.

| Request | Response |
|---|---|
| `GET /instructions` | Team objective, role permissions and timing |
| `GET /tools` | JSON schemas and SI units for `act` and `joints` |
| `POST /start` with `{}` | Initial observation. Repeating the call returns the current observation without resetting. |
| `POST /call` | Observation after one simultaneous team command |
| `GET /summary` | Call count and outcome, plus the current HUD after start |

The following client drives Fire forward while Water waits.

```python
from base64 import b64decode
import json
from urllib.request import Request, urlopen

def post(path, body):
    data = json.dumps(body).encode()
    req = Request("http://localhost:8770/" + path, data=data,
                  headers={"Content-Type": "application/json"})
    with urlopen(req) as answer:
        return json.load(answer)

first = post("start", {})
obs = post("call", {"name": "act", "arguments": {
    "jaco_fire": {"action": "drive", "ahead": 0.18, "left": 0, "turn": 0},
    "jaco_water": {"action": "hold", "seconds": 1.2}
}})
fire_view = b64decode(obs["pictures"]["fire_head"])
print(obs["data"]["hud"])
```

`pictures` holds four base64 PNGs, each 640 × 360 — `fire_head`,
`fire_wrist`, `water_head` and `water_wrist`. `data.hud` exposes only
`clock`, `deadline`, `gems`, `score`, `milestones`, `ended` and `result`.
`data.robots` contains `q` and `dq` for each robot. The first three
base readings are relative to that robot's start. The server withholds
world positions, layout, seed, contacts, the map and the spectator view.

Choose one mode for the episode. `act` accepts `drive(ahead,left,turn)`
in body axes, `tool(z,reach)` for the downward hand, `grip(gap)` for
the nominal three-finger aperture, and `hold(seconds)`. An 80 mm command
opens the hand. A 48.4 mm command preloads it on the 50 mm waist.
Omitted robots hold. Simulation time stops between calls.
A call uses whole 10 ms ticks within `budget_s` (default 10 s, maximum
30 s). If an arm path would violate a joint limit, the server rejects
both motions before advancing time. Check the returned observation for
blocked motion.

`joints` takes a **17-value** reference per named robot and interpolates it
over 0.10 s. The [joint order](env/robot.py) is base x and y, yaw, lift,
arm 1–7, finger bases 1–3, then fingertips 1–3. The base uses the same
relative origin as the observations. Use metres and radians.

To test the full route, start a fresh seed 0 server for **each** mode.
Run one of these [client](analysis/http_replay.py) commands in a second
process inside this task.

| Client command | Input and validation |
|---|---|
| `python -S -m analysis.http_replay --port 8770 --actions` | Repeat the [public tool calls](results/actions.json) and compare each HUD with the original response. |
| `python -S -m analysis.http_replay --port 8770` | Send archived motor targets at 10 Hz. Append `--write` to regenerate the [joint replay report](results/http.json). |

Both [live tests](NOTES.md#playing-through-http) finished with 13/13
milestones. The tool route used 88 calls. The joint route used 2,188
calls, returning 8,756 verified PNGs including the initial observation.
These are known commands for a surveyed layout. They test the interface
and dynamics. They do not measure a policy's ability to infer the
route from vision.

### Local Python interface

```python
from env.controls import Controller, instruction
from env.temple_env import TempleEnv

team = Controller(TempleEnv(seed=20, render=True))
goal, obs = instruction(), team.observe()
obs = team.call({r: {"action": "hold", "seconds": 0.5} for r in obs["robots"]})
```

The in-process [Controller](env/controls.py) uses absolute base encoders
and `drive(x,y,yaw)` targets in world axes. `Controller.step({robot: q})`
takes a 10 Hz joint target. `TempleEnv.step({robot: (q, dq)})` advances
one servo tick. `observe(render=True)` supplies uint8 RGB arrays in
height × width × 3 order and includes an additional 1280 × 720 overview.
To run an alternate baseline, add a function taking one environment to
[plans.py](policies/plans.py) and use `--try NAME` in the trial runner.

## Run it

Install [Isaac Lab 2.3.2 with Isaac Sim 5.1.0](https://isaac-sim.github.io/IsaacLab/v2.3.2/source/setup/installation/pip_installation.html)
and accept the simulator licence. Use the same Python 3.11 environment
throughout. Start in the repository root.

On a shared host, use device isolation to expose only the assigned GPU
to each outer process and its children, including the trial runner and
task checker. Unset `DISPLAY` and `CUDA_VISIBLE_DEVICES` before startup.
Set `FW_RENDER_GPU=0` for the sole visible device. The launcher disables
multi-GPU rendering.

```bash
T=tasks/fireboy-watergirl-temple-gate-kinova-jaco2
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
(cd "$T" && python -m env.get_assets && python -S -m env.get_assets --verify-only)
(cd "$T" && python -m analysis.catalog --meshes && python -m analysis.clearance --all)
python -S "$S/scan_layouts.py" "$T" --seeds 0-159
python "$S/run_trials.py" "$T" --replay --only win --seeds 0-1
python "$S/run_trials.py" "$T" --try cross_goo_bypass --off goo_fatal --seeds 0-1
```

The [asset cache](ASSETS.md#rebuild-the-local-cache) needs network access
only for missing originals. The three USD files live in
`downloads/KinovaJaco2/`. Set `FW_JACO_USD` to the absolute path of
`j2n7s300_instanceable.usd` to use a verified external copy with both
dependencies. `FW_REAL` can redirect the rest of the cache.

Run the tests and strict review in the same environment.

```bash
(cd "$T" && python -S -m unittest discover -s tests -t . -v)
python "$S/check_task.py" "$T" --strict
```

Without Isaac the suite skips 11 physics tests and one live RGB test.
The offline commands below verify the committed evidence with Python's
standard library. Automatic hosted simulation is disabled.

```bash
(
  set -e
  cd "$T"
  python -S -m analysis.audit
  python -S -m analysis.sweep
  python -S -m analysis.rates
  python -S -m analysis.fine_controls --table
  python -S -m analysis.friction
)
```

### Repeat the comparison

The [formal table](results/trials.csv) holds 16 declared seeds × four
conditions plus four unseen cooperative runs. On a checkout with this
table, `--replay` regenerates local recordings and compares the rows
and events. On a code-only checkout, first run the following two commands
in order.

```bash
python "$S/run_trials.py" "$T"
python "$S/run_trials.py" "$T" --only win --seeds 100-103
```

To reproduce all measurements, start with a populated table. The second
pass requires every recording to be newly written and byte-identical.
Reduce `--workers` on smaller machines.

```bash
python "$S/run_trials.py" "$T" --replay
(
  set -e
  cd "$T"
  python -m analysis.rerun replay --workers 7
  python -m analysis.rerun controls --workers 7
  python -m analysis.rerun probes --workers 7
  python -m analysis.friction --run
  for dt in 0.005 0.0025; do
    python -m analysis.substeps --dt "$dt"
    python -m analysis.deposit_controls --dt "$dt"
  done
  python -m env.calibrate_time --workers 4
  python -S -m analysis.audit --records recordings --write
  python -m analysis.pad_geometry --write
  python -m analysis.hand_clearance --write --rushes recordings
  python -m analysis.sweep --run --workers 7
  python -m analysis.pad_geometry --survey
  python -m analysis.rates --run --workers 7
  python -m analysis.pad_geometry --rates
  python -m analysis.fine_controls --run --workers 7
  python -S -m analysis.fine_controls --pairs
  python -m analysis.hand_clearance --fine-rushes recordings/fine
  python -S -m analysis.figures
)
```

The [all-rules sweep](results/sweep.csv) reuses the 20 formal wins.
It runs the other 140 layouts separately. The [build calibration](results/build.csv)
uses a disabled deadline only on seeds 20–35. The [step-size comparison](results/rates.csv)
tracks the crystal in the moving hand frame on each formal winning layout.
The [gate measurements](results/relay-loads.csv) sample wheel contacts,
spring loads and the three pad forces at each crossing. Another
[64 controls](results/fine-controls.csv) check both sides of the rush and
bypass comparisons at 400 Hz. Use `--table` for a check of the published
rows. Use `--pairs` to compare the 20 Hz motion before the decision,
the gate release and sump entry. Running `python -m analysis.fine_controls`
without flags also rechecks the complete local state logs against those rows.

### View or reproduce the evidence

The [v3 directory](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/tree/v3/kinova-jaco2)
is the intended publication target. The [release manifest](results/release.json)
pins the two films, four plates and 16 winning runs by size and SHA-256.
The links point to the planned release. After publication, download
the directory from the repository root.

```bash
T=tasks/fireboy-watergirl-temple-gate-kinova-jaco2
hf download lyang116/fireboy-watergirl-temple-gate --repo-type dataset --revision v3 --include "kinova-jaco2/*" --local-dir tasks/fireboy-watergirl-temple-gate-kinova-jaco2/downloads
(cd "$T" && python -S -m analysis.release)
```

[Cutaway](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/issue_01_whole_scene.png) ·
[Objects](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/issue_02_objects_closeup.png) ·
[Two carriers](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/issue_03_robot_at_work.png) ·
[Native sensors](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/issue_04_robot_camera.png)

<details>
<summary>Winning recordings by declared seed</summary>

[0](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-0.json.gz) · [1](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-1.json.gz) · [2](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-2.json.gz) · [3](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-3.json.gz) · [4](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-4.json.gz) · [5](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-5.json.gz) · [6](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-6.json.gz) · [7](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-7.json.gz) · [8](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-8.json.gz) · [9](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-9.json.gz) · [10](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-10.json.gz) · [11](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-11.json.gz) · [12](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-12.json.gz) · [13](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-13.json.gz) · [14](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-14.json.gz) · [15](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-15.json.gz)

</details>

[Check the 96 deposits offline](NOTES.md#checking-the-16-public-recordings).
With NumPy and SciPy, `python -m analysis.pad_geometry` also reconstructs
all three pad positions using the [measured joint frames](results/pad-geometry.json).
[See how the tread fits the quartz](NOTES.md#do-the-fingers-meet-the-visible-crystal)
for a second check using visible surfaces.
Local runs use `downloads/` and `recordings/` directly. Both checks also
understand the downloaded `downloads/kinova-jaco2/` directory. To
inspect a published copy frame by frame, install the pinned fonts
and Python packages as above, then use
`python -m analysis.audit_media --source downloads/kinova-jaco2 --pages`
from the task directory. The contact sheets go in `recordings/inspection/`.

Both films follow the archived seed 0 [win](results/games/win-0.json.gz)
and [loss](results/games/lose-0.json.gz) with [labelled playback speeds](NOTES.md#reviewing-the-films).
The win lasts 154.792 s. The loss lasts 31.917 s, including the
accelerated wait at the shut gate. The large view tracks the team.
Two onboard views switch to the wrist for grasp, deposit and lever motion.
A live floor plan shows all six chambers. [The media audit](results/media.json)
checks all 4,481 encoded frames against the state logs and sensor
samples saved before encoding. In a [separate live run](results/live.json)
the four unmodified views at 51.35 s supply the camera plate.
[Wrist framing and fixture clearance](results/hand-clearance.json) cover
the approach, pickup and release windows at the encoded frame times.
[Visibility checks](NOTES.md#can-we-see-all-three-fingers) project the actual
USD triangles at each of these 462 views and compare the exposed fingers,
rubber and quartz against decoded inset colours.

Rebuild from the task directory with FFmpeg, libx264, ffprobe and Pillow.
The HUD uses Pillow’s basic layout engine with the pinned Roboto faces.
Run the RTX steps one at a time. The final visibility check needs the
USD bindings and FFmpeg 6 or later. It also accepts
`--source downloads/kinova-jaco2` for the release copy.

```bash
python -m env.render results/games/win-0.json.gz --out downloads --samples 4 --settle 64
python -m env.live_cameras results/games/win-0.json.gz --out recordings/native
cp recordings/native/issue_04_robot_camera.png downloads/
cp recordings/native/live.json results/
python -m analysis.wrist_views
for name in win lose; do
    python -m env.film "results/games/$name-0.json.gz" --name "$name" --out downloads \
        --samples 4 --settle 14 --fps 24 --sensors "results/$name-eyes.gz"
done
python -m analysis.highlights
python -m analysis.audit_media --pages --write
python -m analysis.wrist_visibility
```

To prepare a new release after reproducing all 16 winning runs and the
media, run `python -S -m analysis.release --write --stage` in this
task. The command checks the movies and plates against the media audit
and the 16 logs against the replay receipts. It creates a new
`recordings/release-v3/` with just those files, then rechecks the copy.
Verify an existing copy with
`python -S -m analysis.release --source recordings/release-v3`.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `cooperate_and_hold` | 16/16 | 0 | 218.2 | 8 | 100 |
| Losing plan | `rush_without_holding` | 0/16 | 16 | 329.22 | 0 | 7.69 |
| Losing plan, tested rule off | `rush_without_holding` | 16/16 | 0 | 215.5 | 8 | 100 |
| Shortcut | `cross_goo_bypass` | 0/16 | 0 | 21.25 | 0 | 0 |
| Winning plan, new seeds | `cooperate_and_hold` | 4/4 | 0 | 220.1 | 8 | 100 |
<!-- /results -->

The [68 replays](results/replay.csv) match the original events and gzip
bytes. With only `goo_fatal` disabled, the [same shortcut](results/counterfactuals.csv)
works on every declared seed and saves **7.617 s on average**. It
scores 9/13 because the team skips both plates and both crossings.
Doing nothing always times out at zero. The [transport ledger](results/deliveries.csv)
tracks 312 deliveries across the 68 trials and 32 controls. All keep
bed support through the last recorded sample.

The [full survey](NOTES.md#all-160-layouts-with-every-rule-on) includes
the 20 cooperative trials above. With all rules on, the same controller
completed **160/160 layouts** and delivered **960 crystals**. The largest
placement error at credit was 0.429 mm.

[Calibration](results/calibration.json) covers 12 physical probes and a
separate empty-room bench at both rates. In a [friction control](NOTES.md#does-the-lift-depend-on-friction)
the same 928 motor commands lift both crystals about 176 mm with the
rubber pads. At zero friction neither crystal rises even 0.002 mm.
[5 ms](results/substeps-200hz.json) and [2.5 ms](results/substeps-400hz.json)
measurements track loaded motion. Across all 20 winning layouts,
[240 carries at both rates](NOTES.md#does-the-physics-step-change-the-result)
had a maximum slip of **0.151 mm** against the 3 mm limit.
All [64 extra controls at 400 Hz](NOTES.md#does-the-finer-step-change-the-decision)
retained the same outcomes as at 200 Hz.

The [200 Hz](results/deposit-controls-200hz.json) and
[400 Hz](results/deposit-controls-400hz.json) interventions test dropping,
swapping and recovering the first pair.

![Three-finger loads, release and bed support in the seed 0 run](results/contacts.svg)

## Work record

**Author:** Shangbin Xie (`@xsb2lyang`) — task proposal, level & rule
adaptation, three-robot benchmark design (selecting Kinova Jaco2
J2N7S300 as the three-finger robot model), physical/visual inspection,
and final verification of all code, videos, and evidence released under
Apache-2.0.

**AI assistance (verified by Shangbin Xie):** Gemini assisted with
architecture, rule compliance audits, and release orchestration; Codex
inspected the official Kinova USD, adapted kinematics, three-finger
controls, cameras, and tests, ran all simulations, and assembled the
[experimental record](NOTES.md). The [original Temple Gate task](../fireboy-watergirl-temple-gate/)
at `49cf127` provided the six-chamber scene, rules, and evaluation
protocol; Game2Sim's Arctic Station informed the wheeled base, rendering,
and HTTP workflow. Human engineering time was not logged. Independent
review remains separate.
