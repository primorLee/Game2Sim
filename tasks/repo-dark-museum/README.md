# R.E.P.O.: get past laser beams in a dark museum

In R.E.P.O., players carry valuables out of a house and lose money for every bump. Here a wheeled robot with one arm does it in a dark museum, where its own two lamps give most of the light. Laser beams run through doorways and around the best exhibits. Breaking one costs 20 of 100 points of health and rings an alarm. The alarm calls the Listener, a blind figure in an old gown with a horn in place of a head, and each of its blows costs 30 points. Three of the nine sets of beams go out for 20 seconds, again and again. The others stay on, and there is a way around them. Each of the two docks wants goods worth $13,952. A score of 100 means that both docks are filled, the robot is back in its truck, and no goods got damaged.

A dock is what the game calls an extraction point: a platform with a button beside it and a press above it. The button opens the dock. When goods worth its goal lie on the platform, the press comes down and takes them. The robot wins when both docks are done and it presses the button in its truck.

[![The robot waits in front of laser beams until they go out](results/win.webp)](https://primorlee.github.io/Game2Sim/film/dark-museum-win.mp4)

The picture opens the film of the winning plan. The [film of the losing plan](https://primorlee.github.io/Game2Sim/film/dark-museum-lose.mp4) shows the same robot when it takes the beams for mere light.

## What is in this folder

1. [RULES.md](RULES.md) holds the rules, their numbers, and where each number comes from.
2. [env/haul/env.py](env/haul/env.py) runs one game. These files beside it hold its parts:
   - [places/museum.py](env/haul/places/museum.py) builds the museum and its laser beams and says what a seed changes. [museum_listener.py](env/haul/places/museum_listener.py) moves the Listener, and [museum_goods.py](env/haul/places/museum_goods.py) holds the goods
   - [player.py](env/haul/player.py) holds the skills that all levels share, and [places/museum_player.py](env/haul/places/museum_player.py) how to get past beams and the Listener
   - [game.py](env/haul/game.py) keeps the money, the damage, and the docks, with the numbers in [rules.py](env/haul/rules.py)
   - [isaac/](env/haul/isaac) is the only part that talks to Isaac Sim
   - The files in [places/](env/haul/places) that begin with `museum` hold more of this museum. The others belong to other levels, and this one takes some of its furniture and surfaces from them
3. [policies/plans.py](policies/plans.py) holds the winning plan, the losing plan, and the shortcut. The first two want the same goods, and both stand still when the Listener is close. The winning plan waits until beams go out and drives around those that stay on. The losing plan drives as if there were no beams. The third brings goods to one dock only. A fourth one, `around_but_never_waits`, stands between the first two.
4. [task.json](task.json) tells the scripts which plans and seeds to play and which rule to switch off. [env/trial.py](env/trial.py) plays one trial and reports it to them.
5. [tests/](tests) checks the docks, the knocks, the tested rule, what a seed changes, the recordings against the table, and the list of surfaces against the downloads. Most of it needs numpy and scipy, so GitHub skips it.
6. [results/trials.csv](results/trials.csv) has a row for every trial, and [results/games](results/games) holds two complete recordings.
7. [ASSETS.md](ASSETS.md) names the source and the license of everything that you see.

## Task

- Task ID: `repo-dark-museum`
- Proposal: none. This is one more level of [repo-arctic-station](../repo-arctic-station), and a new level of your own task needs no proposal
- New in this level: laser beams in the dark. Some go on and off in a fixed rhythm, some never go out, and breaking one calls a creature that hears
- Authors: the Game2Sim core team, contact [@primorLee](https://github.com/primorLee)
- Ability: understanding mechanisms. The lamps on the posts show whether a beam is on, off, or about to come on. Which of the red ones go out again can only be learned by watching them
- Decision being tested: when to pass a beam, and when to take another way. The losing plan drives through as if the beams were only light
- Length: in every one of the 16 trials, the winning plan completes at least 10 scored sub-goals (a thing that a press takes, a dock that is done, and the round itself). It uses five kinds of action: driving, pushing the cart, grasping, placing, and pressing a button
- Changes to the rules of the game: one creature of our own in place of its monsters, no shop, and laser beams with our own numbers. Goods, prices, damage, and goals follow level 9 of the game. The museum is one fixed building of our own, see [RULES.md](RULES.md)

## Environment

- Simulator and version: Isaac Sim 5.1.0 with Isaac Lab 2.3.2, Python 3.11, and the packages in [env/requirements.txt](env/requirements.txt). A trial runs on the processor alone. Pictures and films need an NVIDIA RTX card. Our renders crashed with driver 590 and later, and 580 works
- Robot: a Franka Panda arm with its two-finger gripper on a lifting column and a round base. The base is 0.50 m wide and drives in all directions at up to 0.8 m/s
- What the policy sees: the plans read the true positions of everything, when each beam goes out, and where the Listener will be in the next seconds. A model that plays through the server gets two camera pictures, the numbers that the game shows, the position of the robot and its hand, and a map of the rooms it has been in. Before the game it is told the rules in words, see [briefing.py](env/haul/briefing.py)
- What the policy controls: the plans drive the base, the lift, the arm, and the fingers, 100 times a second. A model uses tools such as `drive`, `grasp`, and `place`
- Start and seeds: a seed says how far the beams are in their rhythm of 30 seconds when the game begins, and where on its round the Listener is. It also sets how much each knock costs. Rooms, goods, prices, and goals stay the same. Seeds 0 to 15 are in the table below, and both films show seed 0. We built and tuned the plans on seeds 0 to 15 and kept seeds 100 to 159 for a last test. Seeds 16 to 99 are free for training, and nobody has trained on any seed
- What is simplified: the base slides on joints, so it cannot tip or skid. Gravity does not pull on the arm, as if its motors always held it up. The pads of the fingers grip better than real rubber. The doorways have no doors, and the furniture cannot be moved or knocked over. The press is only drawn: at the end of the countdown, the rules take what lies on the platform, destroy what lies across its edge, and end the game if the base of the robot reaches over it. What breaks is gone at once, and its pieces in the films are only drawn. The Listener is a heavy body on a drive, so walls stop it. It cannot tip over.

## Run it

Install [Isaac Lab 2.3.2 with Isaac Sim 5.1.0](https://isaac-sim.github.io/IsaacLab/v2.3.2/source/setup/installation/pip_installation.html) first. Then run `python -c "import isaacsim"` once and accept the license of Isaac Sim, or the first trial will ask for it in a log file and wait. Everything below runs with the same Python, from the root of the repository:

```bash
pip install -r tasks/repo-dark-museum/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/repo-dark-museum --try nothing
python skills/game2sim/scripts/run_trials.py tasks/repo-dark-museum --replay --only win --seeds 0
python skills/game2sim/scripts/check_task.py tasks/repo-dark-museum
```

- **The second command** lets the robot stand still for a minute of the game. Isaac Sim can take ten minutes to start for the first time, and the screen stays empty until the game is over. What the simulator says goes into `tasks/repo-dark-museum/recordings/nothing-0.log`. In the end you read `not completed` and a score of 0, because nobody played.
- **The third command** plays the winning plan once and compares it with the table. It ends with `All 1 trials came out the same.` On another processor the last digits may differ. Then add `--endings`, which only compares how the game ends. The game lasts about 10 minutes and took us 2 minutes to compute on four processor cores.

Every game leaves a recording in `tasks/repo-dark-museum/recordings/`. These commands turn it into pictures and a film:

```bash
cd tasks/repo-dark-museum/env
python get_assets.py
python -m haul.cuts ../recordings/wait_for_the_gap-0 --mishaps --speed 5 --out ../recordings/cuts.json
python -m haul.show ../recordings/wait_for_the_gap-0 --empty --views above --out ../recordings/pictures
python -m haul.show ../recordings/wait_for_the_gap-0 --cuts ../recordings/cuts.json --views head wrist follow --out ../recordings/pictures
python -m haul.film ../recordings/wait_for_the_gap-0 --cuts ../recordings/cuts.json --pictures ../recordings/pictures --out ../recordings/film.mp4
```

- `get_assets.py` downloads 1.0 GB of surfaces, models, and skies. Without them everything is drawn in plain colors, and the game plays the same.
- `haul.show` needs the graphics card. It skips pictures that exist, so you can start it again after an interruption, and every game needs a folder of its own.
- `haul.film` needs [ffmpeg](https://ffmpeg.org/download.html).
- To make a film without playing first, make the folder with `mkdir ../recordings`, and use `../results/games/win-0` in place of `../recordings/wait_for_the_gap-0`.

### Play it with your own policy

**A script.** Add a function to [policies/plans.py](policies/plans.py), such as `nothing`, which is the shortest one. It gets the running game as `env`, an object of the class `Haul` in [env/haul/env.py](env/haul/env.py). `run_trials.py tasks/repo-dark-museum --try <its name> --seeds 0-15` plays it on the seeds of the table and leaves the table alone. The README of [repo-arctic-station](../repo-arctic-station#play-it-with-your-own-policy) lists what `env` offers. The function returns nothing, and a game that is not over by then counts as given up.

**A model.** Run `get_assets.py` first, or the model sees plain colors. Then start the server in `env/`. It needs a graphics card, because every answer comes with two pictures:

```bash
python -m haul.server --seed 0 --port 8770
```

The README of [repo-arctic-station](../repo-arctic-station#play-it-with-your-own-policy) shows the loop for your model. It is the same here, with 400 calls for a game. The instructions for the model explain all rules of this level, also the tested one. Do not use `--tier skills` here. Its whole skills drive through beams, do not mind the Listener, and cannot lift the glass off.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `wait_for_the_gap` | 16/16 | 0 | 614.83 | 28100 | 100 |
| Losing plan | `straight_through` | 0/16 | 0 | 350.73 | 14000 | 27.76 |
| Losing plan, tested rule off | `straight_through` | 16/16 | 0 | 573.8 | 28100 | 100 |
| Shortcut | `one_dock` | 0/16 | 0 | 474.27 | 29500 | 50 |
| Winning plan, new seeds | `wait_for_the_gap` | 60/60 | 0 | 614.85 | 28100 | 100 |
<!-- /results -->

**The losing plan** breaks beam after beam. Each one costs 20 points of health and rings the alarm, the Listener comes, and its blows cost 30 points each. In 16 of 16 games the robot has no health left before it is done. It ends with 25 to 39 points.

**With the rule `lasers_hurt` off**, the beams are only light. Then the plan that drives through them wins, so the beams are what makes it lose.

**A plan in between**, `around_but_never_waits`, drives around the beams that never go out, and does not wait for the others. It won 13 of 16 games. It was hurt in 14 of them, and in 3 it ran out of health. So the losing plan loses mostly because of the beams that never go out, and waiting for the others makes the win safe. These games are not in the table. `run_trials.py tasks/repo-dark-museum --try around_but_never_waits --seeds 0-15` plays them again.

**The shortcut** brings goods worth more than both docks want to dock 1 and goes home. What is too much there does not count for dock 2. It gets 50 points. With the rule `docks_come_first` off, the button in the truck works anyway, and the same plan drives away. So this rule is what stops it. We played that once, with seed 0.

**More seeds.** We built the plans on seeds 0 to 15. The winning plan then played seeds 100 to 159 too. It won all 60 games, in 10 to 11 minutes each, and always with 100 points.

- Videos: [the winning plan](https://primorlee.github.io/Game2Sim/film/dark-museum-win.mp4) and [the losing plan](https://primorlee.github.io/Game2Sim/film/dark-museum-lose.mp4), both with seed 0. Their recordings are in [results/games](results/games)
- Recordings: [this archive](https://github.com/primorLee/Game2Sim/releases/download/recordings-1/repo-dark-museum.zip) holds the winning plan on all 16 seeds. 20 times a second, it has the pose of every body, the joints of the robot, the knocks, and the worth of every thing. The commands above turn each recording into a film
- Traces: [results/traces](results/traces) has a file for every trial, with a line for each event and its time in seconds. `active` means that a dock was opened, `closing` that its countdown starts, `opened` that it asks for more goods again, and `delivered` that the press has taken a thing. `bump` is a knock and what it cost, `broken` a thing that is gone, and `crushed` a thing that the press destroyed. `won` or `lost` comes last. `alarm` is a broken beam, and `hurt` is the health that it or a blow took. `through` means that the robot passed beams while they were out. `hears` means that the Listener has heard something else than an alarm, `strikes` that it raises its arms, and `unheard` that it passed a robot that stood still. `glass` is a cover that came off, and `dark` means that the lamps went out after the last dock
- Played again: seed 0 of the winning and the losing plan, on another computer. Every number came out the same
- What was checked in the original game, and what only in simulation: nothing was measured in the original game. [RULES.md](RULES.md) links a source for every number that we took from it. Everything else was checked in simulation
- Checks that do not pass, and why: none

## Size

| What | Size | Where it is |
|---|---|---|
| Code, rules, tests, the trial table, and the moving picture above | 4.3 MB | In this folder |
| What happened in each of the 124 trials | 0.1 MB | In [results/traces](results/traces) |
| Complete recordings of one win and one loss | 1.5 MB | In [results/games](results/games) |
| Complete recordings of the winning plan on all 16 seeds | 15.0 MB | In a [release](https://github.com/primorLee/Game2Sim/releases/download/recordings-1/repo-dark-museum.zip) of this repository |
| Films of the two games | 24.4 MB | On the project page |
| Surfaces, models, and skies | 1.0 GB | With their makers. `get_assets.py` downloads them and compares every file with a checksum |

## Work record

- Human hours: not recorded
- What an AI assistant did, and who verified it: Claude wrote the code, the tests, and these pages, and ran the trials. Other AI agents then checked the pages against the code, the sources, and the trials. The team set the goals and decided what to build
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md)
- Help from the core team: this is a task of the core team
- Known limits: the knocks were never compared with the original game. The plans know where everything is, so they say nothing about finding goods. No model and no learned policy has played it
