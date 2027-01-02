# Railbound: lay track so that the cars arrive in order

A model railway stands on a table. Three cars with the numbers 1 to 3 wait on a board of 5 by 4 cells, and an engine waits in the station. One Franka Emika Panda takes straight pieces, curves, and switches out of a tray, lays them into the cells, and pulls a lever. Then all three cars start at the same moment and run equally fast, and nobody may touch anything any more. The cars have to reach the engine in the order 1, 2, 3.

**So the robot has to plan the length of each way before it lays the first piece.** The smallest track that links every car always brings them in a wrong order. A right one is longer: it sends some car around, and which one is different from level to level.

Each of 8 sub-goals gives the same share of 100 points, and `completed` in the table says whether the round was won. No model has played yet.

## What is in this folder

1. [RULES.md](RULES.md) holds the rules, their sources, and what we chose ourselves.
2. [env/track.py](env/track.py) is the puzzle without any physics: pieces, ways, and a search for every layout. [env/layout.py](env/layout.py) turns a seed into a level, [env/habits.py](env/habits.py) lists the habits that must not win, and [env/rules.py](env/rules.py) decides what an event means. `env/draws.json` only saves the time of the search, and [fast_draw.py](fast_draw.py) fills it.
3. [env/scene.py](env/scene.py) builds the level in MuJoCo, and [env/world.py](env/world.py) runs it and watches what happens.
4. [env/robot.py](env/robot.py) holds the skills that all plans share, and [policies/plans.py](policies/plans.py) the plans.
5. [interface.py](interface.py) is the way in for a model: pictures come out, and tools go in. [by_tools.py](by_tools.py) plays a level through it.
6. [luck.py](luck.py) works out how often luck and fixed habits win.
7. `results/trials.csv` has a row for every trial of the four conditions. `results/extra.csv` has one more condition, for which the table of the Skill has no row, and [extra.py](extra.py) plays it. `results/rounds/` holds recordings, `results/traces/` what happened in every trial, and `results/machine.json` the computer that played the tables.
8. `look/` and [film.py](film.py) draw pictures and videos from a recording. No trial needs them.
9. [ASSETS.md](ASSETS.md) lists the files of other people, and [NOTES.md](NOTES.md) says what was decided, what failed, and what is open.

## Task

- Game and the part chosen: *Railbound*, one board with three numbered cars, straight pieces, curves, and switches that join two tracks
- Ability: thinking ahead
- Decision being tested: whether the robot compares how long the way of each car will be, and lays a longer track on which car 1 arrives first, then car 2, then car 3, or lays the smallest track that links every car
- Length: 8 scored sub-goals in a winning round: three cars linked to the engine, the start, three cars coupled in order, and the train at rest. On the way, the robot lays 9 to 12 pieces. Four kinds of action: grasping, turning a piece in the air, placing it into a cell, and pulling a lever
- Changes to the rules of the game: a curve is shorter than a straight piece, there is one start, and no hand may touch the cars. See [RULES.md](RULES.md#kept-changed-left-out)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and NumPy 2.4.6, with Python 3.11 or later. One processor core and 70 MB of memory for a trial. No graphics card. On another kind of processor, the same round has the same events in the same order, but they can come some seconds earlier or later: we compared 15 rounds on an AMD EPYC 9754 and on an Apple M5 Pro, and the largest difference was 1.5 s. We had asked for 0.1 s at first, and allowed 3 s after we saw this. All rounds of the table come from one and the same Mac, and there a replay has to repeat every number. Pictures and videos need Python 3.12 or later, because the renderer of MuJoCo does
- Robot: one Franka Emika Panda with its own gripper, bolted to the table, from MuJoCo Menagerie. The joints stay within the speeds of the data sheet
- What the policy sees: a model gets two pictures, from a camera above the board and from the one beside the hand, the time left, and whether the robot is busy. The numbers of the cars, the kinds of the pieces, and the ponds are in the pictures. `look()` names no length, no order, and no score. **Our own plans take the board and the tray from the simulator and not from a picture.** They show that a round can be won, and not that everything needed can be seen
- What the policy controls: a model starts tools, which are `lay`, `put_back`, `rest`, and `pull_lever`. Below them, a policy sets the place of the fingertips, the heading of the hand, and the opening of the fingers, 50 times a second. The physics runs in steps of 2 ms
- **The skill that sets a piece down looks at the true pose.** A piece slips by 2 or 3 mm in the fingers. Just above the cell, the skill reads from the simulator where the piece is, and moves over by what is missing. All plans and the tools of a model use it
- Start and seeds: a seed decides where the cars stand, where they look and which number each one has, the row of the station, the ponds, and what lies where in the tray. Seeds 0 to 9 were used while building. The table uses 300 to 315, and 316 to 379 as new seeds. **An earlier version of our code has played most of these seeds already.** It finished 388 of the 400 rounds, and then the skill that moves a car stopped with an error on seeds 319 and 353, see [NOTES.md](NOTES.md#failed-and-why). We repaired this skill, counted none of these rounds, and play all 400 anew. Levels, rules, and plans stayed as they were. Before that, only the rules alone had walked through these seeds, to test the levels and to count what luck and habits win. Seeds from 1000 on are free for training, but some of them have a board of the table, see the known limits. Finding the level of a new one takes half a minute on average, and several minutes for a few. With a C compiler, [fast_draw.py](fast_draw.py) does it in about a second
- What is simplified:
  - Each car rolls on four steel balls and is pushed by a small motor that holds its speed. It has no wheels with flanges. Discs under the car run between the rails and steer it
  - Cars do not hook into each other. A car counts as coupled when it touches the engine or the last car of the train
  - The pieces do not click into each other. Each one lies in a cell between low strips of wood, with 1 mm to spare
  - The arm holds its own weight, as the real one does by its controller

### Your own policy

**In Python.** A policy is a function in `policies/plans.py`. It gets the running level and returns a generator, which is advanced 50 times a second. `nothing` is the shortest one. `run_trials.py tasks/railbound-coupling-order --try <its name> --seeds 1` plays it and leaves the table alone. A fair policy reads only `Session.look()` and `Session.point()`. `level.plan`, `level.data`, and `level.game` are the true state.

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
pip install -r tasks/railbound-coupling-order/env/requirements.txt
python tasks/railbound-coupling-order/env/get_robot.py  # 34 MB, no account
python skills/game2sim/scripts/run_trials.py tasks/railbound-coupling-order --replay --only win --seeds 300
python skills/game2sim/scripts/run_trials.py tasks/railbound-coupling-order --replay
python skills/game2sim/scripts/run_trials.py tasks/railbound-coupling-order --try swap_cars --off hands_off --seeds 300
python tasks/railbound-coupling-order/luck.py
python skills/game2sim/scripts/check_task.py tasks/railbound-coupling-order
```

The third command repeats one row of the table, and the fifth one the first row of `extra.csv`. On one core of our server, which had other work to do, a winning round of seeds 1 to 3 took 17 to 31 s. Every round leaves a recording in `recordings/`, which git ignores.

| Plan | What it does |
|---|---|
| `win` | Takes the smallest track on which car 1 arrives first, then car 2, then car 3 |
| `lose` | The same code. Takes the smallest track that links every car, and does not ask in which order they arrive |
| `swap_cars` | The shortcut: lays the track of `lose`, and then lifts the cars over, so that car 1 stands where the way is shortest |
| `nothing` | Stands still |

Pictures of a round, and a video. Both need Python 3.12 or later, and the surfaces and the things of the room are another 34 MB:

```bash
cd tasks/railbound-coupling-order
pip install pillow imageio imageio-ffmpeg
python look/get_assets.py
python look/stills.py results/rounds/win-300.npz  # writes into downloads/stills/
python film.py results/rounds/win-300.npz --out downloads/win.mp4 --seconds 5
```

## Results

<!-- results -->
<!-- /results -->

<!-- extra: not played yet -->

- Videos: TODO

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

- Proposal: not posted yet
- Author: [ChenYX24](https://github.com/ChenYX24), who is responsible for the task
- Human hours: not counted yet. The author will add the number
- What an AI assistant did, and who verified it: Gemini, an AI assistant, wrote the first draft of the idea. Claude (Claude Opus 5.6, in Claude Code) read the sources, changed the design, wrote the code, the tests, and these pages, and played the first rounds on a server. Gemini then read the rules and the code, and counted the chances of luck and habits again. It found three faults, which Claude reproduced and fixed, see [NOTES.md](NOTES.md#played-against-our-own-rules). Gemini has not seen the fixes. No person has checked the rules in the game yet
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why)
- Help from the core team: none, apart from the Skill and its scripts
- Known limits: the search that our plans use knows every layout, and a model has to find one by looking. The plans read the level from the simulator, and the skill that sets a piece down reads the true pose. A player who counts the cells of each way, as the game does, and forgets that a curve is shorter, does compare the ways, but not well enough: the smallest layout that looks right by this count is right on 72 % of the boards of the table. Nobody has tried whether pieces that lie as badly as the rules still allow slow a car down. **Boards repeat.** The tests of a puzzle are so strict that only a few hundred boards pass, about 250 by a rough count. The 80 seeds of the table have 71 different boards, and 4 of the 64 new seeds have a board of the first 16. The tray differs every time. Whoever trains on many seeds will meet most boards of the table. The best fixed habit wins on 16 % of the boards, see [How far luck and habits get](#how-far-luck-and-habits-get)
