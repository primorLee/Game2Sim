# Sokoban: fill the storeroom and its doorway

A wheeled robot with one arm pushes crates onto storage places, as in Sokoban. One place is the doorway of a storeroom and the others lie behind it. A crate in the doorway shuts the storeroom for good, and it is also the place nearest to the robot. So the robot has to leave the nearest place for last. It wins when every crate stands on a place. A high score means that it chose the right order and pushed without a detour.

## Task

- Task ID: `sokoban-storeroom`
- Proposal: TODO link to the issue
- Authors, three at most, and what each one did: Ruslan Rakhimov ([rakhimovv](https://github.com/rakhimovv)) set the goal and the limits of the task and checked the result
- Others who helped: none
- Ability: Thinking ahead
- Decision being tested: Which storage place is filled first, when the nearest one blocks the others and a push cannot be taken back
- Changes to the rules of the game: no undo, no restart, and a door frame and handles of our own, see [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.1.0 and numpy 2.4.6 on Python 3.11 or later. It needs a processor and no graphics card. One trial takes 3 to 20 s
- Robot: wheeled base, gripper, 1 in total. A Franka Emika Panda on a box of 0.5 x 0.5 m that slides along x and y and turns. It pushes with at most 60 N. One crate needs 39 N and two need 78 N
- What the policy sees: a plan gets the running trial. It may read `level` (the map), `crates` and `man` (the cells of the crates and of the robot), because the screen of the game shows them, and the pose and the joints of its own robot. Our plans also read the exact positions of the crates, through the skills in `env/world.py`. No camera is set up
- What the policy controls: either whole moves with `play()`, or the robot itself: `goal` of the base (m, m, rad), `speed` (m/s), `target` of the seven arm joints (rad), and `grip` (0 shut to 255 open), with one `tick()` for every 10 ms
- Start and seeds: a seed moves the doorway, the length of the aisle, the crates, and the robot. Even seeds have two crates, odd seeds three. Seeds 800-831 are the table. Seeds below 800 and from 5000 on were used for building. None is set aside for training
- Your own policy: write a function of the running trial into `policies/plans.py`, as `nothing` and `farthest_first` do. `run_trials.py tasks/sokoban-storeroom --try <its name>` plays it and leaves the table alone. The clock runs only while the policy calls `tick()` or a skill, so time to think is not counted
- How exact a push has to be: a push more than about 5 cm beside the middle of the face makes the crate drift off its line. After 5 cm of drift the trial stops with `pulled`, because a crate may only move the way it is pushed
- What is simplified: the base cannot tip and has no rolling wheels. All crates have the same weight and the same friction. The places are only drawn. The robot knows where everything is

## Run it

Run the first two lines in the folder of the task, and the others in the root of the repository.

```bash
pip install -r env/requirements.txt
python env/get_robot.py
python skills/game2sim/scripts/run_trials.py tasks/sokoban-storeroom --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/sokoban-storeroom --replay
python skills/game2sim/scripts/check_task.py tasks/sokoban-storeroom
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `farthest_first` | 32/32 | 0 | 106.5 | 5248.44 |  |
| Losing plan | `nearest_first` | 0/32 | 32 | 600.01 | 100 |  |
| Losing plan, tested rule off | `nearest_first` | 32/32 | 0 | 119.99 | 5248.44 |  |
| Shortcut | `pull_it_back` | 0/32 | 0 | 46.85 | 100 |  |
<!-- /results -->

- The timeouts of the losing plan are dead ends and not a slow robot: in each of these trials the plan stops because no move helps, and nothing happens until our own limit of 600 s. The game does not declare a loss
- Videos: [a trial that wins](results/win.mp4) and [a trial that loses](results/lose.mp4)
- What was checked in the original game, and what only in simulation: the rules come from manuals and the official site. Nobody played this part in an original game, and no recording was found of a player who makes this mistake
- Checks that do not pass or do not apply, and why: none

## Work record

- Human hours: not recorded
- What an AI assistant did, and who verified it: an AI assistant wrote the code, the tests, and the texts, and played the trials. A second assistant reviewed the rules, the tests, and the detectors. Ruslan Rakhimov verified it
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md)
- Help from the core team: none
- Known limits: the task asks for one decision. The arm pushes with open fingers and does little else. No learned policy and no real robot was tried
