# Pipe Mania: lay the pipe before the flooz comes

A wheeled robot with one arm plays one level of Pipe Mania at a workshop bench. A steel board of 5 x 5 sockets holds a fixed start piece on its west side and a fixed end piece on its east side. Pipe tiles of 54 mm lie in a dispenser rack in queue order, and together they make exactly one route from the start to the end. After a countdown of 25 s the flooz leaves the start piece and fills one piece every 20 s. The robot takes the tiles one by one, drives along the bench, and sets each into a socket without turning it, since pieces cannot be turned. A robot that builds outward from the start stays ahead of the flooz, presses the valve button for fast flow, and passes the level. One that lays the same tiles in the same order, but each into the matching cell nearest the end piece, leaves the cell next to the start empty, and the flooz spills there. A high score means the flooz reached the end piece: a benchmark score of 100.

## Task

- Task ID: `pipe-mania-flooz`
- Proposal: [#181](https://github.com/primorLee/Game2Sim/issues/181)
- Authors, three at most, and what each one did: Henry Shen, who asked for the task, set its limits, and is responsible for it. An AI assistant chose the game and built the task, see the work record
- Others who helped: none
- Ability: Thinking ahead
- Length: in every trial of the winning plan, 9 to 11 scored sub-goals (each of the 8 to 10 pieces of the route that the flooz fills, and the level) and 2 kinds of action that count: driving and pressing a button. The robot also grasps and places, which the list of 2 January 2027 no longer counts
- Decision being tested: with the same queue of tiles taken in the same order, whether the robot sets each tile into the free cell of the route that the flooz reaches first, or into the matching cell nearest the end piece
- Changes to the rules of the game: a small board, a queue drawn to fit one route, no cross pieces, and own times. See [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and numpy 2.6.0 on Python 3.12 (`env/requirements.txt`). Trials need only a CPU, 10 to 45 s of wall time each on one core. Videos need OpenGL through EGL, and Pillow and imageio with ffmpeg
- Robot: wheeled base, gripper, 1 in total. A Franka Emika Panda arm with its two-finger hand (the models of [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie)) on a Clearpath Ridgeback, an omnidirectional base of 0.96 x 0.79 m, with the arm on a column of 0.30 m, 0.15 m ahead of the middle of the base, so that it works at a bench of 0.90 m. Everything that belongs to the arm and its hand stands in `env/robot.py`
- The other robots that play this level: a Universal Robots UR5e arm with a Robotiq 2F-85 gripper, in [`pipe-mania-flooz-ur5e`](../pipe-mania-flooz-ur5e) and a Kinova Gen3 arm with 7 joints and a Robotiq 2F-85 gripper, in [`pipe-mania-flooz-gen3`](../pipe-mania-flooz-gen3). All stand on the same base, in the same scene, with the same rules, seeds, and plans. Three models of one type: each is an arm with a two-finger gripper on a wheeled base. The three folders differ only in `env/robot.py`, `env/assets.json`, `task.json`, and the pages
- What the policy sees: through `agent/tools.py`, the picture of a camera on the robot's head, of a player's camera over the bench, or of one over the board, and the screen of the game: the countdown, whether the flooz flows and how fast, the DIST counter (pieces still to fill before the minimum), the points, and the pieces waiting in the dispenser, front first. Which cells hold which piece and which hold flooz, a model has to see in the picture. Our scripted plans read the true state instead, see below
- Renderer: the renderer of MuJoCo 4.2.0 (OpenGL through EGL) draws everything, live while a trial runs: the pictures of `look` for a model, the pictures in the pull request, and the videos. `tools/render.py` plays a recording back through the same renderer. Nothing is rendered again in another program
- What the policy controls: through `agent/tools.py`, tools that take time in the simulation: `look`, `go` (to the start, a place of the rack, a column of the board, or the valve), `pick` (a row), `place` (a row, without turning), `press`, `release`, and `wait` (at most 30 s). They report only what a person would notice, such as whether the fingers closed on something. Underneath, the base follows velocity commands and the arm follows joint targets at 100 Hz, physics at 500 Hz
- Start and seeds: a seed draws the rows of the start and end piece, a route of 8 to 10 cells between them whose first piece comes again at place 3 or later of the queue (so that the decision matters), and shifts each tile on the rack by up to 4 mm. Seeds 0 to 15 are the seeds of the table and were also used while building. Seeds 16 to 31 are new seeds that nobody used while building: the winning plan was played on them once, and they have lines of their own in the table. Nothing is trained
- Your own policy: add a function `def my_plan(task)` to `policies/plans.py`. It gets the running task (`env/trial.py`, class `Task`) and returns nothing. A policy for a model should only use `agent.tools.Tools(task)`. `task.skills`, `task.sim`, and `task.layout`, which holds the route, are for scripted plans. `agent/play.py` connects a function that gets an observation (instruction, picture, screen) and returns a tool call. `run_trials.py tasks/pipe-mania-flooz --try <its name>` plays a function of `policies/plans.py` and leaves the table alone
- What is simplified:
  - The flooz is not a fluid. The rules move it from piece to piece by the clock, and the video draws it green in every filled piece
  - Tiles are boxes with a channel drawn on top. A tile counts as set into a socket when it rests on the plate within 15 mm of the socket's centre; the sockets have no walls
  - The base slides and turns without wheels, with speed and acceleration limits of our own below those of the Ridgeback. It cannot tip
  - The arm has gravity compensation, as the real Panda's controller does, within the torque limits of Menagerie. The gripper squeezes with up to 70 N, the finger pads have friction 2.0 and stiffer contacts. `env/robot.py` holds these numbers
  - The look is a workshop with brick and plaster walls, a wooden bench, a pegboard, cabinets, and lamps, textures made by code. It is drawn only, so the trials of the table run without it

## Run it

```bash
cd tasks/pipe-mania-flooz
pip install -r env/requirements.txt
python env/fetch_assets.py        # the robot of env/robot.py from MuJoCo Menagerie, at a fixed commit, checked by SHA-256
cd ../..
python skills/game2sim/scripts/run_trials.py tasks/pipe-mania-flooz --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/pipe-mania-flooz --replay
python skills/game2sim/scripts/check_task.py tasks/pipe-mania-flooz
```

The fastest way to repeat one row: `python skills/game2sim/scripts/run_trials.py tasks/pipe-mania-flooz --replay --seeds 0 --only shortcut`, a few seconds on one CPU core. A winning trial takes about 40 s.

Recordings and videos, from the task folder, with Pillow and imageio-ffmpeg installed:

```bash
python tools/record.py win 0                      # recordings/win-0.npz and .json: poses, joints, contacts, board, flooz, score, events, actions at 20 Hz
MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 172.08 | 1934.38 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 45 | 0 | 0 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 186.79 | 2212.5 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 7.01 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 168.47 | 1915.62 | 100 |
<!-- /results -->

- Videos: [a win, seed 0](https://huggingface.co/datasets/HanyueShen/pipe-mania-flooz/resolve/v2/win-0.mp4), [a loss, seed 0](https://huggingface.co/datasets/HanyueShen/pipe-mania-flooz/resolve/v2/lose-0.mp4), and [the shortcut, seed 0](https://huggingface.co/datasets/HanyueShen/pipe-mania-flooz/resolve/v2/shortcut-0.mp4), 1280 x 720. The main picture is a player's view over the bench, with the robot's head camera and a view of the board from above in small pictures, and the countdown, DIST, points, queue, plan, seed, and speed factor on the screen. The recordings of all 16 seeds for the winning and the losing plan are in [the same dataset](https://huggingface.co/datasets/HanyueShen/pipe-mania-flooz/tree/v2/recordings), tag `v2`. The other robots win on seed 0 too: [with the UR5e](https://huggingface.co/datasets/HanyueShen/pipe-mania-flooz/resolve/v2/ur5e/win-0.mp4) and [with the Gen3](https://huggingface.co/datasets/HanyueShen/pipe-mania-flooz/resolve/v2/gen3/win-0.mp4), and their recordings are in [`ur5e/recordings`](https://huggingface.co/datasets/HanyueShen/pipe-mania-flooz/tree/v2/ur5e/recordings) and [`gen3/recordings`](https://huggingface.co/datasets/HanyueShen/pipe-mania-flooz/tree/v2/gen3/recordings). The videos and recordings were made with commit `8b10476`; the trials of the table were played again with `f46fc4c`, which changed only what happens when `no_turning` is off and a turned tile is set onto a taken cell, which no plan of the table does, and all 80 ended with the same numbers, so the recordings show the same trials, though the code hash in their .json is that of `8b10476`
- What was checked in the original game, and what only in simulation: nothing was checked by playing the game. The rules rest on manuals and pages that a second assistant (Codex) found and quoted, see RULES.md, and Henry Shen has checked them and the task before submission. Everything else was checked only in simulation
- Checks that do not pass or do not apply, and why: all three checks of `check_task.py` pass. One line of [what a task needs](https://github.com/primorLee/Game2Sim/blob/main/CONTRIBUTING.md#what-a-task-needs) is not met: since 2 January 2027 grasping and placing no longer count as kinds of action, and the winning plan then has two kinds, driving and pressing, where three are asked
- How the trials ended: the winning plan by `reached_end_piece` in all 16, with every piece of the route filled, and in all 16 new seeds (16 to 31) as well. The losing plan by `flooz_spilled` in all 16, at 45 s, when the flooz left the start piece into the empty cell next to it. With `flooz_countdown` off, the flooz waited for the valve and the losing plan reached the end piece in all 16. The shortcut by `level_failed` in all 16, when it lifted the end piece (`moved_fixed_piece`)
- Shortcuts tried: moving the fixed end piece next to the start piece, so that no pipe is needed. It ends the level at the lift. With `fixed_pieces` off (`run_trials.py tasks/pipe-mania-flooz --try shortcut --off fixed_pieces`, seed 0) the robot sets the end piece next to the start and presses the valve, and the level still fails at 21.3 s with `moved_fixed_piece` in the trace, because the flooz passed fewer pieces than the minimum. The same is in `tests/test_rules.py`. By the rules alone, in the tests: taking a tile out of queue order, setting one in turned, and lifting a filled piece. Each ends the level. Not tried: pushing tiles along the bench, or pressing the valve before any tile lies
- Does it matter how well the work is done: not measured. A tile must rest within 15 mm of its socket, and the time per tile decides how far ahead of the flooz the robot stays

## Work record

- Human hours: not recorded for the build. Henry Shen reviewed the task and its verification results before submission
- What an AI assistant did, and who verified it: This is prepared with the assistance of Claude Code and Codex. Claude Code (Opus 5.5) implemented the task; Codex found rule sources. Henry Shen verified the task and the AI-assisted work before submission. On 2 January 2027 Claude Code (Opus 5.5) also moved the robot into `env/robot.py` and added the UR5e and the Gen3, each in a task folder of its own.
- Attempts that failed, and what fixed them: see NOTES.md
- Help from the core team: none
- Known limits: the rules were checked against their sources by Henry Shen before submission; they were not checked by playing the game. One level only, with a small board and no cross pieces. The queue always fits one route, so the game's choice of where to put an unneeded piece is gone. No model has played the tools. The decision is of the same kind on every seed: build from the start. A fixed piece or a tile on the board that is pushed, not lifted, is not detected as moved. Three robot models of one type: all are arms with two-finger grippers on the same wheeled base, and there is no humanoid and no dexterous hand
