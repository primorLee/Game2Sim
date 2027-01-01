# Temple Gate · a two-robot handover

A **Franka Emika Panda** reaches a spring switch. If it leaves too soon, the
gate closes before its partner can get through. If it waits, the partner
can reach the return switch and let it through in turn. Two mobile arms
must also lift four fragile specimens, operate a lever, push a ballast
crate and finish inside separate airlocks.

![Seed-zero win, chronological excerpts from the RTX film](results/win.webp)

## Task

[Game2Sim proposal 31](https://github.com/primorLee/Game2Sim/issues/31)
takes the button and lever mechanics of *Fireboy and Watergirl* into a
purpose-built hydraulic research station. The tested ability is
**cooperation**. The same motor skills run in both plans. A single decision
in [the plan](policies/plans.py) changes when the first robot leaves the
outer pressure plate.

| Experiment | What changes | Diagnostic |
|---|---|---|
| Cooperate | Wait on the outer plate for the partner | Cross under two different live loads |
| Rush | Leave on the first opportunity | The returning gate blocks the path |
| Rush with hold disabled | Only the outer switch gains a latch | The same rush can now succeed |
| Sump bypass | Avoid the switch pair and use the open channel | Toxicity ends the trial on contact |
| Sump bypass with toxicity disabled | Only the consequence of entering the sump changes | Check that the route is traversable and faster on every matched seed |

![Two switch loads aligned with Gate A motion in the two recorded runs](results/relay.svg)

The [rulebook](RULES.md) gives sources, thresholds, eight scored milestones
and five action kinds. The source proxy counts four collections and two
finish points. The benchmark score awards 12.5 points per milestone.
Completion requires all four collections and 0.50 s together inside the
matching exits. [The development log](NOTES.md) includes unsuccessful
attempts, calibration and the limits of the comparison.

## Environment

- **Platform.** Isaac Sim 5.1.0, Isaac Lab 2.3.2, Python 3.11 and
  [these pins](env/requirements.txt) on Linux. CPU PhysX at 200 Hz, a
  100 Hz servo interface and optional RTX RealTimePathTracing on a single
  isolated RTX PRO 6000 GPU. Each run gets a new simulation process.
- **Two arms.** Thermal-shielded Fire A (`panda_fire`) wears copper panels
  and can cross the thermal bed. IP68 Water B (`panda_water`) wears
  marine-slate panels and can cross the drain. Both use the published
  7-axis Panda USD and Franka Hand with 80 mm total opening on a 0.50 m
  omnidirectional wheeled base with a 0.30 m lift. Both have the same
  actuators. The shielding and IP68 designation are simulated roles, with no hardware certification implied.
- **Layout.** A 13.6 × 6.8 × 3.8 m facility has three principal chambers, a
  middle security partition and a grated bypass. [The survey](env/layout.py)
  varies handedness, initial holder, openings, stations and exit assignments.
  Seeds 20–35 set the clock. Seeds 0–15 test the four main conditions.
  Seeds 100–103 test generalisation to additional layouts. The geometric
  scan covers 0–159. No policy was trained.
- **Observation.** The team receives encoder positions and velocities
  (`q`, `dq`) for both robots and a HUD with elapsed time, deadline,
  collected specimen IDs, score, milestone count and terminal status.
  With rendering enabled it also receives a 1280 × 720 `overview` and
  640 × 360 `fire_head`, `fire_wrist`, `water_head`, `water_wrist` RGB
  arrays, uint8 in height × width × 3 order. The raw observation contains
  no seed, true object coordinates, grasp success or contact flags.
- **Assumptions.** The scripted baselines know the surveyed docking points
  and the role ordering. They use encoder feedback to wait at obstructions.
  Their results measure the consequences of the plan under simulation,
  without a visual localisation or learning challenge. The simulation
  clock pauses while the controller computes.

### Connect a controller

Use [`instruction()`](env/controls.py) for the common objective and give
the policy the return value of `observe()`. Select one control mode per
episode. Use a fresh process for another reset.

```python
from env.controls import Controller, instruction
from env.temple_env import TempleEnv

team = Controller(TempleEnv(seed=20, render=True))
goal, obs = instruction(), team.observe()
while not obs["hud"]["ended"]:
    # Replace this two-robot hold with a policy of (goal, obs).
    actions = {r: {"action": "hold", "seconds": 0.5} for r in obs["robots"]}
    obs = team.call(actions)
```

`Controller.call` runs numeric tools concurrently for a bounded interval
(default 10 s). Select `drive(x, y, yaw)` in world metres and radians,
`tool(z, reach)` for height and forward reach of the downward hand in
metres, `grip(gap)` for total opening in metres or `hold(seconds)`.
The simulator can block any of these movements. An unreachable IK target
raises a value error. Reobserve to judge progress. These are primitive
commands. The scripted grasp, press/hold, pull and push sequences combine
them with driving in [the skill implementation](env/skills.py).

For direct control, `Controller.step({robot: q_goal})` takes a 10 Hz
reference, interpolated across ten servo updates. The lower-level
`TempleEnv.step({robot: (q, dq)})` advances one servo update. The
[13-coordinate order](env/robot.py) is base x and y (m), yaw (rad), lift
(m), arm joints 1–7 (rad), and both finger displacements (m). Velocities
use the corresponding units per second. Omitted robots maintain their
targets. Positions are absolute, with +x toward the exits and +z up.
To exercise another scripted policy in the runner, add a function taking
one environment to [plans.py](policies/plans.py), then use `--try NAME`.
The default runner is headless. Use the example above for RGB episodes.

### Physical scope

The arms, grippers, base hulls, interacting objects and partitions collide.
The hand uses opposed friction contacts. The crate moves under bumper
contact. Gate, deck and lever drives act on physical joints. The base
approximates omnidirectional wheels with force-limited planar joints,
yaw and tyre contacts. It cannot tip. Joint gravity compensation and
simplified convex collision surfaces reduce simulation cost. A grate
has a continuous supporting hull above the recessed bed. Hazard effects
are footprint rules. Liquid, chemistry, heat transfer, cloth, breakage
and individual tyre slip are outside the model. Rubble, barrels and
pipes are visual dressing. [Asset details](ASSETS.md) include the
official arm, every downloaded scan and the procedural geometry.

## Run it

Install [Isaac Lab 2.3.2 with Isaac Sim 5.1.0](https://isaac-sim.github.io/IsaacLab/v2.3.2/source/setup/installation/pip_installation.html)
and accept the simulator licence. Keep the same Python 3.11 interpreter.
The public Panda must resolve via Isaac Lab or `FW_PANDA_USD`. Allow network
access on the first launch. FFmpeg with libx264 and ffprobe are needed for
films. Start at the repository root.

```bash
T=tasks/fireboy-watergirl-temple-gate
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
python -c "import isaacsim"
(cd "$T" && python -m env.get_assets)
(cd "$T" && python -m unittest discover -s tests -t . -v)
python -S "$S/scan_layouts.py" "$T" --seeds 0-159
python "$S/run_trials.py" "$T" --try nothing --seeds 0
python "$S/run_trials.py" "$T" --replay --only win --seeds 0-1
python "$S/run_trials.py" "$T" --try cross_goo_bypass --off goo_fatal --seeds 0-3
python "$S/run_trials.py" "$T" --replay --only win --seeds 100-103
python "$S/check_task.py" "$T" --strict
```

On systems without Isaac, `python3 -S -m unittest discover -s tests -t . -v`
from the task directory runs the standard-library checks and explicitly skips
the ten physics tests. `python3 -S -m analysis.audit` checks the published
event evidence, extra controls and two complete state logs without a simulator.
Automatic hosted simulation is disabled with `on_github: null`.

### Repeat the comparison

For an existing results table, `python "$S/run_trials.py" "$T" --replay`
repeats and compares all rows. A fresh code-only checkout can generate the
table as follows. Synchronise the workers before merging.

```bash
for i in $(seq 1 12); do
    python "$S/run_trials.py" "$T" --part "$i/12" &
done
wait
python "$S/run_trials.py" "$T" --merge
python "$S/run_trials.py" "$T" --only win --seeds 100-103
python "$S/run_trials.py" "$T" --try nothing --seeds 0-15
python "$S/run_trials.py" "$T" --try cross_goo_bypass --off goo_fatal --seeds 0-15
```

For one CPU worker replace the loop, wait and merge with
`python "$S/run_trials.py" "$T"`. On shared hosts
hide GPU device nodes from CPU workers, as Kit may probe devices at
startup. Use an isolated idle RTX device for the render steps. The
launcher disables multi-GPU rendering. `FW_RENDER_GPU` selects the visible
renderer index, normally 0 when only one device is bound. Keep
`CUDA_VISIBLE_DEVICES` unset.

### Reproduce the visuals

Use the same Pillow text layout as the renderer when checking encoded
glyphs. The release uses RAQM. On macOS with Homebrew FriBidi, make it
discoverable by running `export DYLD_FALLBACK_LIBRARY_PATH="$(brew --prefix fribidi)/lib"`
before starting Python. Confirm that `PIL.features.check('raqm')` returns true.

From the task directory after fetching the assets, run the following on
one RTX device. The fourth PNG is replaced by the four **online** sensors
captured together at the same 4.70 s instant.

```bash
python -m env.render results/games/win-0.json.gz --out downloads
python -m env.live_cameras results/games/win-0.json.gz --out recordings/cameras
cp recordings/cameras/issue_04_robot_camera.png downloads/
python -m env.film results/games/win-0.json.gz --name win --samples 4 --settle 7
python -m env.film results/games/lose-0.json.gz --name lose --samples 4 --settle 7
python -m analysis.highlights
python -m analysis.audit_media --pages --write
python -S -m analysis.figures
```

[Whole room](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v1/issue_01_whole_scene.png) ·
[Object details](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v1/issue_02_objects_closeup.png) ·
[Gate transfer](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v1/issue_03_robot_at_work.png) ·
[Policy cameras](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v1/issue_04_robot_camera.png)

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `cooperate_and_hold` | 16/16 | 0 | 81.54 | 6 | 100 |
| Losing plan | `rush_without_holding` | 0/16 | 16 | 125 | 2 | 25 |
| Losing plan, tested rule off | `rush_without_holding` | 16/16 | 0 | 80.41 | 6 | 100 |
| Shortcut | `cross_goo_bypass` | 0/16 | 0 | 14.02 | 2 | 25 |
| Winning plan, new seeds | `cooperate_and_hold` | 4/4 | 0 | 81.8 | 6 | 100 |
<!-- /results -->

- Videos: [cooperate](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v1/win.mp4) and [rush](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v1/lose.mp4).
  Both films, the four reference stills, and one full state recording per declared seed (`0–15`) are archived at fixed revision `v1` in [`lyang116/fireboy-watergirl-temple-gate`](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/tree/v1) (see [ASSETS.md](ASSETS.md) for the download command) and are also reproducible locally with the commands above. The two input records
  [win](results/games/win-0.json.gz) and [lose](results/games/lose-0.json.gz)
  are part of the repository.
- [Paired controls](results/counterfactuals.csv) add 16 zero-action timeouts
  and 16 successful sump crossings with toxicity disabled. The nonlethal bypass
  saves 7.23–8.02 s on every pair and skips two milestones. The clock
  advances only during simulation. All figures are from scripted policies
  with a known survey.
- [Measurements](results/calibration.json) and [live sensor checks](results/live.json)
  accompany the [trial table](results/trials.csv), [replay checks](results/replay.csv)
  and [local media checksums](results/media.json). The three checks target
  this simulator and decision. No hardware, learned-policy or original-game
  performance is inferred.

## Work record

Proposal author `xsb2lyang` defined the cooperative comparison. The task
specification supplied the robot choice, acceptance tests and the core
team’s visual feedback. Game2Sim's Arctic Station reference task informed the actuation and rendering workflow. Codex wrote
and tested this standalone adaptation, inspected the rendered views and
assembled the evidence. Human engineering time was not logged. Independent
review remains separate from these checks. [NOTES.md](NOTES.md) records
the apparatus, rejected variants, reproduction steps and limitations.
