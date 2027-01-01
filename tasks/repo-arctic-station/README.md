# R.E.P.O.: fill two docks past a golem

In R.E.P.O., players carry valuables out of a house and lose money for every bump. Here a wheeled robot with one arm does it in an arctic station. It has to bring goods worth $21,900 to each of two docks and drive back to its truck. One dock lies at the far end of a machine hall, and a golem of ice walks its rounds there. The robot has to cross with a loaded cart while the golem looks the other way. A score of 100 means that both docks are filled, the robot is back in the truck, and nothing got damaged.

[![The robot crosses the hall behind the golem](results/win.webp)](https://primorlee.github.io/Game2Sim/film/arctic-win.mp4)

The picture opens the film of the winning plan. The [film of the losing plan](https://primorlee.github.io/Game2Sim/film/arctic-lose.mp4) shows the same robot when it ignores the golem.

## Read it in this order

This folder is the first full task in the repository, and it follows the same [guide](../../CONTRIBUTING.md) as every other one.

1. [RULES.md](RULES.md) holds the rules, their numbers, and where each number comes from.
2. [env/haul/env.py](env/haul/env.py) runs one game. These files beside it hold its parts:
   - [places/station.py](env/haul/places/station.py) builds the station and gives the golem its round
   - [foes.py](env/haul/foes.py) holds what the golem sees, hears, and does, with the switch for the tested rule
   - [game.py](env/haul/game.py) keeps the money, the damage, and the docks, with the numbers in [rules.py](env/haul/rules.py)
   - [isaac/](env/haul/isaac) is the only part that talks to Isaac Sim
3. [policies/plans.py](policies/plans.py) holds the winning plan, the losing plan, and the shortcut. They share all skills and differ in what they do about the golem: the first hides from it, the second ignores it, and the third never enters its hall. The skills are in [player.py](env/haul/player.py) and [station_player.py](env/haul/places/station_player.py).
4. [task.json](task.json) tells the scripts which plans and seeds to play and which rule to switch off. [env/trial.py](env/trial.py) plays one trial and reports it to them.
5. [tests/](tests) checks the rules without the simulator, the recordings against the table, and the list of surfaces against the downloads. The first part needs numpy and scipy, so GitHub skips it. The reset has no test of its own, because `check_task.py` compares the starts of all trials with the same seed.
6. [results/trials.csv](results/trials.csv) has a row for every trial, and [results/games](results/games) holds two complete recordings.
7. [ASSETS.md](ASSETS.md) names the source and the license of everything that you see.

## Task

- Task ID: `repo-arctic-station`
- Proposal: none. The core team built this level before the proposal form existed
- Authors: the Game2Sim core team, see [Contact](../../README.md#contact). In your own task, name up to three people here and say what each one did, see [AUTHORSHIP.md](../../AUTHORSHIP.md)
- Others who helped: nobody outside of the team
- Ability: awareness of others. The [catalog](../../CATALOG.md) lists R.E.P.O. under careful handling, which most of its levels test. In this one the golem decides
- Decision being tested: what to do about the golem. The winning plan waits until it looks away, stays out of its sight, and hides when it has been noticed. The losing plan ignores it
- Changes to the rules of the game: the golem and the station are new, and two docks share what four share in the game. The goods are 17 kinds of its arctic map, with models of our own. Damage and quotas follow the game, see [RULES.md](RULES.md)

## Environment

- Simulator and version: Isaac Sim 5.1.0 with Isaac Lab 2.3.2, Python 3.11, and the packages in [env/requirements.txt](env/requirements.txt). A trial runs on the processor alone. Pictures and films need an NVIDIA RTX card. Our renders crashed with driver 590 and later, and 580 works
- Robot: a Franka Panda arm with its two-finger gripper on a lifting column and a round base. The base is 0.50 m wide and drives in all directions at up to 0.8 m/s
- What the policy sees: the plans read the true positions of everything, and the winning plan also knows the round of the golem in advance. A model that plays through the server gets two camera pictures, the numbers that the game shows, the position of the robot and its hand, and a map of the rooms it has been in
- What the policy controls: the plans drive the base, the lift, the arm, and the fingers, 100 times a second. A model uses tools such as `drive`, `grasp`, and `place`
- Start and seeds: the rooms and the goods are the same every time. A seed says where on its round the golem begins and how much each knock costs, up to a tenth more or less. Seeds 0 to 15 are reported, and nobody trained on any seed
- Your own policy: see [below](#play-it-with-your-own-policy)
- What is simplified: the base slides on joints, so it cannot tip or skid. Gravity does not pull on the arm, as if its motors always held it up. The pads of the fingers grip better than real rubber. The doorways have no doors. The golem cannot fall over

## Run it

Install [Isaac Lab 2.3.2 with Isaac Sim 5.1.0](https://isaac-sim.github.io/IsaacLab/v2.3.2/source/setup/installation/pip_installation.html) first. Then run `python -c "import isaacsim"` once and accept the license of Isaac Sim, or the first trial will ask for it in a log file and wait. Everything below runs with the same Python, from the root of the repository:

```bash
pip install -r tasks/repo-arctic-station/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/repo-arctic-station --try nothing
python skills/game2sim/scripts/run_trials.py tasks/repo-arctic-station --replay --only win --seeds 0
python skills/game2sim/scripts/check_task.py tasks/repo-arctic-station
```

- **The second command** lets the robot stand still for a minute of the game. Isaac Sim can take ten minutes to start for the first time, and the screen stays empty until the game is over. What the simulator says goes into `tasks/repo-arctic-station/recordings/nothing-0.log`. In the end you read `not completed` and a score of 0, which is right, because nobody played.
- **The third command** plays the winning plan once and compares it with the table. It ends with `All 1 trials came out the same.` The game lasts about 12 minutes and took us 3 minutes to compute on four processor cores.

Every game leaves a recording in `tasks/repo-arctic-station/recordings/`. These commands turn it into pictures and a film:

```bash
cd tasks/repo-arctic-station/env
python get_assets.py
python -m haul.cuts ../recordings/wait_and_cross-0 --mishaps --speed 8 --out ../recordings/cuts.json
python -m haul.show ../recordings/wait_and_cross-0 --empty --views above --out ../recordings/pictures
python -m haul.show ../recordings/wait_and_cross-0 --cuts ../recordings/cuts.json --views head wrist follow --out ../recordings/pictures
python -m haul.film ../recordings/wait_and_cross-0 --cuts ../recordings/cuts.json --pictures ../recordings/pictures --out ../recordings/film.mp4
```

- `get_assets.py` downloads 1.0 GB of surfaces, models, and skies. Without them everything is drawn in plain colors, and the game plays the same.
- `haul.show` needs the graphics card. The first of its two commands takes one picture, and the second one takes about 3,900 with each of three cameras. It skips pictures that exist, so you can start it again after an interruption, and every game needs a folder of its own.
- `haul.film` needs [ffmpeg](https://ffmpeg.org/download.html).
- To make a film without playing first, make the folder with `mkdir ../recordings`, and use `../results/games/win-0` in place of `../recordings/wait_and_cross-0`.

### Play it with your own policy

**A script.** Add a function to [policies/plans.py](policies/plans.py), such as `nothing`, which is the shortest one. It gets the running game as `env`, an object of the class `Haul` in [env/haul/env.py](env/haul/env.py):

- `env.body` moves the robot, see [body.py](env/haul/body.py)
- `env.robot` and `env.thing(row)` say where everything is
- `env.game` keeps the money, the docks, and the health

`run_trials.py tasks/repo-arctic-station --try <its name> --seeds 0-15` plays it on the seeds of the table and leaves the table alone. A game that is not over when the function returns counts as given up.

**A model.** Run `get_assets.py` first, or the model sees plain colors. Then start the server in `env/`. It needs a graphics card, because every answer comes with two pictures:

```bash
python -m haul.server --seed 0 --port 8770
```

Once it says `ready at http://127.0.0.1:8770`, let your model play from any other process:

```python
import json, urllib.request

def ask(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen("http://127.0.0.1:8770" + path, data) as answer:
        return json.load(answer)

told, tools = ask("/instructions")["instructions"], ask("/tools")
answer = ask("/start", {})
while (summary := ask("/summary"))["outcome"] == "running":
    name, arguments = your_model(told, tools, answer)
    answer = ask("/call", {"name": name, "arguments": arguments})
print(summary["outcome"], summary["score"])
```

`answer["pictures"]` holds what the cameras on the head and the wrist see, as PNG in base64. `answer["data"]` holds the numbers. The model points at places in the pictures and says what to do there. It has 400 calls, and the game goes on while it thinks, unless you add `--timing paused`.

Two other sets of tools ask for less, and the game waits for the model with both. With `--tier motions` it moves the hand by coordinates. With `--tier skills` each tool is a whole skill, such as fetching a thing, and every answer lists all goods with their rooms.

The server plays one game, saves it in `recordings/session`, and stops. Give the next game another folder with `--log`.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `wait_and_cross` | 16/16 | 0 | 700.06 | 48562.5 | 99.93 |
| Losing plan | `never_wait` | 0/16 | 0 | 195.48 | 16500 | 27.94 |
| Losing plan, tested rule off | `never_wait` | 16/16 | 0 | 581.4 | 48725 | 99.91 |
| Shortcut | `one_dock` | 0/16 | 0 | 928.95 | 44437.5 | 50 |
<!-- /results -->

**The losing plan** does the same work with the same skills as the winning one, and it ignores the golem. The golem notices it and strikes it until its health is gone. In 11 of its 16 games it has filled the near dock by then. In the film it does not even get into the hall. The golem sees it through the doorway while it loads the cart, comes out, and strikes it down.

**With the rule `golem_notices` off**, the golem walks the same round but sees and hears nothing. Then the same plan wins, so being noticed is what makes it lose.

**The shortcut** brings goods worth at least both quotas to the near dock and stays out of the hall. The second dock stays empty, so the level is not won.

- Videos: [the winning plan](https://primorlee.github.io/Game2Sim/film/arctic-win.mp4) and [the losing plan](https://primorlee.github.io/Game2Sim/film/arctic-lose.mp4), both with seed 0. Their recordings are in [results/games](results/games)
- Traces: [results/traces](results/traces) has a file for every trial, with a line for each event and its time in seconds. `active`, `closing`, and `delivered` are about a dock, and `dark` means that the lamps go out. `chases`, `strikes`, `rests`, `searches`, and `roams` say what the golem begins to do. `behind` and `passes` mean that it was near and did not notice the robot. `bump` is a knock and what it cost, and `hurt` is a blow and the health it took
- Played again: seed 0 of both plans on a computer without a graphics card. Every number came out the same
- What was checked in the original game, and what only in simulation: nothing was measured in the original game. [RULES.md](RULES.md) links a source for every number that we took from it. Everything else was checked in simulation
- Checks that do not pass, and why: none

## How this folder was handed in

You can hand in your own task the same way. First claim a part, fork the repository, and make your branch and your folder, as in [step 1 of the guide](../../CONTRIBUTING.md#1-claim-one-part-of-a-game). Then run these commands from the root of the repository, with your own ID in place of `repo-arctic-station`:

```bash
python skills/game2sim/scripts/check_task.py tasks/repo-arctic-station
git add tasks/repo-arctic-station
git commit -m "Add repo-arctic-station"
python skills/game2sim/scripts/run_trials.py tasks/repo-arctic-station
python skills/game2sim/scripts/check_task.py tasks/repo-arctic-station --write
git add tasks/repo-arctic-station
git commit -m "Add the trials of repo-arctic-station"
git push -u origin repo-arctic-station
gh pr create
```

- The first commit holds the code, because every row of the trial table names the version that played it.
- We ran the fourth command 24 times side by side, with `--part 1/24` to `--part 24/24` and three to five processor cores for each, and joined the parts with `--merge`.
- Before the fifth command, we copied one win and one loss from `recordings/` to `results/games/`.
- `gh` is the [GitHub CLI](https://cli.github.com). The website of GitHub does the same.
- The [pull request](https://github.com/primorLee/Game2Sim/pull/10) shows the form with every field filled in. Open yours as a [draft](../../CONTRIBUTING.md#4-open-a-pull-request) much earlier, as soon as your scene can be reset on another computer.

| What | Size | Where it is |
|---|---|---|
| Code, rules, tests, the trial table, and the moving picture above | 3.8 MB | In this folder |
| What happened in each of the 64 trials | 0.1 MB | In [results/traces](results/traces) |
| Complete recordings of one win and one loss | 8.0 MB | In [results/games](results/games), because each file is below 10 MB |
| Films of these two games | 57 MB | On the project page. Yours go into a [dataset](../../CONTRIBUTING.md#large-files) |
| Surfaces, models, and skies | 1.0 GB | With their makers. `get_assets.py` downloads them and compares every file with a checksum. Files that have no such home go into a dataset, too |

## Work record

- Human hours: not recorded
- What an AI assistant did, and who verified it: Claude wrote the code, the tests, and these pages, and ran the trials. The team set the goals, watched the films, and decided what to change
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md)
- Help from the core team: this is a task of the core team
- Known limits: one layout with one golem, no comparison with the original game, and no results of a model or a learned policy yet. The tools for a model push the cart at 0.55 m/s, slower than the winning plan crosses the hall. By our forecast, a cart at that speed gets through unseen only if it leaves the snow lock within the right 2 seconds of each round
