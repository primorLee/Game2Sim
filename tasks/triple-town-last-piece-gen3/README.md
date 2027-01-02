# Triple Town: where the last piece of a group goes, played by a Gen3

A wheeled robot with one arm plays one short round of Triple Town on the landscape table of a planning office. A board of 6 by 6 cells already holds a few wooden pieces, and five more are dealt in a fixed order. Three connected equal pieces merge into one of the next kind, grass to bush to tree to hut, and the new piece appears where the last one was laid. The round asks for one hut. A robot that lays the last grass next to the waiting bushes and trees gets a bush, a tree, and a hut in one chain. One that fills the same cells in another order gets a bush at the far end of its group, and nothing follows. A high benchmark score means a hut: 100.

## Task

- Task ID: `triple-town-last-piece-gen3`
- Proposal: [#196](https://github.com/primorLee/Game2Sim/issues/196)
- Authors, three at most, and what each one did: Henry Shen, who asked for the task and is the author responsible for it. AI assistants designed and built it, see the work record
- Others who helped: none
- Ability: Thinking ahead
- Length: in every trial of the winning plan, 8 scored sub-goals (five pieces laid and three merges, each of which gives points) and 2 kinds of action that count: driving and pressing a button. The robot also grasps and places each piece, which the list of 2 January 2027 no longer counts as kinds of action
- Decision being tested: on which cell of its group the last grass is laid, next to the waiting pairs or away from them
- Changes to the rules of the game: the whole deal is known from the start and has five pieces, the goal is one hut, there are no bears and no storehouse, and the round has a clock. See [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and numpy 2.6.0 on Python 3.12 (`env/requirements.txt`). Trials need only a CPU, about 35 s of wall time each on one core. Videos need OpenGL through EGL, and Pillow and imageio with ffmpeg
- Robot: wheeled base, gripper, 1 in total. A Kinova Gen3 arm with 7 joints and a Robotiq 2F-85 gripper (the models of [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie)) on a Clearpath Ridgeback, an omnidirectional base of 0.96 × 0.79 m, with the arm on a column of 0.50 m, 0.37 m ahead of the middle of the base, because its links are shorter than those of the Panda. Everything that belongs to the arm and its gripper stands in `env/robot.py`
- The other robots that play this level: a Franka Emika Panda with its own hand, in [`triple-town-last-piece`](../triple-town-last-piece), and a Universal Robots UR5e with a Robotiq 2F-85, in [`triple-town-last-piece-ur5e`](../triple-town-last-piece-ur5e). All stand on the same base, in the same room, with the same rules, seeds, and plans. Three models, one type: each is an arm with a two-finger gripper on a wheeled base. The three folders differ only in `env/robot.py`, `env/assets.json`, `task.json`, and the pages
- What the policy sees: through `agent/tools.py`, the picture of the camera on a mast at the back of the base or of a fixed camera over the table, and the screen of the game: the board, the piece that is dealt now, the pieces still to come, the score, the goal, and the clock. Our scripted plans read the true state instead, see below
- Renderer: the renderer of MuJoCo 4.2.0 (OpenGL through EGL) draws everything, live while a trial runs: the pictures of `look` for a model, the pictures in the proposal, and the videos. `tools/render.py` plays a recording back through the same renderer, with the textures and decoration of `env/decor.py`. Nothing is rendered again in another program
- What the policy controls: through `agent/tools.py`, tools that take time in the simulation: `look`, `press_start`, `pick` (from one of the five places of the tray or the three of the supply shelf), `place` (a column and a row from 0 to 5), `release`, and `wait` (at most 30 s). They report only the gap of the fingers. `pick` aims with the true pose of the piece at that place, in place of a grasp detector on the picture. This is privileged information for the controller, and a result has to say so. Underneath, the base follows velocity commands and the arm follows joint targets at 100 Hz, physics at 500 Hz
- Start and seeds: a seed draws the cell where the last grass has to go, the two other cells of the grass, the pairs of cells for the bushes and the trees, four stray pieces, and the order of the first four dealt pieces. It also shifts each piece on the tray and the shelf by up to 1 cm and turns it by up to 0.15 rad. A layout is drawn again until the rules say that the winning order builds a hut and the losing order does not. Seeds 0 to 15 are the seeds of the table and were also used while building. Seeds 100 to 115 are for testing the winning plan. They were also played with an earlier version of the layouts, and nothing was changed because of them. Nothing is trained
- Your own policy: add a function `def my_plan(task)` to `policies/plans.py`. It gets the running task (`env/trial.py`, class `Task`) and returns nothing. A policy for a model should only use `agent.tools.Tools(task)`, as `tests/test_reset.py` does. `task.skills`, `task.sim`, and `task.layout`, which holds the cells of both plans, are for scripted plans. `agent/play.py` connects a function that gets an observation (instruction, picture, screen) and returns a tool call. `run_trials.py tasks/triple-town-last-piece-gen3 --try <its name>` plays a function of `policies/plans.py` and leaves the table alone
- What is simplified:
  - When a group merges, its pieces leave the scene and one piece of the next kind stands on the cell, as in the game. This is the only time that the rules move a body. Every piece, also on the board, is a free body that only friction holds, and nothing guides it into its cell
  - Each piece has a square brass peg for the fingers, 14 mm wide and 78 mm high. To let go, the hand opens by 9 mm on each side, so that the fingers stay clear of the pegs beside it
  - The contact shape of a bush, a tree, and a hut is a block of 30 mm inside what is drawn
  - The base slides and turns without wheels, as the Skill allows, with speed and acceleration limits of our own below those of the Ridgeback. It cannot tip, and it floats 2 mm above the floor
  - The arm has gravity compensation, as the controller of the real Gen3 does, within the torque limits of Menagerie. The damping of its joint servos is lower than in Menagerie (kv 20 and 10 in place of 100 and 50), because there the joints trailed their targets by 50 to 100 ms, while the real arm follows closely. The 2F-85 keeps the actuator of Menagerie, which squeezes a peg with about 90 N in all, within the 20 to 235 N of its data sheet. The finger pads have friction 2.0 and stiffer contacts, as references/physics.md asks. `env/robot.py` holds these numbers
  - The look is a planning office with windows, a model landscape, drawing desks, books, and plants, made by code. It is drawn only, so the trials of the table run without it

## Run it

```bash
cd tasks/triple-town-last-piece-gen3
pip install -r env/requirements.txt
python env/fetch_assets.py        # the robot of env/robot.py from MuJoCo Menagerie, at a fixed commit, checked by SHA-256
cd ../..
python skills/game2sim/scripts/run_trials.py tasks/triple-town-last-piece-gen3 --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/triple-town-last-piece-gen3 --replay
python skills/game2sim/scripts/check_task.py tasks/triple-town-last-piece-gen3
```

The fastest way to repeat one row: `python skills/game2sim/scripts/run_trials.py tasks/triple-town-last-piece-gen3 --replay --seeds 0 --only win`, about 35 s on one CPU core.

Recordings and videos, from the task folder, with Pillow and imageio-ffmpeg installed:

```bash
python tools/record.py win 0                      # recordings/win-0.npz and .json: poses, joints, contacts, board, score, events, actions at 20 Hz
MUJOCO_GL=egl python tools/render.py recordings/win-0.npz recordings/win-0.mp4 --view fixed
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 159.99 | 755 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 159.4 | 155 | 60 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 160 | 755 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 41.6 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 159.74 | 755 | 100 |
<!-- /results -->

- Videos, 1280 × 720, all of seed 0: with the Panda, [a win](https://huggingface.co/datasets/HanyueShen/triple-town-last-piece/resolve/v2/win-0.mp4), [a loss](https://huggingface.co/datasets/HanyueShen/triple-town-last-piece/resolve/v2/lose-0.mp4), and [the shortcut](https://huggingface.co/datasets/HanyueShen/triple-town-last-piece/resolve/v2/shortcut-0.mp4). A win with [the UR5e](https://huggingface.co/datasets/HanyueShen/triple-town-last-piece/resolve/v2/ur5e/win-0.mp4) and one with [the Gen3](https://huggingface.co/datasets/HanyueShen/triple-town-last-piece/resolve/v2/gen3/win-0.mp4). The main picture is the fixed camera `player`, which looks down on the board as the game shows it (`tools/render.py --view fixed`). Two small ones show the table from farther away and the robot's own camera, and the board is also drawn as letters, with the last laid cell framed. The score, the plan, the seed, the speed factor, and the robot are on the screen
- Recordings: every seed of the table, for the winning and the losing plan, for each robot: [Panda](https://huggingface.co/datasets/HanyueShen/triple-town-last-piece/tree/v2/recordings), [UR5e](https://huggingface.co/datasets/HanyueShen/triple-town-last-piece/tree/v2/ur5e/recordings), [Gen3](https://huggingface.co/datasets/HanyueShen/triple-town-last-piece/tree/v2/gen3/recordings), in the dataset [HanyueShen/triple-town-last-piece](https://huggingface.co/datasets/HanyueShen/triple-town-last-piece), tag `v2`
- What was checked in the original game, and what only in simulation: nothing was checked by playing the game. The rules rest on pages that a second assistant (Codex) found, opened, and quoted in a web search, see RULES.md, and Henry Shen has checked them and the task before submission. Everything else was checked only in simulation
- Checks that do not pass or do not apply, and why: the three checks of `check_task.py` pass. Since 2 January 2027 the list of what a task needs asks for three kinds of action besides grasping and placing, and this task has two: driving and pressing the start button. Laying a piece is the only move of Triple Town, and we did not add an action that the game does not have
- How the trials ended, the same for all three robots: the winning plan by `hut_built` in all 16 and on all 16 new seeds, each with five pieces laid and three merges, for 755 points. The losing plan by `goal_missed` in all 16, with all five pieces laid and one merge, for 155 points. With `merge_at_last` off it built the hut on all 16. The shortcut by `undealt_piece_laid` in all 16. No piece was dropped or refused in the tables
- Shortcuts tried: taking two finished trees from the supply shelf and laying them next to the tree on the board. The first one ends the round. With `dealt_piece_only` off, it built a hut on all 16 seeds with the Panda and the Gen3 and on 13 of 16 with the UR5e, always with `undealt_piece_laid` in the trace (`results/extra/` has seed 1), which `task.json` lists as prohibited. On seeds 4, 5, and 7 the UR5e moved the second tree after laying it, and the round ended by `laid_piece_moved`. These trials are not in the table. Lifting a piece off the board ends the round by `laid_piece_moved`, in a test with the simulator. Not tried: pushing a piece along the board on purpose, and throwing
- Does it matter how well the work is done: with the Panda, before the robot was moved into `env/robot.py` and before the hand paused above the cell, we played the winning plan on seeds 0 to 7 with an error in where it aims each piece, in a random direction. With 3 and 5 mm it completed 8 of 8, with 7 mm 5 of 8, with 9 mm 1 of 8, and with 12 mm none. These trials are not in the table and were not played again. A piece that does not stand in a free cell is not laid, this plan does not notice it, and the next piece is then out of turn. The first tables of the UR5e and the Gen3 showed the same: a piece that came down 7 to 15 mm off its cell rested on its neighbour, see NOTES.md
- Does the cell matter: by the rules alone, we laid the five pieces on random free cells, 300 times on each of 300 layouts. 5 of the 90,000 rounds built a hut

## Work record

- Human hours: not recorded for the build. Henry Shen reviewed the task and its verification results before submission
- AI assistant and model, what it did, and who verified it: This is prepared with the assistance of Claude Code and Codex. Claude Code (Opus 5.6) designed and implemented the task with the Panda, wrote the pages, and ran the tests, the trials, and the videos. Claude Code (Opus 5.5) moved the robot into `env/robot.py`, added the UR5e and the Gen3, found and fixed the faults of their first tables, and played all trials again. Codex searched the web for the sources of the rules and reviewed the code. Henry Shen verified the task and the AI-assisted work before submission
- Attempts that failed, and what fixed them: see NOTES.md
- Help from the core team: none
- Known limits: nothing was checked by playing the game. No model has played the tools. Three models of one type: each robot is an arm with a two-finger gripper on the same wheeled base, so no dexterous hand or legged robot plays the level. The base is a box that slides, not a model of the Ridgeback. The decision is of the same kind on every seed: the last piece is always the grass, and one cell of its group is right. The whole deal is known, which takes the luck out of the game. One level only
