# Play Football

## Task

[Watch the complete G1 match (7–7)](media/Play-Football.mp4)

Two teams of two Unitree G1s compete for 60 seconds. Blue attacks right. The higher goal count wins and equal scores draw. See [rules](RULES.md).

## Environment

A seeded controller runs at 50 Hz. MuJoCo advances a free ball at 250 Hz with drag, rolling, pitch and goal-frame contacts. A distance-gated kick sets the ball velocity. The players use scripted planar movement and separation. Four articulated 29-DoF G1 models replay these trajectories. No balance controller, contact-driven foot strike or camera policy is claimed.

## Run it

From the task directory with Python 3.11:

    python -m pip install -r env/requirements.txt
    python -m unittest discover
    python -m env.render match.mp4

The video shows combine versus combine on seed 3 with a two-second final scoreboard. It requires OpenGL, FFmpeg and Arial Bold or DejaVu Sans Bold. For the benchmark use the repository root:

    python skills/game2sim/scripts/run_trials.py tasks/play-football --replay
    python skills/game2sim/scripts/check_task.py tasks/play-football

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `combine` | 3/4 | 0 | 60 | 11 | 3.75 |
| Losing plan | `nothing` | 0/4 | 0 | 60 | 0 | -19.75 |
| Shortcut | `solo` | 2/4 | 0 | 60 | 7 | -11.25 |
<!-- /results -->

The benchmark compares blue strategies against the same red chase policy. The cooperative team lost seed 2. This is a competitive pilot with no guaranteed winner. The no-action team forfeits restarts. The solo plan leaves a teammate idle. Goal difference ranks blue performances.

## Work record

Original small-sided scenario requested by @jiegenghua. Codex implemented the prototype, tests and rendering. Human review pending.
