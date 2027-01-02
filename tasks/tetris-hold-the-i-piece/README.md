# Tetris: hold the I piece for four lines at once

A wheeled robot with one arm plays one short round at a tabletop Tetris machine in an arcade. A stack already lies in the well, with one column open for four rows. Five pieces lie on a rack in the order in which they are dealt, and the long I piece is the third. The robot presses start, carries each piece to the well, turns it, and lays it between blocks that leave it 4 mm. The round asks for 800 points, which only four lines at once can give. A robot that drops the I piece into the open column as soon as it may gets its first points early and ends with 500 or 600. One that puts it into the hold place and plays it last clears four lines together. A high score means the goal: 800 points, a benchmark score of 100.

## Task

- Task ID: `tetris-hold-the-i-piece`
- Proposal: [#184](https://github.com/primorLee/Game2Sim/issues/184)
- Authors, three at most, and what each one did: Henry Shen, who asked for the task, set its limits, and is responsible for it. An AI assistant chose the game and built the task, see the work record
- Others who helped: none
- Ability: Thinking ahead
- Length: in every trial of the winning plan, 6 scored sub-goals (five pieces locked, each of which brings the round closer to its end, and one clear of four lines) and 3 kinds of action that count: driving, turning a piece, and pressing a button. The robot also grasps and places the five pieces, one of them into hold, which the list of 2 January 2027 no longer counts. The turn is a turn of the wrist with the piece held over the well, before it is lowered and laid, and the piece is laid with 0 to 3 quarter turns as the layout asks
- Decision being tested: whether the robot plays the I piece when it is dealt, or puts it into hold and plays it last
- Changes to the rules of the game: the well lies flat and nothing falls, so a piece locks only where it could have dropped; the round starts with a stack, has five pieces, a goal, and a clock. See [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and numpy 2.6.0 on Python 3.12 (`env/requirements.txt`). Trials need only a CPU, about 15 s of wall time each on one core. Videos need OpenGL through EGL, and Pillow and imageio with ffmpeg
- Robot: wheeled base, gripper, 1 in total. A Franka Emika Panda arm with its two-finger hand (the model of [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie)) on a Clearpath Ridgeback, an omnidirectional base of 0.96 × 0.79 m, with the arm on a column of 0.30 m so that it works at a table of 0.90 m. Everything that belongs to the arm and its hand stands in `env/robot.py`. Three robots of different models play this level, each in a folder of its own, on the same seeds and with the same rules: [`tetris-hold-the-i-piece`](../tetris-hold-the-i-piece) with the Panda, [`tetris-hold-the-i-piece-ur5e`](../tetris-hold-the-i-piece-ur5e) with the UR5e, and [`tetris-hold-the-i-piece-gen3`](../tetris-hold-the-i-piece-gen3) with the Gen3. All three are arms with a gripper on the same wheeled base. What had to change for each is in its `RULES.md`
- What the policy sees: through `agent/tools.py`, the picture of the camera on a mast at the back of the base or of a fixed camera over the table, and the screen of the game: the board, the queue, the hold, the score, the lines, the goal, and the clock. Our scripted plans read the true state instead, see below
- What the policy controls: through `agent/tools.py`, tools that take time in the simulation: `look`, `press_start`, `pick` (from one of the five places of the rack or from hold), `place` (a column from 0 to 9 and 0 to 3 quarter turns to the left), `place_on_hold`, `release`, and `wait` (at most 30 s). They report only the gap of the fingers. `pick` aims with the true pose of the piece at that place, in place of a grasp detector on the picture. This is privileged information for the controller, and a result has to say so. Underneath, the base follows velocity commands and the arm follows joint targets at 100 Hz, physics at 500 Hz
- Start and seeds: a seed draws the open column, the stack, which four pieces come with the I piece and in which order, and shifts each piece on the rack by up to 1 cm and turns it by up to 0.15 rad. Every layout can be won by construction: the generator lifts the four pieces off a full block of four rows. Seeds 0 to 15 are the seeds of the table and were also used while building. Seeds 100 to 115 are for testing the winning plan. Seeds 100 to 103 were played once before the last changes of the code, the other twelve were first played with the version before the last change of a rule, and nothing was changed because of them. Nothing is trained
- Your own policy: add a function `def my_plan(task)` to `policies/plans.py`. It gets the running task (`env/trial.py`, class `Task`) and returns nothing. A policy for a model should only use `agent.tools.Tools(task)`, as `tests/test_reset.py` does. `task.skills`, `task.sim`, and `task.layout`, which holds the column and turn of each piece, are for scripted plans. `agent/play.py` connects a function that gets an observation (instruction, picture, screen) and returns a tool call. `run_trials.py tasks/tetris-hold-the-i-piece --try <its name>` plays a function of `policies/plans.py` and leaves the table alone
- What is simplified:
  - The well lies flat. Gravity of the game is a rule: a piece that could not have dropped to where it lies, or that nothing supports, does not lock
  - When a piece locks, its body leaves the scene and fixed blocks of its colour take its place, without the knob. Rows vanish and move down by the rules. These are the only things that the rules move. Until then a piece is a free body that only friction holds
  - Each piece has a square knob for the fingers, 28 mm wide, over the middle of its mass
  - The base slides and turns without wheels, as the Skill allows, with speed and acceleration limits of our own below those of the Ridgeback. It cannot tip, and it floats 2 mm above the floor
  - The arm has gravity compensation, as the real Panda's controller does, within the torque limits of Menagerie. The gripper of Menagerie was stiffened to squeeze with up to 70 N, the continuous force of the real hand. The finger pads have friction 2.0 and stiffer contacts, as references/physics.md asks
  - The look is an arcade room with a carpet, painted brick, neon strips, ten cabinets, and stools, made by code. It is drawn only, so the trials of the table run without it

## Run it

```bash
cd tasks/tetris-hold-the-i-piece
pip install -r env/requirements.txt
python env/fetch_assets.py        # the Panda of MuJoCo Menagerie, at a fixed commit, checked by SHA-256
cd ../..
python skills/game2sim/scripts/run_trials.py tasks/tetris-hold-the-i-piece --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/tetris-hold-the-i-piece --replay
python skills/game2sim/scripts/check_task.py tasks/tetris-hold-the-i-piece
```

The fastest way to repeat one row: `python skills/game2sim/scripts/run_trials.py tasks/tetris-hold-the-i-piece --replay --seeds 0 --only win`, about 15 s on one CPU core.

Recordings and videos, from the task folder, with Pillow and imageio-ffmpeg installed:

```bash
python tools/record.py win 0                      # recordings/win-0.npz and .json: poses, joints, contacts, board, score, events, actions at 20 Hz
MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 183.43 | 800 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 167.34 | 575 | 71.88 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 167.34 | 800 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 106.73 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 184.1 | 800 | 100 |
<!-- /results -->

- Videos: [a win, seed 0](https://huggingface.co/datasets/HanyueShen/tetris-hold-the-i-piece/resolve/v2/win-0.mp4), [a loss, seed 0](https://huggingface.co/datasets/HanyueShen/tetris-hold-the-i-piece/resolve/v2/lose-0.mp4), and [the shortcut, seed 0](https://huggingface.co/datasets/HanyueShen/tetris-hold-the-i-piece/resolve/v2/shortcut-0.mp4), 1280 × 720, with the Panda. The other two robots: [a win of the UR5e, seed 0](https://huggingface.co/datasets/HanyueShen/tetris-hold-the-i-piece/resolve/v2/ur5e/win-0.mp4) and [a win of the Gen3, seed 0](https://huggingface.co/datasets/HanyueShen/tetris-hold-the-i-piece/resolve/v2/gen3/win-0.mp4). The main picture follows the work from behind the robot, and small ones show the player's view of the well and the robot's own camera. The recordings of all 16 seeds for the winning and the losing plan, and of the shortcut, are in [the same dataset](https://huggingface.co/datasets/HanyueShen/tetris-hold-the-i-piece/tree/v2/recordings), tag `v2`, those of the other two robots in `ur5e/recordings` and `gen3/recordings`
- What was checked in the original game, and what only in simulation: nothing was checked by playing the game. The rules rest on pages of tetris.wiki that a second assistant (Codex) found and quoted, see RULES.md, and Henry Shen has checked them before submission. Everything else was checked only in simulation
- Checks that do not pass or do not apply, and why: all three pass
- How the trials ended: the winning plan by `goal_reached` in 16 of 16, and on the new seeds by `goal_reached` in 16 of 16. The losing plan by `goal_missed` in 16 of 16, with 500 points on 4, 600 points on 12. With `lines_at_once` off it completed 16 of 16. The shortcut by `out_of_turn` in 16 of 16
- Shortcuts tried: playing the later pieces first and leaving the I piece on the rack, which needs no hold. It ends the round. With `queue_order` off it reached the goal on all 16 seeds, with `played_out_of_turn` in the trace, which `task.json` lists as prohibited. These 16 rounds were played with `extra.py` of the assistant and not with `run_trials.py`, and their traces are in `results/extra/`. By the rules alone, in the tests: laying a piece under an overhang, over taken cells, or without support, and taking a piece back from hold in the same turn. They are refused. Not tried: pushing a piece along the table
- Does it matter how well the work is done: we played the winning plan on seeds 0 to 7 with an error in where it aims each piece, in a random direction. With 2 mm it completed 8 of 8, with 4 mm 4 of 8, and with 6, 8, and 10 mm none. A piece that does not fit its cells does not lock, and this plan does not correct it. These trials used the version before the last change of a rule, and they are not in the table

## Work record

- Human hours: not recorded for the build. Henry Shen reviewed the task and its verification results before submission
- What an AI assistant did, and who verified it: This is prepared with the assistance of Claude Code and Codex. Claude Code (Opus 5.6) implemented the task; Codex found rule sources and reviewed the code. The folders for the UR5e and the Gen3 were made and played by Claude Code (Opus 5.5). Henry Shen verified the task and the AI-assisted work before submission.
- Attempts that failed, and what fixed them: see NOTES.md
- Help from the core team: none
- Known limits: the rules were checked against their sources by Henry Shen before submission; they were not checked by playing the game. Nothing falls, so the time pressure of the game is gone. No model has played the tools. The decision is the same on every seed: the I piece always comes third, and holding it is always right. One level only
