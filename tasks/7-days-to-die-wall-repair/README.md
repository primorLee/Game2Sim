# 7 Days to Die: fetch wood and repair the wall before the Blood Moon horde arrives

In 7 Days to Die, a horde attacks the base of the player in the night of every seventh day, and the evening before it is the last time to mend the walls. Here a wheeled robot with one arm works through that evening in the closed yard of a boarded-up house. Six blocks of the wooden wall have holes. The robot lifts panels of planks from a chest into a rack on its base, sets one in front of each hole, takes a hammer from its holder, and drives the panel flat against the wall, where two sprung clips hold it. A repair needs wood, and every way back to the chest costs time, so the robot has to decide how much wood to load at once. A high score means that the wall was whole before 22:00.

## Task

- Task ID: `7-days-to-die-wall-repair`
- Proposal: https://github.com/primorLee/Game2Sim/issues/77
- Authors, three at most, and what each one did: Liankang Zhou (@LiankangZhou) chose the game, the part, and the decision, decided on the robot and the look of the yard, and supervised the code and the experiments
- Others who helped: nobody
- Ability: Time pressure
- Decision being tested: load the wood for all six blocks at once, or go back to the store for one panel before every block
- Length: 6 scored sub-goals (6 blocks made whole) and 5 kinds of action (driving, grasping, placing on the robot, setting a panel at the wall, striking with a held tool)
- Changes to the rules of the game: see [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 with Python 3.11, on a CPU. [env/requirements.txt](env/requirements.txt) has the versions. Only pictures need a graphics driver, with OpenGL 4.5, and the film also needs `imageio` and `imageio-ffmpeg`
- Robot: wheeled base, gripper, 1 in total. A Franka Panda arm with its two-finger gripper, from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie), on an Omron LD-60 mobile base with a column, as in the robot `PandaOmron` of [robosuite](https://github.com/ARISE-Initiative/robosuite). We add a rack for six panels, a holder for the hammer, and a mast with a camera. The joints have the force limits of the model. Each finger grips with up to 70 N and carries a flat tip of 24 by 40 mm in place of the small original one. A panel weighs 1.25 kg and the hammer 0.53 kg. Both are held by friction alone
- What the policy sees: the plans read the true positions of everything. A model gets three camera pictures, the clock, the points repaired, the wood on the robot, and where the robot itself is
- What the policy controls: the plans move the base (at most 0.6 m/s and 1.2 rad/s), the seven joints of the arm, and the fingers, 100 times a second. A model uses tools such as `load_wood`, `set_panel`, `take_hammer`, and `strike`
- Start and seeds: a seed chooses which 6 of the 9 blocks of the wall are damaged, whether each one lacks 250, 350, or 450 of its 500 points, where the chest with the wood stands, and where the robot starts. Seeds 0 to 15 are reported. The seed also gives each hole its shape. Seeds 100 to 115 and 200 to 215 were used for building and for the length of the evening
- Your own policy: see [below](#play-it-with-your-own-policy)
- What a repair is: under each hole is a ledge of wood with a steel plate. The robot takes a panel from its rack and sets it onto the ledge, 45 to 60 mm in front of the wall. The hammer then drives it flat against the wall, past two sprung clips. These snap down in front of its upper edge and press it against the wall. A blow counts when the head of the hammer meets a panel on a ledge at 0.4 m/s or more. The block is whole when it has its points and the panel is 1.5 mm or less from the wall. The panel then covers the hole and stays there. No rule moves, removes, or attaches anything
- What can be touched: everything that is drawn inside the yard and at its edge. The wall, the ledges and clips, the chest, the house with its porch, the sides of the yard, the barrels, the crates, the tyres, the canister, the firewood, the lanterns, the stakes, and the trunks of the near trees all have contact shapes, mostly boxes and cylinders around the drawn thing ([env/solids.py](env/solids.py), written from the drawn yard by `pilot/solids.py`, and a test compares the two). The flames of the fire and the ferns outside the yard have none
- What is simplified: the base moves on planar joints, so its wheels do not roll and it cannot tip. It slides up to 0.5 m sideways at the wall and the store, which a real LD-60 with its two driven wheels cannot do. The arm carries its own weight, as the real one does. The finger tips have a friction of 1.0, which we chose. The rack, the holder, the mast, and the ledges with their clips are our own design. In the game the player strikes the face of the block, and the wood goes from the backpack into the block by itself. During the evening the wall, the chest, and the house cannot move or break

## Run it

From the root of the repository, with Python 3.11:

```bash
pip install -r tasks/7-days-to-die-wall-repair/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/7-days-to-die-wall-repair --try nothing
python skills/game2sim/scripts/run_trials.py tasks/7-days-to-die-wall-repair --replay --seeds 0
python skills/game2sim/scripts/check_task.py tasks/7-days-to-die-wall-repair
```

The second command lets the robot stand still for an evening and ends with `not completed` and a score of 0. The third one plays four evenings again and compares them with the table.

Every evening leaves its whole state in `recordings/`, 20 times a second.

### Play it with your own policy

**A script.** Add a function to [policies/plans.py](policies/plans.py). It gets the running evening as `world`, an object of the class `World` in [env/world.py](env/world.py). `world.lay` says where everything is, `world.game` keeps the rules, and jobs such as `world.fetch(count)` and `world.repair(block)` move the robot. `world.repair` takes a panel from the robot, sets it onto the ledge, and strikes it. `run_trials.py tasks/7-days-to-die-wall-repair --try <its name> --seeds 0-15` plays it and leaves the table alone.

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

`answer["pictures"]` holds the whole yard, the view from the mast, and the view of the camera at the hand, as PNG in base64. The model points at a place in a picture, and a tool goes there and acts. A tool does not say whether it worked. The model has 200 calls. **The evening stands still while the model thinks**, so a result says how well it plans its time, not how fast it thinks.

To show that these tools are enough, a script that points at the right places with an error of up to 2 pixels played seeds 100 to 115 through them: it won 16 of 16 evenings, after 376 to 391 s of the 410 s, see [pilot/by_tools.py](pilot/by_tools.py). The script knows where to point, so this says nothing about the eyes of a model. No model has played yet.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 359.39 | 2200 | 100 |
| Losing plan | `lose` | 0/16 | 16 | 410 | 1781.25 | 81.25 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 471.67 | 2200 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 410 | 0 | 0 |
<!-- /results -->

- The horde: [env/horde.py](env/horde.py) plays on from the last state of an evening, for the videos alone. Seven zombies hit the wall, boards fall, and they walk in through the gap. It is not part of a trial and changes no score
- Videos: `python -m pilot.demo win 100` and `python -m pilot.demo lose 100` film one evening each, into `downloads/`, with the view of a player, the two cameras of the robot, the score, the plan, the seed, and the speed on the screen, and with the horde after 22:00. Seed 100: [win](https://huggingface.co/datasets/Lucas12122002/7-days-to-die-wall-repair/resolve/v1/win.mp4), [loss](https://huggingface.co/datasets/Lucas12122002/7-days-to-die-wall-repair/resolve/v1/lose.mp4)
- Recordings: [all 64 trials](https://huggingface.co/datasets/Lucas12122002/7-days-to-die-wall-repair/tree/v1/recordings), seeds 0 to 15 of each condition
- What was checked in the original game, and what only in simulation: @LiankangZhou knows from playing the game that a damaged wood block shows holes, that a destroyed one disappears as a whole, and that zombies both gather at one spot and spread out. The numbers were not checked in the game yet. They come from the wiki and from the XML files of V3.5.0 as the modding wiki shows them, see [RULES.md](RULES.md). Everything else is from the simulation
- On another computer: in a Linux container with Python 3.11 (Debian 12, without a graphics card), `.github/replay.py` played all 64 trials again, and every one ended as in the table. 43 of them gave slightly other numbers
- Checks that do not pass or do not apply, and why: all three pass

## Work record

- Human hours: 10
- What an AI assistant did, and who verified it: Claude, an AI assistant, researched the rules, wrote the code, ran the experiments, built the yard, and drafted the texts. @LiankangZhou chose the game, the part, and the decision, chose the robot base and the panels, asked for the closed yard and the horde, set the requirements for the look, and reviews the result
- Attempts that failed, and what fixed them: see the end of [NOTES.md](NOTES.md). The hammer turned in the hand until the fingers held it 50 mm behind the head and between two collars. The mast of the camera stood in the way of the arm and went behind the base. In the first version a repair used up a bundle of wood by a rule, and most of the yard was only drawn. Now the hammer drives a panel over the hole, and the yard can be touched. Some panels slid back from the wall, because the clips only lay on top of them. The clips now snap down in front. And the hand, which is wider than the head of the hammer, pushed the panel before the hammer did, until the robot stood 13 mm further back and the head got 10 mm longer
- Help from the core team: none so far
- Known limits: nobody has compared the numbers with a copy of the game. The wood for a repair is one panel for each block, and no source says how the game rounds it. The evening is 410 s long in place of 600 s.
