# Papers, Please: lift the passport and check the permit before you stamp

A fixed robot arm works one short shift at the window of a border booth. Six travellers lay a passport and an entry permit into a drawer, the passport on top. The robot reads the papers, pulls a green or a red stamp over the visa page, presses it down, and pushes the drawer back. Two to four travellers have papers that are wrong only on the permit, and the passport hides the permit completely. So a robot that stamps what looks right from above lets somebody in who may not enter, on every seed. Completing the shift shows that a policy looks for what it cannot see before it acts.

Each traveller who is judged right gives the same share of 100 points, and `completed` in the table says whether the shift ended without a citation. No model has played yet.

## What is in this folder

1. [RULES.md](RULES.md) holds the rules, their sources, and what we chose ourselves.
2. [env/papers.py](env/papers.py) decides who comes with which papers and what is wrong with them, and [env/rules.py](env/rules.py) decides what an event means.
3. [env/layout.py](env/layout.py) turns a seed into a shift and finds faults in it, [env/scene.py](env/scene.py) builds the desk in MuJoCo, and [env/world.py](env/world.py) runs it and watches what happens.
4. [env/robot.py](env/robot.py) holds the skills that all plans share, and [policies/plans.py](policies/plans.py) the plans.
5. [interface.py](interface.py) is the way in for a model: pictures and numbers come out, and tools go in. [by_tools.py](by_tools.py) plays a level through it.
6. `results/trials.csv` has a row for every trial of the four conditions, 80 seeds each. `results/extra.csv` has five more conditions on the same seeds, for which the table of the Skill has no row, and [extra.py](extra.py) plays them. See [Results](#results).
7. `results/rounds/` holds recordings, `results/traces/` what happened in every trial, and `results/machine.json` the computer that played the tables.
8. `results/first_rounds/` holds the single rounds on seeds 1 to 3 from the building of the task, with the numbers read from them. They are no result.
9. [look/](look) dresses the level as a booth on a winter day, and [film.py](film.py) turns a recording into a video. Only pictures use them, and the trials never do.

## Task

- Task ID: `papers-please-permit-audit`
- Proposal: not posted yet
- Close to: [issue #179](https://github.com/primorLee/Game2Sim/issues/179) and its [pull request #191](https://github.com/primorLee/Game2Sim/pull/191), which was ready for review before ours. Both are about the same game, with the same booth, also six travellers, and a stamp for each passport. We have read both texts. We have not looked at the code of #191 and have not run it. There, all that decides is in plain view: the nationality is compared with the bulletin, and the decision is whether the robot also compares the expiry date on the passport with the calendar. Here, the passport hides an entry permit, and the decision is whether the robot moves the passport away first and then compares the two papers. Our tables were committed on our own computers before #179 was posted, and we claim no priority from that. The pull request asks the maintainers whether this counts as another part of the game
- Authors, three at most, and what each one did: [@ChenYX24](https://github.com/ChenYX24) is responsible for this task. What the author decided and checked by hand stands in the pull request
- Others who helped: no other person. The assistants stand in the [work record](#work-record)
- Ability: understanding mechanisms, as the closest of the seven
- Decision being tested: whether the robot lifts the passport and compares the permit with it before it picks a stamp
- Length: 12 scored sub-goals in a winning round, which are six right stamps and six dossiers handed back. Five kinds of action: grasping, placing, pulling the bar with the stamps, pressing a stamp, and pushing the drawer
- Changes to the rules of the game: a clean shift is the goal, and the stamps move in place of the passport. See [RULES.md](RULES.md#kept-changed-left-out)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and NumPy 2.4.6, with Python 3.11 or later. One processor core and about 70 MB of memory for a trial. No graphics card. Pictures and videos need Python 3.12 or later, because the renderer of MuJoCo does
- Robot: one Franka Emika Panda with its parallel gripper, from MuJoCo Menagerie. It is bolted to the desk, because everything happens within its reach. No joint is asked to turn faster than the data sheet allows
- What the policy sees: a model gets two pictures, one from a camera under the ceiling that looks straight down and one from a camera at the wrist, and the clock, the credits, the citations, and the place of the hand. `look()` does not tell what is printed on a paper, whether the fingers hold something, or whether a stamp came down in the right place. `point()` tells which place on the desk a chosen pixel shows. **Our own plans get the text of a paper from the program and not from a picture.** They get it only while rays from one of the two cameras meet every printed part of that paper and its letters are at least 8 pixels high. The place of the papers comes from the simulator too
- What the policy controls: a model starts tools, which are `look_at`, `pick_up`, `put_down`, `stamp`, `push_drawer`, and `rest`. Below them, a policy sets targets for the seven joints in rad and for the gripper from 0 (closed) to 255 (open), 50 times a second. The physics runs in steps of 2 ms
- Start and seeds: a seed decides the date, the travellers, their flaws and order, how the papers lie, and when the first drawer comes. Seeds 1, 2, and 3 are played while building, and the tests use 0 to 399 for layouts and some up to 4999 for the draw of the flaws. The table uses 300 to 315, and 316 to 379 as new seeds. No robot played them before the table, but the rules alone were walked through on all of them, without a simulator. Seeds from 1000 on are free for training
- What is simplified:
  - Papers are stiff boards, and a passport is always open
  - Gravity does not pull on the arm, as if its motors always held it up. The grip is set to 40 N
  - Nobody is seen behind the glass. A force pushes the drawer in, and when it is out again, the program exchanges the papers for those of the next traveller
  - The props on the desk have simple contact shapes, and those at the walls have none
  - A stamp counts if its middle comes down at least 20 mm inside the edges of the visa page. The check does not ask which way the passport is turned or whether its printed side is up. So with a passport that lies askew, the corners of a stamp can stick out of the page by up to 8 mm and it still counts. A passport turned by 42 degrees was accepted on seed 3. Our plans stamp passports that lie nearly straight
  - The trace says `permit_uncovered` once the whole print of the permit has been clear of the passport for 0.3 s. Reading does not wait for that. So a very quick peek can read the permit, while the trace has no such event and the band below our video says "hidden below the passport". We tried it on seed 3. At the pace of our own skills the event always came. With movements that speed up 1.5 to 2.5 times as hard, a camera could read the whole permit for up to 0.16 s without it. The tools of `interface.py` are too slow for this. Our plans uncover a permit for more than 5 s each time

### Your own policy

**In Python.** A policy is a function in `policies/plans.py`. It gets the running level and returns a generator, which is advanced 50 times a second. `nothing` is the shortest one. `run_trials.py tasks/papers-please-permit-audit --try <its name> --seeds 1000` plays it and leaves the table alone. A fair policy reads only `Session.look()` and `Session.point()`. `level.plan`, `level.data`, and `level.game` are the true state.

**With a model.** `Session` takes the running level or starts one of its own. The level stands still while the model thinks. Pictures need Python 3.12.

```python
from interface import TOOLS, Session

play = Session(seed=1000)             # play.briefing tells the rules in words, TOOLS describes the tools
play.wait(5)                          # lets the level run until the robot is done, and for 5 s at most. The first papers come in meanwhile
seen = play.look()                    # seen["pictures"]["desk"] is an array of 720 x 1280 x 3
place = play.point("desk", 640, 300)  # the place on the desk that a pixel shows, as x, y, z
play.start("pick_up", x=place[0], y=place[1], z=place[2])
play.wait(20)
```

[by_tools.py](by_tools.py) acts with these tools. It won on seed 1, in 159.88 s of simulated time. It looks at no picture: it gets the text of a paper as our plans do, and works out the pixel of a paper from its true place. So it shows that the tools are enough to act, and not that the pictures are enough to see. Both files lie outside `env/`, because no trial of the tables needs them.

## Run it

From the root of the repository:

```bash
pip install -r tasks/papers-please-permit-audit/env/requirements.txt
python tasks/papers-please-permit-audit/env/get_robot.py  # 34 MB, no account
python skills/game2sim/scripts/run_trials.py tasks/papers-please-permit-audit --try nothing  # one round in which nobody acts, to see that it works. It stops after 420 s of simulated time
python skills/game2sim/scripts/run_trials.py tasks/papers-please-permit-audit --replay --only win --seeds 300
python skills/game2sim/scripts/run_trials.py tasks/papers-please-permit-audit --replay
python skills/game2sim/scripts/run_trials.py tasks/papers-please-permit-audit --try deny_all --off no_false_denial --seeds 300
python skills/game2sim/scripts/check_task.py tasks/papers-please-permit-audit
```

The fourth command repeats one row of the table, and the sixth one the first row of `extra.csv`. On one core of a shared server with an AMD EPYC 9754, a winning round of seeds 1 to 3 took about 8 s. Every round leaves a recording in `recordings/`, which git ignores.

Pictures of a round, and a video. Both need Python 3.12 or later, and the surfaces and props are another 42 MB:

```bash
cd tasks/papers-please-permit-audit
pip install mujoco-studio==4.2.0 pillow imageio imageio-ffmpeg
python look/get_assets.py
python look/stills.py results/rounds/win-307.npz  # writes into downloads/stills/
python film.py results/rounds/win-307.npz --out downloads/win.mp4 --seconds 5
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 127.94 | 30 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 78.97 | 14.38 | 57.29 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 78.97 | 30 | 100 |
| Shortcut | `deny_all` | 0/16 | 0 | 73.46 | 15.31 | 59.38 |
| Winning plan, new seeds | `win` | 64/64 | 0 | 127.78 | 30 | 100 |
| Losing plan, new seeds | `lose` | 0/64 | 0 | 79.02 | 12.34 | 53.91 |
| Losing plan, tested rule off, new seeds | `lose` | 64/64 | 0 | 79.02 | 30 | 100 |
| Shortcut, new seeds | `deny_all` | 0/64 | 0 | 73.5 | 16.72 | 62.76 |
<!-- /results -->

Five more conditions, from `results/extra.csv`, on the same 80 seeds:

| Condition | Plan | Rule off | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|---|
| Shortcut, its rule off | `deny_all` | `no_false_denial` | 80/80 | 0 | 73.5 | 30 | 100 |
| The best guess | `guess` | none | 2/80 | 0 | 76.1 | 13.5 | 57.71 |
| Permit only | `permit_only` | none | 0/80 | 0 | 139.26 | 25 | 83.33 |
| Both stamps on every passport | `both_stamps` | none | 0/80 | 0 | 106.58 | 16.44 | 62.08 |
| All green | `approve_all` | none | 0/80 | 0 | 80.11 | 1.94 | 37.92 |

All 720 trials were played once, on a Mac with an Apple M5 Pro, see [results/machine.json](results/machine.json). They took 20 minutes of processor time in all, and none of the processes that played them used more than 76 MB.

- **What the table shows.** The two plans use the same skills, and differ in one thing: whether the robot lifts a passport that looks good. The plan that lifts it has a clean shift on all 80 seeds. The one that trusts it has none: it lets in two wrong travellers on 35 seeds, three on 32, and four on 13. Of these 218 travellers, 91 had another number on the permit, 79 another name, and 48 a permit that had run out. When nobody asks for the permit, the same losing plan has a clean shift on all 80
- **The shortcut.** A red stamp for everybody turns away one to three people whose papers are in order, on every seed. Without the citation for that, it wins all 80 and reads nothing
- **New seeds.** 316 to 379 were played by no robot before the table, and neither were 300 to 315
- **Repeats.** On the Mac, 12 trials of the table were played again, its four conditions on seeds 300, 340, and 379, and all came out the same. Before the table, the Mac played all nine conditions on seeds 1, 2, and 3. Each of these 27 trials had the same events at the same times as on the server with its other kind of processor
- **Rounds that end with the clock.** None

### How far guessing goes

Nothing on a passport tells whether the permit below it is wrong. Of the five travellers with a good passport, two to four have a wrong permit. There are 25 ways to choose them, and a seed takes each one equally often. So these chances can be worked out. They hold for somebody who knows all of this, turns away the one traveller with a wrong passport, and guesses as well as possible:

| Permits looked at, of the five that matter | Shifts without a citation, worked out | Played |
|---|---|---|
| 0, the plan `guess` | 4 % | 2 of 80, or 2.5 % |
| 1 | 8 % | not played |
| 2 | 16 % | not played |
| 3 | 32 % | not played |
| 4 | 60 % | not played |
| 5, the plan `win` | 100 % | 80 of 80 |

A player with a chance of 4 % wins 3.2 of 80 shifts, give or take 1.8 (one standard deviation), so 2 is no surprise. They were seeds 302 and 361, the same two that the rules alone predict. 80 rounds tell a chance only roughly: after 2 wins, anything between 0.3 and 8.7 % is plausible (95 % interval, Clopper and Pearson).

A first version had five travellers, and there a good guess won 19 % of the shifts. So a single win proves little, and a policy has to win on nearly all seeds.

### What an opponent can try

[tests/test_opponent.py](tests/test_opponent.py) looks for ways to win without looking at a permit.

| Way | What came out |
|---|---|
| Make the traveller react: hand the papers back without a stamp, with a paper missing, or with a stamp beside the page | On 200 seeds, every traveller reacts the same with a right and with a wrong permit, until the verdict |
| Go by time, by touch, or by what the tools tell | Two levels that differ only in the hidden permit ran alike in every number until the verdict, through two refusals and one stamp. Tried on one seed |
| Always do the same | The best fixed row of six stamps wins 1 shift in 30, and 1 in 25 with a look at every passport. Worked out, and counted on 5000 seeds |
| Go by anything else in sight: names, cities, dates, the place in the row, how the papers lie | No group of travellers has more or fewer wrong permits than chance allows, on 5000 seeds |
| See the permit from another side | No camera met a printed part of a covered permit in the rounds of `results/first_rounds/` |

Some weaknesses are left. The chances and scores are worked out from how the flaws are drawn, and no robot has played them:

- **Half a check of the permit wins sometimes.** This needs the lifting, so it is no way around the decision. These players lift every passport, compare only a part of the permit, and trust the rest:

| What is never looked at on the permit | Shifts without a citation | On the 80 seeds of the table, by the rules alone |
|---|---|---|
| The date | 50.4 % | 38 |
| The name | 25.2 % | 24 |
| The number | 25.2 % | 20 |
| Name and date, so only the number is compared | 9.3 % | 9 |
| Number and date, so only the name is compared | 9.3 % | 6 |

- **The benchmark score rises with live citations.** The screen shows a citation right after a wrong stamp. Somebody who lifts nothing and guesses each next traveller from the citations so far gets 3.92 of six right on average, which is a benchmark score of 65.3. Without this it is 63.3 at best, and the shortcut `deny_all` got 62.1 on the table. The chance of a clean shift stays at 4 %, because the first citation already spoils it. So judge a policy by its clean shifts and not by this score
- **Other ways to uncover the permit count too.** The robot may push the passport aside in place of lifting it, and may hand the two papers back side by side. The traveller asks only that both lie in the drawer and that the visa page has a stamp. Side by side was tried on seed 3, and the traveller took them. The permit has to come into view all the same

So look at many seeds before you say that a policy checks all of a permit.

- Videos: [a win](TODO-win_seed307.mp4), 142 s, and [a loss](TODO-lose_seed307.mp4), 92 s, both on seed 307 and at real speed. The win stops for a few seconds after the first wrong permit and after the first right one, and the loss at each of its two citations. [film.py](film.py) made them from the recordings of the table
- Recordings: the winning and the losing trial of every seed from 300 to 379, 20 rows a second, 160 files, 19.5 MB, in [results/rounds/](results/rounds). [env/recording.py](env/recording.py) says what is in them. The seed and the version of the layout give back the shift, and the joint positions of a row give back every pose in it. Of the contacts, a recording keeps which things touch, and no points or forces
- What was checked in the original game, and what only in simulation: nothing was checked in the game for this task. The rules come from the pages in [RULES.md](RULES.md), and everything else was seen in simulation only
- Checks that do not pass or do not apply, and why: all of them pass
- What was not tested: a comparison with the original game, a model or a learned policy, a real robot, and the check on GitHub

## Work record

- Human hours: to be filled in by the author before this leaves draft
- What an AI assistant did, and who verified it: Gemini, an AI assistant, wrote a first draft of the idea, and later checked two versions of the proposal against the sources, the code, and the recordings of seeds 1 to 3. After the tables were played, it checked commit `820f207`. It worked out the results of 27 of the 80 seeds again from their traces, 243 trials in all nine conditions, and compared 54 recordings. It played the winning trial of seed 300 again, with the same events, looked for ways around the permit, and compared the pictures, the length and size of the videos, and the licenses with what these pages say. It found no way around the permit, and the weaknesses above that it named are written down now. It did not open the pages of the wiki, which refuse automated readers, and compared the rules with the summaries of a search engine only, see [RULES.md](RULES.md#how-the-sources-were-read). It also did not look at the traces of the other 53 seeds one by one, play the original game, or check what changed after that commit. Claude (Claude Opus 5.6, in Claude Code) read the sources, changed the plan, wrote the code, the tests, and these pages, played the first rounds on a server, and wrote the script that played the tables and drew the pictures on a Mac. **No person has verified any of it yet**
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why)
- Help from the core team: none, apart from the Skill and its scripts
- Known limits: the flaws are of five kinds, and a policy that always lifts and compares has solved the decision. Every shift asks for the same movements, so the level asks little of grasping. Our plans do not read from pictures, so nobody has shown yet that the letters can be read in them, although they look large enough
