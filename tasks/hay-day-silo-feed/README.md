# Hay Day · Leave room for corn

A fixed Franka Emika Panda receives five crop lots for a feed mill. The two plans use the very same lots. With two wheat in stock, a second wheat lot strands the mill without room for corn. Waiting or moving faster cannot fix the stock balance. This tests intake order independently of recipe duration, item selection or a workday deadline.

[Proposal #106](https://github.com/primorLee/Game2Sim/issues/106) · `hay-day-silo-feed` · Thinking ahead requested, classification pending. **Physics prototype.** The production scene and final footage are pending review.

## Task

- Five distinct crop admissions and four queue admissions give nine progress events. Grasp, place and press are three action types. [Rules, assumptions and references](RULES.md) explain why queued batches and finished goods differ.
- A fixed arm reaches the entire station. The capped silo, not navigation, is the variable under test. The test changes one decision at the last pair of packets. The shortcut holds the key and tries to register the final packet without letting go.

## Environment

- MuJoCo 3.13.0, Python 3.12, CPU. Development seeds 0–399, reserved training range 400–999, prototype comparison 1000–1015. The preload alternates, crop labels shuffle and the packets start up to 4 mm off centre on each axis.
- Add `def my_plan(tools):` in `policies/plans.py`. Read `tools.picture("station")` or `tools.picture("wrist")` for 640 × 360 RGB and `tools.display()` for wheat, corn and admitted orders. Call `take(slot)` for front row slots 0–2 or rear slots 3–4, left to right in the station view. Ochre is wheat and yellow is corn. Call `place()`, `press()` or `wait(seconds)`. All methods are on tools. Return when finished. Only the three reference functions get the crop labels as a string. No controller uses the randomized packet coordinates to aim.
- Actions block while MuJoCo steps at 400 Hz. The watchdog is 120 simulated seconds. Each recording in `recordings/` holds 20 Hz state samples and the terminal state, controls, contacts, gripper flags, inventory and event times.

## Run it

From the repository root

```bash
python -m pip install -r tasks/hay-day-silo-feed/env/requirements.txt
python tasks/hay-day-silo-feed/fetch_panda.py
python skills/game2sim/scripts/run_trials.py tasks/hay-day-silo-feed --try nothing
python skills/game2sim/scripts/run_trials.py tasks/hay-day-silo-feed --try shortcut --off release --seeds 17
python skills/game2sim/scripts/run_trials.py tasks/hay-day-silo-feed --replay
python skills/game2sim/scripts/check_task.py tasks/hay-day-silo-feed
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 44.06 | 4 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 31.92 | 2 | 50 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 44.05 | 4 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 43.89 | 3 | 75 |
<!-- /results -->

The [work log](NOTES.md) distinguishes development runs from the comparison. No game client or trained agent was run. Source mechanics are documented from published references. The original robot station is evaluated only in simulation.

## Work record

ymping666 selected the task and directed development. Codex assisted with research, physics, scripts, tests and documentation. Human review of the trial evidence and scene is pending.

