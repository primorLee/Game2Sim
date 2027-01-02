# Six pots before opening, with the cooking rules of Mole's World

A robot has to cook six pots on three stoves before the restaurant opens, and carry each one to the serving window while it is still warm. Quick dishes go cold soon after they are done, slow dishes much later. With one pair of hands, the robot has to decide which pot cannot wait. A benchmark score of 100 means that no dish went cold.

The kitchen follows the look and the arrangement of the restaurant kitchen in the game, as a [player's video](https://www.bilibili.com/video/BV1Z5411M7YR/) shows it at 1:20: a row of red single stoves, each with a round clock, sinks in mint cabinets and blue fridges along the wall, and across the aisle a partition of wooden posts and glass, with small arches over the serving window and an arched doorway to the guests. The camera looks along the aisle from the same side, and a sign over each stove counts down. We made everything that is seen ourselves or took it from free scans, with the materials and the muted colors of a real kitchen. No file of the game is used. Sizes, distances, and what a seed changes are our own. The rules of cooking, keeping warm, and portions come from the game too, with their sources in [RULES.md](RULES.md).

## Task

- Task ID: `moles-world-kitchen-panda`
- Proposal: [primorLee/Game2Sim#76](https://github.com/primorLee/Game2Sim/issues/76)
- Authors, three at most, and what each one did: Liankang Zhou (@LiankangZhou) chose the game and the scope, decided on the look, the robots, the portions, the score, and the full round of six pots, and supervised the code and the experiments
- Others who helped: nobody
- Ability: Time pressure
- Decision being tested: carry the pot that goes cold first, or do what is nearest
- Length: 6 scored sub-goals (6 pots served) and 3 kinds of action (driving, pressing the button of a stove, and opening the sliding door of the fridge). Grasping and placing come on top and are not counted
- Changes to the rules of the game: see [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 with Python 3.11, on a CPU. [env/requirements.txt](env/requirements.txt) has the versions. Only pictures need a graphics driver, with OpenGL 4.5
- Renderer: Filament, which comes with MuJoCo 4.2.0. It draws the pictures for the model and the videos, with the same code in [env/look.py](env/look.py)
- Robot: wheeled base, gripper, 1 in total. A Franka Emika Panda arm with its own hand, from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie). The base is the one of the [Stanford TidyBot](https://github.com/google-deepmind/mujoco_menagerie) and drives in all directions. Shapes, weights, joints, and the drives of the arm are as published. Two things of the hand are not: its motor gives up to 120 N in place of 100 N, and its finger pads have the friction (0.7) and the softness of rubber pads. The camera at the wrist is added, since the published model has none. A pot weighs 0.56 kg, and the gripper holds it by friction alone
- The other robots that play this level: a Stanford TidyBot with its Kinova Gen3 arm in [moles-world-kitchen](../moles-world-kitchen) and a UR5e arm in [moles-world-kitchen-ur5e](../moles-world-kitchen-ur5e). Scene, rules, seeds, score, and plans are the same in all three
- What the policy sees: the plans read the true state of everything. A model gets three pictures, two of the kitchen and one from the camera at the wrist, the clock, the portions, what each stove shows, and where the robot itself is
- What the policy controls: the plans move the base (at most 0.6 m/s and 1.2 rad/s), the place and the angle of the gripper, and the fingers, 100 times a second. A search that starts at the last place gives the joints of the arm. A model uses tools such as `take`, `put`, and `press`
- Start and seeds: a seed chooses the dish in each of the 6 pots, which way round the kitchen is, and where the robot starts. **The 16 seeds of the table are chosen** from seeds 0 to 159, so that the order of the pots decides who wins and the clock is too short to cook one pot at a time. 45 of the 160 pass this test, and the 16 are among them. They were the first 16 to pass it in the first version of this kitchen, and were kept when the fridge and 10 s of clock were added. Seeds 200 to 359 were used for building
- Your own policy: see [below](#play-it-with-your-own-policy)
- What is simplified: the base slides on joints with a force of at most 300 N, so its wheels do not roll and it cannot tip. The arm carries its own weight, as the real one does. Cooking is a clock, without flames, heat, steam, or smell. The food is a solid part of the pot and cannot spill. The glass door of the fridge slides on a joint and moves only when the robot pulls its handle. Oven doors, the closed fridges, the knobs, the towels, and the lamps do not move. Everything that the robot can reach has a contact shape, mostly boxes. The loose things on the tables and shelves have weight and can be pushed. The tables and chairs of the guests behind the partition are only drawn. The signs over the stoves and the dishes are written over the picture

## Run it

From the root of the repository, with Python 3.11:

```bash
pip install -r tasks/moles-world-kitchen-panda/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/moles-world-kitchen-panda --try nothing
python skills/game2sim/scripts/run_trials.py tasks/moles-world-kitchen-panda --replay --seeds 3
python skills/game2sim/scripts/check_task.py tasks/moles-world-kitchen-panda
```

The second command lets the robot stand still until the restaurant opens and ends with `not completed` and a score of 0. The third one plays four rounds again and compares them with the table. A round takes about 30 s of computing.

Every round leaves its whole state in `recordings/`, 20 times a second.

### Play it with your own policy

**A script.** Add a function to [policies/plans.py](policies/plans.py). It gets the running round as `world`, an object of the class `World` in [env/world.py](env/world.py). `world.lay` says where everything is, `world.game` keeps the rules, and skills such as `world.load(pot)` and `world.serve(pot)` in [env/skills.py](env/skills.py) move the robot. `run_trials.py tasks/moles-world-kitchen-panda --try <its name> --seeds 3` plays it and leaves the table alone.

**A model.** Start the server in this folder. It needs a computer that can draw pictures:

```bash
python -m env.server --seed 3 --port 8770
```

Once it says `ready at http://127.0.0.1:8770`, let your model play from any other process:

```python
import json, urllib.request

def ask(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen("http://127.0.0.1:8770" + path, data) as answer:
        return json.load(answer)

told, tools = ask("/instructions")["instructions"], ask("/tools")
answer = ask("/call", {"name": "look", "arguments": {}})
while ask("/summary")["outcome"] == "running":
    name, arguments = your_model(told, tools, answer)
    answer = ask("/call", {"name": name, "arguments": arguments})
print(ask("/summary"))
```

`answer["pictures"]` holds `room`, a view along the aisle as in the game, `front`, the stoves from the side of the guests, and `wrist`, the view of the camera at the gripper, as PNG in base64. The model points at a place in a picture, and a tool goes there and acts:

| Tool | What it does |
|---|---|
| `look`, `wait` | Lets time pass, and takes new pictures |
| `drive_to` | Stands in front of a place |
| `take`, `put` | Lifts a pot by its handle, and sets it down |
| `press` | Pushes the button of a stove |
| `open_fridge` | Grips the handle of the glass door and slides it open |
| `open_gripper` | Lets go |

A tool measures distances in the picture, as a depth camera does, and never reads a true position. It does not say whether it worked. The model has 100 calls. **The clock stands still while the model thinks**, so a result says how well it plans its time, not how fast it thinks.

To show that these tools are enough, a script that points at the right places with an error of up to 2 pixels won 15 of 16 rounds on seeds 200 to 215 through them, see [pilot/by_tools.py](pilot/by_tools.py). The script knows where to point, so it tests the tools and not the eyes of a model. The first pictures take up to a minute, because the kitchen is built then. No model has played with this robot.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 277.94 | 115 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 262.92 | 112.44 | 83.33 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 262.92 | 115 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 141.19 | 0 | 0 |
<!-- /results -->

The game counts portions, and the benchmark score is the share of the six dishes that were served warm. The quick dishes, which go cold first, have the fewest portions, so the score counts dishes.

**The losing plan** does the same work with the same skills. It leaves the stove with the most urgent pot for later because something else is nearer, and one dish goes cold.

**With the rule `cold_dish` off**, its cold dishes count in full and it completes every round. So the cold dishes are what makes it lose.

**The shortcut** never uses a stove and gets no portions. With the rule `raw_dish` off, it completes the level, so this rule is what stops it.

- Videos: a win on seed 42, the same as in the first folder, which also has the loss. [win.mp4](https://huggingface.co/datasets/Lucas12122002/moles-world-kitchen/resolve/v2/panda/win.mp4). The [recordings](https://huggingface.co/datasets/Lucas12122002/moles-world-kitchen/tree/v2/panda/recordings) of all 64 trials are there too
- What was checked in the original game, and what only in simulation: Liankang Zhou has played Mole's World. The rule of the cold dish is based on this experience, and the guide says the same. The two plans were compared in simulation only. The numbers of the rules come from the pages in [RULES.md](RULES.md). Everything else was checked in simulation
- Other layouts: on seeds 0 to 159 the winning plan completes 159 of 160 and the losing plan 106, played with the first robot. Where the losing plan completes the round, the nearest pot was also a good choice. [pilot/scan.csv](pilot/scan.csv) has all 320 rounds, and `python -m pilot.scan` in this folder counts them
- Other ways to win: `one_by_one` cooks one pot at a time, so nothing can go cold. By calculation, the clock ends it on every seed of the table, with 38% to 89% of the portions. `slow_first` cooks the slow dishes side by side and then each quick one alone. By calculation it completes 13 of the 16 seeds. It wins by planning around the cooling, which is what the task asks for, without choosing between two cooling pots
- Checks that do not pass or do not apply, and why: none

## Work record

- Human hours: 38, of which 14 for the first version
- AI assistant and model, what it did, and who verified it: AI tools (Claude Code with Claude Opus 5.6) helped with the design, the code, the tests, the trials, and the text, under the supervision of Liankang Zhou, who made the decisions named above, verified the work, and decides what is published
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why)
- Help from the core team: none
- Known limits: one kitchen with 3 stoves and 6 pots. The losing plan takes its latest pot 1.3 to 41.4 s too late, 4.3 s in the middle, and the winning plan takes every pot at least 3.0 s before it goes cold. The sixth joint of the arm reaches its limit of 12 Nm in about 1% of the time. The sources differ on the cold dish, see [RULES.md](RULES.md#not-found-or-sources-disagree). Not tested: the two plans side by side in the original game, a learned policy, and a real robot. Models have played no round with this robot
