# Keep Talking and Nobody Explodes: one bomb of mission 2.1

A bomb with three modules stands on a turntable, 5:00 is on its countdown, and the third mistake sets it off. A robot has to push the bomb around to read the serial number and the batteries on its sides, cut one of 3 to 6 soft wires with spring cutters, press or hold the big button, and solve the five stages of Memory.

**Memory is what the task is about.** From stage 2 on, the manual asks for the position or the label of a key that was pressed in an earlier stage, and the bomb shows nothing of it. The winning plan writes down every key that it presses. The losing plan does everything else just as well, follows the same manual, and keeps no notes.

Mission 2.1 draws its modules, and Wires, the Button, and Memory on one bomb are one of the draws. Each of 7 sub-goals gives the same share of 100 points, and `completed` in the table says whether the bomb was defused. No model has played yet.

## What is in this folder

1. [RULES.md](RULES.md) holds the rules, their sources, what we kept, changed, and left out, and what we chose ourselves.
2. [env/manual.py](env/manual.py) is the manual, [env/rules.py](env/rules.py) the bomb, and [env/layout.py](env/layout.py) turns a seed into a bomb. None of them needs a simulator.
3. [env/scene.py](env/scene.py) builds the level in MuJoCo, [env/arms.py](env/arms.py) is the only file that knows which robot works there, [env/world.py](env/world.py) runs the level and watches what happens, and [env/detect.py](env/detect.py) turns motion into events.
4. [env/robot.py](env/robot.py) holds the skills that all plans share, and [policies/plans.py](policies/plans.py) the plans.
5. [interface.py](interface.py) is the way in for a model: pictures come out, and tools go in. [by_tools.py](by_tools.py) plays a level through it.
6. [luck.py](luck.py) works out how often a player without memory wins, and [extra.py](extra.py) plays such a player with the robot.
7. `results/` is empty until the tables are played. Then `trials.csv` has a row for every trial, `extra.csv` the rows of a fifth condition, `rounds/` holds recordings, `traces/` what happened in every trial, and `machine.json` the computer that played the tables.
8. `look/` and [film.py](film.py) draw pictures and videos from a recording. No trial needs them.
9. [ASSETS.md](ASSETS.md) lists the files of other people, and [NOTES.md](NOTES.md) says what was decided, what failed, and what is open.

## Task

- Game and the part chosen: *Keep Talking and Nobody Explodes*, mission 2.1 "Something Old, Something New", one bomb that it can draw. [A video of such a bomb](https://www.youtube.com/watch?v=OuMi2v-a9Bs)
- Three robots play the same task: a [Franka Panda](../ktane-three-modules), a [UR5e with a Robotiq 2F-85](../ktane-three-modules-ur5e), and a [TidyBot++, a Kinova Gen3 with the same hand on a base with wheels](../ktane-three-modules-gen3). Scene, rules, seeds, score, and plans are the same in all three folders
- Ability: understanding mechanisms
- Decision being tested: whether the robot remembers which key it pressed in each stage
- Length: 7 scored sub-goals in a winning round: the wire, the button, and five stages. Apart from grasping and placing, there are three kinds of action: pushing a button or a key, also holding it down, cutting, and turning the bomb by a push
- Changes to the rules of the game: only rounds of Memory that look back, one robot in place of two players, and labels on two sides only. See [RULES.md](RULES.md#kept-changed-left-out)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and NumPy 2.4.6, with Python 3.11 or later. One processor core and up to about 250 MB of memory for a trial. No graphics card. All rounds of the table will be played on one and the same Mac, and there a replay has to repeat every number. On another kind of processor the last digits can differ, so a round may end a little earlier or later. We have not compared this yet. Pictures and videos need Python 3.12 or later, because the renderer of MuJoCo does
- Robot: one TidyBot++, which is a Kinova Gen3 with 7 joints and a Robotiq 2F-85 gripper on a base with wheels, from MuJoCo Menagerie. It starts at some distance, drives to the table, and stays there. What the makers allow for speed, torque, and load, and where we read it, is in [NOTES.md](NOTES.md#the-robots)
- What the policy sees: a model gets two pictures, from a camera above the table and from the one beside the hand, and whether the robot is busy. It has to read the countdown, the wires, the button, the digits, and the labels on the sides in these pictures. `look()` names none of them, no score, and no key that was pressed before. **Our own plans do not read pictures.** They get the digits and the colors from the simulator, but only those that one of the two cameras really sees at that moment: a label on a side is missing until the bomb has been turned, and the strip is missing while the hand hides it. So the plans show that a round can be won, and not that a model can read everything
- What the policy controls: a model starts tools, which are `look`, `turn_to`, `look_side`, `take_cutters`, `cut`, `put_cutters`, `press`, `hold`, and `release`. Below them, a policy sets the place of the fingertips, the direction of the hand, and the opening of the fingers, 50 times a second. The physics runs in steps of 2 ms
- Start and seeds: the table uses seeds 100 to 115, and 116 to 179 as new ones. **These seeds are not untouched.** While building, we played single rounds of some of them, worked out on all 80 by the rules alone which ones a player without memory wins, and sent the hands through some of them without physics. The bombs of the trials before the tables were seeds 200 to 439 and 500 to 619. Seeds from 1000 on are free for training. [RULES.md](RULES.md#what-a-seed-decides) says what a seed draws, and which draws never come up
- What is simplified:
  - Each half of a wire is an elastic rod of four pieces. Only its middle can part, and only under both blades. A wire cannot be torn out. See [NOTES.md](NOTES.md#the-wires)
  - The keys, the button, and the turntable each move on one joint, with a spring or with friction
  - What lights up is no body. The digits, the lamps, and the strip are numbers in the simulator, and the renderer draws them
  - The arm holds its own weight, as the real one does by its controller
  - The plans take the place of the bomb and of the cutters from the simulator

### Your own policy

**In Python.** A policy is a function in `policies/plans.py`. It gets the running level and returns a generator, which is advanced 50 times a second. `nothing` is the shortest one. `run_trials.py tasks/ktane-three-modules-gen3 --try <its name> --seeds 1000` plays it and leaves the table alone. A fair policy reads only `level.look()`, or `Session.look()` and `Session.point()`. `level.plan`, `level.data`, and `level.game` are the true state.

**With a model.** `Session` takes the running level or starts one of its own. The level stands still while the model thinks. Pictures need Python 3.12 and the files from `look/get_assets.py`.

```python
from interface import TOOLS, Session

play = Session(seed=1000)              # play.briefing tells the rules and the manual in our words, TOOLS describes the tools
seen = play.look()                     # seen["pictures"]["wrist"] is an array of 720 x 1280 x 3
place = play.point("wrist", 590, 360)  # the place that a pixel shows, as x, y, z in m, or None
play.start("press", x=place[0], y=place[1], z=place[2])
play.wait(20)                          # lets the level run until the robot is done, and for 20 s at most
```

[by_tools.py](by_tools.py) acts with these tools. It looks at no picture: it takes what the bomb shows from `level.look()`. So it shows that the tools are enough to act, and not that the pictures are enough to see. It defused the bombs of seeds 1 and 3 with the Panda, and the one of seed 1 with the TidyBot++.

## Run it

From the root of the repository:

```bash
pip install -r tasks/ktane-three-modules-gen3/env/requirements.txt
python tasks/ktane-three-modules-gen3/env/get_robot.py  # 7 MB, no account
python skills/game2sim/scripts/run_trials.py tasks/ktane-three-modules-gen3 --replay --endings --only win --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/ktane-three-modules-gen3 --replay --endings --only lose --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/ktane-three-modules-gen3 --replay --endings --only lose_rule_off --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/ktane-three-modules-gen3 --replay --endings --only shortcut --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/ktane-three-modules-gen3 --try no_memory --seeds 100
python tasks/ktane-three-modules-gen3/luck.py
python skills/game2sim/scripts/check_task.py tasks/ktane-three-modules-gen3
```

**The commands with `--replay` work only after the tables are played,** because each one repeats one row of the table. Until then, `--try win --seeds 500` in place of `--replay --endings --only win --seeds 100` plays a round. The command with `no_memory` works now. The same commands work for the other two robots, with the name of their folder. With `--endings`, a round has to end as it did in the table, and may take a little more or less time. Without `--endings`, every number has to be the same, and that holds only on a processor of the same kind as in [results/machine.json](results/machine.json). A winning round took 3 to 5 s of computing on a Mac with an M5 Pro, with about three rounds at the same time, and 25 s alone on one core of our server. Every round leaves a recording in `recordings/`, which git ignores.

| Plan | What it does |
|---|---|
| `win` | Reads the sides, cuts the wire, works the button, and writes down the position and the label of every key of Memory that it presses |
| `lose` | The same code, without the notes. Where the manual asks for an earlier key, it takes the key with the digit that the display shows now |
| `no_memory` | The same code, without the notes. It has the best habit for a player without memory that `luck.py` has found, so it wins now and then |
| `all_keys` | The shortcut: does everything else like `win`, and then pushes all four keys of Memory down together |
| `nothing` | Stands still |

Pictures of a round, and a video. Both need Python 3.12 or later, and the surfaces and the things of the room are another 41 MB:

```bash
cd tasks/ktane-three-modules-gen3
pip install pillow imageio imageio-ffmpeg
python look/get_assets.py
python look/stills.py results/rounds/win-100.npz --out downloads/stills
python film.py results/rounds/win-100.npz --out downloads/win.mp4 --seconds 5
```

## Results

**The tables have not been played yet.** They will have 80 seeds and five conditions for each robot. So there is no `trials.csv`, no recording, and no video in this folder, and `check_task.py` says so.

**What there is so far: a small test before the tables.** It is not the table, and it shows only that the code works. It was played on 2 January 2027, on a Mac with an M5 Pro, with the code of this folder. Its seeds are 500 to 619, and none of them is in the table. 16 more rounds used earlier seeds from 202 to 421, which are not in the table either. So did 3 of the checks without physics, with seeds 331, 332, and 336. Each cell says how many bombs were defused:

| Plan | Seeds | Panda | UR5e | TidyBot++ |
|---|---|---|---|---|
| `win` | 500 to 519 | 20 of 20 | 20 of 20 | 20 of 20 |
| `lose` | 500 to 504 | 0 of 5 | 0 of 5 | 0 of 5 |
| `lose`, earlier presses of no matter | 500 to 504 | 5 of 5 | 5 of 5 | 5 of 5 |
| `all_keys` | 500 to 504 | 0 of 5 | 0 of 5 | 0 of 5 |
| `nothing` | 500 | 0 of 1 | 0 of 1 | 0 of 1 |
| `no_memory` | 540 to 619 | 11 of 80 | not played | not played |
| Seconds of a round that `win` wins | 500 to 519 | 69 to 79 | 67 to 77 | 92 to 108 |

- **All 188 rounds ended as the rules say.** The plans `lose` and `all_keys` lost by three strikes, and `nothing` by the countdown. In the 80 rounds of `no_memory`, the same 11 bombs were defused as by the rules alone. In no round did the robot fail, touch the casing, or ask a joint for more than its speed limit.
- **Cutting alone:** each robot cut one wire on 40 seeds, 500 to 539, with a random error of its aim, 1 mm in each direction (standard deviation). The right wire parted at the first cut in 39 of the 40, and at the second cut in the last one. This is the same for all three robots. No wrong wire was cut.
- **183 checks without physics** ask whether the arm reaches every place, in which pose, and how near it comes to other things. All passed.
- **16 more rounds** were played on seeds on which an earlier version had failed a round or a check. All ended as they should.
- **This was the fourth such test.** The three before it found faults, most of them in the movement of the Panda. They are repaired, and [NOTES.md](NOTES.md#failed-and-why) lists them.

**The table, still empty.**

All three robots, with the same seeds, rules, and plans. Each cell says how many of 80 rounds were won:

| Robot | `win` | `lose` | `lose`, earlier presses of no matter | `all_keys` | `no_memory` | Rounds in which the robot failed |
|---|---|---|---|---|---|---|
| [Franka Panda](../ktane-three-modules) | not played | not played | not played | not played | not played | not played |
| [UR5e with a 2F-85](../ktane-three-modules-ur5e) | not played | not played | not played | not played | not played | not played |
| [TidyBot++](../ktane-three-modules-gen3) | not played | not played | not played | not played | not played | not played |

**A round in which the robot fails is not won.** If it cannot finish a movement in several times the usual time, the round ends with `robot_failed`. It stays in the number of rounds, and the last column counts it apart.

<!-- numbers of this robot -->
The robot of this folder:

<!-- results -->
<!-- /results -->

One more condition, from `results/extra.csv`, on all 80 seeds:

| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean benchmark score |
|---|---|---|---|---|---|
| The best habit without memory | `no_memory` | not played | not played | not played | not played |

When the 400 trials are played, this section will say where, how long they took, how the plans lost, how often a wire needed a second cut, and whether they repeat.
<!-- /numbers of this robot -->

- **Why `no_memory` may win sometimes.** By the rules alone, this habit solves Memory in 14.8% of all bombs, and on 11 of these 80 seeds. Any count far from 11 would mean that the scene plays by other rules than `env/rules.py`. With every display allowed, as the game seems to draw them, the best habit would win 38.9%. See [RULES.md](RULES.md#kept-changed-left-out)
- **New seeds.** 116 to 179 are new for the table, but not untouched, see [Environment](#environment)
- **Videos:** none yet
- **Recordings:** none yet. They will come with the tables. [env/recording.py](env/recording.py) says what is in them
- **What was checked in the original game, and what only in simulation:** the rules come from the manual that the makers give away and from a wiki, and an AI assistant read them there. They were not checked in the game for this task. Whether the author has played the game is not recorded. Of two videos of this bomb we have only seen the preview pictures. Everything else was seen in simulation only
- **What was not tested:** a comparison with the original game, a model or a learned policy, whether a model can read everything it needs from the pictures, a real robot, and the check on GitHub

## Work record

- Proposal: [#268](https://github.com/primorLee/Game2Sim/issues/268)
- Author: [ChenYX24](https://github.com/ChenYX24), who is responsible for the task
- Human hours: not recorded
- What an AI assistant did, and who verified it: Claude (Claude Opus 5.6, in Claude Code) read the sources, designed the level, wrote the code, the tests, and these pages, played single rounds on a server, and wrote the scripts that play the trials and draw the pictures on a Mac. The trials and the tests were run by AI assistants only. What a person has checked stands in the pull request
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why)
- Help from the core team: none, apart from the Skill and its scripts
- Known limits: the plans read what the bomb shows from the simulator, as far as a camera sees it. **The rounds of Memory are harder than in the game,** because only displays that look back come up. The force that cuts a wire is our own number. The labels are on two sides only. The robot knows the whole manual, so nobody has to talk. **The countdown of 5:00 is the same for all robots**, also for the TidyBot++, which moves 1.3 times as slowly and has to drive to the table first. So it has less time to spare than the others, and nothing was made easier for it. A policy could keep its notes in the countdown, by pressing at chosen moments, and nothing stops that
