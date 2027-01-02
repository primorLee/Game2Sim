# Among Us: stay together for the tasks, split up for the reactor, with TIAGo

The same level as in [`among-us-reactor-meltdown`](../among-us-reactor-meltdown), played by four TIAGo robots with five fingers instead of four Stretch 3 with a gripper. Two crew robots do four ship tasks by hand, while one of two other robots is the impostor. A crew robot that is alone with the impostor is switched off, so the two stay side by side. But when the reactor alarm starts, two hand scanners have to be held at the same time, so they have to split up. They cannot talk to each other, and each one works out its part from what it sees. The score counts the four tasks and the reactor.

![TIAGo at the scanner, the buttons, the card, and the garbage lever, with the view of its camera](https://github.com/user-attachments/assets/03891916-6feb-4f78-beba-7816c4993580)

## Task

- Task ID: `among-us-reactor-meltdown-tiago`
- Proposal: [#188](https://github.com/primorLee/Game2Sim/issues/188)
- Authors, three at most, and what each one did: Liangqi Yuan (Purdue University, [@liangqiyuan](https://github.com/liangqiyuan)) chose the game, decided the design, directed the work, and reviewed the result
- Others who helped: nobody
- Ability: Cooperation
- Decision being tested: whether the two robots do the tasks side by side, or share out the rooms to save time
- Changes to the rules of the game: see [what is kept, changed, and left out](RULES.md#kept-changed-left-out)
- Scored sub-goals of the winning plan: 5, four tasks and the reactor. Kinds of action: 5, driving, sliding a card, pressing buttons, pulling a lever, and holding a scanner or a lever

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 with Python 3.12, see `env/requirements.txt`. Trials run on the CPU, and a winning one of 140 s takes about 45 s on one core. Only pictures need a graphics card
- Robot: wheeled base, dexterous hand, 4 in total. PAL Robotics TIAGo from MuJoCo Menagerie, with the five fingers of the PAL [Hey5](https://docs.pal-robotics.com/edge/hardware/end-effectors/end-effector-hey5) in place of its gripper. PAL sells this pair. `env/tiago.py` puts them together. The hand has 19 joints, which three motors move: one for the thumb, one for the index finger, and one for the other three. Red and blue are the crew, and the environment drives green and yellow
- The other robots that play this level: Hello Robot Stretch 3 in [`among-us-reactor-meltdown`](../among-us-reactor-meltdown), and Stanford TidyBot in [`among-us-reactor-meltdown-tidybot`](../among-us-reactor-meltdown-tidybot). The rules, the layouts, the two other robots, and the plans are the same, and `NOTES.md` lists the files that differ
- What the policy sees: pictures from the camera in the head of its own robot, 640 by 480. Its own pose and place. The screen of the ship, which shows the finished tasks, the countdown, and for how long one scanner has been waiting for a second user. And the map with the tasks and scanners. Our own plans also read the poses of the other robots from the simulator
- Renderer: Filament, which is a part of MuJoCo, draws the pictures for the policy and the videos
- What the policy controls: either the tools in `env/tools.py`, or the targets of the joints at 50 Hz. These are the wheels in rad/s, the torso in m, and the seven joints of the arm, the two of the head, and the 19 of the hand in rad
- Start and seeds: a seed draws the places of the tasks, the scanners, and the robots, who the impostor is, which room comes first, and when the alarm starts. Seeds 0 to 15 are for the table. While building with this robot, we also used 16 to 39 and 700 to 731. Take others for training and testing
- Your own policy: add a function to `policies/plans.py`. It is called once for red and once for blue with the robot `me`, and it returns a generator. The trial runs it until the next `yield`, every 0.02 s. `run_trials.py tasks/among-us-reactor-meltdown-tiago --try <its name>` plays it and leaves the table alone. [A model](#let-a-model-play) has an easier way in
- What is simplified:
  - Nothing is picked up. The palm presses the scanner, the index finger the buttons, and the fingers lie behind the card and around the levers. Card, levers, buttons, and scanners run on joints and cannot come off.
  - Levers and the card have no weight, so that they stay where they are.
  - The poses of all robots are exact. Our plans, the two others, and the witnesses use them.
  - Whether somebody is seen is a question of distance and walls. Where a robot looks does not count.
  - The fingers of a hand pass through each other, and the motors of the hand are strong enough to hold them straight while the arm pushes.
  - The doors have no leaves. Furniture cannot be moved.
  - Only drawn: glass, cables, mugs, papers, the hard hats, the screens, and the red light of the alarm.

## Run it

```bash
cd tasks/among-us-reactor-meltdown-tiago
pip install -r env/requirements.txt  # Python 3.12
git clone --filter=blob:none --no-checkout https://github.com/google-deepmind/mujoco_menagerie downloads/mujoco_menagerie
git -C downloads/mujoco_menagerie sparse-checkout set pal_tiago
git -C downloads/mujoco_menagerie checkout 75baad4273c9baa79bbafd158a96098831a96b3a
git clone https://github.com/pal-robotics/hey5_description downloads/hey5_description
git -C downloads/hey5_description checkout 345a28a6fe52752b4ef26f9028d7565bf015ebe3
cd ../..
python skills/game2sim/scripts/run_trials.py tasks/among-us-reactor-meltdown-tiago --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/among-us-reactor-meltdown-tiago --replay
python skills/game2sim/scripts/check_task.py tasks/among-us-reactor-meltdown-tiago
```

A recording and a video of one trial, which need `pip install imageio imageio-ffmpeg` and a graphics card:

```bash
cd tasks/among-us-reactor-meltdown-tiago
python -m env.film record together 0 recordings/win-0.npz
python -m env.film video recordings/win-0.npz recordings/win-0.mp4
```

## Let a model play

A model plays red, blue, or both through the tools in `env/tools.py`. It gets an observation, answers with one tool, and is asked again when the tool is done or the alarm starts. The clock of the ship stands still while it thinks.

```python
from env.tools import play

def my_model(me):  # a function in policies/plans.py
    def decide(seen):
        picture = seen.picture("head")  # an array of height, width, and RGB
        print(seen.screen, seen.self, seen.map, seen.last)
        return "do_task", {"task": "card"}
    return play(me, decide)
```

| Tool | What it does |
|---|---|
| `go_to` | Drives to the middle of a `place`: `reactor bay`, `mess hall`, `control room`, `power room` |
| `do_task` | Drives to a `task` and does it: `card`, `buttons`, `breaker`, `garbage` |
| `hold_scanner` | Drives to a `scanner`, `upper` or `lower`, and keeps it pressed |
| `let_go` | Folds the arm |
| `follow_partner` | Stays one meter behind the other crew robot for some `seconds` |
| `wait` | Stands still for some `seconds` |

`by_tools` in `policies/plans.py` is a small example that plays this way and wins. It knows only what a model is told. No model has played yet.

Pictures need a graphics card. The first one in a trial takes about 20 s, because the look of the ship is built then.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `together` | 16/16 | 0 | 140.23 | 5 |  |
| Losing plan | `apart` | 0/16 | 0 | 31.45 | 1.25 |  |
| Losing plan, tested rule off | `apart` | 16/16 | 0 | 121.42 | 5 |  |
| Shortcut | `alone` | 0/16 | 1 | 50.91 | 1 |  |
<!-- /results -->

- How they ended: the losing plan always lost because a robot was alone with the impostor, after 31 s on average. The shortcut ended in the same way 15 times, and once by the meltdown
- Video: [a win](https://github.com/user-attachments/assets/d991fb48-db5f-4c39-a02f-7339aed81315) with seed 0, the same seed as in the videos of [Stretch 3](../among-us-reactor-meltdown/README.md#results). The ship is seen from above, as in the game, and below it is what red and blue see. The long drives run at 4 times the speed, and the speed is on the screen
- Recordings: [one full trial of the winning plan for every seed](https://huggingface.co/datasets/liangqiy/game2sim-among-us-reactor-meltdown/tree/d92d8b2999c824bb616a993ff72844aff624b1b4), the files `tiago-seed-00.npz` to `tiago-seed-15.npz`. The page of the dataset says what is in them
- What was checked in the original game, and what only in simulation: nothing was played in the original game. All results come from the simulation, with plans that we wrote. No learned policy and no real robot was tested
- Checks that do not pass or do not apply, and why: none

## Work record

- Human hours: about 1.5 for this robot, by Liangqi Yuan on 1 January 2027, on top of the 3.5 for the level with Stretch 3. This includes waiting for the assistant
- AI assistant and model, what it did, and who verified it: Claude Code (Claude Opus 5.6) proposed TIAGo with the Hey5 hand, and Liangqi Yuan agreed. It wrote the code and these documents, searched for the arm postures, and made the video. It also checked the code, with the tests and the trials. Liangqi Yuan gave the direction, reviewed the level and its rules, and watched the video of this robot
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why)
- Help from the core team: none so far
- Known limits:
  - The losing plan can win by luck, when the innocent robot happens to walk along and sees everything. On seeds outside the table, this happened in 2 of 56 rounds, see [NOTES.md](NOTES.md#results-outside-the-table).
  - The arm takes postures that were searched once for this scene. If the height of a button or a scanner changes, they have to be searched again.
  - The impostor always sabotages the reactor, and only once.
