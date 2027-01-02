# PlateUp!: thick steaks for two tables, with the Franka Panda

A wheeled robot with one manipulator runs a small restaurant alone. It takes the orders of two tables of two guests, cooks four thick steaks on two hobs, washes the two dishes that are still dirty, lays each steak into a clean dish, and carries the dishes to the tables. It wins when every guest has a steak that is done as ordered. What makes it hard is a short clock: once the first dish stands on a table, this table waits 92 s for the second one, and a raw steak needs at least 96 s on the hob until it is done as ordered. Whoever cooks one steak for each table first, and serves each dish at once, has nothing ready for the partners, and the run is lost. A high score means that the robot took the orders, washed up, and served the dishes before anybody ran out of patience.

## Task

- Task ID: `plateup-thick-steaks-panda`
- Proposal: [#235](https://github.com/primorLee/Game2Sim/issues/235)
- Authors, three at most, and what each one did: Ruslan Rakhimov ([rakhimovv](https://github.com/rakhimovv)) set the goal and the limits of the task
- Others who helped: none
- Ability: Time pressure
- Decision being tested: When both hobs are free, do both steaks of one table go on, or one steak for each table?
- Length: the winning plan completes eight scored sub-goals: two orders taken, two dishes washed, and four dishes served. It uses three kinds of action: driving, pressing, and wiping. Picking things up and putting them down is not counted. The traces list the sub-goals, and the recordings name the skill and what the robot touches 20 times a second. A winning round takes 399 to 453 s of simulated time
- Changes to the rules of the game: all times are 4 times as long, two groups come at once, and nobody orders a rare steak, see [RULES.md](RULES.md#kept-changed-left-out)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.1.0 and numpy 2.4.6 on Python 3.11 or later. It needs a processor and no graphics card. One round takes about half a minute
- Robot: wheeled base, gripper, 1 in total. A Franka Panda with its own gripper, the Franka Hand, as published in [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda). It stands on the plain wheeled base of the [Stanford TidyBot](https://tidybot.cs.princeton.edu), in the place of its Kinova arm. Nobody sells this pair, and `env/arm.py` puts it together. Three things are ours. The motors of the base push with at most 60 N and turn with at most 20 N m. A camera stands on a thin mast at the back of the base. And the spring of the gripper is stiffer, because the published one holds a bar of 4 cm with about 1 N. It still presses with at most 50 N a finger, and the fingers move at 5 cm/s. The [manual of the hand](https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf), section 5.1, gives 30 to 70 N and 5 cm/s. The torque limits of the arm are those of the published model, 87 and 12 N m
- The other robots that play this evening: [Stanford TidyBot with a Kinova Gen3 arm](../plateup-thick-steaks) and [UR5e with a Robotiq 2F-85 gripper](../plateup-thick-steaks-ur5e), each in a folder of its own with the same kitchen, rules, seeds, and plans
- What the policy sees: a plan gets the running trial, here called `world`. `world.seen(table)` gives what the game shows over a table: its phase, the patience that is left from 1 to 0, and the order once it is taken. `world.done(steak)` tells how far a steak is cooked, which the game shows by its color, `world.on_hob` lists the steaks on the hobs, and `world.dirty` the dishes that are still dirty, which the game shows too. It may also read the pose and the joints of its own robot. The skills of our plans read the exact positions of steaks and dishes. A policy reads nothing else of `world`: `world.level`, `world.game`, and `world.start()` hold the orders before anybody has taken them
- What the policy controls: either whole skills, `take_order(table)`, `cook(steak)`, `plate(steak)`, `serve(steak, table)`, `take_back(steak)`, `wash(dish)`, and `wait(seconds)`, or the robot itself, `world.robot`: set its `goal` (x, y, and yaw of the base in m and rad), `speed` (m/s), `target` (seven joint angles in rad), and `grip` (0 open to 255 shut), and call `world.robot.tick()` once for every 10 ms
- Start and seeds: a seed changes the orders, the places of the two tables, which end of the counter has the steaks and which the dishes, and by about 1 cm and 6 degrees where each thing lies. Seeds 0-15 are for the table. Seeds from 5000 on were used for building. None is set aside for training
- Your own policy: see [below](#your-own-policy). The clock runs only while the policy calls `tick()` or a skill, so time to think is not counted
- What is simplified:
  - The base slides along x and y and turns, as in the published model. It cannot tip and has no rolling wheels
  - A steak is a stiff block of 11 x 6 x 3 cm and 0.21 kg. Heat is a clock that runs while the steak lies on a hob, and all that changes is the color
  - A dish has an upright handle for the gripper, which the plate of the game does not have. It can slip, tip, and fall, and so can a steak. Nothing breaks or spills
  - Dirt is a clock too: it runs while the brush, in the hand of the robot, moves over the floor of a dish in the sink, and the drawn spots vanish one by one. There is no water, and the bristles are one sprung piece
  - The guests, the counter, and the tables cannot move. The guests only sit there, and a button on each table takes the order
  - The mast of the camera is only drawn and touches nothing
  - The finished look is only drawn: everything is touched as a plain shape, and nothing touches the walls, the shelf, and the lamps. The drawn shapes differ a little from the touched ones. The counter and the tables are closed boxes down to the floor: the handles and knobs of the counter stick out of its box by up to 2 cm, its plinth stands 8 cm behind the front, and the folds of a tablecloth lie up to 2 cm inside. Random rays from outside, about 200 to 900 for each thing, seed 5000: the drawn surface lay more than 3 cm behind the touched one for 6 % of the rays at the counter, mostly at its plinth, 3 % at the tables, and at most 1.5 % at a guest. A steak is up to 5 mm shorter than its block, and more at the corners. A guest and the chair are touched as 32 round and square pieces that follow the drawing. Only the hair, the face, and the cutlery are drawn alone: the hair stands up to 7 cm outside the touched pieces, and a thumb up to 2.5 cm. The ribs of the hob leave their marks on all sides of a steak

## Run it

From the root of the repository:

```bash
cd tasks/plateup-thick-steaks-panda
pip install -r env/requirements.txt
python env/get_robot.py
cd ../..
# one round in which nobody acts: it ends "not completed", score 0, after 810 s of simulated time
python skills/game2sim/scripts/run_trials.py tasks/plateup-thick-steaks-panda --try nothing --seeds 5000
# one round of the winning plan: it ends "completed", score 100, after 452 s of simulated time
python skills/game2sim/scripts/run_trials.py tasks/plateup-thick-steaks-panda --try win --seeds 5000
# all trials of the table again, and the check of the task
python skills/game2sim/scripts/run_trials.py tasks/plateup-thick-steaks-panda --replay
python skills/game2sim/scripts/check_task.py tasks/plateup-thick-steaks-panda
```

### Your own policy

Write a function into `policies/plans.py`:

```python
def one_guest(world):
    while world.seen(0)["phase"] == "thinking":
        world.wait(0.5)
    world.take_order(0)
    wanted = world.seen(0)["waiting_for"][0]
    world.cook(0)
    while world.done(0) != wanted:
        world.wait(0.5)
    world.plate(0)
    world.serve(0, table=0)
```

Tables, steaks, and hobs count from 0. Play it from the root, as often as you like, without touching the table:

```bash
python skills/game2sim/scripts/run_trials.py tasks/plateup-thick-steaks-panda --try one_guest --seeds 5000
```

It prints how the round ended: one guest eats, the partner gets nothing, and the patience of the table runs out. While your function is in the file, `check_task.py` says that the code has changed since the trials. That is expected: do not play the table with `--again`, take the function out again.

### A model as the player

```bash
cd tasks/plateup-thick-steaks-panda
pip install -r tools/requirements.txt
python tools/play.py 5000
```

This starts a round and reads one call per line, such as `{"tool": "take_order", "table": 0}`, `{"tool": "cook", "steak": 0}`, or `{"tool": "wait", "seconds": 5}`. After every call it answers with one line of JSON: what happened in words, the time, the score, what the game shows over each table, how far each steak is cooked, which steaks are on a hob, in a dish, or eaten, which dishes are clean and which are dirty, how many hobs are free, where the robot itself is, the new events, and the path of a picture from the camera of the robot. It does not tell an order that nobody has taken or why a skill failed, and it gives no list of places. But a skill ends with the robot right in front of the thing it handled, so the pose of the robot, rounded to 1 cm, shows where that was. Neither the answers nor the help tell how long a steak cooks or how long a table waits. `{"tool": "help"}` names the goal, explains the answers, and lists the tools. With `drive`, `hand`, and `grip` a model can also move the robot itself. The skills `cook`, `plate`, `serve`, `take_back`, and `wash` find the steaks, the dishes, and the brush by their exact positions. What the hand still holds after a failed skill or a move by hand goes back to its place on the counter before the next skill.

The clock runs only while a tool works, so time to think is not counted. Steaks count from 0 and start raw on the counter. The picture comes from Filament, the renderer that also draws the videos, and needs Python 3.12 and a graphics card with Vulkan. Without them, `python -m env.tools 5000` takes the same calls and gives the same answers, but its picture comes from the older renderer of MuJoCo, needs OpenGL, and looks plainer. When the round or the input ends, the recording is in `recordings/model-5000.npz`, and `python tools/video.py model-5000 out.mp4` makes a video of it.

For whoever runs the round: the times stand in [RULES.md](RULES.md), above all that a table waits a shorter time after its first dish. Say them to the model or let it find out, and report which. Play one round at a time in a folder, because the names of the picture and of the recording stay the same.

A script that reads only these answers plays a whole round with `python tools/play_round.py 5000`: completed, 20 coins, 434 s. A model, Claude Sonnet 5.6, has played one round with each of the three robots, one call at a time, and completed all three:

| Robot | Seed | Ended | Coins | Length | Calls |
|---|---|---|---|---|---|
| [Stanford TidyBot](../plateup-thick-steaks) | 5024 | completed | 20 | 405 s | 23 |
| Franka Panda | 5025 | completed | 20 | 384 s | 21 |
| [UR5e](../plateup-thick-steaks-ur5e) | 5026 | completed | 20 | 432 s | 21 |

Every player was a new one. It read this section up to here, and in it that a table waits a shorter time after its first dish, but not how long. It also had the help, the answers, and the pictures, and nothing else of the task. All three missed the names of the stages of a steak and of two phases of a table, and two of them a list of the dishes. Now the help and the answers have them. Every call and every answer of the round is in `rounds/`, and `python tools/play_round.py 5025 rounds/5025.jsonl` makes the calls again. With the code of the table it ends as recorded, to the hundredth of a second. What a player was told is our own report. Three rounds are too few to give a rate.

### Pictures and videos

Every trial writes its motion into `recordings/`. `tools/picture.py` draws one moment of it and `tools/video.py` the whole round. Nothing is played again. They need Python 3.12, a graphics card with Vulkan, and for the videos ffmpeg.

```bash
cd tasks/plateup-thick-steaks-panda
pip install -r tools/requirements.txt
python tools/picture.py win-5000 100 pictures
python tools/video.py win-5000 win.mp4
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 431.68 | 20 | 100 |
| Losing plan | `lose` | 0/16 | 16 | 320.12 | 0 | 75 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 433.05 | 20 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 496.96 | 0 | 50 |
<!-- /results -->

A winning round takes 399 to 453 s and a losing one 281 to 342 s. Every losing round ends because a table that has its first dish waits in vain for the second. Nothing was thrown, and no plan stopped. What the plans did on the seeds for building is in [NOTES.md](NOTES.md#done).

- Videos: [a win](https://huggingface.co/datasets/rusrakhimov/game2sim-plateup-thick-steaks/resolve/v2/videos/win-panda.mp4) with this robot and [a loss](https://huggingface.co/datasets/rusrakhimov/game2sim-plateup-thick-steaks/resolve/v2/videos/lose.mp4) with the TidyBot, both on seed 0
- Recordings of all 64 trials, one for every seed and condition: [recordings-panda](https://huggingface.co/datasets/rusrakhimov/game2sim-plateup-thick-steaks/tree/v2/recordings-panda)
- What was checked in the original game, and what only in simulation: the short patience after the first dish and the speed of the starter hob were measured in recordings of other players. The times of the thick steak come from the wiki alone. Nobody played this part in the original game
- Two other ways also win, and the game allows both: holding the first dish of a table back until its partner is done, and cooking ahead of the orders. They are `hold_back` and `cook_ahead` in `policies/plans.py`, and `--try hold_back` plays one. So the losing plan loses by its cooking order together with the habit of serving at once, which both plans share
- What was not tested: a learned policy, a model that moves the robot itself instead of using the skills, a real robot, and a comparison with a round in the original game
- Checks that do not pass or do not apply, and why: none, all three pass. The shortcut, raw steaks, gets 50 of 100 for the two orders it takes and the two dishes it washes

## Work record

- Human hours: not recorded
- What an AI assistant did, and who verified it: an AI assistant wrote the code, the tests, and the texts, measured in the recordings, and played the trials. Other AI assistants reviewed the rules, the detectors, and the tests in two rounds, the finished look and the videos in two more, the tools for a model in a fifth, a fresh one reviewed the whole task in a sixth, three more reviewed the washing, the other two robots, the repairs, and these pages, and one more the code of the new look of the guests and steaks. Ruslan Rakhimov reviewed sampled frames from the four videos of this task, a win with each of the three robots and a loss with the first one: all four matched their descriptions, with no obvious clipping or floating in the frames inspected
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed)
- Help from the core team: none
- Known limits: the right cooking order is the same on every seed. Seeds change the orders, the tables, and the places on the counter, and by the rules alone that gives 9 different rounds
