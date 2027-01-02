# Temple Gate · six crystals, two hands, one handover

At **15.13 s**, Fire has a ruby between its fingers and a spring plate
under its wheels. Water is bringing a sapphire towards the open gate.
If Fire drives away now, the gate shuts in front of Water. If Fire stays,
Water can cross and hold the return plate. The same two robots then have
to deliver four more crystals and get out together.

[Watch the win](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v2/win.mp4) ·
[Watch the early departure](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v2/lose.mp4) ·
[Explore the six rooms](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v2/issue_01_whole_scene.png) ·
[Read the rulebook](RULES.md) ·
[Jump to key moments](NOTES.md#reviewing-the-films)

[![Chronological excerpts from the winning seed 0 RTX film](results/win.webp)](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v2/win.mp4)

## Task

The **cooperation** task `fireboy-watergirl-temple-gate` adapts the spring
switches, lever and elemental roles of *Fireboy and Watergirl* to an
original hydraulic temple.
[Proposal 31](https://github.com/primorLee/Game2Sim/issues/31) motivates
the paired experiment. This is the parallel-gripper reference model;
sibling folders run the exact same six chambers, rules, and layouts with
two [Kinova Jaco2 J2N7S300 three-finger robots](../fireboy-watergirl-temple-gate-kinova-jaco2/)
and two [KUKA LBR iiwa + 16-DoF Wonik Allegro dexterous-hand robots](../fireboy-watergirl-temple-gate-kuka-allegro/).
The [two plans](policies/plans.py) differ in one decision — whether to
delay the first departure until the partner has reached the return plate.
Both use **four physical action kinds** outside grasp and place.

| Action | Evidence in the simulation |
|---|---|
| Drive | Separate wheel contacts, obstructed motion, guarded grates and two simultaneous exit poses |
| Press and hold | Two independent 35 N spring decks with overlapping loads at Gate A |
| Pull lever | Finger contact rotates the hinged lever from −45° through the +45° detent to open B |
| Push crate | A bumper pushes the 7 kg crate up the approach onto a scale which must stay loaded to hold C |

**Six crystal deliveries** add a separate friction manipulation requirement
(not counted in the four action kinds above). **A lift alone earns nothing.**
Each crystal must travel in the corresponding
Franka Hand, be released inside its own basin and rest under gravity for
0.25 s. A bed contact sensor distinguishes a supported crystal from a
crystal suspended in the fingers. Displacement revokes credit. Completion
requires all six deposits and both bases in their own airlocks for 0.50 s.
The [13 milestones](RULES.md#scoring-start-and-end) are equally weighted.
The game score proxy gives one point per deposit plus two for finishing.

![Outer and inner loads and Gate A height for the two seed 0 plans](results/relay.svg)

## Environment

| Property | Implementation |
|---|---|
| Simulation | Linux, Python 3.11, Isaac Sim 5.1.0, Isaac Lab 2.3.2. CPU PhysX at 200 Hz, 100 Hz motor references, 20 Hz recordings with substep events. Each episode starts a fresh process. |
| Team | Two official Franka Emika Panda arms, each with seven axes and a Franka Hand on a 0.50 m omnidirectional wheeled base with a 0.30 m lift. Fire (`panda_fire`) wears copper and handles ruby. Water (`panda_water`) wears slate blue and handles sapphire. |
| Facility | 24.8 × 11.6 × 3.8 m. Two entry docks, a handover vestibule, a parallel toxic sump, two guarded wings in the lever gallery, a ballast vault and a twin airlock sanctuary. The [generator](env/layout.py) varies side, starting holder, room spans, doorways, stations, lever, ramp travel and exits. |
| Visuals | RTX RealTimePathTracing, 26 CC0 Poly Haven models in 69 placements, 17 PBR surfaces and a sky. [Asset inventory](ASSETS.md) and [placement measurements](results/placements.csv) include the service galleries outside the playable floor. |
| Policy | Scripted baselines know the initial survey and use encoder feedback. They never read object motion, switch states or contact flags. External agents can instead play from four egocentric cameras, joint readings and a HUD. Simulation time stops between calls. |

The arms, bases, grippers, crystals, trays, gates, crate and partitions
collide. Both self-collision and inter-robot contact are enabled. No
attachment joint, deletion or live pose write transports a specimen.
The planar base uses force-limited joints and tyre contacts. It cannot
tip. Gravity compensation applies to the robot. Grates have continuous
supporting hulls. Liquid hazards are footprint rules. The model omits
fluid flow, thermal damage dynamics and independent wheel slip. These
results concern a scripted team in simulation, with no hardware or
learned-policy performance claim.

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
    "panda_fire": {"action": "drive", "ahead": 0.18, "left": 0, "turn": 0},
    "panda_water": {"action": "hold", "seconds": 1.2}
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
the distance between fingers, and `hold(seconds)`. Omitted robots hold.
A call uses whole 10 ms ticks within `budget_s` (default 10 s, maximum
30 s). If an arm path would violate a joint limit, the server rejects
both motions before advancing time. Check the returned observation for
blocked motion.
`joints` takes a 13-value reference per named robot and interpolates it
over 0.10 s. The [joint order](env/robot.py) is base x and y, yaw, lift,
arm 1–7 and both finger displacements. Use metres and radians.

To test the full route, start a fresh seed 0 server for **each** mode.
Run one of these [client](analysis/http_replay.py) commands in a second
process inside this task.

| Client command | Input and validation |
|---|---|
| `python -S -m analysis.http_replay --port 8770 --actions` | Repeat the [public tool calls](results/actions.json) and compare each HUD with the original response. |
| `python -S -m analysis.http_replay --port 8770` | Send archived motor targets at 10 Hz. Append `--write` to regenerate the [joint replay report](results/http.json). |

Both runs check the response fields, decode every PNG and require a
full-score finish. These are known commands for a surveyed layout.
They test the interface and dynamics. They do not measure a policy's
ability to infer the route from vision.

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
and accept the simulator licence. Keep the same Python 3.11 interpreter.
Start at the repository root. The first download needs network access.
The [fetcher](env/get_assets.py) checks the size and MD5 of each original,
including the official instanceable Panda and its dependencies.

```bash
T=tasks/fireboy-watergirl-temple-gate
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
(cd "$T" && python -m env.get_assets && python -S -m env.get_assets --verify-only)
(cd "$T" && python -m analysis.catalog --meshes && python -m analysis.clearance --all)
python -S "$S/scan_layouts.py" "$T" --seeds 0-159
python "$S/run_trials.py" "$T" --replay --only win --seeds 0-1
python "$S/run_trials.py" "$T" --try cross_goo_bypass --off goo_fatal --seeds 0-1
```

On shared systems run CPU trials with GPU device nodes hidden. For RTX,
expose one idle device in an isolated process, unset `DISPLAY` and
`CUDA_VISIBLE_DEVICES`, and use `FW_RENDER_GPU=0` for the only visible
renderer. The launcher disables multi-GPU rendering. Run the following
two checks in the same single-device environment for full coverage.

```bash
(cd "$T" && python -S -m unittest discover -s tests -t . -v)
python "$S/check_task.py" "$T" --strict
```

Without Isaac, the standard-library suite explicitly skips the ten
physics checks and one live RGB test. `python3 -S -m analysis.audit` in
this task verifies the public event evidence, extra controls and both
seed 0 state logs offline. Automatic hosted simulation is disabled.

### Repeat the comparison

The [table](results/trials.csv) includes 64 declared runs and four
additional wins. On a checkout with that table, use `--replay` to
regenerate the local recordings and compare rows and events. To create
the table from a code-only revision, run one `--part K/11` for each
K from 1 through 11, wait for those workers, run `--merge`, then run
`--only win --seeds 100-103`. Use `--again` for rows belonging to older
code. The following sequence also checks a second run byte for byte.

```bash
python "$S/run_trials.py" "$T" --replay
(
  cd "$T"
  python -m analysis.rerun replay --workers 11
  python -m analysis.rerun controls --workers 11
  python -m analysis.rerun probes --workers 11
  python -m analysis.substeps --dt 0.005
  python -m analysis.substeps --dt 0.0025
  python -m analysis.deposit_controls --dt 0.005
  python -m analysis.deposit_controls --dt 0.0025
  python -m env.calibrate_time --workers 8
  python -S -m analysis.audit --records recordings --write
  python -m analysis.sweep --run --workers 11
  python -m analysis.rates --run --workers 11
  python -S -m analysis.figures
)
```

The separate [physical sweep](results/sweep.csv) reuses the 20 published
wins and runs the other 140 layouts with all rules on. All 160 finished
with full credit, delivering 960 crystals in total. The sweep leaves the
formal comparison table unchanged. The [deadline calibration](results/build.csv)
uses only seeds 20–35 with the deadline disabled. The
[paired step-size study](results/rates.csv) measures the six loaded
intervals directly on each of the 20 formal winning layouts, at both
200 and 400 Hz. At 400 Hz a further [64 matched controls](results/fine-controls.csv)
reproduce the rush and bypass outcomes with each rule on and off.
Verify the sweep and paired grip measurements offline with
`python -S -m analysis.sweep` and `python -S -m analysis.rates`.

### View or reproduce the evidence

The [fixed v2 dataset](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/tree/v2)
is the publication target for the two films, four 1280 × 720 plates
and 16 winning recordings. The
[release manifest](results/release.json) identifies the 22 files by
size and SHA-256. The [media audit](results/media.json) records the
decoded frame counts, checked display marks and native camera checks.
From the repository root, after publication, run

```bash
T=tasks/fireboy-watergirl-temple-gate
hf download lyang116/fireboy-watergirl-temple-gate --repo-type dataset --revision v2 --local-dir tasks/fireboy-watergirl-temple-gate/downloads
(cd "$T" && python -S -m analysis.release)
```

[Cutaway](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v2/issue_01_whole_scene.png) ·
[Objects](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v2/issue_02_objects_closeup.png) ·
[Two carriers](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v2/issue_03_robot_at_work.png) ·
[Native sensors](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v2/issue_04_robot_camera.png)

The [offline check](NOTES.md#checking-the-16-public-recordings) follows all
96 deliveries in the downloaded recordings. It needs no simulator.

The films use the archived [win](results/games/win-0.json.gz) and
[loss](results/games/lose-0.json.gz). The 134.375 s win and 29.042 s loss
show the complete episodes with [labelled playback speeds](NOTES.md#reviewing-the-films).
The right column shows two RTX views from the recorded head or wrist
poses and a floor plan reconstructed from geometry and time-stamped
state. The native sensor plate comes from a separate live run at
47.30 s. [The camera checks](results/live.json) confirm that its four
panels retain the original pixels.

Rebuild from the task directory with FFmpeg, libx264, ffprobe and Pillow.
The HUD uses Pillow’s basic layout engine with the pinned Roboto faces.
Run the RTX steps one at a time. The last two commands run on the CPU.

```bash
python -m env.render results/games/win-0.json.gz --out downloads --samples 4 --settle 64
python -m env.live_cameras results/games/win-0.json.gz --out recordings/native
cp recordings/native/issue_04_robot_camera.png downloads/
cp recordings/native/live.json results/
for name in win lose; do
    python -m env.film "results/games/$name-0.json.gz" --name "$name" --out downloads \
        --samples 4 --settle 10 --fps 24 --sensors "results/$name-eyes.gz"
done
python -m analysis.highlights
python -m analysis.audit_media --pages --write
```

To prepare a new release after reproducing all 16 winning runs and the
media, run `python -S -m analysis.release --write --stage` in this
task. The command checks the movies and plates against the media audit
and the 16 logs against the replay receipts. It creates a new
`recordings/release-v2/` with just those files, then rechecks the copy.
Verify an existing copy with
`python -S -m analysis.release --source recordings/release-v2`.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `cooperate_and_hold` | 16/16 | 0 | 198.66 | 8 | 100 |
| Losing plan | `rush_without_holding` | 0/16 | 16 | 300 | 0 | 7.69 |
| Losing plan, tested rule off | `rush_without_holding` | 16/16 | 0 | 195.96 | 8 | 100 |
| Shortcut | `cross_goo_bypass` | 0/16 | 0 | 19.23 | 0 | 0 |
| Winning plan, new seeds | `cooperate_and_hold` | 4/4 | 0 | 200.56 | 8 | 100 |
<!-- /results -->

The [paired controls](results/counterfactuals.csv) add 16 idle timeouts
and 16 successful bypasses with only toxicity disabled. Every bypass
saves 7.16–7.85 s and skips four Gate A milestones. Comparing the full
successful skill sequences under cooperation and latched rush gives
[one changed action per seed](NOTES.md#what-the-handover-changes).
[Replay receipts](results/replay.csv) compare each formal recording
with a fresh simulation. The [transport ledger](results/deliveries.csv)
follows every successful delivery from the first qualifying grip to
measured bed support through the last frame. Across 312 deposits the
largest centre error was 0.628 mm.

[Calibration](results/calibration.json)
and [additional probes](results/fine-probes.json) cover all 12 physical
checks at both frequencies. [Gate measurements](NOTES.md#who-holds-the-switch-during-a-crossing)
distinguish spring compression from direct wheel contact.
Direct PhysX measurements at [5 ms](results/substeps-200hz.json) and [2.5 ms](results/substeps-400hz.json)
found at most 0.320 mm of slip across six full carries on build seed 20.
Separate [200 Hz](results/deposit-controls-200hz.json) and
[400 Hz](results/deposit-controls-400hz.json) tests physically drop,
swap, retrieve and return the first pair to challenge the scoring rules.

![Physical delivery, contact and support measurements from the seed 0 run](results/contacts.svg)

## Work record

**Author:** Shangbin Xie (`@xsb2lyang`) — task proposal, level & rule
adaptation, three-robot benchmark design (Franka Panda, Kinova Jaco2,
and KUKA LBR iiwa + Allegro Hand), physical/visual inspection, and final
verification of all code, videos, and evidence released under Apache-2.0.

**AI assistance (verified by Shangbin Xie):** Gemini assisted with
architecture, rule compliance audits, and release orchestration; Codex
implemented the Isaac Sim / Isaac Lab environment, controllers, test
suite, RTX renders, and [experimental record](NOTES.md). Game2Sim's
Arctic Station informed the wheeled lifting base, rendering, and HTTP
workflow. Human engineering time was not logged. Independent review
remains separate.
