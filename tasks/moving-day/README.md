# Moving Day · two Unitree H1 robots

## Task
Draft cooperation and scheduling experiment. The game mapping is open. This original courtyard layout has not been verified against a shipped level. [Watch the full 1 m doorway run](media/Moving-Day-1m-Full.mp4) · [Watch the wide-door parallel run](media/Moving-Day.mp4).

![Two robots lifting a long table](media/pair.png)

## Central doorway

The opening is 2.30 m high with a 55 mm sill. Seed 0 reproduces the 3.16 m doorway in the original videos. Choose a seed for a repeatable layout or specify a clear width from 1.0 to 3.6 m. The recording stores the width so the renderer rebuilds the same door.

    python -m env.play --seed 2
    python -m env.play --width 1.25
    python -m env.render

| Seed | Opening | Long tables | First two short tables |
|---|---|---|---|
| 0 | 3.16 m | Side by side | Parallel |
| 5 | 2.20 m | Tandem | Parallel |
| 1 | 1.50 m | Tandem | Sequential |
| 2 | 1.00 m | Tandem | Sequential |

Below 3.0 m, the H1s pivot 90 degrees around the table centre, cross in single file with the leader walking backwards, then pivot back. The grasp locations drive a torque on the free table. The simulator checks its orientation before crossing. To leave space for this manoeuvre the pickup row moves 0.70 m farther into the yard, so timings across widths also include different travel distances. Empty robots queue below 2.1 m. The gait and clearance thresholds are scripted.

![Central passage](media/portal.png)

## Run it

Use Python 3.11 from this directory. Leave assertions enabled.

    python -m pip install -r env/requirements.txt
    python -m tests.check
    python -m env.play
    python -m env.play serial
    python -m env.render bed
    python -m env.render

The first check verifies 21 mesh hashes, rejects illegal assignments and repeats both schedules. The two move commands write NPZ trajectories and JSON timings. Simulation is CPU-only. Rendering requires OpenGL, FFmpeg with H.264 and Arial Bold or DejaVu Sans Bold. The video plays at 2× speed with a real-time threshold close-up.

## Flexible bedding

[Watch the bedding close-up](media/Bedding.mp4) · [Final overhead view](media/finished.png)

![Both H1s unfolding the quilt](media/unfolding.png)

The quilt stays folded during transport. After all five placements, the controller copies the robot and furniture state and clock into the flex scene. It runs two 2 ms physics steps per control cycle. The quilt has bending and stretching elasticity, self-contact and mattress friction. Springs hold the head edge. Each end effector must approach a free corner within 35 mm before a force-limited spring engages. The controller lifts, unfolds, lowers and releases both corners, then waits 1.1 s before measuring. These parameters have not been calibrated against real bedding.

The close-up slows down the pull. The full movie uses the recorded poses. On the parallel pilot, coverage rose from 51.48% to 92.54%, the wrinkle proxy fell from 11.24 mm to 0.44 mm and the final foot-edge spread was 8.25 mm.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `parallel` | 4/4 | 0 | 185.21 | 6 | 0.01 |
| Losing plan | `tables_only` | 0/4 | 0 | 175.64 | 5 | 0 |
| Losing plan, tested rule off | `tables_only` | 4/4 | 0 | 175.64 | 5 | 0.01 |
| Shortcut | `cut_through_wall` | 0/4 | 0 | 0 | 0 | 0 |
<!-- /results -->

Two robots move two long and three short tables to marked spots, then pull two corners of one flexible quilt to the foot of the bed. A long table needs two distinct robots at opposing handles. A short one uses one robot. Compare concurrent and sequential short carries where space permits. Both schedules use sequential carries in narrow openings. Minimize simulated completion time, excluding the end hold.

The fixed-layout pilot took 147.144 s with concurrent carries and 165.620 s with sequential carries. See tests/check.py for placement, velocity, orientation, assignment and quilt checks. No optimality claim.

The [trial table](results/trials.csv) and [event logs](results/traces) cover four conditions. The parallel plan completes both stages. On seed 0, stopping after delivery fails at 137.58 s and succeeds at the same time with only the bedding requirement disabled. A direct path through the wall is rejected before motion. The serial schedule is a separate timing comparison.

From the repository root, use the same Python environment to replay and validate:

    python skills/game2sim/scripts/run_trials.py tasks/moving-day --replay
    python skills/game2sim/scripts/check_task.py tasks/moving-day

## Environment

The scripted controller has access to poses and the layout. Pelvis and joint trajectories are prescribed, with robot collision proxies enabled against the doorway assembly only. A compliant fixture applies forces and torques to free tables. The two-person rule is enforced by the scheduler. A 21 × 17 MuJoCo flex grid models the quilt during bedding. Dynamic balance, friction-based finger grasping and collision-free walking have not been demonstrated. The bed starts with pillows in place.

Seeds select one of four door widths. Furniture destinations are fixed. Failure videos and original-game evidence are still missing. No claim has been confirmed. See ASSETS.md for credits.

## Work record

@jiegenghua proposed the scenario and task requirements. Codex assisted with implementation, checks, rendering and documentation. Human verification is pending.
