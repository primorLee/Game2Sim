# Sokoban: fill the storeroom and its doorway, with a Franka Panda

The same task as [`sokoban-storeroom`](../sokoban-storeroom), played by another robot. Only the robot and its skills differ.

A wheeled robot with one arm opens a storeroom and pushes four crates onto storage places, as in Sokoban. One place is the doorway of the storeroom and the other three lie behind it. A crate in the doorway shuts the storeroom for good, and it is also the place nearest to the robot. So the robot has to leave the nearest place for last. It wins when every crate stands on a place. A high score means that it chose the right order and pushed without a detour.

## Task

- Task ID: `sokoban-storeroom-panda`
- Proposal: [issue 94](https://github.com/primorLee/Game2Sim/issues/94)
- Authors, three at most, and what each one did: Ruslan Rakhimov ([rakhimovv](https://github.com/rakhimovv)) set the goal and the limits of the task
- Others who helped: none
- Ability: Thinking ahead
- Decision being tested: Which storage place is filled first, when the nearest one blocks the others and a push cannot be taken back
- Length: in every trial the winning plan completes five scored sub-goals, the opened door and four stored crates, and then the level itself. It uses three kinds of action: driving, opening, and pushing. Taking the handle of the door is not counted
- Changes to the rules of the game: no undo, no restart, and a sliding door, a door frame, and handles of our own, see [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.1.0 and numpy 2.4.6 on Python 3.11 or later. It needs a processor and no graphics card. One trial takes 5 to 30 s
- Robot: wheeled base, gripper, 1 in total. A Franka Panda with its own gripper, the Franka Hand, as published in [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda). It stands on the plain wheeled base of the [Stanford TidyBot](https://tidybot.cs.princeton.edu), in the place of its Kinova arm. Nobody sells this pair, and `env/arm.py` puts it together. Three things are ours. The motors of the base push with at most 60 N and turn with at most 20 N m: one crate needs 39 N and two need 78 N. A camera stands on a thin mast at the back of the base. And the spring of the gripper is stiffer, because the published one holds a bar of 4 cm with about 1 N. It still presses with at most 50 N a finger, and the fingers move at most 5 cm/s. The [manual of the hand](https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf), section 5.1, gives 30 to 70 N and 5 cm/s. The torque limits of the arm are those of the published model, 87 and 12 N m
- The other robots that play this level: [Stanford TidyBot with a Kinova Gen3 arm](../sokoban-storeroom) and [UR5e with a Robotiq 2F-85 gripper](../sokoban-storeroom-ur5e), each in a folder of its own with the same level, rules, seeds, and plans
- What the policy sees: a plan gets the running trial, here called `world`. It may read `world.level` (the map), `world.crates` and `world.man` (the cells of the crates and of the robot), because the screen of the game shows them, and the pose and the joints of its own robot. Our plans also read the exact positions of the crates, through the skills in `env/world.py`. A model gets a picture from the camera on the mast of the robot, see [A model as the player](#a-model-as-the-player)
- Renderer: Filament, the second renderer that MuJoCo installs. It draws live, and it draws everything: the picture for a model (`tools/play.py`), the videos (`tools/video.py`), and single pictures (`tools/picture.py`)
- What the policy controls: either whole skills, `world.open_door()` and `world.play(moves)`, or the robot itself, `world.robot`: set its `goal` (x, y, and yaw of the base in m and rad), `speed` (m/s), `target` (seven joint angles in rad), and `grip` (0 open to 255 shut), and call `world.robot.tick()` once for every 10 ms
- Start and seeds: a seed moves the doorway, the lengths of the aisles, the crates, the robot, and the side to which the door slides. The door is shut at the start. Seeds 800-831 are the table. Other seeds below 1000 and from 5000 on were used for building. None is set aside for training
- Your own policy: see [below](#your-own-policy). The clock runs only while the policy calls `tick()` or a skill, so time to think is not counted
- How exact a push has to be: a push more than about 5 cm beside the middle of the face makes the crate drift off its line. After 5 cm of drift the trial stops with `pulled`, because a crate may only move the way it is pushed
- What is simplified: the base slides along x and y and turns, as in the published model. It cannot tip and has no rolling wheels. All crates have the same weight and the same friction. The places are only drawn, and so is everything around the room. The robot knows where everything is

## Run it

From the root of the repository:

```bash
cd tasks/sokoban-storeroom-panda
pip install -r env/requirements.txt
python env/get_robot.py
cd ../..
# one round in which nobody acts: it ends "not completed", score 0, after 600 s of simulated time
python skills/game2sim/scripts/run_trials.py tasks/sokoban-storeroom-panda --try nothing
# repeat one row of the table, then all 128
python skills/game2sim/scripts/run_trials.py tasks/sokoban-storeroom-panda --replay --only win --seeds 813
python skills/game2sim/scripts/run_trials.py tasks/sokoban-storeroom-panda --replay
python skills/game2sim/scripts/check_task.py tasks/sokoban-storeroom-panda
```

### Your own policy

Write a function into `policies/plans.py`:

```python
def one_step(world):
    from env.level import moves
    world.open_door()
    move = next(move for move, *_ in moves(world.level, world.crates, world.man) if move.kind == "walk")
    print(move, world.play([move]), world.man)
```

`play()` takes a list of moves `Move(kind, crate, direction)`. `moves()` gives every legal one, with the crates and the robot after it. A cell is 1 m, and x leads from the hall to the storeroom. Play it from the root, as often as you like, without touching the table:

```bash
python skills/game2sim/scripts/run_trials.py tasks/sokoban-storeroom-panda --try one_step --seeds 20
```

It prints how each trial ended. While your function is in the file, `check_task.py` says that the code has changed since the trials. That is expected: do not play the table with `--again`, take the function out again.

### A model as the player

```bash
cd tasks/sokoban-storeroom-panda
python tools/play.py 800
```

This starts a trial and reads one call per line, such as `{"tool": "open_door"}` or `{"tool": "push", "direction": "east", "cells": 2}`. After every call it answers with one line of JSON: what happened, the score, the cells of crates, places, and robot, and the path of a picture from the camera of the robot. `{"tool": "help"}` lists the tools. The picture needs Python 3.12, pillow, and a graphics card with Vulkan. Without them, `python -m env.tools 800` plays the same tools with a plain picture from the classic renderer of MuJoCo, which is enough to try the calls. When the input ends, the recording is in `recordings/model-800.npz`, and `tools/video.py model 800 out.mp4` makes a video of it.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `farthest_first` | 32/32 | 0 | 149.13 | 5393.75 |  |
| Losing plan | `nearest_first` | 0/32 | 32 | 600.01 | 100 |  |
| Losing plan, tested rule off | `nearest_first` | 32/32 | 0 | 180.36 | 5393.75 |  |
| Shortcut | `pull_it_back` | 0/32 | 0 | 81.64 | 100 |  |
<!-- /results -->

- The timeouts of the losing plan are dead ends and not a slow robot: the crate in the doorway shuts the storeroom, no push helps any more, and nothing happens until our own limit of 600 s. The game does not declare a loss
- Video: [a trial that wins](results/win.mp4), with the seed of the first robot's video. The corner shows the camera of the robot. The loss is shown with the [first robot](../sokoban-storeroom/results/lose.mp4)
- Recordings of one trial for every seed: [32 winning trials, seeds 800-831](https://huggingface.co/datasets/rusrakhimov/game2sim-sokoban-storeroom/tree/v3/recordings-panda)
- What was checked in the original game, and what only in simulation: the rules come from manuals and the official site. Nobody played this part in an original game, and no recording was found of a player who makes this mistake
- Checks that do not pass or do not apply, and why: none

## Work record

- Human hours: not recorded
- AI assistant and model, what it did, and who verified it: Claude Code with Claude Opus 5.6 wrote the code, the tests, and the texts, and played the trials. A second assistant reviewed the rules, the tests, and the detectors. Ruslan Rakhimov reviewed sampled frames from the four videos of this task, a win with each of the three robots and a loss with the first one: all four matched their descriptions, with no obvious clipping or floating in the frames inspected. The only unusual thing was the explicitly marked time jump at the end of the loss
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md)
- Help from the core team: none
- Known limits: the task asks for one decision, and the right order is the same on every seed. The arm opens the door and pushes, and nothing is lifted. No learned policy, no model, and no real robot was tried
