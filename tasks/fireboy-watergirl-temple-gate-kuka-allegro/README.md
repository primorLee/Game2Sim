# Temple Gate · two KUKA arms, eight fingers, one handover

A ruby in one hand and a sapphire in the other. At Gate A the copper
robot has to keep a spring deck down until the blue robot can take its
place on the far side. Leave early and both crystals stay on the wrong
side of a closed gate.

[Watch the win](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/win.mp4) ·
[Watch the early departure](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/lose.mp4) ·
[Read the rules](RULES.md) ·
[Inspect the measurements](NOTES.md)

[![Seed 0, from the first opposed grip to the twin airlocks](results/win.webp)](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/win.mp4)

## Task

**Cooperation** in *Fireboy and Watergirl*. This is the dexterous-hand
version of [Temple Gate](../fireboy-watergirl-temple-gate/) at `49cf127`.
Both players change together. One team controller drives two separate
mobile manipulators through the same six chambers. The surveyed layouts
and game rules match those of the parallel gripper version. The new
arm and hand let us check whether the same handover still works with
four contacts per robot. The [plans](policies/plans.py) differ in one
decision about when the first robot leaves its plate. The test disables
only `button_requires_hold` and retries the early departure on the
same starts.

These are the **four physical action kinds** counted outside grasp and place.

| Action | What moves and what counts |
|---|---|
| Drive | Each base crosses its own elemental grates, passes through doorways and parks inside a separate exit. |
| Press & hold | Tyre contact compresses one of two spring decks. The partners exchange responsibility while carrying the first pair. |
| Pull lever | Three curved fingers sweep the roller from −45° through the +45° detent to open Gate B. |
| Push crate | The bumper moves a 7 kg block onto a scale. Continuing load keeps Gate C open. |

**Six deliveries** add a separate manipulation test. An opposing thumb
and three fingers close around each 50 mm waist. All four distal contacts
must persist through lift and transport. Open inside the numbered brass
tray and let the bed support the crystal for 0.25 s. A disturbed crystal
loses credit. To finish, keep all six seated and both robots in their own
airlocks for 0.50 s. The [13 milestones](RULES.md#scoring-start-and-end)
carry equal weight. Each deposit earns one game point and the joint
finish earns two.

![Measured plate loads and Gate A travel under the two departure decisions](results/relay.svg)

## Environment

| Property | Implementation |
|---|---|
| Team | `kuka_fire` in copper-orange handles rubies. `kuka_water` in slate blue handles sapphires. Each has a 0.50 m omnidirectional wheeled chassis, 0.30 m lift, 7-axis KUKA LBR iiwa and 16-axis, four-finger Wonik Allegro Hand. |
| Model | Two references to NVIDIA's public `KukaAllegro/kuka.usd`. The supplied USD has `iiwa7` joints. [Drive limits](NOTES.md#apparatus-and-limits) use the lower per-axis limits of the 7 R800 and 14 R820. |
| Simulation | Linux, Python 3.11, Isaac Sim 5.1.0 with Isaac Lab 2.3.2. CPU PhysX at 200 Hz with a 400 Hz comparison. Motor references at 100 Hz, state logs at 20 Hz and events at the physics rate. |
| Temple | 24.8 × 11.6 × 3.8 m. The [generator](env/layout.py) varies spans, stations, doorways, starting roles, lever location, push distance and exits. The [survey](results/layouts.csv) covers seeds 0–159. |
| Appearance | RTX RealTimePathTracing, 17 PBR surfaces, an HDR sky and 26 CC0 Poly Haven models in [69 placements](results/placements.csv). See [assets and licences](ASSETS.md). |
| Policy | The scripts use a surveyed layout and encoder feedback. They receive no live object poses, contact flags or switch states. The HTTP interface supplies four cameras, joint readings and a HUD. |

Both self-collision and inter-robot contact are enabled. No attachment,
deletion or live pose write carries a specimen. The base has a
force-limited planar guide and tyre contacts. It cannot tip. Gravity
compensation applies to the robot. The grates are solid and hazard
effects follow footprint overlap. The model omits wheel slip dynamics,
fluid flow and thermal damage. All results refer to scripted simulation.

### HTTP policy interface

Run `python -m env.server --seed 0 --port 8770` inside this task after
the [setup](#run-it) below. The [server](env/server.py) uses the Python
standard library and binds to localhost by default. It serves one team
episode per process. Start a fresh process for a new layout. The
simulation clock pauses between calls, including policy computation time.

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
    "kuka_fire": {"action": "drive", "ahead": 0.18, "left": 0, "turn": 0},
    "kuka_water": {"action": "hold", "seconds": 1.2}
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
in body axes, `tool(z,reach)` for the downward hand, `grip(index,middle,ring,thumb)` for
four independent closures between 0 (open) and 1 (loaded), and
`hold(seconds)`. Omitted robots hold.
A call uses whole 10 ms ticks within `budget_s` (default 10 s, maximum
30 s). If an arm path would violate a joint limit, the server rejects
both motions before advancing time. Check the returned observation for
blocked motion.

`joints` takes a 27-value reference per named robot and interpolates it
over 0.10 s. The [joint order](env/robot.py) is base x and y, yaw, lift,
arm 1–7 and angles 0–3 of index, middle, ring and thumb in order. Units are metres and radians.

To test the full route, start a fresh seed 0 server for **each** mode.
Run one of these [client](analysis/http_replay.py) commands in a second
process inside this task.

| Client command | Input and validation |
|---|---|
| `python -S -m analysis.http_replay --port 8770 --record-actions` | Generate the [tool route](analysis/tool_route.py) from the seed 0 survey and save the commands and HUD responses in `results/actions.json`. |
| `python -S -m analysis.http_replay --port 8770 --actions` | Repeat the [public tool calls](results/actions.json) and compare each HUD with the original response. |
| `python -S -m analysis.http_replay --port 8770` | Send archived motor targets at 10 Hz. Append `--write` to regenerate the [joint replay report](results/http.json). |

The [live tests](NOTES.md#live-http-evaluation) reached full score with
1,993 paired joint commands and, on a separate run, 88 tool calls.
Replaying the 88 calls on a fresh server reproduced every HUD response.
The client checked 8,688 PNG images across the three sessions. Both
routes use a known survey. These results test the interface and dynamics.
They do not measure visual navigation performance.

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

Use [Isaac Lab 2.3.2 with Isaac Sim 5.1.0](https://isaac-sim.github.io/IsaacLab/v2.3.2/source/setup/installation/pip_installation.html)
and accept the simulator licence. Keep the same Python 3.11 interpreter.
From the repository root, fetch the [203 pinned originals](ASSETS.md)
once. `--robot-only` limits the fetch to the eight public USD layers.
`FW_REAL` can name a complete read-only scenery cache. `FW_KUKA_USD`
can name the local `kuka.usd` entry file with its adjacent dependencies.
All eight files are verified in either case.

```bash
T=tasks/fireboy-watergirl-temple-gate-kuka-allegro
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
(cd "$T" && python -m env.get_assets && python -S -m env.get_assets --verify-only)
(cd "$T" && python -m analysis.assembly && python -m analysis.catalog --meshes)
(cd "$T" && python -m analysis.clearance --all)
python -S "$S/scan_layouts.py" "$T" --seeds 0-159
python "$S/run_trials.py" "$T" --replay --only win --seeds 0-1
python "$S/run_trials.py" "$T" --try cross_goo_bypass --off goo_fatal --seeds 0-1
```

On shared hosts expose one RTX device through OS-level isolation for
the entire process tree, including the outer test runner. Unset `DISPLAY`
and `CUDA_VISIBLE_DEVICES` and set `FW_RENDER_GPU=0` inside that
single-device environment. The launcher disables multi-GPU rendering.

```bash
(cd "$T" && python -S -m unittest discover -s tests -t . -v)
python "$S/check_task.py" "$T" --strict
(cd "$T" && python -S -m analysis.audit && python -S -m analysis.sweep &&
    python -S -m analysis.rates && python -S -m analysis.fine_controls --table-only)
```

The last command audits the saved evidence without the simulator. Standard
library tests skip simulator-dependent cases when Isaac is unavailable.
Automatic hosted simulation is disabled.

### Repeat the comparison

The [table](results/trials.csv) contains 64 declared trials and four
unseen wins. On a fresh checkout run the first command to populate the
ignored recordings. To build the table from a code-only revision,
run `python "$S/run_trials.py" "$T" --again` first and add
`--only win --seeds 100-103` in a second invocation. The runner supports
`--part K/8` followed by `--merge`. Use a fresh Kit process per trial.

```bash
python "$S/run_trials.py" "$T" --replay
(
  cd "$T"
  python -m analysis.rerun replay --workers 8
  python -m analysis.rerun controls --workers 8
  python -m analysis.rerun probes --workers 8
  python -m env.calibrate_time --workers 8
  for dt in 0.005 0.0025; do
    python -m analysis.envelope --dt "$dt" --write
    python -m analysis.substeps --dt "$dt"
    python -m analysis.deposit_controls --dt "$dt"
  done
  python -S -m analysis.audit --records recordings --write
  python -m analysis.sweep --run --workers 8
  python -m analysis.rates --run --workers 8
  python -m analysis.fine_controls --run --workers 8
  python -m analysis.facets --records recordings --all-layouts --write
  python -S -m analysis.figures
)
```

The [build calibration](results/build.csv) disables the deadline only
on seeds 20–35. The [sweep](results/sweep.csv) reuses the 20 formal
wins and runs another 140 layouts without changing the comparison
table. **All 160 layouts finished with six deposits each.** Across
960 deliveries, the largest centre error at credit was 1.168 mm.
The [pad geometry](results/sweep-facet-loads.csv) and [joint
ranges](results/sweep-joint-travel.csv) cover all 160 wins. To check
just the 16 public recordings in the local simulation directory, run
`python -m analysis.facets --records recordings`.

The [carry study](results/rates.csv) and
[partner-load measurements](results/relay-loads.csv) inspect every
physics step on the 20 winning layouts at both rates. At 400 Hz
[64 more runs](results/fine-controls.csv) repeat the early departure
and sump shortcut with the corresponding rules on and off. The
64 outcomes and scores match their 200 Hz counterparts.

### Films, plates and recordings

The following links target the fixed **v3** dataset revision under
[`kuka-allegro/`](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/tree/v3/kuka-allegro).
The local [manifest](results/release.json) pins all 22 files by size
and SHA-256. Publishing is a separate step. The 134.375 s win and
29.042 s loss are H.264 recordings at 1280 × 720 and 24 fps.
The preview above samples 13 intervals from the win.

[Win](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/win.mp4) ·
[Loss](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/lose.mp4) ·
[Cutaway](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/issue_01_whole_scene.png) ·
[Objects](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/issue_02_objects_closeup.png) ·
[Two loaded arms](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/issue_03_robot_at_work.png) ·
[Native sensors](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/issue_04_robot_camera.png)

Winning recordings by seed

[0](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-0.json.gz) · [1](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-1.json.gz) · [2](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-2.json.gz) · [3](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-3.json.gz) · [4](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-4.json.gz) · [5](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-5.json.gz) · [6](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-6.json.gz) · [7](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-7.json.gz) · [8](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-8.json.gz) · [9](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-9.json.gz) · [10](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-10.json.gz) · [11](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-11.json.gz) · [12](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-12.json.gz) · [13](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-13.json.gz) · [14](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-14.json.gz) · [15](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-15.json.gz)

After publication, download and check the dataset from the repository root.

```bash
hf download lyang116/fireboy-watergirl-temple-gate --repo-type dataset --revision v3 --include "kuka-allegro/*" --local-dir tasks/fireboy-watergirl-temple-gate-kuka-allegro/downloads
(cd "$T" && python -S -m analysis.release --source downloads)
```

The films use the archived [win](results/games/win-0.json.gz) and
[loss](results/games/lose-0.json.gz). The right column shows head or
wrist views and a minimap of the six chambers reconstructed from
time-stamped state. [Plate 4](results/live.json) comes from a separate
live run at 47.65 s. See [key moments](NOTES.md#reviewing-the-films).

The [ten win segments](analysis/film_parts.py) split the continuous
timeline at existing camera cuts. Each segment runs in a fresh Kit
process and can be rerendered independently. The join checks every
timestamp and concatenates the encoded video and sensor samples in
order, without a second encode. A SHA-256 comparison of the decoded
YUV pixels checks every joined frame against its segment.

Use FFmpeg with libx264, ffprobe and Pillow for the following steps
inside the task directory. Run one renderer at a time. The release
command checks all 96 deliveries against their original events and
measurements. It also needs all 16 winning recordings in `recordings/`.
It creates a fresh `recordings/release-v3/kuka-allegro/` directory.

```bash
python -m env.render results/games/win-0.json.gz --out downloads --samples 4 --settle 64
python -m env.live_cameras results/games/win-0.json.gz --out recordings/native
cp recordings/native/issue_04_robot_camera.png downloads/
cp recordings/native/live.json results/
for part in 1 2 3 4 5 6 7 8 9 10; do
    python -m analysis.film_parts --part "$part"
done
python -m analysis.film_parts --join
python -m env.film results/games/lose-0.json.gz --name lose --out downloads \
    --samples 4 --settle 10 --fps 24 --sensors results/lose-eyes.gz
python -m analysis.highlights
python -m analysis.audit_media --pages --write
python -S -m analysis.release --write --stage
python -S -m analysis.release --source recordings/release-v3
```

## Results

In all 16 paired trials, pressing the outer switch and leaving early
stranded the team at Gate A. Turning off only `button_requires_hold`
let the same departure succeed every time. Each robot started as the
holder on eight layouts. The two switches shared load for 2.630–2.645 s
on the winning routes.

Elapsed times count simulated seconds. Physics pauses for policy computation.
The scripted plans know the layout and use their own joint encoders.

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `cooperate_and_hold` | 16/16 | 0 | 198.69 | 8 | 100 |
| Losing plan | `rush_without_holding` | 0/16 | 16 | 300 | 0 | 7.69 |
| Losing plan, tested rule off | `rush_without_holding` | 16/16 | 0 | 195.99 | 8 | 100 |
| Shortcut | `cross_goo_bypass` | 0/16 | 0 | 19.23 | 0 | 0 |
| Winning plan, new seeds | `cooperate_and_hold` | 4/4 | 0 | 200.59 | 8 | 100 |
<!-- /results -->

[Event traces](results/traces) · [Replay receipts](results/replay.csv) ·
[Matched controls](results/counterfactuals.csv) · [Deliveries](results/deliveries.csv) ·
[Camera and encoding checks](results/media.json)

The [comparison with the original grippers](NOTES.md#comparison-with-the-parallel-grippers)
matches outcomes and scores in all 68 paired rounds. The four-finger
setup takes 30 ms longer on each successful round and shows more slip.
The 16 declared wins include 96 deliveries. The centre of each crystal
landed within 1.16 mm of its matching target. The [visible contact
check](results/facet-loads.csv) follows all four pads through 76,537
samples. Both [arm and hand logs](results/joint-travel.csv) stay
within the angular and speed limits. The separate
[substep measurements](results/rates.csv) cover the periods between
recorded images.

![Fingertip forces and tray support during the first pair of deliveries](results/contacts.svg)

## Work record

**Author:** Shangbin Xie (`@xsb2lyang`) — task proposal, level & rule
adaptation, cross-type three-robot benchmark design (selecting KUKA LBR
iiwa + 16-DoF Wonik Allegro Hand as the dexterous-hand model),
physical/visual inspection, and final verification of all code, videos,
and evidence released under Apache-2.0.

**AI assistance (verified by Shangbin Xie):** Gemini assisted with
architecture, rule compliance audits, and release orchestration; Codex
implemented the KUKA + Allegro adaptation, ran all simulations, and
prepared the [experimental record](NOTES.md). This variant retains the
original Temple Gate layout, rules, and policy decision; Game2Sim's
Arctic Station informed the wheeled base, rendering, and HTTP interface.
Human engineering time was not logged. Independent review remains separate.
