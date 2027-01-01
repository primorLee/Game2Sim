# R.E.P.O.: empty a large house and let nothing fall

In R.E.P.O., players carry valuables out of a house and lose money for every bump. Here a wheeled robot with one arm does it in a house of 26 rooms with five docks. Each one wants goods worth $6,972 with seed 0, and together that is 70 percent of what the house holds. So the robot may lose less than a third on the way. A fall of 12 cm takes ten percent from most things and destroys the most fragile ones, which are 28 percent of the worth with seed 0. A score of 100 means that all docks are filled, the robot is back in its truck, and nothing got damaged.

A dock is what the game calls an extraction point: a platform with a button beside it and a press above it. The button opens the dock. When goods worth its goal lie on the platform, the press comes down and takes them. The robot wins when all docks are done and it presses the button in its truck.

[![The robot holds a thing until it stands in the cart](results/win.webp)](https://primorlee.github.io/Game2Sim/film/house-5-win.mp4)

The picture opens the film of the winning plan. The [film of the losing plan](https://primorlee.github.io/Game2Sim/film/house-5-lose.mp4) shows the same robot when it lets everything fall onto the floor first.

## What is in this folder

1. [RULES.md](RULES.md) holds the rules, their numbers, and where each number comes from.
2. [env/haul/env.py](env/haul/env.py) runs one game. These files beside it hold its parts:
   - [places/estate.py](env/haul/places/estate.py) says which house belongs to a seed, and [house.py](env/haul/house.py) builds it: rooms, furniture, and goods
   - [player.py](env/haul/player.py) holds the skills that all plans share, and [hoarder.py](env/haul/hoarder.py) a player that fills its cart before it goes to a dock
   - [scan.py](env/haul/scan.py) looks at a house without playing in it
   - [game.py](env/haul/game.py) keeps the money, the damage, and the docks, with the numbers in [rules.py](env/haul/rules.py)
   - [isaac/](env/haul/isaac) is the only part that talks to Isaac Sim
   - The other files in [places/](env/haul/places) belong to other levels, and the houses take only a rug and the letters on some goods from them
3. [policies/plans.py](policies/plans.py) holds the winning plan, the losing plan, and the shortcut. The first two choose their goods and their routes with the same code. The winning plan holds a thing until it stands in the cart. The losing plan lets it fall onto the floor first, from 12 cm, and takes it up again from there. The third brings one full cart to one dock.
4. [task.json](task.json) tells the scripts which plans and seeds to play and which rule to switch off. [env/trial.py](env/trial.py) plays one trial and reports it to them.
5. [tests/](tests) checks the docks, the knocks, the tested rule, the houses, the recordings against the table, and the list of surfaces against the downloads. Most of it needs numpy and scipy, so GitHub skips it.
6. [results/trials.csv](results/trials.csv) has a row for every trial, and [results/games](results/games) holds two complete recordings.
7. [ASSETS.md](ASSETS.md) names the source and the license of everything that you see.

## Task

- Task ID: `repo-house-5`
- Proposal: none. This is one more level of [repo-arctic-station](../repo-arctic-station), and a new level of your own task needs no proposal
- New in this level: the margin. The docks want 70 percent of everything, so what breaks on the way is missing at the last dock
- Authors: the Game2Sim core team, contact [@primorLee](https://github.com/primorLee)
- Ability: careful handling. No single fall decides the game, but one fall for every thing does
- Decision being tested: whether to hold a thing until it stands in the cart, or to let it fall first. On the floor it is easy to reach, and most things look the same after the fall
- Length: in every one of the 16 trials, the winning plan completes at least 20 scored sub-goals (a thing that a press takes, a dock that is done, and the round itself). It uses five kinds of action: driving, pushing the cart, grasping, placing, and pressing a button
- Changes to the rules of the game: in the game, what a dock gets beyond its goal comes back as a bag of money for the next one. Here it is lost. There are no monsters and no shop, and the lamps stay on. The goods are 23 kinds of its mansion, with models of our own. The number of rooms and docks, the prices, the damage, and the goals follow level 20 of the game. The docks stand farther from the truck, see [RULES.md](RULES.md)

## Environment

- Simulator and version: Isaac Sim 5.1.0 with Isaac Lab 2.3.2, Python 3.11, and the packages in [env/requirements.txt](env/requirements.txt). A trial runs on the processor alone. Pictures and films need an NVIDIA RTX card. Our renders crashed with driver 590 and later, and 580 works
- Robot: a Franka Panda arm with its two-finger gripper on a lifting column and a round base. The base is 0.50 m wide and drives in all directions at up to 0.8 m/s
- What the policy sees: the plans read the true positions of everything. A model that plays through the server gets two camera pictures, the numbers that the game shows, the position of the robot and its hand, and a map of the rooms it has been in. Before the game it is told the rules in words, see [briefing.py](env/haul/briefing.py)
- What the policy controls: the plans drive the base, the lift, the arm, and the fingers, 100 times a second. A model uses tools such as `drive`, `grasp`, and `place`
- Start and seeds: a seed chooses one of 160 houses, and with it the rooms, the furniture, the goods, and how much each knock costs. Seeds 0 to 15 are in the table below, and both films show seed 0. We built and tuned the plans on seeds 0 to 15 and kept seeds 100 to 159 for a last test. Seeds 16 to 99 are free for training, and nobody has trained on any seed
- What is simplified: the base slides on joints, so it cannot tip or skid. Gravity does not pull on the arm, as if its motors always held it up. The pads of the fingers grip better than real rubber. The doorways have no doors, and the furniture cannot be moved or knocked over. The press is only drawn: at the end of the countdown, the rules take what lies on the platform, destroy what lies across its edge, and end the game if the base of the robot reaches over it. What breaks is gone at once, and its pieces in the films are only drawn.

## Run it

Install [Isaac Lab 2.3.2 with Isaac Sim 5.1.0](https://isaac-sim.github.io/IsaacLab/v2.3.2/source/setup/installation/pip_installation.html) first. Then run `python -c "import isaacsim"` once and accept the license of Isaac Sim, or the first trial will ask for it in a log file and wait. Everything below runs with the same Python, from the root of the repository:

```bash
pip install -r tasks/repo-house-5/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/repo-house-5 --try nothing
python skills/game2sim/scripts/run_trials.py tasks/repo-house-5 --replay --only win --seeds 0
python skills/game2sim/scripts/check_task.py tasks/repo-house-5
```

- **The second command** lets the robot stand still for a minute of the game. Isaac Sim can take ten minutes to start for the first time, and the screen stays empty until the game is over. What the simulator says goes into `tasks/repo-house-5/recordings/nothing-0.log`. In the end you read `not completed` and a score of 0, because nobody played.
- **The third command** plays the winning plan once and compares it with the table. It ends with `All 1 trials came out the same.` On another processor the last digits may differ. Then add `--endings`, which only compares how the game ends. The game lasts about 23 minutes and took us 5 minutes to compute on four processor cores.

This looks at 160 houses without playing in them, needs no simulator, and writes [results/layouts.csv](results/layouts.csv):

```bash
python skills/game2sim/scripts/scan_layouts.py tasks/repo-house-5 --seeds 0-159
```

Every game leaves a recording in `tasks/repo-house-5/recordings/`. These commands turn it into pictures and a film:

```bash
cd tasks/repo-house-5/env
python get_assets.py
python -m haul.cuts ../recordings/straight_to_the_cart-0 --mishaps --speed 16 --out ../recordings/cuts.json
python -m haul.show ../recordings/straight_to_the_cart-0 --empty --views above --out ../recordings/pictures
python -m haul.show ../recordings/straight_to_the_cart-0 --cuts ../recordings/cuts.json --views head wrist follow --out ../recordings/pictures
python -m haul.film ../recordings/straight_to_the_cart-0 --cuts ../recordings/cuts.json --pictures ../recordings/pictures --out ../recordings/film.mp4
```

- `get_assets.py` downloads 1.0 GB of surfaces, models, and skies. They go into `tasks/repo-house-5/downloads`. The five houses show the same files, so for the other four you can set the environment variable `HAUL_REAL` to the full path of this folder. Without them everything is drawn in plain colors, and the game plays the same.
- `haul.show` needs the graphics card. It skips pictures that exist, so you can start it again after an interruption, and every game needs a folder of its own.
- `haul.film` needs [ffmpeg](https://ffmpeg.org/download.html).
- To make a film without playing first, make the folder with `mkdir ../recordings`, and use `../results/games/win-0` in place of `../recordings/straight_to_the_cart-0`.

### Play it with your own policy

**A script.** Add a function to [policies/plans.py](policies/plans.py), such as `nothing`, which is the shortest one. It gets the running game as `env`, an object of the class `Haul` in [env/haul/env.py](env/haul/env.py). `run_trials.py tasks/repo-house-5 --try <its name> --seeds 0-15` plays it on the seeds of the table and leaves the table alone. The README of [repo-arctic-station](../repo-arctic-station#play-it-with-your-own-policy) lists what `env` offers. The function returns nothing, and a game that is not over by then counts as given up.

**A model.** Run `get_assets.py` first, or the model sees plain colors. Then start the server in `env/`. It needs a graphics card, because every answer comes with two pictures:

```bash
python -m haul.server --seed 0 --port 8770
```

The README of [repo-arctic-station](../repo-arctic-station#play-it-with-your-own-policy) shows the loop for your model. It is the same here, with 1,000 calls for a game. The instructions for the model explain all rules of this level, also the tested one.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `straight_to_the_cart` | 16/16 | 0 | 1447.23 | 39343.75 | 100 |
| Losing plan | `let_it_fall` | 0/16 | 0 | 2493.97 | 28021.5 | 32.48 |
| Losing plan, tested rule off | `let_it_fall` | 16/16 | 0 | 2081.55 | 39550 | 100 |
| Shortcut | `one_dock` | 0/16 | 0 | 617.19 | 19187.5 | 25.1 |
| Winning plan, new seeds | `straight_to_the_cart` | 60/60 | 0 | 1426.99 | 38798.33 | 100 |
<!-- /results -->

**The losing plan** lets each thing fall once. Every fall costs a part of the price, and glass breaks at once. It loses goods worth $14,139 to $19,157 in a game, fills three to four of the five docks, and then finds that what is left is not enough. It ends with 24.6 to 39.2 points.

**With the rule `knocks_cost` off**, falls take nothing away. Then the same plan wins, so the damage is what makes it lose.

**The shortcut** brings one full cart to the nearest dock and goes home. It gets 21.6 to 28.6 points.

**More houses.** We built the plans on seeds 0 to 15. The winning plan then played seeds 100 to 159 too. It won all 60 games, in 20 to 31 minutes each, and always with 100 points.

- Videos: [the winning plan](https://primorlee.github.io/Game2Sim/film/house-5-win.mp4) and [the losing plan](https://primorlee.github.io/Game2Sim/film/house-5-lose.mp4), both with seed 0. Their recordings are in [results/games](results/games)
- Recordings: [this archive](https://github.com/primorLee/Game2Sim/releases/download/recordings-1/repo-house-5.zip) holds the winning plan on all 16 seeds. 20 times a second, it has the pose of every body, the joints of the robot, the knocks, and the worth of every thing. The commands above turn each recording into a film
- Traces: [results/traces](results/traces) has a file for every trial, with a line for each event and its time in seconds. `active` means that a dock was opened, `closing` that its countdown starts, `opened` that it asks for more goods again, and `delivered` that the press has taken a thing. `bump` is a knock and what it cost, `broken` a thing that is gone, and `crushed` a thing that the press destroyed. `won` or `lost` comes last
- Played again: seed 0 of the winning and the losing plan, on another computer. Every number came out the same
- What was checked in the original game, and what only in simulation: nothing was measured in the original game. [RULES.md](RULES.md) links a source for every number that we took from it. Everything else was checked in simulation
- Checks that do not pass, and why: none

## Size

| What | Size | Where it is |
|---|---|---|
| Code, rules, tests, the trial table, and the moving picture above | 4.4 MB | In this folder |
| What happened in each of the 124 trials | 0.2 MB | In [results/traces](results/traces) |
| Complete recordings of one win and one loss | 5.8 MB | In [results/games](results/games) |
| Complete recordings of the winning plan on all 16 seeds | 30.4 MB | In a [release](https://github.com/primorLee/Game2Sim/releases/download/recordings-1/repo-house-5.zip) of this repository |
| Films of the two games | 59.0 MB | On the project page |
| Surfaces, models, and skies | 1.0 GB | With their makers. `get_assets.py` downloads them and compares every file with a checksum |

## Work record

- Human hours: not recorded
- What an AI assistant did, and who verified it: Claude wrote the code, the tests, and these pages, and ran the trials. Other AI agents then checked the pages against the code, the sources, and the trials. The team set the goals and decided what to build
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md)
- Help from the core team: this is a task of the core team
- Known limits: the knocks were never compared with the original game. The plans know where everything is, so they say nothing about finding goods. No model and no learned policy has played it
