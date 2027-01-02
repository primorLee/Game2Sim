# Fireboy and Watergirl: hold the gate for your partner

Two robots have to get from one room into the next, pick up their gems, and reach their exits. There is one button in each room, and the gate between the rooms opens while somebody holds one of them and starts to close when nobody does. So the robot that gets through first has to stop and hold the far button for the other one. If it goes on to its own exit, its partner is shut out for good. Each of the 8 sub-goals gives 12.5 points, and `completed` in the table says whether the level was won.

## What is in this folder

1. [RULES.md](RULES.md) holds the rules, their sources, and what we chose ourselves.
2. [env/layout.py](env/layout.py) turns a seed into a layout and finds faults in it, [env/scene.py](env/scene.py) builds it in MuJoCo, and [env/world.py](env/world.py) runs it and watches what happens.
3. [env/rules.py](env/rules.py) decides what an event means, and [env/robot.py](env/robot.py) holds the skills that all plans share.
4. [env/interface.py](env/interface.py) is the way in for a model: pictures and numbers come out, and tools go in.
5. [policies/plans.py](policies/plans.py) holds all plans. The winning and the losing plan are one function with one switch.
6. [results/trials.csv](results/trials.csv) has a row for every trial of the four conditions, 80 seeds each, [results/rounds/](results/rounds) a full recording for every seed, and [results/extra.csv](results/extra.csv) the plans and rules that the table leaves out.
7. [look/](look) dresses the level as the corner of a ruined temple under the open sky. Only pictures use it, and the trials never do.
8. [film.py](film.py) turns a recording into a video, and [extra.py](extra.py) plays what stands in `extra.csv`.

## Task

- Task ID: `fireboy-watergirl-gate`
- Proposal: [issue #78](https://github.com/primorLee/Game2Sim/issues/78), posted after the level was built. [Issue #31](https://github.com/primorLee/Game2Sim/issues/31) came first. In both tasks, two robots take turns at two buttons. There, the robot at the near button decides whether to wait for its partner or to rush the gate. Here, the first robot through decides whether to help its partner or to go to its own exit. This task was built separately
- Authors, three at most, and what each one did: [@ChenYX24](https://github.com/ChenYX24) is responsible for this task. What the author decided and checked by hand stands in the pull request
- Others who helped: nobody
- Ability: cooperation. One policy drives both robots, and communication between independent agents is not tested
- Decision being tested: whether the robot that gets through the gate first stops to hold the far button, or goes on to its own exit
- Length: in every winning trial 8 scored sub-goals, which are 4 gems collected, 2 robots through the gate, and 2 robots out. Four kinds of action: driving, grasping, placing, and pressing. A recording names what each robot is doing at every moment. In a trace, the actions show as `crossed` and `docked`, `gem_lifted`, `gem_collected`, and `button_pressed`
- Changes to the rules of the game: two rooms on one floor in place of platforms, hands in place of feet on the buttons, no liquids, no blocks. An exit takes only a robot that has its gems, and keeps it. See [RULES.md](RULES.md#kept-changed-left-out)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and NumPy 2.4.6, with Python 3.11 or later. One processor core and 300 MB of memory for a trial. No graphics card. Pictures can be drawn on the processor too, and need more memory
- Robot: two Stanford TidyBots, each with a base that slides and turns, a Kinova Gen3 arm, and a Robotiq 2F-85 gripper, from MuJoCo Menagerie. Each carries a bin on its front. `Robot.advance()` limits what every skill and policy can ask of the base to 0.5 m/s
- What the policy sees: a model gets a picture of the whole level, as the player has it, a picture of the gate, and two cameras on each robot, one at the front and one at the wrist. It also gets the clock, the gems of each robot, and the pose of each base. `look()` does not tell the places of things, whether the fingers hold something, whether a button is down, or how wide the gate is open. `point()` tells which place in the room a chosen pixel shows. **Our own plans read the true state.** They show that a level can be won, and not that everything needed can be seen
- What the policy controls: a model starts tools, such as `go_to_work`, `grasp`, `stow`, `press`, `let_go`, and `drive`. Below them, a policy sets the speed of each base in m/s and rad/s, the place of the hand in m, and the fingers, 50 times a second. The physics runs in steps of 2 ms
- Start and seeds: a seed decides which robot goes first and on which side of the room it works, where the gate, the buttons, the gems, the exits, and the robots are, and to which side the gate slides. Seeds 100 to 119 were used for building, and seeds 0 to 159 for the scan of the layouts. The table uses 300 to 315. The new seeds of the table are 400 to 403, which were used while building, and 500 to 559, which were not. After the first run of 500 to 559 we corrected how the level judges some rare moments, see [NOTES.md](NOTES.md#failed-and-why), and played the whole table again. `extra.csv` uses 400 to 407. Seeds from 1000 on are free for training
- What is simplified:
  - The base slides on joints. It cannot tip or skid, and it has no wheels that turn. Each of its two sliding motors pushes with up to 400 N
  - Gravity does not pull on the arm, as if its motors always held it up
  - The skills for grasping and pressing expect the thing 0.58 m in front of the middle of the robot. To put a gem into the bin, the whole arm turns to the side
  - The gate slides into a slot of the wall and touches only robots and gems. It pushes with up to 60 N
  - The rules decide when a button opens the gate, when a gem counts, and when an exit takes a robot. The base of a robot that is out is told to stand still
  - The pedestals, posts, and walls cannot be knocked over. The outer walls are drawn low and reach higher for contact, so that the big camera can look over them
  - The pictures show more than the physics has: carved stone, cut gems, wooden bins, sand, and ruins outside. What is drawn follows the contact shapes roughly. Some faces of a pedestal lie 14 mm deeper, the planks of the gate 6 mm, and the beam over the gate is decoration
  - The gems are plain boxes, 40 mm wide, held by friction. Nothing is fastened to a hand

### Your own policy

**In Python.** A policy is a function in `policies/plans.py`. It gets the running level and returns a generator, which is advanced 50 times a second. `nothing` is the shortest one. `run_trials.py tasks/fireboy-watergirl-gate --try <its name> --seeds 1000` plays it and leaves the table alone. A fair policy reads only `Session.look()` and `Session.point()`. `level.plan`, `level.data`, and the detectors such as `level.pressed` are the true state.

**With a model.** `Session` takes the running level or starts one of its own. The level stands still while the model thinks.

```python
from env.interface import BRIEFING, TOOLS, Session

play = Session(seed=1000)              # BRIEFING tells the rules in words, TOOLS describes the tools
seen = play.look()                     # seen["pictures"]["level"] is an array of 720 x 1280 x 3
place = play.point("level", 412, 305)  # the place in the room that a pixel shows, as x, y, z
play.start("red", "go_to_work", x=place[0], y=place[1])
play.start("blue", "drive", x=-0.8, y=0.1, heading=0.0)
play.wait(20)                          # lets the level run until a robot is done, and for 20 s at most
```

[policies/by_tools.py](policies/by_tools.py) acts with these tools and won on seeds 400 and 401. It looks at no picture: it reads from the true layout who goes first and where the gate, the exits, the gems, and the buttons are. So it shows that the tools are enough to act, and not that the pictures are enough to see. No model has played yet.

## Run it

From the root of the repository:

```bash
pip install -r tasks/fireboy-watergirl-gate/env/requirements.txt
python tasks/fireboy-watergirl-gate/env/get_robot.py  # 7 MB, no account
python skills/game2sim/scripts/run_trials.py tasks/fireboy-watergirl-gate --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/fireboy-watergirl-gate --replay --only win --seeds 300
python skills/game2sim/scripts/run_trials.py tasks/fireboy-watergirl-gate --replay
python skills/game2sim/scripts/check_task.py tasks/fireboy-watergirl-gate
```

The fourth command repeats one row of the table. The whole table was played on an Apple M5 Pro with macOS 26.4.1, Python 3.11.15, MuJoCo 4.2.0, and NumPy 2.4.6, several trials at a time, each on one core and without the graphics card. All 320 trials took 6.1 minutes of processor time, so 1.1 s each. The peak memory of a process was 282 MB. On one core of a shared server with an AMD EPYC 9754, a trial took about 7 s of processor time and 224 MB. Every round leaves a recording in `recordings/`, which git ignores.

Pictures and videos need the surfaces of the temple, 18 files, 13 MB. The renderer is Filament, which comes with MuJoCo. On a computer without a graphics card, set `G2S_SOFTWARE=1`. The processor then needs about 1 s for a frame on a runner of GitHub:

```bash
cd tasks/fireboy-watergirl-gate
pip install pillow imageio imageio-ffmpeg
python look/get_textures.py
python film.py results/rounds/win-300.npz --out downloads/win.mp4 --seconds 5
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 58.11 | 4 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 42.7 | 3 | 62.5 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 68.93 | 4 | 100 |
| Shortcut | `wedge` | 0/16 | 0 | 21.4 | 2 | 25 |
| Winning plan, new seeds | `win` | 64/64 | 0 | 58.19 | 4 | 100 |
| Losing plan, new seeds | `lose` | 0/64 | 0 | 42.85 | 3 | 62.5 |
| Losing plan, tested rule off, new seeds | `lose` | 64/64 | 0 | 69.03 | 4 | 100 |
| Shortcut, new seeds | `wedge` | 0/64 | 0 | 21.58 | 2 | 25 |
<!-- /results -->

- **What the table shows.** The two plans differ only in what the first robot does after the gate. When it holds the far button, all 80 levels are completed. When it goes on, all 80 end with `nobody_can_open_the_gate`, and never with the clock. When the gate no longer needs a held button, the same losing plan completes all 80
- **New layouts.** The 64 new seeds are 500 to 559, which were not used while building, and 400 to 403, which were. The table holds one trial for each seed and condition. It was played twice as a whole, first on the server with commit `9ddbf8d`. Then we corrected how the level judges some rare moments, and played it on the Mac with `f561960`. Every one of the 320 trials ended in the same way and after the same time as before
- **The loss needs an exit that keeps its robot.** This is our own rule. With only `exit_keeps_robot` off, the losing plan on seed 400 stays at its exit until the clock ends the level, see `results/extra.csv`
- **The shortcut needs a rule of our own.** `wedge` keeps the gate from closing with its body, and `no_gate_blocking` ends the level. Without this rule, `wedge` won on all 8 seeds that we tried, 400 to 407, after 50.41 to 55.31 s. On the four of them that are in the table, it was 1.78 to 6.83 s quicker than the winning plan. We found no source that says what the game does there, see [RULES.md](RULES.md#what-the-player-cannot-do)
- **Repeats.** On the Mac, 12 trials of the table were played again, all four conditions on seeds 300, 400, and 510, and all came out the same to the last digit. Two kinds of processor do not agree to the last digit: the server played 80 of the 320 trials with the same code, and all 80 ended in the same way, with the same score and after the same time, while in 23 of them the time of at least one event before the end differs
- **Rounds that end with the clock.** None in the table. Four of the 18 rounds in `extra.csv` run into our limit of 240 s, and each was expected to. `dash`, on seeds 400 and 401, has one robot press, let go, and race the gate: it comes too late and then waits before a shut gate. `lose` with `exit_keeps_robot` off, on seed 400, cannot be lost for good, but the plan does not turn back to help. `nothing`, on seed 400, does not act

- Videos: [a win](https://chenyx24.github.io/game2sim-gate-media/win_seed300.mp4), 60 s, and [a loss](https://chenyx24.github.io/game2sim-gate-media/lose_seed300.mp4), 54 s, both on seed 300. [Four pictures](https://github.com/ChenYX24/game2sim-gate-media/tree/1dca30dbf25de81389844acfcf7765e5ef5d074a) of the winning round lie beside them. [film.py](film.py) made the videos. Both show the whole round at normal speed and hold the last picture for a moment, and the one of the losing plan also stops twice to say what went wrong. They were drawn from recordings that the server played with `f561960`, and not from the two files of seed 300 in `results/rounds/`, which come from the Mac. The traces of both computers agree to the last digit on this seed, so every time, score, and message on the screen fits the table
- Recordings: the winning trial of each of the 80 seeds and the losing trial of seed 300, 20 rows a second, 18 MB, in [results/rounds/](results/rounds). [env/recording.py](env/recording.py) says what is in them. The seed and the version of the layout give back the level, and the joint positions of a row give back every pose in it, also those of the cameras, which hang on the level and on the robots. Of the contacts, a recording keeps which fingers touch a gem, and whether a robot touches the gate or the other robot, and no points or forces
- What was checked in the original game, and what only in simulation: nothing was checked in the game, and nobody has played it for this task. The rules come from four web pages, and everything else was seen in simulation only
- Checks that do not pass or do not apply, and why: none
- What was not tested: a comparison with the original game, a model or a learned policy, a real robot, the pictures of other seeds than 300, and the check on GitHub

## Work record

- Human hours: to be filled in by the author before this leaves draft
- What an AI assistant did, and who verified it: Claude (Claude Opus 5.6, in Claude Code) read the sources, wrote the code, the tests, and these pages, ran the trials on the server, and wrote the script that played the table on the Mac. Codex, another AI assistant, checked the rules, the sources, the traces, the recordings, and samples of both videos for faults, and replayed 12 rows of the table of commit `9ddbf8d` with the same results. Gemini, a third AI assistant, took no part in the writing. At commit `c300b54`, it computed the whole table and the 18 extra rounds again from the files, checked the traces of 12 trials, and replayed the winning trial of seed 300 from a clean copy, with the same result. The pull request says what the author has verified
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why)
- Help from the core team: none, apart from the Skill and its scripts
- Known limits: the plans always stand in the same way in front of a thing, so the level asks little of grasping. The decision is a single one, and a policy that has read the briefing may guess it. Both robots obey one policy, so this tests whether it plans for two bodies, and not whether two strangers understand each other
