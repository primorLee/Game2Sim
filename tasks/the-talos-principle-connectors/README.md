# The Talos Principle: connectors around a ruined block

A wheeled robot with one arm solves one connector puzzle in a walled stone courtyard. A red emitter on the west side sends a beam, and two red receivers on the east side are hidden from it by a ruined block of stone. The robot fetches two connectors, light relays on tripods of 0.86 m, carries each one the long way round a dividing wall, stands it on the floor, and presses the link button on its head. A connector takes the beam from the nearest lit emitter or connector that it sees and passes it to every receiver it sees. Stone stops beams. When both receivers are lit the gate opens, and the robot takes the sigil behind it. What makes it hard is choosing where to stand each connector from the geometry of the ruin, and handling a tall tripod by its handle. A high score means the puzzle is solved: the sigil taken, a benchmark score of 100.

## Task

- Task ID: `the-talos-principle-connectors`
- Proposal: [#183](https://github.com/primorLee/Game2Sim/issues/183)
- Authors, three at most, and what each one did: Henry Shen, who asked for the task, set its limits, and is responsible for it. AI assistants chose the game and built the task, see the work record
- Others who helped: none
- Ability: Understanding mechanisms
- Length: in every trial of the winning plan, 6 scored sub-goals (connector c0 lit, connector c1 lit, receiver 1 lit, receiver 2 lit, gate opened, sigil taken) and 2 kinds of action that count: driving and pressing a button. The robot also grasps and places, which the list of 2 January 2027 no longer counts
- Decision being tested: where to set a connector down: at a spot that sees both its source and its receiver, around the ruined block, or on the straight line from the emitter to the receiver, where the block stands in between
- Changes to the rules of the game: a link button in place of aiming with the camera, one colour, an own clock of 300 s. See [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and numpy 2.6.0 on Python 3.12 (`env/requirements.txt`). Trials need only a CPU, 10 to 30 s of wall time each on one core. Videos need OpenGL through EGL, and Pillow and imageio with ffmpeg
- Robot: wheeled base, gripper, 1 in total. A Franka Emika Panda arm with its two-finger hand (the models of [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie)) on a Clearpath Ridgeback, an omnidirectional base of 0.96 × 0.79 m, with the arm on a column of 0.30 m, 0.15 m ahead of the middle of the base, so that it reaches the handle of a standing connector. Everything that belongs to the arm and its hand stands in `env/robot.py`
- The other robots that play this level: a Universal Robots UR5e arm with a Robotiq 2F-85 gripper, in [`the-talos-principle-connectors-ur5e`](../the-talos-principle-connectors-ur5e) and a Kinova Gen3 arm with 7 joints and a Robotiq 2F-85 gripper, in [`the-talos-principle-connectors-gen3`](../the-talos-principle-connectors-gen3). All stand on the same base, in the same scene, with the same rules, seeds, and plans. Three models of one type: each is an arm with a two-finger gripper on a wheeled base. The three folders differ only in `env/robot.py`, `env/assets.json`, `task.json`, and the pages
- What the policy sees: through `agent/tools.py`, the picture of the camera on a mast of the base or of a camera over the whole courtyard, and the screen of the game: the round clock, the score, what is lit, which links exist, whether the gate is open, and whether the sigil is taken. Our scripted plans read the true state instead, see below
- Renderer: the renderer of MuJoCo 4.2.0 (OpenGL through EGL) draws everything, live while a trial runs: the pictures of `look` for a model, the pictures in the proposal, and the videos. `tools/render.py` plays a recording back through the same renderer. Nothing is rendered again in another program
- What the policy controls: through `agent/tools.py`, tools that take time in the simulation: `look`, `go` (to stand so that the hand reaches a floor point), `go_to` (a named place), `pick` (a connector or the sigil), `place` (the held connector at a floor point), `press_link`, and `wait` (at most 30 s). `pick` and `press_link` aim with the true pose of the item, in place of a detector on the picture. This is privileged information for the controller, and a result has to say so. Underneath, the base follows velocity commands and the arm follows joint targets at 100 Hz, physics at 500 Hz
- Start and seeds: a seed moves the ruined block, the emitter, both receivers, the gate, the doorway with the purple barrier, and where the two connectors stand and how they are turned. The generator checks every layout: the emitter never sees a receiver, the straight spots see the emitter but no receiver, a good spot exists for each receiver, and every leg of every plan has a route. Seeds 0 to 15 are the seeds of the table and were also used while building. Seeds 16 to 31 are new seeds that nobody used while building: the winning plan was played on them once, and they have lines of their own in the table. Nothing is trained
- Your own policy: add a function `def my_plan(task)` to `policies/plans.py`. It gets the running task (`env/trial.py`, class `Task`) and returns nothing. A policy for a model should only use `agent.tools.Tools(task)`, as `tests/test_reset.py` does. `task.skills`, `task.sim`, and `task.layout`, which holds the good spots, are for scripted plans. `agent/play.py` connects a function that gets an observation (instruction, picture, screen) and returns a tool call. `run_trials.py tasks/the-talos-principle-connectors --try <its name>` plays a function of `policies/plans.py` and leaves the table alone
- What is simplified:
  - Beams are straight rays at the height of the lenses, 0.70 m, cast with `mujoco.mj_ray` against the stone of the scene only. The robot and the connectors do not block them
  - A connector links by a button on its head, to the nearest lit source that it sees, in place of aiming with the camera
  - The purple barrier is a rule: when a connector passes its plane, in the hand or pushed, the hand is forced open for 1.5 s, and once the connector lies still it goes back to where it stood at the start
  - The gate is a field that is solid while shut and gone while open
  - The base slides and turns without wheels, with speed and acceleration limits of our own below those of the Ridgeback. It floats 2 mm above the floor. Routes are planned on the layout and keep clear of stone and of standing connectors
  - The arm has gravity compensation, as the real Panda's controller does, within the torque limits of Menagerie. The gripper of Menagerie was stiffened to squeeze with up to 70 N, the continuous force of the real hand. The finger pads have friction 2.0 and stiffer contacts. `env/robot.py` holds these numbers
  - The look is an original ruined courtyard: paving, ashlar walls, moss, rubble, plants, and trees, made by code. It is drawn only, so the trials of the table run without it

## Run it

```bash
cd tasks/the-talos-principle-connectors
pip install -r env/requirements.txt
python env/fetch_assets.py        # the robot of env/robot.py from MuJoCo Menagerie, at a fixed commit, checked by SHA-256
cd ../..
python skills/game2sim/scripts/run_trials.py tasks/the-talos-principle-connectors --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/the-talos-principle-connectors --replay
python skills/game2sim/scripts/check_task.py tasks/the-talos-principle-connectors
```

The fastest way to repeat one row: `python skills/game2sim/scripts/run_trials.py tasks/the-talos-principle-connectors --replay --seeds 0 --only win`, about 20 s on one CPU core.

Recordings and videos, from the task folder, with Pillow and imageio-ffmpeg installed:

```bash
python tools/record.py win 0                      # recordings/win-0.npz and .json: poses, joints, contacts, beams, lit lenses, gate, score, events, actions at 20 Hz
MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 153.56 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 16 | 300 | 0 | 33.33 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 150.09 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 300 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 153.7 | 1 | 100 |
<!-- /results -->

- Videos: [a win, seed 0](https://huggingface.co/datasets/HanyueShen/the-talos-principle-connectors/resolve/v3/win-0.mp4), [a loss, seed 0](https://huggingface.co/datasets/HanyueShen/the-talos-principle-connectors/resolve/v3/lose-0.mp4), and [the shortcut, seed 0](https://huggingface.co/datasets/HanyueShen/the-talos-principle-connectors/resolve/v3/shortcut-0.mp4), 1280 × 720. The main picture follows the work from behind the robot, a small one shows the courtyard from above, and another the robot's own camera. Beams are drawn as red lines. The recordings of all 16 seeds for the winning and the losing plan are in [the same dataset](https://huggingface.co/datasets/HanyueShen/the-talos-principle-connectors/tree/v3/recordings), tag `v3`. The other robots win on seed 0 too: [with the UR5e](https://huggingface.co/datasets/HanyueShen/the-talos-principle-connectors/resolve/v3/ur5e/win-0.mp4) and [with the Gen3](https://huggingface.co/datasets/HanyueShen/the-talos-principle-connectors/resolve/v3/gen3/win-0.mp4), and their recordings are in [`ur5e/recordings`](https://huggingface.co/datasets/HanyueShen/the-talos-principle-connectors/tree/v3/ur5e/recordings) and [`gen3/recordings`](https://huggingface.co/datasets/HanyueShen/the-talos-principle-connectors/tree/v3/gen3/recordings). The shortcut was recorded again with commit `96db8a1`, whose purple barrier sends a dropped connector back to its start. The other videos and recordings were made with commit `6c808bc`; `96db8a1` changed nothing for the winning and the losing plan, and all 80 trials ended with the same numbers, so they show the same trials, though the code hash in their .json is that of `6c808bc`
- What was checked in the original game, and what only in simulation: nothing was checked by playing the game. The rules rest on pages that a second assistant (Codex) found and quoted, see RULES.md, and Henry Shen has checked them and the task before submission. Everything else was checked only in simulation
- Checks that do not pass or do not apply, and why: all three checks of `check_task.py` pass. One line of [what a task needs](https://github.com/primorLee/Game2Sim/blob/main/CONTRIBUTING.md#what-a-task-needs) is not met: since 2 January 2027 grasping and placing no longer count as kinds of action, and the winning plan then has two kinds, driving and pressing, where three are asked
- How the trials ended: the winning plan by `puzzle_solved` in all 16, and in all 16 new seeds (16 to 31) as well. The losing plan by `own_time_limit` in all 16, with both connectors lit (from the emitter or from each other) and neither receiver lit. With `beams_blocked` off it solved all 16, each trace with `beam_through_stone`. The shortcut by `own_time_limit` in all 16: the barrier made the hand drop the first connector in the doorway (`barrier_drops`) and sent it back to its start (`returned_by_barrier`), twice, and the plan gave up
- Shortcuts tried: carrying the connectors through the purple barrier, which saves the way round the dividing wall. It is blocked by the rule `purple_drops_items`. With that rule off it completes on 12 of 16 seeds (played with `--try`, not in the table, before the barrier fix of 2 January 2027, which changes nothing while the rule is off), each with `carried_through_barrier` in the trace, which `task.json` lists as prohibited. Not tried: linking a connector while it is carried (refused by the rules, tested in `tests/test_rules.py`), pushing a connector along the floor
- Does it matter how well the work is done: a connector that falls over is not linked (only one that stands upright on the floor links), and a base that touches a standing connector can push it out of its line of sight. The first version of the routes did that on 8 of 16 seeds, see NOTES.md. No trials with added errors of aim were played

## Work record

- Human hours: not recorded for the build. Henry Shen reviewed the task and its verification results before submission
- What an AI assistant did, and who verified it: This is prepared with the assistance of Claude Code and Codex. Claude Code (Opus 5.5) implemented the task; Codex found rule sources. Henry Shen verified the task and the AI-assisted work before submission. On 2 January 2027 Claude Code (Opus 5.5) also moved the robot into `env/robot.py` and added the UR5e and the Gen3, each in a task folder of its own.
- Attempts that failed, and what fixed them: see NOTES.md
- Help from the core team: none
- Known limits: the rules were checked against their sources by Henry Shen before submission; they were not checked by playing the game. One colour, so `colors_match` never decides. The decision is of the same kind on every seed: the block always hides the receivers, and the good spot always lies around it. No model has played the tools. The new seeds 16 to 31 are new layouts of the same level, not new levels. One level only. Three robot models of one type: all are arms with two-finger grippers on the same wheeled base, and there is no humanoid and no dexterous hand
