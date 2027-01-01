# R.E.P.O.: cross a tunnel where a horse charges

In R.E.P.O., players carry valuables out of a house and lose money for every bump. Here a wheeled robot with one arm does it in an old gold mine. One of the two docks lies behind a chasm. A wagon on rails takes the ore across, and the robot has to drive around through a tunnel, there and back. A mechanical horse watches this tunnel and charges at whoever it sees. A hit costs 50 of 100 points of health, so the second one ends the round. But after each charge the horse needs half a minute until it watches again, and the tunnel has niches to hide in. Each dock wants goods worth $28,199. A score of 100 means that both docks are filled, the robot is back in its truck, and nothing got damaged.

A dock is what the game calls an extraction point: a platform with a button beside it and a press above it. The button opens the dock. When goods worth its goal lie on the platform, the press comes down and takes them. The robot wins when both docks are done and it presses the button in its truck.

[![The robot hides in a doorway of the tunnel while the horse charges past](results/win.webp)](https://primorlee.github.io/Game2Sim/film/western-mine-win.mp4)

The picture opens the film of the winning plan. The [film of the losing plan](https://primorlee.github.io/Game2Sim/film/western-mine-lose.mp4) shows the same robot when it never looks out for the horse.

## What is in this folder

1. [RULES.md](RULES.md) holds the rules, their numbers, and where each number comes from.
2. [env/haul/env.py](env/haul/env.py) runs one game. These files beside it hold its parts:
   - [places/mine.py](env/haul/places/mine.py) builds the mine, the wagon, and the horse, and says what a seed changes. [mine_rooms.py](env/haul/places/mine_rooms.py) holds the look of the rooms, and [mine_goods.py](env/haul/places/mine_goods.py) the goods
   - [player.py](env/haul/player.py) holds the skills that all levels share, and [places/mine_player.py](env/haul/places/mine_player.py) how to use the wagon and get past the horse
   - [game.py](env/haul/game.py) keeps the money, the damage, and the docks, with the numbers in [rules.py](env/haul/rules.py)
   - [isaac/](env/haul/isaac) is the only part that talks to Isaac Sim
   - The other files in [places/](env/haul/places) belong to other levels, and this one does not use them
3. [policies/plans.py](policies/plans.py) holds the winning plan, the losing plan, and the shortcut. The first two load the same ore, send the same wagon, and take the same tunnel. The winning plan shows itself in a doorway and steps back, so that the horse charges at nobody. Then it drives on, and it waits in a niche while the horse comes back. The losing plan drives through as if there were no horse. The third brings goods to the near dock only.
4. [task.json](task.json) tells the scripts which plans and seeds to play and which rule to switch off. [env/trial.py](env/trial.py) plays one trial and reports it to them.
5. [tests/](tests) checks the docks, the knocks, the tested rule, what a seed changes, the recordings against the table, and the list of surfaces against the downloads. Most of it needs numpy and scipy, so GitHub skips it.
6. [results/trials.csv](results/trials.csv) has a row for every trial, and [results/games](results/games) holds two complete recordings.
7. [ASSETS.md](ASSETS.md) names the source and the license of everything that you see.

## Task

- Task ID: `repo-western-mine`
- Proposal: none. This is one more level of [repo-arctic-station](../repo-arctic-station), and a new level of your own task needs no proposal
- New in this level: a horse that charges through the only way to the second dock, and a wagon that takes the goods there
- Authors: the Game2Sim core team, contact [@primorLee](https://github.com/primorLee)
- Ability: awareness of others. The horse follows its own rhythm, and the robot has to cross while the horse cannot attack
- Decision being tested: when to cross the tunnel. The losing plan drives through as if there were no horse
- Length: in every one of the 16 trials, the winning plan completes at least 13 scored sub-goals (a thing that a press takes, a dock that is done, and the round itself). It uses five kinds of action: driving, pushing the cart, grasping, placing, and pressing a button
- Changes to the rules of the game: one horse of our own in place of its monsters, and no shop. Damage and goals follow level 10 of the game. The mine, its goods, and their prices are our own, see [RULES.md](RULES.md)

## Environment

- Simulator and version: Isaac Sim 5.1.0 with Isaac Lab 2.3.2, Python 3.11, and the packages in [env/requirements.txt](env/requirements.txt). A trial runs on the processor alone. Pictures and films need an NVIDIA RTX card. Our renders crashed with driver 590 and later, and 580 works
- Robot: a Franka Panda arm with its two-finger gripper on a lifting column and a round base. The base is 0.50 m wide and drives in all directions at up to 0.8 m/s
- What the policy sees: the plans read the true positions of everything, and the winning plan also reads what the horse is doing and since when. A model that plays through the server gets two camera pictures, the numbers that the game shows, the position of the robot and its hand, and a map of the rooms it has been in. Before the game it is told the rules in words, see [briefing.py](env/haul/briefing.py)
- What the policy controls: the plans drive the base, the lift, the arm, and the fingers, 100 times a second. A model uses tools such as `drive`, `grasp`, and `place`
- Start and seeds: seed 0 is the mine as we drew it, with the horse at its end of the tunnel. With the other seeds of the table the horse is on its way back there, 0.6 to 17 m away. Thirteen lumps of ore are turned. Those on the floor outside the tunnel also lie up to 25 cm farther to each side, and the three on the loading bench are shuffled. The seed also sets how much each knock costs. Rooms, goods, prices, and goals stay the same. Seeds 0 to 15 are in the table below, and both films show seed 0. We built and tuned the plans on seeds 0 to 15 and kept seeds 100 to 159 for a last test. Seeds 16 to 99 are free for training, and nobody has trained on any seed
- What is simplified: the base slides on joints, so it cannot tip or skid. Gravity does not pull on the arm, as if its motors always held it up. The pads of the fingers grip better than real rubber. The doorways have no doors, and the furniture cannot be moved or knocked over. The press is only drawn: at the end of the countdown, the rules take what lies on the platform, destroy what lies across its edge, and end the game if the base of the robot reaches over it. What breaks is gone at once, and its pieces in the films are only drawn. The wagon runs on a straight track and cannot jump off it. The horse is a heavy body on a drive, and it cannot tip over. That it rears up is only drawn.

## Run it

Install [Isaac Lab 2.3.2 with Isaac Sim 5.1.0](https://isaac-sim.github.io/IsaacLab/v2.3.2/source/setup/installation/pip_installation.html) first. Then run `python -c "import isaacsim"` once and accept the license of Isaac Sim, or the first trial will ask for it in a log file and wait. Everything below runs with the same Python, from the root of the repository:

```bash
pip install -r tasks/repo-western-mine/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/repo-western-mine --try nothing
python skills/game2sim/scripts/run_trials.py tasks/repo-western-mine --replay --only win --seeds 0
python skills/game2sim/scripts/check_task.py tasks/repo-western-mine
```

- **The second command** lets the robot stand still for a minute of the game. Isaac Sim can take ten minutes to start for the first time, and the screen stays empty until the game is over. What the simulator says goes into `tasks/repo-western-mine/recordings/nothing-0.log`. In the end you read `not completed` and a score of 0, because nobody played.
- **The third command** plays the winning plan once and compares it with the table. It ends with `All 1 trials came out the same.` On another processor the last digits may differ. Then add `--endings`, which only compares how the game ends. The game lasts about 10 minutes and took us 2 minutes to compute on four processor cores.

Every game leaves a recording in `tasks/repo-western-mine/recordings/`. These commands turn it into pictures and a film:

```bash
cd tasks/repo-western-mine/env
python get_assets.py
python -m haul.cuts ../recordings/hide_and_cross-0 --mishaps --speed 5 --out ../recordings/cuts.json
python -m haul.show ../recordings/hide_and_cross-0 --empty --views above --out ../recordings/pictures
python -m haul.show ../recordings/hide_and_cross-0 --cuts ../recordings/cuts.json --views head wrist follow --out ../recordings/pictures
python -m haul.film ../recordings/hide_and_cross-0 --cuts ../recordings/cuts.json --pictures ../recordings/pictures --out ../recordings/film.mp4
```

- `get_assets.py` downloads 0.7 GB of surfaces, models, and skies. Without them everything is drawn in plain colors, and the game plays the same.
- `haul.show` needs the graphics card. It skips pictures that exist, so you can start it again after an interruption, and every game needs a folder of its own.
- `haul.film` needs [ffmpeg](https://ffmpeg.org/download.html).
- To make a film without playing first, make the folder with `mkdir ../recordings`, and use `../results/games/win-0` in place of `../recordings/hide_and_cross-0`.

### Play it with your own policy

**A script.** Add a function to [policies/plans.py](policies/plans.py), such as `nothing`, which is the shortest one. It gets the running game as `env`, an object of the class `Haul` in [env/haul/env.py](env/haul/env.py). `run_trials.py tasks/repo-western-mine --try <its name> --seeds 0-15` plays it on the seeds of the table and leaves the table alone. The README of [repo-arctic-station](../repo-arctic-station#play-it-with-your-own-policy) lists what `env` offers. The function returns nothing, and a game that is not over by then counts as given up.

**A model.** Run `get_assets.py` first, or the model sees plain colors. Then start the server in `env/`. It needs a graphics card, because every answer comes with two pictures:

```bash
python -m haul.server --seed 0 --port 8770
```

The README of [repo-arctic-station](../repo-arctic-station#play-it-with-your-own-policy) shows the loop for your model. It is the same here, with 400 calls for a game. The instructions for the model explain all rules of this level, also the tested one. Do not use `--tier skills` here. Its tools cannot load or send the wagon, and they cannot stop in a niche.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `hide_and_cross` | 16/16 | 0 | 625.89 | 62500 | 100 |
| Losing plan | `never_look` | 0/16 | 0 | 276.08 | 31500 | 35.3 |
| Losing plan, tested rule off | `never_look` | 16/16 | 0 | 597.15 | 62500 | 100 |
| Shortcut | `one_dock` | 0/16 | 0 | 546.12 | 57600 | 50 |
| Winning plan, new seeds | `hide_and_cross` | 60/60 | 0 | 625.78 | 62500 | 100 |
<!-- /results -->

**The losing plan** gets the ore across and drives into the tunnel without looking. The horse hits it on the way there, and it still fills the dock behind the chasm. On the way back the horse hits it again, and in 16 of 16 games that is the end. It gets 35.3 points.

**With the rule `horse_charges` off**, the horse stays where it is. Then the plan that never looks wins, so the horse is what makes it lose.

**The shortcut** carries goods worth more than both docks want to the near dock and goes home. What is too much there does not count for the other one. It gets 50 points. With the rule `docks_come_first` off, the button in the truck works anyway, and the same plan drives away. So this rule is what stops it. We played that once, with seed 0.

**More seeds.** We built the plans on seeds 0 to 15. The winning plan then played seeds 100 to 159 too. It won all 60 games, in about 10 minutes each, and always with 100 points.

- Videos: [the winning plan](https://primorlee.github.io/Game2Sim/film/western-mine-win.mp4) and [the losing plan](https://primorlee.github.io/Game2Sim/film/western-mine-lose.mp4), both with seed 0. Their recordings are in [results/games](results/games)
- Recordings: [this archive](https://github.com/primorLee/Game2Sim/releases/download/recordings-1/repo-western-mine.zip) holds the winning plan on all 16 seeds. 20 times a second, it has the pose of every body, the joints of the robot, the knocks, and the worth of every thing. The commands above turn each recording into a film
- Traces: [results/traces](results/traces) has a file for every trial, with a line for each event and its time in seconds. `active` means that a dock was opened, `closing` that its countdown starts, `opened` that it asks for more goods again, and `delivered` that the press has taken a thing. `bump` is a knock and what it cost, `broken` a thing that is gone, and `crushed` a thing that the press destroyed. `won` or `lost` comes last. `wagon_…` and `horse_…` are about the wagon and the horse. `hurt` is a hit by the horse, which the code calls `bronco`, or by the wagon, with the health that it cost
- Played again: seed 0 of the winning and the losing plan, on another computer. Every number came out the same
- What was checked in the original game, and what only in simulation: nothing was measured in the original game. [RULES.md](RULES.md) links a source for every number that we took from it. Everything else was checked in simulation
- Checks that do not pass, and why: none

## Size

| What | Size | Where it is |
|---|---|---|
| Code, rules, tests, the trial table, and the moving picture above | 6.6 MB | In this folder |
| What happened in each of the 124 trials | 0.2 MB | In [results/traces](results/traces) |
| Complete recordings of one win and one loss | 1.1 MB | In [results/games](results/games) |
| Complete recordings of the winning plan on all 16 seeds | 12.0 MB | In a [release](https://github.com/primorLee/Game2Sim/releases/download/recordings-1/repo-western-mine.zip) of this repository |
| Films of the two games | 35.3 MB | On the project page |
| Surfaces, models, and skies | 0.7 GB | With their makers. `get_assets.py` downloads them and compares every file with a checksum |

## Work record

- Human hours: not recorded
- What an AI assistant did, and who verified it: Claude wrote the code, the tests, and these pages, and ran the trials. Other AI agents then checked the pages against the code, the sources, and the trials. The team set the goals and decided what to build
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md)
- Help from the core team: this is a task of the core team
- Known limits: the knocks were never compared with the original game. The plans know where everything is, so they say nothing about finding goods. No model and no learned policy has played it
