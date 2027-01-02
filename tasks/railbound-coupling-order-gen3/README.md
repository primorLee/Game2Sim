# Railbound: lay track so that the cars arrive in order

This is level 1-13A of *Railbound*, and 79 more boards after its rules. A model railway stands on a table. Three cars with the numbers 1 to 3 wait on a board of 5 by 6 cells, or 5 by 4 on the other boards, and an engine waits in the station. One TidyBot, which is a Kinova Gen3 with a Robotiq 2F-85 on a base with wheels, takes straight pieces, curves, and switches out of a tray, lays them into the cells, and pulls a lever. Then all three cars start at the same moment and run equally fast, and nobody may touch anything any more. The cars have to reach the engine in the order 1, 2, 3.

**So the robot has to plan the length of each way before it lays the first piece.** The smallest track that links every car always brings them in a wrong order. A right one is longer: it sends some car around, and which one is different from level to level.

Each of 8 sub-goals gives the same share of 100 points, and `completed` in the table says whether the round was won. No model has played yet.

## What is in this folder

1. [RULES.md](RULES.md) holds the rules, their sources, and what we chose ourselves.
2. [env/track.py](env/track.py) is the puzzle without any physics: pieces, ways, and a search for every layout. [env/layout.py](env/layout.py) turns a seed into a level, [env/habits.py](env/habits.py) lists the habits that must not win, and [env/rules.py](env/rules.py) decides what an event means. `env/draws.json` only saves the time of the search, and [fast_draw.py](fast_draw.py) fills it.
3. [env/scene.py](env/scene.py) builds the level in MuJoCo, [env/arms.py](env/arms.py) is the only file that knows which robot works there, and [env/world.py](env/world.py) runs it and watches what happens.
4. [env/robot.py](env/robot.py) holds the skills that all plans share, and [policies/plans.py](policies/plans.py) the plans.
5. [interface.py](interface.py) is the way in for a model: pictures come out, and tools go in. [by_tools.py](by_tools.py) plays a level through it.
6. [luck.py](luck.py) works out how often luck and fixed habits win.
7. `results/trials.csv` has a row for every trial of the four conditions. `results/extra.csv` has one more condition, for which the table of the Skill has no row, and [extra.py](extra.py) plays it. `results/fresh.csv` has the 80 rounds of the winning plan on seeds 380 to 459. `results/rounds/` holds recordings, `results/traces/` what happened in every trial, and `results/machine.json` the computer that played the tables.
8. `look/` and [film.py](film.py) draw pictures and videos from a recording. No trial needs them.
9. [ASSETS.md](ASSETS.md) lists the files of other people, and [NOTES.md](NOTES.md) says what was decided, what failed, and what is open.

## Task

- Game and the part chosen: *Railbound*, [level 1-13A](https://gameplay.tips/wp-content/uploads/2022/09/1-13A.jpg), which is seed 113, and boards that we drew after its rules, with three numbered cars, straight pieces, curves, and switches that join two tracks
- Three robots play the same task: a [Franka Panda](../railbound-coupling-order), a [UR5e with a Robotiq 2F-85](../railbound-coupling-order-ur5e), and a [TidyBot, a Kinova Gen3 with the same hand on a base with wheels](../railbound-coupling-order-gen3). Scene, rules, seeds, score, and plans are the same in all three folders. The code differs in `env/which_robot.txt`, and in three lines of `env/arms.py` that only the TidyBot has, see [NOTES.md](NOTES.md#failed-and-why)
- Ability: basic manipulation. Apart from grasping and placing, the robot has one kind of action, which is pulling a lever
- Decision being tested: whether the robot compares how long the way of each car will be, and lays a longer track on which car 1 arrives first, then car 2, then car 3, or lays the smallest track that links every car
- Length: 8 scored sub-goals in a winning round: three cars linked to the engine, the start, three cars coupled in order, and the train at rest. On the way, the robot lays 14 pieces in level 1-13A, and 10 to 12 on the other seeds of the table. The task has a plan that loses all the same, because what it lays decides the round, and not how it grasps
- Changes to the rules of the game: a curve is shorter than a straight piece, there is one start, and no hand may touch the cars. See [RULES.md](RULES.md#kept-changed-left-out)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and NumPy 2.4.6, with Python 3.11 or later. One processor core and up to 200 MB of memory for a trial. No graphics card. On another kind of processor, the same round has the same events in the same order, but they can come some seconds earlier or later: with an earlier version we compared 15 rounds on an AMD EPYC 9754 and on an Apple M5 Pro, and the largest difference was 1.5 s. We had asked for 0.1 s at first, and allowed 3 s after we saw this. With this version we compared the winning round of level 1-13A, once for each robot. The events were the same, and the largest difference was 0.01 s. All rounds of the table come from one and the same Mac, and there a replay has to repeat every number. Pictures and videos need Python 3.12 or later, because the renderer of MuJoCo does
- Robot: one Stanford TidyBot++ from MuJoCo Menagerie: a base on wheels that carries a Kinova Gen3 with a Robotiq 2F-85. It starts 0.7 m away from the table, drives there with the force and the speed of its wheels, and parks with its front below the top. While it works, its wheels hold it, and nothing else does. What the makers allow for speed, torque, and load, and where we read it, is in [NOTES.md](NOTES.md#the-robots)
- **The table is low.** Its top is 40 cm above the floor, for all three robots, so that the base of the TidyBot can park with its front below it. We chose this, and it has nothing to do with the game. An arm that is bolted down stands beside the table on a post of wood
- What the policy sees: a model gets two pictures, from a camera above the board and from the one beside the hand, the time left, and whether the robot is busy. The numbers of the cars, the kinds of the pieces, and the ponds are in the pictures. `look()` names no length, no order, and no score. **Our own plans take the board and the tray from the simulator and not from a picture.** They show that a round can be won, and not that everything needed can be seen
- What the policy controls: a model starts tools, which are `lay`, `put_back`, `rest`, and `pull_lever`. Below them, a policy sets the place of the fingertips, the heading of the hand, and the opening of the fingers, 50 times a second. The physics runs in steps of 2 ms
- **The hand sets pieces down without looking.** No skill reads from the simulator where the piece in the hand is. The hand goes where the cell is, and the strips between the cells guide the last millimeter. It only waits until the piece hangs still, and for that it does read whether it moves
- Start and seeds: seed 113 is level 1-13A, and only what lies where in its tray is drawn. Every other seed decides where the cars stand, where they look and which number each one has, the row of the station, the ponds, and what lies where in the tray. Seeds 0 to 9 were used while building, and 113, 300, 301, and 302 for the last trials before the tables. The table uses 113 and 300 to 314, and 315 to 378 as new seeds. Together, these 80 seeds have 71 different boards, and the first 16 have 16. **These boards are not untouched.** An earlier version of this task has played seeds 300 to 379 twice, see [NOTES.md](NOTES.md#the-tables). Since then, level 1-13A came in, the hand no longer looks where a piece is, the fingers close half as fast, and the tray, the table, and the robot stand a little differently, and two more robots play. The boards, the rules, and the plans stayed the same. Seeds from 1000 on are free for training, but some of them have a board of the table, see the known limits. Finding the level of a new one takes half a minute on average, and several minutes for a few. With a C compiler, [fast_draw.py](fast_draw.py) does it in about a second
- What is simplified:
  - Each car rolls on four steel balls and is pushed by a small motor that holds its speed. It has no wheels with flanges. Discs under the car run between the rails and steer it
  - Cars do not hook into each other. A car counts as coupled when it touches the engine or the last car of the train
  - The pieces do not click into each other. Each one lies in a cell between low strips of wood, with 1 mm to spare
  - **Much of what the pictures show cannot be touched.** The trials have the table, the board, the track, the cars, the engine, the lever, and the robot. They have no floor and no walls, and the station house, the platform, the trees, and all things in the room are only drawn. No plan goes near them. The rules of 2 January 2027 ask for more, and this is going to change
  - The arm holds its own weight, as the real one does by its controller

### Your own policy

**In Python.** A policy is a function in `policies/plans.py`. It gets the running level and returns a generator, which is advanced 50 times a second. `nothing` is the shortest one. `run_trials.py tasks/railbound-coupling-order-gen3 --try <its name> --seeds 1` plays it and leaves the table alone. A fair policy reads only `Session.look()` and `Session.point()`. `level.plan`, `level.data`, and `level.game` are the true state.

**With a model.** `Session` takes the running level or starts one of its own. The level stands still while the model thinks. Pictures need Python 3.12 and the files from `look/get_assets.py`.

```python
from interface import TOOLS, Session

play = Session(seed=1)                 # play.briefing tells the rules in words, TOOLS describes the tools
seen = play.look()                     # seen["pictures"]["above"] is an array of 720 x 1280 x 3
place = play.point("above", 300, 410)  # the place that a pixel shows, as x, y, z in m, or None
play.start("lay", x=place[0], y=place[1], column=2, row=1, quarter_turns=1)
play.wait(30)                          # lets the level run until the robot is done, and for 30 s at most
```

[by_tools.py](by_tools.py) acts with these tools. It won on seed 1. It looks at no picture: it takes the kinds of the pieces and the places of the cars from the simulator. So it shows that the tools are enough to act, and not that the pictures are enough to see.

## Run it

From the root of the repository:

```bash
pip install -r tasks/railbound-coupling-order-gen3/env/requirements.txt
python tasks/railbound-coupling-order-gen3/env/get_robot.py  # 7 MB, no account
python skills/game2sim/scripts/run_trials.py tasks/railbound-coupling-order-gen3 --replay --endings --only win --seeds 113
python skills/game2sim/scripts/run_trials.py tasks/railbound-coupling-order-gen3 --replay --endings
python skills/game2sim/scripts/run_trials.py tasks/railbound-coupling-order-gen3 --try swap_cars --off hands_off --seeds 113
python tasks/railbound-coupling-order-gen3/luck.py
python skills/game2sim/scripts/check_task.py tasks/railbound-coupling-order-gen3
```

The third command repeats one row of the table, and the fifth one the first row of `extra.csv`. The same commands work for the other two robots, with the name of their folder. With `--endings`, a round has to end as it did in the table, and may take a little more or less time. Without `--endings`, every number has to be the same, and that holds only on a processor of the same kind as in [results/machine.json](results/machine.json). On one core of our server, which had other work to do, the winning round of seed 113 took about 40 to 60 s. Every round leaves a recording in `recordings/`, which git ignores.

| Plan | What it does |
|---|---|
| `win` | Takes the smallest track on which car 1 arrives first, then car 2, then car 3 |
| `lose` | The same code. Takes the smallest track that links every car, and does not ask in which order they arrive |
| `swap_cars` | The shortcut: lays the track of `lose`, and then lifts the cars over, so that car 1 stands where the way is shortest |
| `nothing` | Stands still |

Pictures of a round, and a video. Both need Python 3.12 or later, and the surfaces, the view from the window, and the things of the room are another 43 MB:

```bash
cd tasks/railbound-coupling-order-gen3
pip install pillow imageio imageio-ffmpeg
python look/get_assets.py
python look/stills.py results/rounds/win-113.npz  # writes into downloads/stills/
python film.py results/rounds/win-113.npz --out downloads/win.mp4 --seconds 5
```

## Results

All three robots, with the same seeds, rules, and plans. Each cell says how many of 80 rounds were won:

| Robot | `win` | `lose` | `lose`, order of no matter | `swap_cars` | `swap_cars`, hands allowed | Rounds in which the robot erred |
|---|---|---|---|---|---|---|
| [Franka Panda](../railbound-coupling-order) | 80 | 0 | 80 | 0 | 80 | 0 of 400 |
| [UR5e with a 2F-85](../railbound-coupling-order-ur5e) | 80 | 0 | 80 | 0 | 80 | 0 of 400 |
| [TidyBot](../railbound-coupling-order-gen3) | 80 | 0 | 80 | 0 | 80 | 0 of 400 |

**The TidyBot has played its table twice, and only the second time counts.** The first time, its winning plan won 77 of 80, and in 7 of 400 rounds a piece had slid between the fingers and did not lie in its cell. Then its arm was changed once, and everything was played again, see [NOTES.md](NOTES.md#the-tables). On 80 more seeds, 380 to 459, its winning plan won 80 of 80, in 137 s on average. These rounds are in `results/fresh.csv` of its folder and in no other number here.

**A round in which the robot errs is not won.** If a piece does not lie in its cell when the lever is pulled, the round ends with `loose_piece`. If a movement takes more than four times as long as it should, it ends with `robot_failed`. Such a round stays in the number of rounds, and the last column counts it apart.

<!-- numbers of this robot -->
The robot of this folder:

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 137.07 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 100.26 | 0 | 53.12 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 102.05 | 1 | 100 |
| Shortcut | `swap_cars` | 0/16 | 0 | 94.73 | 0 | 37.5 |
| Winning plan, new seeds | `win` | 64/64 | 0 | 136.61 | 1 | 100 |
| Losing plan, new seeds | `lose` | 0/64 | 0 | 96.7 | 0 | 53.12 |
| Losing plan, tested rule off, new seeds | `lose` | 64/64 | 0 | 98.44 | 1 | 100 |
| Shortcut, new seeds | `swap_cars` | 0/64 | 0 | 91.45 | 0 | 37.5 |
<!-- /results -->

One more condition, from `results/extra.csv`, on all 80 seeds:

| Condition | Plan | Rule off | Completed | Timeouts | Mean time (s) | Mean benchmark score |
|---|---|---|---|---|---|---|
| Shortcut, its rule off | `swap_cars` | `hands_off` | 80/80 | 0 | 135.03 | 100 |

The 400 rounds of the TidyBot were played on 2 January 2027 on a Mac with an Apple M5 Pro, several at a time, with the code of commit `0852956`, fingerprint `718d9e59af`. The rows say `no-git` under "commit", because this code was an unpacked copy. They took 45 minutes of processor time in all, and a process used at most 280 MB. The longest winning round took 187 s of the 240 s. Afterwards, 12 rounds were played again on the same Mac, and every number came out the same. The robot laid a piece badly or could not finish a movement in 0 of the 400 rounds.

The losing plan lost 80 rounds by the order of the cars: 39 times car 2 came first, 21 times car 3 did, and 20 times car 1 came first and car 3 second. In level 1-13A the winning plan lays 14 pieces and the losing one 10, on the other seeds 10 to 12 and 5 to 9.
<!-- /numbers of this robot -->

- **New seeds.** 315 to 378 are new for the table, but not untouched, see [Environment](#environment)
- Videos: four, all of seed 113 and at real speed: the Panda wins, loses, and tries the shortcut, and the UR5e wins. They show the scene from before the rules of 2 January 2027, which is being built again, see [Environment](#environment). A video of the TidyBot is not drawn yet. Each one stops for 7 s at the beginning, and again before the lever is pulled, where it shows the three ways and says who will be first. A loss stops once more where it is decided, and the shortcut also just before the hand touches the car. At the first stop, and at the one before the hand touches a car, a colored tag beside each car repeats its number. These are their fixed addresses and SHA256 sums:
  - [`railbound_panda_win_720p.mp4`](https://raw.githubusercontent.com/ChenYX24/game2sim-gate-media/6cde1671aba9fce751af16e57aae85b33ed21893/railbound/railbound_panda_win_720p.mp4), or [watch it in the browser](https://chenyx24.github.io/game2sim-gate-media/railbound/railbound_panda_win_720p.mp4): `50ba6c8d3b6f0924abfbd9ea591bfc0b3ba4a353af733c6bc48d3c2759ea0d75`
  - [`railbound_panda_lose_720p.mp4`](https://raw.githubusercontent.com/ChenYX24/game2sim-gate-media/6cde1671aba9fce751af16e57aae85b33ed21893/railbound/railbound_panda_lose_720p.mp4), or [watch it in the browser](https://chenyx24.github.io/game2sim-gate-media/railbound/railbound_panda_lose_720p.mp4): `a6c43b7f0156d1535adec4d30fb1b2eaab302d4ec741541df77d0461f3be4807`
  - [`railbound_panda_swap_cars_720p.mp4`](https://raw.githubusercontent.com/ChenYX24/game2sim-gate-media/6cde1671aba9fce751af16e57aae85b33ed21893/railbound/railbound_panda_swap_cars_720p.mp4), or [watch it in the browser](https://chenyx24.github.io/game2sim-gate-media/railbound/railbound_panda_swap_cars_720p.mp4): `6e713c6c2945fc89be27f26ad48004d34e68700d0f465567c187cd543f05bb17`
  - [`railbound_ur5e_win_720p.mp4`](https://raw.githubusercontent.com/ChenYX24/game2sim-gate-media/6cde1671aba9fce751af16e57aae85b33ed21893/railbound/railbound_ur5e_win_720p.mp4), or [watch it in the browser](https://chenyx24.github.io/game2sim-gate-media/railbound/railbound_ur5e_win_720p.mp4): `92b52ca7eefe28c6810b719870e443d2d2926c58a48e956d6259a491e2a05647`
- **Recordings:** the winning and the losing trial of each of the 80 seeds, 160 files, in [results/rounds/](results/rounds). [env/recording.py](env/recording.py) says what is in them
- **What was checked in the original game, and what only in simulation:** ChenYX24 has played the game. For this task, the rules were taken from web pages, not from memory, and level 1-13A from a picture of it and from the data of a solver. There is [a video of this level](https://www.youtube.com/watch?v=vf7_fExqpQM), which we could not play. Its still pictures on YouTube show the same board, and another solution, which our tray does not allow, see [RULES.md](RULES.md#kept-changed-left-out). Everything else was seen in simulation only
- **What was not tested:** a comparison with the original game, a model or a learned policy, whether a model can read everything it needs from the pictures, a real robot, and the check on GitHub

### How far luck and habits get

Nothing is played for these numbers. [luck.py](luck.py) lists every layout that links all three cars with the pieces in the tray, and counts how many of them are right. The mean over seeds 300 to 499, which include the 80 of the table:

| A player who | wins |
|---|---|
| takes any layout that links all cars | 3.7 % |
| takes any one on which no cars run into each other | 8.0 % |
| gives car 1 the shortest way, and looks no further | 4.6 % |
| uses as many pieces as possible | 5.4 % |
| takes anything but the fewest pieces | 3.9 % |
| takes any one on which some car makes a detour | 3.9 % |
| puts car 1 as far ahead of car 3 as possible | 2.7 % |
| takes any one on which car 1 arrives first, which is half of the rule | 14.7 % |
| has the best of 8003 fixed habits | 15.7 % |
| counts the cells of each way, and forgets that a curve is shorter (seeds 300 to 379) | 72 % |

The draw of a puzzle allows luck at most 8 % on any board. **The best fixed habit gets above that line.** It is "the fewest curves on the way of car 1, and among these the most cells shared by cars 1 and 3". It was picked after the count, out of 8003, so a part of its 15.7 % is accident: the best habit on one half of the boards wins between 8.5 and 15.0 % on the other half. The last row is no habit. Such a player does compare the ways, with a ruler that is slightly wrong.

## Work record

- Proposal: [#265](https://github.com/primorLee/Game2Sim/issues/265)
- Author: [ChenYX24](https://github.com/ChenYX24), who is responsible for the task
- Human hours: not recorded
- What an AI assistant did, and who verified it: Gemini, an AI assistant, wrote the first draft of the idea. Claude (Claude Opus 5.6, in Claude Code) read the sources, changed the design, wrote the code, the tests, and these pages, played the first rounds on a server, and wrote the script that plays the tables and draws the pictures on a Mac. **The checks of Gemini that follow belong to an earlier version**, commit `6cef686`, with the Panda alone and without level 1-13A. There, Gemini read the rules and the code, and counted the chances of luck and habits again. It found three faults, which Claude reproduced and fixed, see [NOTES.md](NOTES.md#played-against-our-own-rules). It also read the fixes, counted the 400 rows of that version anew, compared 20 traces with its tables, and looked at its four pictures. For the version with three robots, Gemini read commit `782d80b` on 2 January 2027. It compared level 1-13A with its two sources, looked for ways to win against the rules, in the rules alone and in short rounds of the Panda, compared the three folders, and compared speeds and forces with the manuals. It found no way to win against the rules, and five faults in the pages, which were corrected. The movement of the hand was changed after that, see [NOTES.md](NOTES.md#failed-and-why), and the tables of this version were not there yet. What the author has looked at stands in the pull request
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why)
- Help from the core team: none, apart from the Skill and its scripts
- Known limits: **the robot does not look at a piece after it has let go of it.** If a piece lies badly, the plan does not notice, lays nothing again, and the round is lost. The search that our plans use knows every layout, and a model has to find one by looking. The plans read the level from the simulator. A player who counts the cells of each way, as the game does, and forgets that a curve is shorter, does compare the ways, but not well enough: the smallest layout that looks right by this count is right on 72 % of the boards of the table. **A light touch goes unpunished.** The rules let a hand touch a car for less than 0.03 s in the whole round, because contacts in a simulation flicker, and let a running car gain or lose up to 6 mm by touches. Before the start, a car may be pushed by up to 4 mm. To change who comes first without a crash, a car has to lose at least its own length, 54 mm. Nobody has tried whether pieces that lie as badly as the rules still allow slow a car down. **Boards repeat.** The tests of a puzzle are so strict that only a few hundred boards pass, about 250 by a rough count. The 80 seeds of the table have 71 different ones. The tray differs every time. Whoever trains on many seeds will meet most boards of the table. **The limit of 240 s is the same for all robots**, also for the TidyBot, which moves 1.3 times as slowly and has to drive to the table first. So it has less time to spare than the others, and nothing was made easier for it. The best fixed habit wins on 16 % of the boards, see [How far luck and habits get](#how-far-luck-and-habits-get)
