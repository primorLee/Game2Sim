# Stardew Valley: water and harvest one field before the day ends

In Stardew Valley, a day on the farm is short, and every trip to the water costs time. Here a wheeled robot with one arm works one field for one day. It waters six plots, picks three ripe parsnips, and puts them into the shipping bin. Its watering can holds water for three plots, so the robot has to decide when a trip to the pump is worth it. A high score means that it finished the field before 2 am.

## Task

- Task ID: `stardew-valley-field`
- Proposal: [primorLee/Game2Sim#30](https://github.com/primorLee/Game2Sim/issues/30)
- Authors, three at most, and what each one did: Liankang Zhou (@LiankangZhou) had the idea for the task, chose the game and the scope, decided on the robot and the look of the farm, supervised the code and the experiments, and checked the rules in the original game
- Others who helped: nobody
- Ability: Time pressure
- Decision being tested: refill the can only when it is empty, or top it up before every plot
- Length: 9 scored sub-goals (6 plots watered, 3 parsnips shipped) and 5 kinds of action (driving, pressing, watering with the held can, grasping, placing)
- Changes to the rules of the game: see [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 with Python 3.11, on a CPU. [env/requirements.txt](env/requirements.txt) has the versions. Only pictures need a graphics driver, with OpenGL 4.5
- Robot: wheeled base, gripper, 1 in total. A Franka Panda arm with its two-finger gripper, from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie), on a round base 0.50 m wide that we built. The joints have the force limits of this model, 87 and 12 Nm. Each finger grips with up to 70 N and carries a flat tip of 24 by 40 mm in place of the small original one. A parsnip weighs 0.25 kg and the can 0.93 kg. A ripe parsnip grows 11 cm deep in the soil, and it takes about 29 N to pull it out. The can is held by friction alone, and it stands in a holder on the base during the harvest
- What the policy sees: the plans read the true positions of everything. A model gets three camera pictures, the clock, the gold, the water in the can, and where the robot itself is
- What the policy controls: the plans move the base (at most 0.6 m/s and 1.2 rad/s), the seven joints of the arm, and the fingers, 100 times a second. The hand points straight down, and it leans forward only to pour. A model uses tools such as `take_can`, `water`, `pick`, and `drop`
- Start and seeds: a seed chooses which 3 of 9 plots are ripe, where and at what angle each parsnip stands, and where the pump and the bin are. Seeds 0 to 15 are reported. Seeds 100 to 115 and 200 to 215 were used for building and for the length of the day, and 400 to 415 to check this length
- Your own policy: see [below](#play-it-with-your-own-policy)
- What is simplified: the base slides on joints, so its wheels do not roll and it cannot tip. The arm carries its own weight, as the real one does. The finger tips have a friction of 1.0, which we chose. The base, the holder of the can, and the mast are our own design. Water is a cone of rays from the can, and the first surface that a ray meets gets wet. The water in the can weighs nothing, and the pump fills the can at once. Loose earth is four clods around each ripe root, which springs press on it with 20 N each, so friction holds the root. This force is our choice. A young plant is rooted, bends when it is pushed, and comes up again. Water runs off it onto its soil. The leaves of a ripe parsnip are only drawn, and the gripper holds its stem. The rest of the plots, the bin, and the fence cannot move. Trees, house, bushes, and grass are only drawn. Trees and house stand behind the fence, where the robot cannot go.

## Run it

From the root of the repository, with Python 3.11:

```bash
pip install -r tasks/stardew-valley-field/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/stardew-valley-field --try nothing
python skills/game2sim/scripts/run_trials.py tasks/stardew-valley-field --replay --seeds 0
python skills/game2sim/scripts/check_task.py tasks/stardew-valley-field
```

The second command lets the robot stand still for a day and ends with `not completed` and a score of 0. The third one plays four days again and compares them with the table.

Every day leaves its whole state in `recordings/`, 20 times a second. The [recordings of all 64 trials](https://huggingface.co/datasets/Lucas12122002/stardew-valley-field/tree/v3/recordings) in the table are on Hugging Face.

### Play it with your own policy

**A script.** Add a function to [policies/plans.py](policies/plans.py). It gets the running day as `world`, an object of the class `World` in [env/world.py](env/world.py). `world.lay` says where everything is, `world.game` keeps the rules, and skills such as `world.water(plot)` move the robot. `run_trials.py tasks/stardew-valley-field --try <its name> --seeds 0-15` plays it and leaves the table alone.

**A model.** Start the server in this folder. It needs a computer that can draw pictures:

```bash
python -m env.server --seed 0 --port 8770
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

`answer["pictures"]` holds the whole farm, the view from the mast, and the view of the camera at the hand, as PNG in base64. The model points at a place in a picture, and a tool goes there and acts. A tool does not say whether it worked. The model has 200 calls. **The day stands still while the model thinks**, so a result says how well it plans its time, not how fast it thinks.

To show that these tools are enough, a script that points at the right places with an error of up to 2 pixels won 16 of 16 days on seeds 100 to 115 through them, and 64 of 64 on seeds 100 to 163, see [pilot/by_tools.py](pilot/by_tools.py). The script knows where to point, so this says nothing about the eyes of a model. Claude Opus 5.6 played one day, seed 200, from the pictures alone and won it after 374.9 s and 20 calls. That was one day with an earlier version of the tools, and no measurement. The first pictures take up to a minute, because the farm is built then.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 353.55 | 105 | 100 |
| Losing plan | `lose` | 0/16 | 16 | 420 | 15.31 | 71.53 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 515 | 105 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 420 | 105 | 33.33 |
<!-- /results -->

**The losing plan** does the same work with the same skills in the same order. It fills the can six times instead of twice, and the day ends before all parsnips are in the bin.

**With the rule `day_end` off**, it finishes the same field. So the time is what makes it lose.

**The shortcut** never goes to the pump. It ships all parsnips and gets the same gold as the winning plan, but every plot stays dry and the level is not completed. With the rule `can_runs_dry` off, it completes the level, so this rule is what stops it. The benchmark score counts finished plots and shows the difference.

- Videos: [a win](https://huggingface.co/datasets/Lucas12122002/stardew-valley-field/resolve/v3/win.mp4) and [a loss](https://huggingface.co/datasets/Lucas12122002/stardew-valley-field/resolve/v3/lose.mp4), both on seed 0, and [all 64 trials side by side](https://huggingface.co/datasets/Lucas12122002/stardew-valley-field/resolve/v3/all-64-trials.mp4)
- What was checked in the original game, and what only in simulation: the author checked the numbers of the rules in the original game, and [RULES.md](RULES.md) links further sources. The two plans were not compared there. Everything else was checked in simulation
- Other layouts: a scan of seeds 0 to 499 by calculation finds none in which the winning plan is too slow or the losing plan fast enough
- Time step: with 1 ms instead of 2 ms, 8 of 8 days ended the same way, see `pilot/halfstep.py`
- Checks that do not pass or do not apply, and why: none

## Work record

- Human hours: about 7, up to 1 January 2027
- What an AI assistant did, and who verified it: the code, the tests, and these pages were written and the trials were run with an AI assistant (Claude), under the supervision of Liankang Zhou, who reviewed the work and is responsible for it
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why)
- Help from the core team: none
- Known limits: one field of 9 plots and one day. No comparison of the plans in the original game, no measured result of a model or a learned policy, and no real robot
