# R.E.P.O.: fill a dock and step back from its press

In R.E.P.O., players carry valuables out of a house and lose money for every bump. Here a wheeled robot with one arm does it in a house of 8 rooms. The only dock wants goods worth $8,456 with seed 0, which is 28 percent of what the house holds. One cart is enough for them. Our plans open the dock first, as players do, so the press comes down by itself 4.5 seconds after the goods have arrived. By then the robot has to let go of the cart and back away. A score of 100 means that the dock is filled, the robot is back in its truck, and nothing got damaged.

A dock is what the game calls an extraction point: a platform with a button beside it and a press above it. The button opens the dock. When goods worth its goal lie on the platform, the press comes down and takes them. The robot wins when the dock is done and it presses the button in its truck.

[![The robot backs away from the cart before the press comes down](results/win.webp)](https://primorlee.github.io/Game2Sim/film/house-1-win.mp4)

The picture opens the film of the winning plan. The [film of the losing plan](https://primorlee.github.io/Game2Sim/film/house-1-lose.mp4) shows the same robot when it keeps its hand on the cart.

## What is in this folder

1. [RULES.md](RULES.md) holds the rules, their numbers, and where each number comes from.
2. [env/haul/env.py](env/haul/env.py) runs one game. These files beside it hold its parts:
   - [places/estate.py](env/haul/places/estate.py) says which house belongs to a seed, and [house.py](env/haul/house.py) builds it: rooms, furniture, and goods
   - [player.py](env/haul/player.py) holds the skills that all plans share
   - [scan.py](env/haul/scan.py) looks at a house without playing in it
   - [game.py](env/haul/game.py) keeps the money, the damage, and the docks, with the numbers in [rules.py](env/haul/rules.py)
   - [isaac/](env/haul/isaac) is the only part that talks to Isaac Sim
   - The other files in [places/](env/haul/places) belong to other levels, and the houses take only a rug and the letters on some goods from them
3. [policies/plans.py](policies/plans.py) holds the winning plan, the losing plan, and the shortcut. The first two are the same except for one step: the winning plan lets go of the cart as soon as it stands on the platform, and the losing plan holds on until the press has come. The third never uses the dock.
4. [task.json](task.json) tells the scripts which plans and seeds to play and which rule to switch off. [env/trial.py](env/trial.py) plays one trial and reports it to them.
5. [tests/](tests) checks the docks, the knocks, the tested rule, the houses, the recordings against the table, and the list of surfaces against the downloads. Most of it needs numpy and scipy, so GitHub skips it.
6. [results/trials.csv](results/trials.csv) has a row for every trial, and [results/games](results/games) holds two complete recordings.
7. [ASSETS.md](ASSETS.md) names the source and the license of everything that you see.

## Task

- Task ID: `repo-house-1`
- Proposal: none. This is one more level of [repo-arctic-station](../repo-arctic-station), and a new level of your own task needs no proposal
- New in this level: the press. Its 4.5 seconds begin when enough goods have crossed the edge of the platform, while the cart is still rolling. About two seconds are then left to let go and to get out from under it
- Authors: the Game2Sim core team, contact [@primorLee](https://github.com/primorLee)
- Ability: understanding mechanisms. The danger follows from how the dock works, and in the room only the light around the platform warns of it. It turns amber 3 seconds before the press comes down
- Decision being tested: whether to let go of the cart and back away while the press is about to come down. The losing plan waits for the press with its hand on the cart
- Length: in every one of the 16 trials, the winning plan completes at least 5 scored sub-goals (a thing that the press takes, the dock that is done, and the round itself). It uses five kinds of action: driving, pushing the cart, grasping, placing, and pressing a button
- Changes to the rules of the game: no monsters and no shop, and the lamps stay on. The goods are 23 kinds of its mansion, with models of our own. The number of rooms and docks, the prices, the damage, and the goals follow level 1 of the game. The dock stands farther from the truck, see [RULES.md](RULES.md)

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
pip install -r tasks/repo-house-1/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/repo-house-1 --try nothing
python skills/game2sim/scripts/run_trials.py tasks/repo-house-1 --replay --only win --seeds 0
python skills/game2sim/scripts/check_task.py tasks/repo-house-1
```

- **The second command** lets the robot stand still for a minute of the game. Isaac Sim can take ten minutes to start for the first time, and the screen stays empty until the game is over. What the simulator says goes into `tasks/repo-house-1/recordings/nothing-0.log`. In the end you read `not completed` and a score of 0, because nobody played.
- **The third command** plays the winning plan once and compares it with the table. It ends with `All 1 trials came out the same.` On another processor the last digits may differ. Then add `--endings`, which only compares how the game ends. The game lasts about 6 minutes and took us 72 seconds to compute on four processor cores.

This looks at 160 houses without playing in them, needs no simulator, and writes [results/layouts.csv](results/layouts.csv):

```bash
python skills/game2sim/scripts/scan_layouts.py tasks/repo-house-1 --seeds 0-159
```

Every game leaves a recording in `tasks/repo-house-1/recordings/`. These commands turn it into pictures and a film:

```bash
cd tasks/repo-house-1/env
python get_assets.py
python -m haul.cuts ../recordings/step_back-0 --mishaps --speed 2.8 --out ../recordings/cuts.json
python -m haul.show ../recordings/step_back-0 --empty --views above --out ../recordings/pictures
python -m haul.show ../recordings/step_back-0 --cuts ../recordings/cuts.json --views head wrist follow --out ../recordings/pictures
python -m haul.film ../recordings/step_back-0 --cuts ../recordings/cuts.json --pictures ../recordings/pictures --out ../recordings/film.mp4
```

- `get_assets.py` downloads 1.0 GB of surfaces, models, and skies. They go into `tasks/repo-house-1/downloads`. The five houses show the same files, so for the other four you can set the environment variable `HAUL_REAL` to the full path of this folder. Without them everything is drawn in plain colors, and the game plays the same.
- `haul.show` needs the graphics card. It skips pictures that exist, so you can start it again after an interruption, and every game needs a folder of its own.
- `haul.film` needs [ffmpeg](https://ffmpeg.org/download.html).
- To make a film without playing first, make the folder with `mkdir ../recordings`, and use `../results/games/win-0` in place of `../recordings/step_back-0`.

### Play it with your own policy

**A script.** Add a function to [policies/plans.py](policies/plans.py), such as `nothing`, which is the shortest one. It gets the running game as `env`, an object of the class `Haul` in [env/haul/env.py](env/haul/env.py). `run_trials.py tasks/repo-house-1 --try <its name> --seeds 0-15` plays it on the seeds of the table and leaves the table alone. The README of [repo-arctic-station](../repo-arctic-station#play-it-with-your-own-policy) lists what `env` offers. The function returns nothing, and a game that is not over by then counts as given up.

**A model.** Run `get_assets.py` first, or the model sees plain colors. Then start the server in `env/`. It needs a graphics card, because every answer comes with two pictures:

```bash
python -m haul.server --seed 0 --port 8770
```

The README of [repo-arctic-station](../repo-arctic-station#play-it-with-your-own-policy) shows the loop for your model. It is the same here, with 200 calls for a game. The instructions for the model explain all rules of this level, also the tested one.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `step_back` | 16/16 | 0 | 342.82 | 9737.5 | 100 |
| Losing plan | `hold_on` | 0/16 | 0 | 301.58 | 9737.5 | 66.7 |
| Losing plan, tested rule off | `hold_on` | 16/16 | 0 | 345.39 | 9737.5 | 100 |
| Shortcut | `skip_the_dock` | 0/16 | 0 | 243.97 | 0 | 33.3 |
| Winning plan, new seeds | `step_back` | 60/60 | 0 | 346.6 | 9821.67 | 100 |
<!-- /results -->

**The losing plan** does everything that the winning one does, up to the dock. Then it holds on to the cart. The platform is 1.6 m wide. When the whole cart stands on it, the robot at the handle is still under the press. In 16 of its 16 games the press comes down on it. The goods are taken at the same moment, so it still gets 66.7 points.

**With the rule `press_hits_robot` off**, the press goes through the robot and does it no harm. Then the plan that holds on to the cart wins, so the press is what makes it lose.

**The shortcut** fills the cart and leaves the dock alone. Goods in the cart count as saved, so it gets 33.3 points, but the button in the truck does nothing before the dock is done.

**More houses.** We built the plans on seeds 0 to 15. The winning plan then played seeds 100 to 159 too. It won all 60 games, in 5 to 7 minutes each, and always with 100 points.

- Videos: [the winning plan](https://primorlee.github.io/Game2Sim/film/house-1-win.mp4) and [the losing plan](https://primorlee.github.io/Game2Sim/film/house-1-lose.mp4), both with seed 0. Their recordings are in [results/games](results/games)
- Recordings: [this archive](https://github.com/primorLee/Game2Sim/releases/download/recordings-1/repo-house-1.zip) holds the winning plan on all 16 seeds. 20 times a second, it has the pose of every body, the joints of the robot, the knocks, and the worth of every thing. The commands above turn each recording into a film
- Traces: [results/traces](results/traces) has a file for every trial, with a line for each event and its time in seconds. `active` means that a dock was opened, `closing` that its countdown starts, `opened` that it asks for more goods again, and `delivered` that the press has taken a thing. `bump` is a knock and what it cost, `broken` a thing that is gone, and `crushed` a thing that the press destroyed. `won` or `lost` comes last. `lost` with the note `crushed` means that the press hit the robot
- Played again: seed 0 of the winning and the losing plan, on another computer. Every number came out the same
- What was checked in the original game, and what only in simulation: nothing was measured in the original game. [RULES.md](RULES.md) links a source for every number that we took from it. Everything else was checked in simulation
- Checks that do not pass, and why: none

## Size

| What | Size | Where it is |
|---|---|---|
| Code, rules, tests, the trial table, and the moving picture above | 4.2 MB | In this folder |
| What happened in each of the 124 trials | 43 KB | In [results/traces](results/traces) |
| Complete recordings of one win and one loss | 0.7 MB | In [results/games](results/games) |
| Complete recordings of the winning plan on all 16 seeds | 6.0 MB | In a [release](https://github.com/primorLee/Game2Sim/releases/download/recordings-1/repo-house-1.zip) of this repository |
| Films of the two games | 20.6 MB | On the project page |
| Surfaces, models, and skies | 1.0 GB | With their makers. `get_assets.py` downloads them and compares every file with a checksum |

## Work record

- Human hours: not recorded
- What an AI assistant did, and who verified it: Claude wrote the code, the tests, and these pages, and ran the trials. Other AI agents then checked the pages against the code, the sources, and the trials. The team set the goals and decided what to build
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md)
- Help from the core team: this is a task of the core team
- Known limits: the danger comes from the order of our plans. A robot that presses the button last stands out of reach of the press, and the instructions for a model advise it to do so. The knocks were never compared with the original game. The plans know where everything is, so they say nothing about finding goods. No model and no learned policy has played it
