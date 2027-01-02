# Job Simulator: Classic Breakfast, with a UR5e

A UR5e arm with a Robotiq 2F-85 gripper at a kitchen counter cooks the first order of the Gourmet Chef job in Job Simulator: it pulls the order ticket, turns on the grill, takes a strip of bacon and an egg out of a drawer, fries them, puts them on the plate, and rings the bell. It wins when the order is served, and the score of the game is the number of green rows on the instruction board, 0 to 4. What makes it hard is the handling of many small, different things by contact alone: a thin strip, an egg that must crack when it is dropped but not when it is set down, a drawer, a dial, a ticket, and a bell button that only rises once cooked food lies on the plate.

## Task

- Task ID: `job-simulator-breakfast-ur5e`, the same level as [`job-simulator-breakfast`](../job-simulator-breakfast) with another robot
- Proposal: [#169](https://github.com/primorLee/Game2Sim/issues/169)
- Authors, three at most, and what each one did: pentium3. I am responsible for design, implementation, experiments and verification, with AI assistance for research, code and testing.
- Others who helped: none
- Ability: Basic manipulation
- Decision being tested: none, because working slowly is enough
- Length: the winning plan reaches 7 scored sub-goals in every trial (ticket pulled, grill on, bacon cooked, egg cooked, bacon on the plate, egg on the plate, order served). Besides grasping and placing, it uses three kinds of action: pulling (the ticket and the drawer), turning (the dial), and pressing (the bell). It also drops the egg so that it cracks
- Changes to the rules of the game: see [RULES.md](RULES.md). The main ones: the cold shelf is a drawer, the egg cracks when it hits something at 1 m/s or faster (our choice, the game gives no number), and a time limit of 180 s of our own ends a trial, because the game has no clock. All times of the game are multiplied by the measured time factor of this robot, 1.05. The scene, the rules, the seeds, and the plans are those of [`job-simulator-breakfast`](../job-simulator-breakfast)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and NumPy 2.4.6 on Python 3.11 or later, see `env/requirements.txt`. The trials run on one CPU core, about 4 s of wall time for the 62 s of a winning trial. Videos need a graphics card or OSMesa for rendering, Pillow, and ffmpeg
- Robot: one Universal Robots UR5e with a Robotiq 2F-85 gripper, fixed to the counter where the Panda of the first folder stands, models from MuJoCo Menagerie ([UR5e](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/universal_robots_ur5e), [2F-85](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/robotiq_2f85)). The catalog suggests a wheeled base. In the game the player mostly stands at one place with the stations to the left and right, so a fixed arm with every station in reach is the simplest robot that does the work. The gripper squeezes with 70 N, within the 20 to 235 N of the data sheet, and closes at 10 cm/s, within its 2 to 15 cm/s, see `env/arm.py`
- The other robots that play this level: a Franka Emika Panda with the Franka Hand (gripper), in [`job-simulator-breakfast`](../job-simulator-breakfast), and a Kinova Gen3 with an Allegro Hand (dexterous hand), in [`job-simulator-breakfast-gen3`](../job-simulator-breakfast-gen3)
- What the policy sees: two cameras of the scene, `player` where the player's head would be, behind the robot and looking down at the counter, and `wrist` on the body of the gripper, looking down between the fingers. A policy renders them with `mujoco.Renderer` at the size and rate it wants. The videos use 1280 × 720 and 352 × 198 at 25 frames per second. It also sees the joint angles and the opening of the fingers, and what the game shows: the rows of the instruction board (ticket, grill, bacon, egg: done or not) and whether the bell is up, from `k.screen()`. Not the positions of the food, not whether it is cooked, not whether the grip holds. The cameras see the drawn shapes of `env/look.py`, which touch nothing: the boxes that touch are hidden in geom group 3, the one cameras leave out, and the food looks raw, cooked, or burnt as the rules say once `look.show` is called, as `env/film.py` does
- Renderer: the renderer of MuJoCo 4.2.0 (`mujoco.Renderer`, OpenGL), for the cameras of the policy and for the videos alike, live while a trial runs or from a recording. It draws the shapes of `env/look.py` with the Poly Haven textures of ASSETS.md
- What the policy controls: joint targets for the six joints in rad and the gripper from 0 (closed) to 255 (8.5 cm open), 50 times per second. The plans use skills built on this (straight moves of the hand with the fingers down, close, open), which read the true state of the scene
- Start and seeds: a seed moves the plate by up to 2 cm, the ticket printer by up to 2 cm, and the bacon and the egg in the drawer by up to 0.8 cm across and 1.5 cm along it. Seeds 0 to 15 are reported in the table. Seeds 20 to 35 were used for building: the time factor and the time limit were measured on them
- Your own policy: a function of the kitchen `k` that yields once per control tick, after it has set the targets with `k.arm.command(q, grip)`, like the plans in `policies/plans.py`. It may read `k.arm.q()`, `k.arm.finger_gap()`, `k.screen()`, and the two cameras, as a player would. `run_trials.py tasks/job-simulator-breakfast-ur5e --try <its name>` plays a function of `policies/plans.py` and leaves the table alone
- What is simplified:
  - The food is rigid. The bacon does not bend, and the egg is an ellipsoid until it cracks. Then the rules put a flat fried egg where it hit, and the whole egg disappears with its shell. The game drops two loose halves of the shell, which count for nothing. Here there are none. Nothing spills or splashes
  - Cooking is a timer of the rules on the hot grill, not heat. The colours of the food and the glow of the grill are only drawn, from the state of the rules
  - The egg stands in a cup of eight small blocks, so that it does not roll away. The drawer, the ticket, and the dial run on their joints without touching the cabinet or the counter
  - The bell is hidden below the counter and rises on a position actuator when the rules say so. Its button is a spring. The ticket cannot be torn off, it only slides out of its slot
  - The arm is fixed and cannot tip. The finger pads keep the friction of the Menagerie model, 0.6 and 0.7, which takes the place of the food's 1.0. The controllers carry the weight of the arm, and the servos of the arm are twice as stiff as in the model, see `env/arm.py`

## Run it

```bash
pip install -r tasks/job-simulator-breakfast-ur5e/env/requirements.txt  # MuJoCo and NumPy, in a new environment
python tasks/job-simulator-breakfast-ur5e/env/get_assets.py             # the robot from MuJoCo Menagerie and 4 CC0 textures from Poly Haven, 47 MB
python skills/game2sim/scripts/run_trials.py tasks/job-simulator-breakfast-ur5e --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/job-simulator-breakfast-ur5e --replay
python skills/game2sim/scripts/check_task.py tasks/job-simulator-breakfast-ur5e
```

To record a trial and make a video of it, from the task folder, with `pip install pillow` and ffmpeg:

```bash
RECORDINGS=recordings python ../../skills/game2sim/scripts/run_trials.py . --try win --seeds 0
MUJOCO_GL=egl python -m env.film recordings/win-0.jsonl.gz win-0.mp4
```

A recording is a gzip file of JSON lines, 25 rows per second. The first line has the outcome, the events, and the names of the columns: the joints with their place in `qpos`, the actuators of `ctrl`, and the cameras with their body, pose, and field of view. Each row has the time, `qpos` (every joint and every free body), `ctrl` (the commands to the arm, the gripper, and the bell lift), every contact with the two shapes and the normal force in N, the score, the board, the bell, whether the grill is hot, what the robot is doing, how done the food is, and what the fingers hold.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 61.6 | 4 |  |
| Shortcut | `shortcut` | 0/16 | 16 | 180 | 1 |  |
<!-- /results -->

- Video: [the winning plan](https://github.com/pentium3/Game2Sim/releases/download/job-simulator-breakfast-ur5e-v1/win-0.mp4) with seed 0, the seed of the videos of the Panda, in the release [job-simulator-breakfast-ur5e-v1](https://github.com/pentium3/Game2Sim/releases/tag/job-simulator-breakfast-ur5e-v1) of our fork, with its SHA-256 sum
- Recordings: [recordings.zip](https://github.com/pentium3/Game2Sim/releases/download/job-simulator-breakfast-ur5e-v1/recordings.zip) in the same release holds all 32 trials of the table, seeds 0 to 15 of `win` and `shortcut`, in the format described under Run it
- What was checked in the original game, and what only in simulation: nobody on the team owns the game. The rules come from one recorded playthrough and from written sources, see [RULES.md](RULES.md). Everything else was checked only in simulation
- Checks that do not pass or do not apply, and why: the second check does not apply, because a task of basic manipulation has no losing plan and no tested rule. With the rule `cooked_first` switched off, the shortcut is served after 40.6 s on seed 20, so this rule is what stops it

## Work record

- Human hours: about 12, for this folder and [`job-simulator-breakfast-gen3`](../job-simulator-breakfast-gen3) together, because both robots were added in one piece of work
- AI assistant and model, what it did, and who verified it: Claude Code 2.1.358 (Anthropic) with the model Claude Opus 5.5 (`claude-opus-5-5`); a few of its helper agents ran on Claude Haiku 5.5. It searched the sources, measured the times in the recording, and wrote the code, the tests, and the documents. pentium3 chose the part and the simulator, agreed to this robot after the assistant proposed it, and checks the results and the videos
- Attempts that failed, and what fixed them: for the level itself, see [`job-simulator-breakfast`](../job-simulator-breakfast). With this robot: the servos of the model lagged 0.2 s behind a moving target, so the drawer stayed half open and the bacon was grasped too high, and the servos of the arm are now twice as stiff. The gripper of the model snapped shut in under 0.1 s, so the command moves at 10 cm/s. Opened all the way, the linkage of the 2F-85 pushed the drawer back in and knocked a whole egg over, so it opens only to 3 cm after the drawer, and only 2 cm wider than the food when it puts food down. When they close on the 3 cm bacon, the pads swing down to 17 mm below the point between them, so that point stays 19 mm above what the food lies on. More in NOTES.md
- Help from the core team: none
- Known limits: the same as for the Panda. The winning plan does not watch the food, so the bacon and the egg burn before they reach the plate. The game still serves burnt food, and the bacon of the recorded player burnt too. All times of the game come from one recording and are good to about 1 s. The plans read the true state of the scene, so they show that the task can be done, not how well a policy that only sees the cameras does it
