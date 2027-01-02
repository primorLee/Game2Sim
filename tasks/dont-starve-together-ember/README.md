# Ember / Night Watch

## Task

Keep three campfires lit until dawn with one Stretch 3 and six logs. Two campers rely on each fire. Which camp should the robot visit next when the closest fire has more fuel than a distant one?

- Proposal: [Game2Sim #68](https://github.com/primorLee/Game2Sim/issues/68)
- Videos: [Guard succeeds](https://raw.githubusercontent.com/jiegenghua/Game2Sim/a4d223c89e537761d24c56b36a84d8df667f44c1/previews/ember/night-watch/guard-0-watch.mp4) · [Nearest first loses](https://raw.githubusercontent.com/jiegenghua/Game2Sim/a4d223c89e537761d24c56b36a84d8df667f44c1/previews/ember/night-watch/nearest-0-final.mp4)

## Environment

MuJoCo simulates the wheels, gripper contacts, lifting and release. The scripted controller travels along one service path with wheel feedback. Each camp has two assigned free logs. Seeds vary the log positions, rocks and forest. Fire, people and the attack sequence are visual effects. The simulation clock stops at the first loss.

The planner has access to the layout and fuel deadlines. In `policies/plans.py`, `choose(policy, now, position, layout, expiry, delivered, dawn)` returns the next camp index or None to wait. It evaluates pending visit orders after every delivery. Guard prioritizes feasible schedules, nearest minimizes time to the next delivery, one_round stops after one log per camp, and nothing waits from the start.

## Run it

Use Python 3.11 with assertions enabled. From this task directory run

    python -m pip install -r env/requirements.txt
    python -m unittest discover
    python -m env.watch 0 guard
    python -m env.watch 0 nearest
    python -m env.movie

Each watch command resets the scene and writes a JSON report and an NPZ trajectory. Use no-burn for the nearest-first diagnostic with expiry termination disabled. Rendering requires OpenGL, FFmpeg with libx264 and Arial Bold or DejaVu Sans Bold. Run `python -m tests.check` for the original twelve-case regression.

From the repository root, run

    python skills/game2sim/scripts/run_trials.py tasks/dont-starve-together-ember --replay
    python skills/game2sim/scripts/check_task.py tasks/dont-starve-together-ember --strict

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `guard` | 4/4 | 0 | 212 | 6 | 1 |
| Losing plan | `nearest` | 0/4 | 0 | 40 | 4 | 0.19 |
| Losing plan, tested rule off | `nearest` | 4/4 | 0 | 212 | 6 | 1 |
| Shortcut | `one_round` | 0/4 | 0 | 145 | 4 | 0.68 |
<!-- /results -->

[Trial table](results/trials.csv) · [Event traces](results/traces)

The nearest-first plan serves the middle fire while the left fire expires at 40 s. With expiry termination disabled the same plan finishes its deliveries. One log per fire delays the first loss until about 145 s. See [rules](RULES.md) for scoring.

## Work record

@jiegenghua designed the scenario and requested the comparisons. Codex assisted with implementation, rendering, tests and documentation. The linked videos show the original seed-0 pilot. See [notes](NOTES.md) for limitations and [asset credits](ASSETS.md) for model provenance.
