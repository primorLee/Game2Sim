# R.E.P.O.: push a piano all the way into the press

In R.E.P.O., players carry valuables out of a house and lose money for every bump. The best pieces are too heavy for one player. Here these pieces stand on wheels, and a robot with one arm pushes them through an old manor. Its doorways are 1.02 m wide, and the largest piece, a piano, is 0.60 m wide and 1.40 m long with its bar. Each of the two docks wants goods worth $34,035. Everything that one hand can carry is worth $29,800 together, so nobody can win without the big pieces. A dock counts a piece as soon as its middle is over the platform, but the press destroys what lies across the edge. A score of 100 means that both docks are filled, the robot is back in its truck, and nothing got damaged.

A dock is what the game calls an extraction point: a platform with a button beside it and a press above it. The button opens the dock. When goods worth its goal lie on the platform, the press comes down and takes them. The robot wins when both docks are done and it presses the button in its truck.

[![The robot pushes a piano onto the platform of a dock](results/win.webp)](https://primorlee.github.io/Game2Sim/film/old-manor-win.mp4)

The picture opens the film of the winning plan. The [film of the losing plan](https://primorlee.github.io/Game2Sim/film/old-manor-lose.mp4) shows the same robot when it stops pushing as soon as the dock counts the piece.

## What is in this folder

1. [RULES.md](RULES.md) holds the rules, their numbers, and where each number comes from.
2. [env/haul/env.py](env/haul/env.py) runs one game. These files beside it hold its parts:
   - [places/manor.py](env/haul/places/manor.py) builds the manor and says what a seed changes. [manor_rooms.py](env/haul/places/manor_rooms.py) holds the look of its rooms, and [manor_goods.py](env/haul/places/manor_goods.py) the goods
   - [player.py](env/haul/player.py) holds the skills that all levels share, and [places/manor_player.py](env/haul/places/manor_player.py) how to push a big piece
   - [game.py](env/haul/game.py) keeps the money, the damage, and the docks, with the numbers in [rules.py](env/haul/rules.py)
   - [isaac/](env/haul/isaac) is the only part that talks to Isaac Sim
   - The files in [places/](env/haul/places) that begin with `manor`, and `coach.py`, `crypt.py`, and `glasshouse.py`, hold more of this manor. The others belong to other levels, and this one takes some of its furniture and surfaces from them
3. [policies/plans.py](policies/plans.py) holds the winning plan, the losing plan, and the shortcut. The first two push with the same skills and the same care, and differ in one number: how far onto the platform. The winning plan goes on until all of the piece is inside the edge. The losing plan stops when the middle of the piece is 5 cm inside. With the tested rule off, both bring the same three pieces to the same docks. The third carries only what one hand can carry.
4. [task.json](task.json) tells the scripts which plans and seeds to play and which rule to switch off. [env/trial.py](env/trial.py) plays one trial and reports it to them.
5. [tests/](tests) checks the docks, the knocks, the tested rule, what a seed changes, the recordings against the table, and the list of surfaces against the downloads. Most of it needs numpy and scipy, so GitHub skips it.
6. [results/trials.csv](results/trials.csv) has a row for every trial, and [results/games](results/games) holds two complete recordings.
7. [ASSETS.md](ASSETS.md) names the source and the license of everything that you see.

## Task

- Task ID: `repo-old-manor`
- Proposal: none. This is one more level of [repo-arctic-station](../repo-arctic-station), and a new level of your own task needs no proposal
- New in this level: pieces that nobody can lift. The robot pushes them by a bar, turns them in narrow passages, and has to bring all of each one into the press
- Authors: the Game2Sim core team, contact [@primorLee](https://github.com/primorLee)
- Ability: careful handling. The number on the dock says that it is enough. Only a look at the edge shows that it is not safe yet
- Decision being tested: when to stop pushing. The losing plan stops as soon as the dock counts the piece, and its end still lies across the edge
- Length: in every one of the 16 trials, the winning plan completes at least 6 scored sub-goals (a thing that a press takes, a dock that is done, and the round itself). It uses four kinds of action: driving, pushing, grasping, and pressing a button
- Changes to the rules of the game: no monsters, no shop, and big pieces that stand on wheels. Prices and goals follow level 6 of the game. So does damage, but the big pieces break more easily than there. The house is one fixed manor of our own, and so are the small things in it, see [RULES.md](RULES.md)

## Environment

- Simulator and version: Isaac Sim 5.1.0 with Isaac Lab 2.3.2, Python 3.11, and the packages in [env/requirements.txt](env/requirements.txt). A trial runs on the processor alone. Pictures and films need an NVIDIA RTX card. Our renders crashed with driver 590 and later, and 580 works
- Robot: a Franka Panda arm with its two-finger gripper on a lifting column and a round base. The base is 0.50 m wide and drives in all directions at up to 0.8 m/s
- What the policy sees: the plans read the true positions of everything. A model that plays through the server gets two camera pictures, the numbers that the game shows, the position of the robot and its hand, and a map of the rooms it has been in. Before the game it is told the rules in words, see [briefing.py](env/haul/briefing.py)
- What the policy controls: the plans drive the base, the lift, the arm, and the fingers, 100 times a second. A model uses tools such as `drive`, `grasp`, and `place`
- Start and seeds: seed 0 is the manor as we drew it. With other seeds, the 17 small things change places among 22 spots and are turned by up to 20 degrees, and each big piece stands up to 10 cm beside its place and is turned by up to 10 degrees. The seed also sets how much each knock costs. Rooms, prices, and goals stay the same. Seeds 0 to 15 are in the table below, and both films show seed 0. We built and tuned the plans on seeds 0 to 15 and kept seeds 100 to 159 for a last test. Seeds 16 to 99 are free for training, and nobody has trained on any seed
- What is simplified: the base slides on joints, so it cannot tip or skid. Gravity does not pull on the arm, as if its motors always held it up. The pads of the fingers grip better than real rubber. The doorways have no doors, and the furniture cannot be moved or knocked over. The press is only drawn: at the end of the countdown, the rules take what lies on the platform, destroy what lies across its edge, and end the game if the base of the robot reaches over it. What breaks is gone at once, and its pieces in the films are only drawn. The castors of the big pieces are smooth balls that slide in every direction with very little friction, so they never roll or jam. The hand holds a bar by friction alone and with a little play, so a piece lags when the robot starts to turn and swings on when it stops.

## Run it

Install [Isaac Lab 2.3.2 with Isaac Sim 5.1.0](https://isaac-sim.github.io/IsaacLab/v2.3.2/source/setup/installation/pip_installation.html) first. Then run `python -c "import isaacsim"` once and accept the license of Isaac Sim, or the first trial will ask for it in a log file and wait. Everything below runs with the same Python, from the root of the repository:

```bash
pip install -r tasks/repo-old-manor/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/repo-old-manor --try nothing
python skills/game2sim/scripts/run_trials.py tasks/repo-old-manor --replay --only win --seeds 0
python skills/game2sim/scripts/check_task.py tasks/repo-old-manor
```

- **The second command** lets the robot stand still for a minute of the game. Isaac Sim can take ten minutes to start for the first time, and the screen stays empty until the game is over. What the simulator says goes into `tasks/repo-old-manor/recordings/nothing-0.log`. In the end you read `not completed` and a score of 0, because nobody played.
- **The third command** plays the winning plan once and compares it with the table. It ends with `All 1 trials came out the same.` On another processor the last digits may differ. Then add `--endings`, which only compares how the game ends. The game lasts about 7 minutes and took us 2 minutes to compute on four processor cores.

Every game leaves a recording in `tasks/repo-old-manor/recordings/`. These commands turn it into pictures and a film:

```bash
cd tasks/repo-old-manor/env
python get_assets.py
python -m haul.cuts ../recordings/all_the_way_in-0 --mishaps --speed 5 --out ../recordings/cuts.json
python -m haul.show ../recordings/all_the_way_in-0 --empty --views above --out ../recordings/pictures
python -m haul.show ../recordings/all_the_way_in-0 --cuts ../recordings/cuts.json --views head wrist follow --out ../recordings/pictures
python -m haul.film ../recordings/all_the_way_in-0 --cuts ../recordings/cuts.json --pictures ../recordings/pictures --out ../recordings/film.mp4
```

- `get_assets.py` downloads 1.0 GB of surfaces, models, and skies. Without them everything is drawn in plain colors, and the game plays the same.
- `haul.show` needs the graphics card. It skips pictures that exist, so you can start it again after an interruption, and every game needs a folder of its own.
- `haul.film` needs [ffmpeg](https://ffmpeg.org/download.html).
- To make a film without playing first, make the folder with `mkdir ../recordings`, and use `../results/games/win-0` in place of `../recordings/all_the_way_in-0`.

### Play it with your own policy

**A script.** Add a function to [policies/plans.py](policies/plans.py), such as `nothing`, which is the shortest one. It gets the running game as `env`, an object of the class `Haul` in [env/haul/env.py](env/haul/env.py). `run_trials.py tasks/repo-old-manor --try <its name> --seeds 0-15` plays it on the seeds of the table and leaves the table alone. The README of [repo-arctic-station](../repo-arctic-station#play-it-with-your-own-policy) lists what `env` offers. The function returns nothing, and a game that is not over by then counts as given up.

**A model.** Run `get_assets.py` first, or the model sees plain colors. Then start the server in `env/`. It needs a graphics card, because every answer comes with two pictures:

```bash
python -m haul.server --seed 0 --port 8770
```

The README of [repo-arctic-station](../repo-arctic-station#play-it-with-your-own-policy) shows the loop for your model. It is the same here, with 400 calls for a game. The instructions for the model explain all rules of this level, also the tested one. Do not use `--tier skills` here, because none of its tools can push a big piece.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `all_the_way_in` | 16/16 | 0 | 438.82 | 81500 | 100 |
| Losing plan | `stop_at_the_count` | 0/16 | 0 | 616.33 | 0 | 0 |
| Losing plan, tested rule off | `stop_at_the_count` | 16/16 | 0 | 451.89 | 81500 | 100 |
| Shortcut | `small_things_only` | 0/16 | 0 | 1407.51 | 0 | 14.41 |
| Winning plan, new seeds | `all_the_way_in` | 60/60 | 0 | 441.03 | 81500 | 100 |
<!-- /results -->

**The losing plan** stops pushing as soon as the dock has counted a piece. The press comes down and destroys the piano. The yard dock still wants goods, so the robot brings the harp and the angel, and after them the coffin and the clock, and the press destroys them, too. What is left in the house is not enough for either dock. The plan loses goods worth $125,000 and ends with 0 points.

**With the rule `edge_is_crushed` off**, the press takes everything that the dock has counted. Then the same plan wins, so the edge is what makes it lose.

**The shortcut** carries the 17 small things to the nearer dock. Together they are worth less than the dock wants, so the dock never takes them. It gets 12.5 to 14.6 points. With the rule `docks_come_first` off, the button in the truck works anyway, and the same plan drives away. So this rule is what stops it. We played that once, with seed 0.

**More seeds.** We built the plans on seeds 0 to 15. The winning plan then played seeds 100 to 159 too. It won all 60 games, in about 7 minutes each, and always with 100 points.

- Videos: [the winning plan](https://primorlee.github.io/Game2Sim/film/old-manor-win.mp4) and [the losing plan](https://primorlee.github.io/Game2Sim/film/old-manor-lose.mp4), both with seed 0. Their recordings are in [results/games](results/games)
- Recordings: [this archive](https://github.com/primorLee/Game2Sim/releases/download/recordings-1/repo-old-manor.zip) holds the winning plan on all 16 seeds. 20 times a second, it has the pose of every body, the joints of the robot, the knocks, and the worth of every thing. The commands above turn each recording into a film
- Traces: [results/traces](results/traces) has a file for every trial, with a line for each event and its time in seconds. `active` means that a dock was opened, `closing` that its countdown starts, `opened` that it asks for more goods again, and `delivered` that the press has taken a thing. `bump` is a knock and what it cost, `broken` a thing that is gone, and `crushed` a thing that the press destroyed. `won` or `lost` comes last. `by the bar`, `doorway`, `bend`, `zigzag`, `aboard`, `spared`, and `fallen over` tell the films where a big piece is. `aboard` means that it has come into the room of a dock, and `spared` says the same when the tested rule is off
- Played again: seed 0 of the winning and the losing plan, on another computer. Every number came out the same
- What was checked in the original game, and what only in simulation: nothing was measured in the original game. [RULES.md](RULES.md) links a source for every number that we took from it. Everything else was checked in simulation
- Checks that do not pass, and why: none

## Size

| What | Size | Where it is |
|---|---|---|
| Code, rules, tests, the trial table, and the moving picture above | 5.0 MB | In this folder |
| What happened in each of the 124 trials | 0.1 MB | In [results/traces](results/traces) |
| Complete recordings of one win and one loss | 1.3 MB | In [results/games](results/games) |
| Complete recordings of the winning plan on all 16 seeds | 8.1 MB | In a [release](https://github.com/primorLee/Game2Sim/releases/download/recordings-1/repo-old-manor.zip) of this repository |
| Films of the two games | 24.9 MB | On the project page |
| Surfaces, models, and skies | 1.0 GB | With their makers. `get_assets.py` downloads them and compares every file with a checksum |

## Work record

- Human hours: not recorded
- What an AI assistant did, and who verified it: Claude wrote the code, the tests, and these pages, and ran the trials. Other AI agents then checked the pages against the code, the sources, and the trials. The team set the goals and decided what to build
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md)
- Help from the core team: this is a task of the core team
- Known limits: the knocks were never compared with the original game. The plans know where everything is, so they say nothing about finding goods. No model and no learned policy has played it
