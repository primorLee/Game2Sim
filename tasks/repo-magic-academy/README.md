# R.E.P.O.: take goods that move by themselves

In R.E.P.O., players carry valuables out of a house and lose money for every bump. In its school of magic, brooms and books can come to life after a knock. In this level, four kinds of goods move from the start: brooms fly from perch to perch, books hop and bite, crystal balls roll, and flasks drift. A wheeled robot with one arm collects them in a castle with pits in the floor and a pool of lava. Each of the two docks wants goods worth $20,612. Everything that stands still is worth $824 less than both docks want together, so the robot needs at least one of the goods that move. All of them rest now and then, and that is the time to take them. A score of 100 means that both docks are filled, the robot is back in its truck, and nothing got damaged.

A dock is what the game calls an extraction point: a platform with a button beside it and a press above it. The button opens the dock. When goods worth its goal lie on the platform, the press comes down and takes them. The robot wins when both docks are done and it presses the button in its truck.

[![The robot holds its hand above the perch and takes a flying broom while it rests](results/win.webp)](https://primorlee.github.io/Game2Sim/film/magic-academy-win.mp4)

The picture opens the film of the winning plan. The [film of the losing plan](https://primorlee.github.io/Game2Sim/film/magic-academy-lose.mp4) shows the same robot when it reaches for the place where a thing was at the start.

## What is in this folder

1. [RULES.md](RULES.md) holds the rules, their numbers, and where each number comes from.
2. [env/haul/env.py](env/haul/env.py) runs one game. These files beside it hold its parts:
   - [places/academy.py](env/haul/places/academy.py) builds the castle, and [academy_alive.py](env/haul/places/academy_alive.py) moves the goods that move and says what a seed changes. [academy_rooms.py](env/haul/places/academy_rooms.py) holds the look of the rooms, and [academy_goods.py](env/haul/places/academy_goods.py) the goods
   - [player.py](env/haul/player.py) holds the skills that all levels share, and [places/academy_player.py](env/haul/places/academy_player.py) how to take what moves
   - [game.py](env/haul/game.py) keeps the money, the damage, and the docks, with the numbers in [rules.py](env/haul/rules.py)
   - [isaac/](env/haul/isaac) is the only part that talks to Isaac Sim
   - The files in [places/](env/haul/places) that begin with `academy`, and `trophies.py` and `glasshouse.py`, hold more of this school. The others belong to other levels, and this one takes some of its furniture and surfaces from them
3. [policies/plans.py](policies/plans.py) holds the winning plan, the losing plan, and the shortcut. The first two want the same goods for the same docks. Each has a fixed list and takes nothing else when something on it gets away. The winning plan goes to where a thing will rest next, waits there, and closes the hand while it rests. The losing plan closes the hand where the thing was when the game began. The third brings goods to one dock only. A fourth one, `looks_but_never_waits`, stands between the first two.
4. [task.json](task.json) tells the scripts which plans and seeds to play and which rule to switch off. [env/trial.py](env/trial.py) plays one trial and reports it to them.
5. [tests/](tests) checks the docks, the knocks, the tested rule, what a seed changes, the recordings against the table, and the list of surfaces against the downloads. Most of it needs numpy and scipy, so GitHub skips it.
6. [results/trials.csv](results/trials.csv) has a row for every trial, and [results/games](results/games) holds two complete recordings.
7. [ASSETS.md](ASSETS.md) names the source and the license of everything that you see.

## Task

- Task ID: `repo-magic-academy`
- Proposal: none. This is one more level of [repo-arctic-station](../repo-arctic-station), and a new level of your own task needs no proposal
- New in this level: goods that move by themselves. Each kind has its own rhythm of moving and resting
- Authors: the Game2Sim core team, contact [@primorLee](https://github.com/primorLee)
- Ability: understanding mechanisms. A robot has to see that these goods move, and look for them again. One that also knows their rhythm can wait where a thing will rest next
- Decision being tested: when and where to reach for a thing that moves by itself. The losing plan reaches for the place where it was when the game began
- Length: in every one of the 16 trials, the winning plan completes at least 11 scored sub-goals (a thing that a press takes, a dock that is done, and the round itself). It uses five kinds of action: driving, pushing the cart, grasping, placing, and pressing a button
- Changes to the rules of the game: no monsters, no shop, and goods that move from the start. In the game a broom wakes up after a hard knock, and a book after a knock or a while in the hand. We found nothing there about crystal balls or flasks that move by themselves. Prices, damage, and goals follow level 7 of the game. The school is one fixed castle of our own, see [RULES.md](RULES.md)

## Environment

- Simulator and version: Isaac Sim 5.1.0 with Isaac Lab 2.3.2, Python 3.11, and the packages in [env/requirements.txt](env/requirements.txt). A trial runs on the processor alone. Pictures and films need an NVIDIA RTX card. Our renders crashed with driver 590 and later, and 580 works
- Robot: a Franka Panda arm with its two-finger gripper on a lifting column and a round base. The base is 0.50 m wide and drives in all directions at up to 0.8 m/s
- What the policy sees: the plans read the true positions of everything. The winning plan also reads from the level when each thing will rest next, where, and for how long. A model that plays through the server gets two camera pictures, the numbers that the game shows, the position of the robot and its hand, and a map of the rooms it has been in. Before the game it is told the rules in words, see [briefing.py](env/haul/briefing.py)
- What the policy controls: the plans drive the base, the lift, the arm, and the fingers, 100 times a second. A model uses tools such as `drive`, `grasp`, and `place`
- Start and seeds: a seed sets at which point of its rhythm each of the ten moving goods begins, so a broom can start at either of its two perches. It also sets where the books hop and how much each knock costs. Rooms, goods, prices, and goals stay the same. Seeds 0 to 15 are in the table below, and both films show seed 0. We built and tuned the plans on seeds 0 to 15 and kept seeds 100 to 159 for a last test. Seeds 16 to 99 are free for training, and nobody has trained on any seed
- What is simplified: the base slides on joints, so it cannot tip or skid. Gravity does not pull on the arm, as if its motors always held it up. The pads of the fingers grip better than real rubber. The doorways have no doors, and the furniture cannot be moved or knocked over. The press is only drawn: at the end of the countdown, the rules take what lies on the platform, destroy what lies across its edge, and end the game if the base of the robot reaches over it. What breaks is gone at once, and its pieces in the films are only drawn. The goods that move are bodies pushed by forces, so things stop them and fingers can hold them.

## Run it

Install [Isaac Lab 2.3.2 with Isaac Sim 5.1.0](https://isaac-sim.github.io/IsaacLab/v2.3.2/source/setup/installation/pip_installation.html) first. Then run `python -c "import isaacsim"` once and accept the license of Isaac Sim, or the first trial will ask for it in a log file and wait. Everything below runs with the same Python, from the root of the repository:

```bash
pip install -r tasks/repo-magic-academy/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/repo-magic-academy --try nothing
python skills/game2sim/scripts/run_trials.py tasks/repo-magic-academy --replay --only win --seeds 0
python skills/game2sim/scripts/check_task.py tasks/repo-magic-academy
```

- **The second command** lets the robot stand still for a minute of the game. Isaac Sim can take ten minutes to start for the first time, and the screen stays empty until the game is over. What the simulator says goes into `tasks/repo-magic-academy/recordings/nothing-0.log`. In the end you read `not completed` and a score of 0, because nobody played.
- **The third command** plays the winning plan once and compares it with the table. It ends with `All 1 trials came out the same.` On another processor the last digits may differ. Then add `--endings`, which only compares how the game ends. The game lasts about 11 minutes and took us 3 minutes to compute on four processor cores.

Every game leaves a recording in `tasks/repo-magic-academy/recordings/`. These commands turn it into pictures and a film:

```bash
cd tasks/repo-magic-academy/env
python get_assets.py
python -m haul.cuts ../recordings/wait_until_it_rests-0 --mishaps --speed 5 --out ../recordings/cuts.json
python -m haul.show ../recordings/wait_until_it_rests-0 --empty --views above --out ../recordings/pictures
python -m haul.show ../recordings/wait_until_it_rests-0 --cuts ../recordings/cuts.json --views head wrist follow --out ../recordings/pictures
python -m haul.film ../recordings/wait_until_it_rests-0 --cuts ../recordings/cuts.json --pictures ../recordings/pictures --out ../recordings/film.mp4
```

- `get_assets.py` downloads 1.1 GB of surfaces, models, and skies. Without them everything is drawn in plain colors, and the game plays the same.
- `haul.show` needs the graphics card. It skips pictures that exist, so you can start it again after an interruption, and every game needs a folder of its own.
- `haul.film` needs [ffmpeg](https://ffmpeg.org/download.html).
- To make a film without playing first, make the folder with `mkdir ../recordings`, and use `../results/games/win-0` in place of `../recordings/wait_until_it_rests-0`.

### Play it with your own policy

**A script.** Add a function to [policies/plans.py](policies/plans.py), such as `nothing`, which is the shortest one. It gets the running game as `env`, an object of the class `Haul` in [env/haul/env.py](env/haul/env.py). `run_trials.py tasks/repo-magic-academy --try <its name> --seeds 0-15` plays it on the seeds of the table and leaves the table alone. The README of [repo-arctic-station](../repo-arctic-station#play-it-with-your-own-policy) lists what `env` offers. The function returns nothing, and a game that is not over by then counts as given up.

**A model.** Run `get_assets.py` first, or the model sees plain colors. Then start the server in `env/`. It needs a graphics card, because every answer comes with two pictures:

```bash
python -m haul.server --seed 0 --port 8770
```

The README of [repo-arctic-station](../repo-arctic-station#play-it-with-your-own-policy) shows the loop for your model. It is the same here, with 400 calls for a game. The instructions for the model explain all rules of this level, also the tested one. Use `--tier skills` with care here: its `fetch` goes to where a thing is now and does not wait until it rests.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `wait_until_it_rests` | 16/16 | 0 | 663.94 | 55800 | 100 |
| Losing plan | `reach_where_it_was` | 0/16 | 0 | 566.64 | 21331.25 | 36.44 |
| Losing plan, tested rule off | `reach_where_it_was` | 16/16 | 0 | 599.74 | 55800 | 100 |
| Shortcut | `one_dock` | 0/16 | 0 | 522.15 | 42200 | 50 |
| Winning plan, new seeds | `wait_until_it_rests` | 60/60 | 0 | 662.96 | 55800 | 100 |
<!-- /results -->

**The losing plan** closes its hand on nothing, again and again. A broom comes back to its first perch now and then, so the plan gets one or both in the end. But a flask never hangs over the middle of its stone again, and a ball never comes back to the middle of its table. The plan has a fixed list for each dock, so it stops although goods that stand still are left. It fills one of the two docks or none, and ends with 11.7 to 46.7 points.

**With the rule `goods_move` off**, brooms, books, balls, and flasks stand still. Then the plan that reaches for their first places wins, so their moving is what makes it lose. A seed then changes little more than at which perch each of the two brooms hangs, so the 16 games of this check are four different ones.

**A plan in between**, `looks_but_never_waits`, looks again where a thing is now, and does not wait until it rests. It won 14 of 16 games, and a book bit it in 10 of them. So the losing plan loses because it never looks again, and waiting makes the win safe. These games are not in the table. `run_trials.py tasks/repo-magic-academy --try looks_but_never_waits --seeds 0-15` plays them again.

**The shortcut** brings goods worth more than both docks want to the west dock and goes home. What is too much there does not count for the north dock. It gets 50 points. With the rule `docks_come_first` off, the button in the truck works anyway, and the same plan drives away. So this rule is what stops it. We played that once, with seed 0.

**More seeds.** We built the plans on seeds 0 to 15. The winning plan then played seeds 100 to 159 too. It won all 60 games, in 10 to 12 minutes each, and always with 100 points.

- Videos: [the winning plan](https://primorlee.github.io/Game2Sim/film/magic-academy-win.mp4) and [the losing plan](https://primorlee.github.io/Game2Sim/film/magic-academy-lose.mp4), both with seed 0. Their recordings are in [results/games](results/games)
- Recordings: [this archive](https://github.com/primorLee/Game2Sim/releases/download/recordings-1/repo-magic-academy.zip) holds the winning plan on all 16 seeds. 20 times a second, it has the pose of every body, the joints of the robot, the knocks, and the worth of every thing. The commands above turn each recording into a film
- Traces: [results/traces](results/traces) has a file for every trial, with a line for each event and its time in seconds. `active` means that a dock was opened, `closing` that its countdown starts, `opened` that it asks for more goods again, and `delivered` that the press has taken a thing. `bump` is a knock and what it cost, `broken` a thing that is gone, and `crushed` a thing that the press destroyed. `won` or `lost` comes last. `catches` means that the hand has held a broom for half a second, `escapes` that a broom tore itself out of the hand, and `misses` that the hand closed on nothing where a thing had been at the start, told once for each thing. `bites` means that a book bit the hand, `hurt` how much health that cost, and `dark` that the lamps went out after the last dock
- Played again: seed 0 of the winning and the losing plan, on another computer. Every number came out the same
- What was checked in the original game, and what only in simulation: nothing was measured in the original game. [RULES.md](RULES.md) links a source for every number that we took from it. Everything else was checked in simulation
- Checks that do not pass, and why: none

## Size

| What | Size | Where it is |
|---|---|---|
| Code, rules, tests, the trial table, and the moving picture above | 6.2 MB | In this folder |
| What happened in each of the 124 trials | 0.1 MB | In [results/traces](results/traces) |
| Complete recordings of one win and one loss | 2.6 MB | In [results/games](results/games) |
| Complete recordings of the winning plan on all 16 seeds | 22.2 MB | In a [release](https://github.com/primorLee/Game2Sim/releases/download/recordings-1/repo-magic-academy.zip) of this repository |
| Films of the two games | 35.5 MB | On the project page |
| Surfaces, models, and skies | 1.1 GB | With their makers. `get_assets.py` downloads them and compares every file with a checksum |

## Work record

- Human hours: not recorded
- What an AI assistant did, and who verified it: Claude wrote the code, the tests, and these pages, and ran the trials. Other AI agents then checked the pages against the code, the sources, and the trials. The team set the goals and decided what to build
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md)
- Help from the core team: this is a task of the core team
- Known limits: the knocks were never compared with the original game. The plans know where everything is, so they say nothing about finding goods. No model and no learned policy has played it
