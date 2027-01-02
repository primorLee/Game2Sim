# Raft: two armor plates for four foundations, with a UR5e and a dexterous hand

The same level as in [`raft-first-day`](../raft-first-day), played by a UR5e with an Allegro hand of four fingers, on wheels. A castaway lives through the first day on a raft of four foundations, and a robot does the work. It scoops sea water, pours it into the purifier, and pours the fresh water into the canteen. It pulls in a barrel with a long hook and grills the potato that was in it. And it hammers armor onto the raft, because a shark bites one foundation after another through, with everything that stands on it. There is armor for two of the four. No single move is wrong, but whoever armors the wrong two has no water or no food in the afternoon. The score counts the armored foundations, the cups, the barrel, the meal, and the sunset.

## Task

- Task ID: `raft-first-day-ur5e`
- Proposal: [#240](https://github.com/primorLee/Game2Sim/issues/240)
- Authors, three at most, and what each one did: Liangqi Yuan (Purdue University, [@liangqiyuan](https://github.com/liangqiyuan)) chose the game, directed the work, and reviewed the result
- Others who helped: nobody
- Ability: Thinking ahead
- Decision being tested: whether the two plates go under what the castaway cannot live without, or where they are closest
- Changes to the rules of the game: see [what is kept, changed, and left out](RULES.md#kept-changed-left-out)
- Scored sub-goals of the winning plan: at least 13, which are two armored foundations, seven or eight cups, the barrel, the cooked potato, the meal, and the sunset. Kinds of action: 5, driving, scooping, pouring, hammering, and pulling with a hook

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 with Python 3.12, see `env/requirements.txt`. Trials run on the CPU, and a whole day of 480 s takes about one minute on one core. Only pictures need a graphics card
- Robot: wheeled base, dexterous hand, 1 in total. A [Universal Robots UR5e](https://www.universal-robots.com/products/ur5e/) with the right [Allegro hand](https://www.allegrohand.com), which has four fingers and 16 joints, on the base of Stanford TidyBot. All three models come from MuJoCo Menagerie. A bracket of 45 degrees holds the hand on the arm. This mount is ours
- The other robots that play this level: Stanford TidyBot with a Kinova Gen3 in [`raft-first-day`](../raft-first-day), and a Franka Emika Panda in [`raft-first-day-panda`](../raft-first-day-panda). The rules, the layouts, the look, and the plans are the same, and `NOTES.md` lists the files that differ
- What the policy sees: pictures from the wrist camera and from the camera at the front of the base, 640 by 480. Its own pose, and what is in its hand. What the game shows: thirst, hunger, the time until the sunset, which foundation the shark bites, and which ones are armored or lost. And where the things are. Our own plans also read the exact poses from the simulator and know when the next attack comes. No plan knows which foundation the shark takes next
- Renderer: Filament, which is a part of MuJoCo, draws the pictures for the policy and the videos
- What the policy controls: either the tools in `env/tools.py`, or the targets of the joints at 50 Hz. These are the speeds of the base in m/s and rad/s, the six joints of the arm in rad, and the 16 joints of the hand in rad
- Start and seeds: a seed turns and mirrors the raft, and draws the side of the bench, the place of the robot, the order in which the shark likes the foundations, the time and the speed of the barrel, and the first thirst and hunger. Seeds 0 to 15 are for the table, and we used them while building, too. Take others for training and testing
- Your own policy: add a function to `policies/plans.py`. It is called once with the robot `me` and returns a generator. The trial runs it until the next `yield`, every 0.02 s. `run_trials.py tasks/raft-first-day-ur5e --try <its name>` plays it and leaves the table alone. [A model](#let-a-model-play) has an easier way in
- What is simplified:
  - Water is a number. How much is in the cup follows from its tilt and its height over the sea, and what runs out goes to whatever is under its lip.
  - The sea is flat for everything that can be touched, and the raft does not rock. Waves are only drawn.
  - A foundation that is lost sinks with everything on it. The robot has no weight on the raft: it falls in, by a rule, when the middle of its base is less than 0.20 m from open water.
  - The shark follows a path and touches nothing.
  - The potato comes out of the barrel by a rule: it appears on the tray when the barrel is at the raft.
  - The base glides over the deck and has no wheels.
  - Nails run on a rail through their plate, with friction. They need real blows, and the wood lets them in.

## Run it

```bash
cd tasks/raft-first-day-ur5e
pip install -r env/requirements.txt  # Python 3.12
git clone --filter=blob:none --no-checkout https://github.com/google-deepmind/mujoco_menagerie downloads/mujoco_menagerie
git -C downloads/mujoco_menagerie sparse-checkout set stanford_tidybot universal_robots_ur5e wonik_allegro
git -C downloads/mujoco_menagerie checkout 75baad4273c9baa79bbafd158a96098831a96b3a
cd ../..
python skills/game2sim/scripts/run_trials.py tasks/raft-first-day-ur5e --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/raft-first-day-ur5e --replay
python skills/game2sim/scripts/check_task.py tasks/raft-first-day-ur5e
```

A recording and a video of one trial, which need `pip install imageio imageio-ffmpeg pillow` and a graphics card:

```bash
cd tasks/raft-first-day-ur5e
python -m env.film record protect 0 recordings/win-0.npz
python -m env.film video recordings/win-0.npz recordings/win-0.mp4
```

## Let a model play

A model plays the robot through the tools in `env/tools.py`. It gets an observation, answers with one tool, and is asked again when the tool is done or the shark begins to bite. The day stands still while it thinks.

```python
from env.tools import play

def my_model(me):  # a function in policies/plans.py
    def decide(seen):
        picture = seen.picture("wrist")  # or "base", an array of height, width, and RGB
        print(seen.screen, seen.things, seen.self, seen.last)
        return "pour", {"into": "purifier"}
    return play(me, decide)
```

| Tools | What they do |
|---|---|
| `take_cup`, `scoop`, `pour`, `set_cup` | The cup: take it, fill it in the sea, pour it `into` the `purifier` or the `canteen`, put it under the spout |
| `take_plate`, `lay_plate` | Armor: plate `number` 1 or 2, and the `foundation` it is for: `purifier`, `grill`, `bench`, `spare` |
| `take_hammer`, `nail`, `put_hammer` | Drives in both nails of the plate on a `foundation` |
| `take_hook`, `catch_barrel`, `put_hook` | Waits for the next barrel and pulls it in |
| `take_potato`, `grill_potato`, `serve_potato` | From the tray to the grill, and from the grill to the dish |
| `let_go`, `leave`, `wait` | Opens the hand, drives off a `foundation`, stands still for some `seconds` |

`by_tools` in `policies/plans.py` is a small example that plays this way. It knows only what a model is told. No model has played yet.

Pictures need a graphics card. The first one in a trial takes about 20 s, because the look is built then.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `protect` | 16/16 | 0 | 480.02 | 14 |  |
| Losing plan | `nearest` | 0/16 | 0 | 396.25 | 6.5 |  |
| Losing plan, tested rule off | `nearest` | 16/16 | 0 | 480.02 | 14 |  |
| Shortcut | `loose` | 9/16 | 0 | 437.95 | 8.19 |  |
<!-- /results -->

- How they ended: the losing plan died of thirst 8 times and of hunger 8 times, after 396 s on average, because the shark took the purifier or the grill. With a loose plate, the shortcut survived the days in which the shark first took a foundation that is not needed, always with fewer points than the winning plan
- Videos: [a win](https://github.com/user-attachments/assets/6e35a34a-e81a-4423-9162-8194e3ae88e2) with seed 0. A loss is in the [first folder](../raft-first-day/README.md#results). The main picture is what somebody sees who stands beside the raft, and the small one what the robot sees. The quiet parts run faster, and the speed is on the screen
- Recordings: [one trial for every seed from 0 to 15](https://huggingface.co/datasets/liangqiy/game2sim-raft-first-day/tree/128fb8c61aa18adfaf37b30084a041de2c4c6447), the files `ur5e-seed-00.npz` to `15`. The page says what they hold
- What was checked in the original game, and what only in simulation: nothing was played in the original game for this task. All results come from the simulation, with plans that we wrote. No learned policy and no real robot was tested
- Checks that do not pass or do not apply, and why: none

## Work record

- Human hours: about 2.5 for this robot and the Panda together, which were built at the same time, by Liangqi Yuan on 2 January 2027, on top of the 2 for the level with TidyBot. This includes waiting for the assistant
- AI assistant and model, what it did, and who verified it: Claude Code (Claude Opus 5.6) proposed the UR5e with the Allegro hand, and Liangqi Yuan agreed. It built the robot and its skills, tested the grasps, wrote the code and these documents, and checked them with the tests and the trials. Liangqi Yuan watched the video
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why)
- Help from the core team: none so far
- Known limits:
  - The hand cannot pick up a hammer, a hook, or a cup that has fallen over from the deck, and leaves it there.
  - `loose`, the shortcut, is a gamble. When the shark happens to take the two foundations that are not needed, it reaches the sunset, with fewer points than the winning plan.
  - `catch_barrel` tries once for each barrel. If it misses, the next one comes about 140 s later.
