# Papers, Please, day 4: lift the passport and check what lies below it

A robot arm works one whole day at the window of a border booth, day 4 of the game, from 6:00 to 18:00. It sounds the horn, a traveller walks up and pushes in a drawer with a passport that lies on a second paper. The robot reads the passport, lifts it off the entry permit or the ID card, and compares both. Then it pulls a green or a red stamp over the visa page, presses it down, and pushes the drawer back. At 18:00 the pay, less the fines, has to cover rent, food, and heat.

The passport hides the second paper completely, and every other second paper is wrong. So a robot that stamps what looks right from above works faster, serves more people, and still ends the day in debt. Winning shows that a policy looks for what it cannot see before it acts, and that it does so fast enough to earn its living. No model has played yet.

## What is in this folder

1. [RULES.md](RULES.md) holds the rules, their sources, what is kept of the day, and what we chose ourselves.
2. [env/papers.py](env/papers.py) decides who comes with which papers and what is wrong with them, and [env/rules.py](env/rules.py) decides what an event means.
3. [env/layout.py](env/layout.py) turns a seed into a day and finds faults in it, [env/scene.py](env/scene.py) builds the desk in MuJoCo, and [env/world.py](env/world.py) runs it and watches what happens.
4. [env/arms.py](env/arms.py) holds the robots with their limits, and [env/which_robot.txt](env/which_robot.txt) names the one of this folder. [env/robot.py](env/robot.py) holds the skills that all plans share, and [policies/plans.py](policies/plans.py) the plans.
5. [interface.py](interface.py) is the way in for a model: pictures and numbers come out, and tools go in. [by_tools.py](by_tools.py) plays a level through it.
6. `results/trials.csv` has a row for every trial of the four conditions, 80 seeds each. `results/extra.csv`, which only the folder of the Panda has, holds five more conditions on the same seeds, and [extra.py](extra.py) plays them.
7. [look/](look) dresses the level as a booth on a winter day, and [film.py](film.py) turns a recording into a video. The pictures for a model use the same scene and the same renderer. The trials of our own plans draw nothing.

## Task

- Task ID: `papers-please-permit-audit`
- Proposal: [issue #259](https://github.com/primorLee/Game2Sim/issues/259)
- Close to: [issue #179](https://github.com/primorLee/Game2Sim/issues/179) and its [pull request #191](https://github.com/primorLee/Game2Sim/pull/191), which was ready for review before ours. Both are about the same game, with the same booth and a stamp for each passport. We have read both texts. We have not looked at the code of #191 and have not run it. There, all that decides is in plain view on the passport and the bulletin: a banned nationality and the expiry date. Here it is day 4, on which a second paper is needed for the first time, and the passport hides it. The pull request asks the maintainers whether this counts as another part of the game
- Authors, three at most, and what each one did: [@ChenYX24](https://github.com/ChenYX24) is responsible for this task. What the author decided and checked by hand stands in the pull request
- Others who helped: no other person. The assistants stand in the [work record](#work-record)
- Ability: understanding mechanisms, as the closest of the eight
- Decision being tested: whether the robot lifts the passport and compares the second paper with it before it picks a stamp
- Length: about 13 travellers in a winning day, and each one is a scored sub-goal: a right visa, handed back. Three kinds of action: **pulling** the bar with the stamps out of its case, **pressing** a stamp and the button of the horn, and **pushing** the drawer. The bar, the stamps, and the horn come from the game. The drawer is our own change. Lifting the passport is needed too, and we do not count it
- Changes to the rules of the game: the day has to pay for itself without savings, three of the first twelve passports are bad, a traveller needs 12.5 s from the horn until the papers lie in the drawer, papers come in a drawer, and the stamp moves in place of the passport. See [RULES.md](RULES.md#kept-changed-left-out)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and NumPy 2.4.6, with Python 3.11 or later. One processor core for a trial, and less than 100 MB of memory with the Panda 170 MB with the UR5e, or 250 MB with the TidyBot. No graphics card. Pictures and videos need Python 3.12 or later, because the renderer of MuJoCo does
- Robot: one Franka Emika Panda with its own parallel gripper, from MuJoCo Menagerie. It is bolted to a column in the gap of the desk. Speeds, torques, and grips stay within the data sheets, see [NOTES.md](NOTES.md#limits-of-the-robots)
- The other robots that play this level: a UR5e, [`papers-please-permit-audit-ur5e`](../papers-please-permit-audit-ur5e) and a TidyBot with a Gen3, [`papers-please-permit-audit-gen3`](../papers-please-permit-audit-gen3). The scene, the rules, the seeds, the plans, and the decision are the same files
- What the policy sees: a model gets two pictures, one from a camera under the ceiling that looks straight down and one from a camera at the wrist, and what the screen of the game shows: the time of the day, the credits, the credits it needs, and the citations. It also gets the place of its own hand. `look()` does not tell what is printed on a paper, whether the fingers hold something, or whether a stamp came down in the right place. `point()` tells which place on the desk a chosen pixel shows. **Our own plans get the text of a paper from the program and not from a picture.** They get it only while rays from one of the two cameras meet every printed part of that paper and its letters are at least 8 pixels high. The place of the papers comes from the simulator too
- Where both papers can be read: before the lifting, the camera under the ceiling shows the whole passport when the arm is at rest. While the hand hangs above the uncovered second paper, the camera at the wrist shows all of that paper, and the one under the ceiling all of the passport, which then lies to the left. At this place, the wrist camera of the UR5e and the TidyBot cuts off the first letters of the passport. On the way back to the passport it shows both papers as a whole for a moment. This was worked out with the same rays for the ten lifts of seed 310 with each robot. The level stands still while a model thinks, and `look_at` brings the wrist camera above the passport as well. No model has tried to read the pictures yet
- What only viewers see: the lower band of the videos prints the text of the papers and marks what is wrong in red. No policy gets these marks. `look()` gives neither text nor marks, and `World.read()`, which our own plans use, gives the text of a paper without a word on whether it is right
- Renderer: the Filament renderer of MuJoCo, live, for the pictures of the policy and for the videos. Both use [look/booth.py](look/booth.py)
- What the policy controls: a model starts tools, which are `call_next`, `look_at`, `pick_up`, `put_down`, `stamp`, `push_drawer`, and `rest`. Below them, a policy sets the place and the heading of the hand and the opening of the fingers, 50 times a second, and [env/arms.py](env/arms.py) turns them into joint targets within the limits of the robot. The physics runs in steps of 2 ms
- Start and seeds: a seed decides the 30 people in the line, their papers and flaws, their order, and how the papers lie. Seeds 1, 2, and 3 are played while building, and the tests use 0 to 399 for layouts. The table uses 300 to 315, and 316 to 379 as new seeds. Seeds from 1000 on are free for training
- What is simplified:
  - The desk is only 0.55 m high, for all three robots. The foot of the arm of the TidyBot is 0.335 m above the floor, and it would not reach the stamps on a desk of the usual 0.75 m, see [RULES.md](RULES.md#one-height-of-the-desk)
  - Papers are stiff boards in the physics, and a passport is always open. The pictures show a booklet with hard covers and a creased sheet, but nothing bends when it is touched. The robot holds only the passport, by its covers
  - Gravity does not pull on the arm, as if its motors always held it up. The joint torques that we report include the weight of the arm. The grip is set to 40 N
  - The travellers are figures without weight or contact behind the glass. A force of 12 N at most pushes the drawer in, and the program puts the papers of the next traveller into the drawer on the far side of the glass
  - The things on the desk have simple contact shapes that are fixed to it, so they can be hit but not knocked over. The rule book, the bulletin, the pen, the citation slips, and the upper half of the case of the stamps have none
  - The walls, the ceiling, everything at the walls and under the ceiling, and everything outside the window are only drawn. Nothing can touch them
- What does not meet the newest rules of the project yet, and will be changed: they ask for a weight and for contact on everything that can be seen, and for soft things that are computed as soft, see [what has to be modelled](https://github.com/primorLee/Game2Sim/blob/main/skills/game2sim/references/objects.md). Here, the travellers and the surroundings have neither weight nor contact, and the papers are stiff

### Your own policy

**In Python.** A policy is a function in `policies/plans.py`. It gets the running level and returns a generator, which is advanced 50 times a second. `nothing` is the shortest one. `run_trials.py tasks/papers-please-permit-audit --try <its name> --seeds 1000` plays it and leaves the table alone. A fair policy reads only `Session.look()` and `Session.point()`. `level.plan`, `level.data`, and `level.game` are the true state.

**With a model.** `Session` takes the running level or starts one of its own. The level stands still while the model thinks, so its thinking costs no time of the day. Pictures need Python 3.12.

```python
from interface import TOOLS, Session

play = Session(seed=1000)             # play.briefing tells the rules in words, TOOLS describes the tools
play.start("call_next")               # presses the button of the horn
play.wait(10)                         # lets the level run until the robot is done, and for 10 s at most
play.wait(20)                         # the traveller walks up, looks for the papers, and pushes them in
seen = play.look()                    # seen["pictures"]["desk"] is an array of 720 x 1280 x 3
place = play.point("desk", 640, 300)  # the place on the desk that a pixel shows, as x, y, z
play.start("pick_up", x=place[0], y=place[1], z=place[2])
play.wait(20)
```

[by_tools.py](by_tools.py) acts with these tools. On seed 1 it won with each of the three robots, with 55 credits and 11 travellers. It looks at no picture: it gets the text of a paper as our plans do, and works out the pixel of a paper from its true place. So it shows that the tools are enough to act, and not that the pictures are enough to see. Both files lie outside `env/`, because no trial of the tables needs them.

## Run it

From the root of the repository:

```bash
pip install -r tasks/papers-please-permit-audit/env/requirements.txt
python tasks/papers-please-permit-audit/env/get_robot.py  # 33 MB, no account
python skills/game2sim/scripts/run_trials.py tasks/papers-please-permit-audit --try nothing  # one day on which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/papers-please-permit-audit --replay --only win --seeds 300
python skills/game2sim/scripts/run_trials.py tasks/papers-please-permit-audit --replay
python skills/game2sim/scripts/run_trials.py tasks/papers-please-permit-audit --try deny_all --off no_false_denial --seeds 300
python skills/game2sim/scripts/check_task.py tasks/papers-please-permit-audit
```

The fourth command repeats one row of the table, and the sixth one the first row of `results/extra.csv` of the Panda. A day takes about 10 s on one core of a Mac with an M5 Pro, with the Panda or the UR5e, and 14 s with the TidyBot. On our server it takes 33 to 55 s. Every round leaves a recording in `recordings/`, which git ignores.

Pictures of a round, and a video. Both need Python 3.12 or later, and the surfaces and props are another 50 MB:

```bash
cd tasks/papers-please-permit-audit
pip install mujoco-studio==4.2.0 pillow imageio imageio-ffmpeg
python look/get_assets.py
python look/stills.py recordings/win-300.npz  # writes into downloads/stills/
python film.py recordings/win-300.npz --out downloads/win.mp4 --speed 2 --seconds 5
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 16 | 451.35 | 65 | 100 |
| Losing plan | `lose` | 0/16 | 16 | 431.02 | 5.31 | 19.38 |
| Losing plan, tested rule off | `lose` | 16/16 | 16 | 431.02 | 80 | 100 |
| Shortcut | `deny_all` | 0/16 | 16 | 443.14 | -11.25 | 5 |
| Winning plan, new seeds | `win` | 64/64 | 64 | 451.16 | 65 | 100 |
| Losing plan, new seeds | `lose` | 0/64 | 64 | 431.02 | 1.09 | 26.25 |
| Losing plan, tested rule off, new seeds | `lose` | 64/64 | 64 | 431.02 | 80 | 100 |
| Shortcut, new seeds | `deny_all` | 0/64 | 64 | 443.12 | -8.52 | 20 |
<!-- /results -->

**Every trial counts as a timeout, and this is right.** The column "Timeouts" counts every trial of every condition, those of the winning plan too. In this level a day never ends because the robot is done. It ends because it is 18:00, as in the game, and then the money is counted. The Skill asks to set `timed_out` whenever a clock ends the trial, and to let the last event say which clock it was. Here the last event of every trial is `day_over`, with the clock "18:00, and the last traveller has left". It is the clock of the game and not a limit of ours. We have such a limit, which would end a day as `day_cut_off`, and it ended none of these trials. None of them ended with `robot_failed` either.

Five more conditions, from `results/extra.csv`, on the same 80 seeds. They were played with the Panda only:

| Condition | Plan | Rule off | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|---|
| Shortcut, its rule off | `deny_all` | `no_false_denial` | 80/80 | 80 | 443.12 | 85 | 100 |
| Throws a coin | `guess` | none | 17/80 | 80 | 423.09 | 1.31 | 36.88 |
| Never asks whether the passport itself is good | `paper_only` | none | 0/80 | 80 | 449.21 | 40 | 80 |
| Both stamps on every passport | `both_stamps` | none | 0/80 | 80 | 441.35 | 13.75 | 32.5 |
| All green | `approve_all` | none | 0/80 | 80 | 434.26 | -94.62 | 0 |

All 720 trials were played once, on a Mac with an Apple M5 Pro, see [results/machine.json](results/machine.json). They took 113 minutes of processor time in all, and none of the processes that played them used more than 98 MB. They were played from an unpacked copy of commit `aaa9ae3` without git, so the tables say `no-git` under "commit". The column "code" holds the fingerprint of all that decides a trial, `3a10cd3629`, and it is still the same.

- **What the table shows.** The two plans use the same skills and differ in one thing: whether the robot lifts a passport that looks good. The plan that lifts it served 13 travellers on each of the 80 days, all of them right, and took in 65 credits. The plan that trusts it is faster and served 16 a day, but it let in five to eight of them with a wrong second paper and ended with 2 credits on average, and with 35 at best. Of these 515 wrong papers, 293 were ID cards with another name or another date of birth, 167 were entry permits that had run out or had another name or number, and 55 were void entry tickets. When nobody asks for the second paper, the same losing plan wins all 80 days
- **The shortcut.** A red stamp for everybody turns away five to nine people a day whose papers are in order, and ends 9 credits in debt on average, with 40 at best. Without the citation for that, it wins all 80 and reads nothing
- **The coin.** It won 17 of 80 days, or 21 %. By the rules alone it wins 16.1 % of 4000 days. With a chance of 16.1 %, 80 days give 13 wins on average, give or take 3.3 (one standard deviation, or 4 points), so 17 is a little more than expected and no surprise. Worked out by the rules alone, the same 17 seeds win: 313, 316, 318, 321, 328, 329, 334, 336, 338, 341, 342, 351, 353, 357, 368, 373, and 377. We name both numbers, and the one from 4000 days is the better estimate
- **The three robots.** The UR5e and the TidyBot played the same table, see [the UR5e](../papers-please-permit-audit-ur5e/README.md#results) and [the TidyBot](../papers-please-permit-audit-gen3/README.md#results). On each of the 320 trials, every traveller got the same verdict from all three, so the credits are the same too. They started from the same days: for each seed, the fingerprint of the start is the same in the three tables
- **New seeds.** 316 to 379 were played by no robot before the table, and neither were 300 to 315
- **Repeats.** On the Mac, 12 trials of the table were played again, its four conditions on seeds 300, 340, and 379, and all came out the same. So did six days that had been played before the table, the winning and the losing plan on seeds 1, 2, and 3

### How far guessing goes

Nothing in sight tells whether the paper below a good passport is wrong, and about half of them are. So nobody who does not look can be right about them much more than half of the time. What helps a guesser is that a day pays 5 credits for each right verdict, that the first two citations cost nothing, and that one may stop calling as soon as 50 credits are there. The plan `guess` does all of this. By the rules alone, with the times of our robot, it wins 16.1 % of 4000 days. Three bad passports a day help it, because it sees them without a look below. The draw of a line is random, but not every line is used, so somebody who remembers all slips of the day and knows the program can do better than a coin. Such a player never lifts a passport, decides by a table learnt from 12000 other lines, and wins 29 % of 2000 days. So a single win proves little. Play many seeds.

Whoever treats all alike wins no day. About every second line would let them, and the seed then draws another line, see [RULES.md](RULES.md#scoring-start-and-end).

### What wins, side by side

These numbers come from the rules alone, on 4000 days, with the times of the Panda, and every plan stops as soon as 50 credits are there. No robot moved for them. What still wins stands next to what does not.

| What the plan does | Wins, before the last change of the draw | Wins now |
|---|---|---|
| Looks at everything | 100 %, 16 travellers | 100 %, 13 travellers |
| Never lifts a passport, and lets in everybody with a good one | 0 % | 0 % |
| Treats everybody alike: all green, all red, or both stamps | 0 % | 0 % |
| Never asks whether the passport itself is good | 100 % | 0 % |
| Never looks at the ID cards of citizens | 94.8 % | 47.5 % |
| Never looks at the papers of foreigners, entry permits among them | 51.6 % | **63.3 %, which is worse** |
| Never lifts a passport, and throws a coin | 8.6 % | **16.1 %, which is worse** |
| Never lifts a passport, but remembers every slip and has learnt the draw from 12000 other lines | 9.1 % of 2000 days | **29.0 % of 2000 days, which is worse** |
| Forgets one of the six checks on second papers | 99.5 to 99.8 % | 82.5 to 98.1 % |
| Forgets two of them | 92.4 to 94.8 % | 47.5 to 88.5 % |
| Forgets three of them | 70.7 to 74.4 % | 38.0 to 73.3 % |
| Gets ten right, and then wastes the rest of the day | 100 % | 100 % |

With the times of the TidyBot, every one of these numbers stays within one point. The numbers for a day that runs until 18:00 are in [RULES.md](RULES.md#plans).

**Three ways to draw the line were tried, and the third one is used.** Each of them has three bad passports among the first twelve travellers.

1. 60 % of the people are citizens, and a coin decides about each second paper. Not used: who never looks at ID cards still won about 64 % of the days, and who never looks at the papers of foreigners about 88 %.
2. The number of wrong second papers among the first twelve is fixed, four of one kind and at most one of the other. Not used: it gave the answer away. Who never lifted a passport and only counted the slips won 53 % of 2000 days.
3. A coin decides about each second paper, and on some days most people are citizens, on the others most are foreigners. It is used, although the papers of foreigners can be left out more often than before, and a coin wins more often. We stopped there, and did not look for better numbers.

### Weaknesses that are left

- **The day forgives mistakes, as the game does.** Two citations cost nothing but the pay. By the rules alone, on 4000 days, a plan that leaves out one of the six checks on the second paper wins 83 to 98 % of the days if it stops at 50 credits, depending on the check. Who leaves out two checks wins 48 to 89 %, and who leaves out three 38 to 73 %. So a win shows that a policy looks below the passport, and not that it checks everything. The number of citations in the trace tells more
- **One kind of second paper can be left out on about every second day.** Who never looks at the ID cards of citizens wins 47.5 % of the days if it stops at 50 credits, and who never looks at the papers of foreigners 63.3 %. With the times of the TidyBot it is the same. Who leaves out both never wins
- **Ten right verdicts are enough.** A careful robot has its 50 credits after about four fifths of the day. Whoever wastes the rest of the day still wins, with the full benchmark score
- **Other ways to uncover the second paper count too.** The robot may push the passport aside in place of lifting it. The second paper has to come into view all the same
- **Our plans do not read pictures,** so nobody has shown yet that the letters can be read in them, although they look large enough

### What an opponent can try

[tests/test_opponent.py](tests/test_opponent.py) looks for ways to win without looking at a second paper.

| Way | What came out |
|---|---|
| Make the traveller react: wait, or hand the papers back without a stamp, with a paper missing, or with a stamp beside the page | On 100 seeds, with ten travellers each at most, everybody reacts the same with a right and with a wrong second paper, until the verdict |
| Go by time, by touch, or by what the tools tell | Two days that differ only in the hidden paper of the first traveller ran alike in every number until the verdict, through two refusals and one stamp. Tried on one seed |
| Always do the same | 28 fixed rows of stamps, with the three bad passports always seen, win 13 to 20 % of 2000 days, about as often as a coin. All red and all green win none |
| Go by anything else in sight: names, cities, dates, the place in the line, how the papers lie | No group of travellers has more or fewer wrong papers than chance allows, on 2000 seeds |
| See the second paper from another side | In the two days above, no camera saw a printed part of it before the verdict |

### Videos, recordings, and checks

- Pictures, all of the ninth traveller on seed 310, drawn from the recordings of the winning plan: [the whole booth](https://raw.githubusercontent.com/ChenYX24/game2sim-gate-media/f1b37c745adff86a261a031aec1a11d60432a55d/papers/1_scene_panda.jpg), [the two papers](https://raw.githubusercontent.com/ChenYX24/game2sim-gate-media/f1b37c745adff86a261a031aec1a11d60432a55d/papers/2_papers_panda.jpg), [the lift](https://raw.githubusercontent.com/ChenYX24/game2sim-gate-media/f1b37c745adff86a261a031aec1a11d60432a55d/papers/3_lift_panda.jpg), and [what a model sees](https://raw.githubusercontent.com/ChenYX24/game2sim-gate-media/f1b37c745adff86a261a031aec1a11d60432a55d/papers/4_cameras_panda.jpg) with the Panda, and [the whole booth](https://raw.githubusercontent.com/ChenYX24/game2sim-gate-media/f1b37c745adff86a261a031aec1a11d60432a55d/papers/5_scene_tidybot.jpg) with the TidyBot
- Videos: four are drawn from the recordings of the three tables, all of seed 310: a win and a loss with the Panda, and a win each with the UR5e and the TidyBot. These are their fixed addresses and SHA256 sums:
  - [`papers_panda_win.mp4`](https://raw.githubusercontent.com/ChenYX24/game2sim-gate-media/b7341d49523ef887c6e4bf353f2cd7bf5f160b36/papers/papers_panda_win.mp4), or [watch it in the browser](https://chenyx24.github.io/game2sim-gate-media/papers/papers_panda_win.mp4): `2e9b1386fb22b9e4c6000f7a4f5a516353ececd7cb8069719335e8974f40651b`
  - [`papers_panda_lose.mp4`](https://raw.githubusercontent.com/ChenYX24/game2sim-gate-media/b7341d49523ef887c6e4bf353f2cd7bf5f160b36/papers/papers_panda_lose.mp4), or [watch it in the browser](https://chenyx24.github.io/game2sim-gate-media/papers/papers_panda_lose.mp4): `85b9f9a3094be7384ab9844aa409fc2e6c4b942e19ec53d5e74ae9a813ec314d`
  - [`papers_ur5e_win.mp4`](https://raw.githubusercontent.com/ChenYX24/game2sim-gate-media/b7341d49523ef887c6e4bf353f2cd7bf5f160b36/papers/papers_ur5e_win.mp4), or [watch it in the browser](https://chenyx24.github.io/game2sim-gate-media/papers/papers_ur5e_win.mp4): `85465c19d4f2db3330ba8a6d13a6f0d323c91bf54058d711956a365358bcf375`
  - [`papers_tidybot_win.mp4`](https://raw.githubusercontent.com/ChenYX24/game2sim-gate-media/b7341d49523ef887c6e4bf353f2cd7bf5f160b36/papers/papers_tidybot_win.mp4), or [watch it in the browser](https://chenyx24.github.io/game2sim-gate-media/papers/papers_tidybot_win.mp4): `8d35439bf3189dcf5d40d2dd8b12a0cc88c1dffc0abbaea3bbfeb0c69492e55e`
- Recordings: every winning day in the tables of the three robots was recorded, one for each seed. They will be published together with the final version of this task. [env/recording.py](env/recording.py) says what is in them. The seed and the version of the layout give back the day, and the joint positions of a row give back every pose in it. Of the contacts, a recording keeps which things touch, and no points or forces
- What was checked in the original game, and what only in simulation: @ChenYX24 has played the game. For this task, the rules were taken from a recording of the game and from pages, not from memory: an AI assistant watched day 4 in the recording, picture by picture, and read the pages, see [RULES.md](RULES.md#sources). Everything else was seen in simulation only
- Checks that do not pass or do not apply, and why: none of the script of the Skill. The seven items of the [self-check](https://github.com/primorLee/Game2Sim/blob/main/skills/game2sim/references/self-check.md) are newer than this version and are not done yet. Item 4, real things, will not pass before the travellers, the surroundings, and the papers are changed, and for item 5, two models still have to play
- What was not tested: a model or a learned policy, a real robot, and the check on GitHub

## Work record

- Human hours: not recorded
- AI assistant and model, what it did, and who verified it: Claude (Claude Opus 5.6, in Claude Code) watched the recording, read the pages, wrote the code, the tests, and these pages, played the first rounds on a server, and wrote the script that plays the tables and draws the pictures on a Mac. Gemini, another AI assistant, wrote a first draft of the idea and checked the earlier version, a shift of six travellers, which stands in the history of this folder up to commit `72e4719`. For this version, it worked out the numbers in the proposal again from the tables of results. It has not checked the code. What the author has looked at stands in the pull request
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why)
- Help from the core team: none, apart from the Skill and its scripts
- Known limits: every traveller asks for the same movements, so the level asks little of grasping. Talking, faces, seals, and the story are left out
