# Notes

For the next person or assistant who works on this folder. It is the level of [job-simulator-breakfast](../job-simulator-breakfast) with a second robot. The brief of the level, its rules, and how it was built are in the [notes of that folder](../job-simulator-breakfast/NOTES.md). This page is only about the robot.

## Why this robot (2 January 2027)

On 2 January 2027 the repository began to ask for at least three robots of different models in every task ([#218](https://github.com/primorLee/Game2Sim/pull/218)). The same arm with another hand is still one model, so a Panda with another hand would not count. We chose:

- this folder: a Universal Robots UR5e with a Robotiq 2F-85. An arm of another maker, with six joints instead of seven, and a gripper of another kind: the 2F-85 closes through a linkage, so its pads swing in an arc instead of sliding straight.
- [job-simulator-breakfast-gen3](../job-simulator-breakfast-gen3): a Kinova Gen3 with an Allegro Hand, a dexterous hand, so that the robots are also of different types.

All three models are in MuJoCo Menagerie at the same commit, under open licenses. A wheeled robot was not a choice: the level stands on one counter, and the Panda folder already puts every station within reach of a fixed arm.

## Measurements of the robot

Measured with `python -m env.robot_check` in an empty scene (counter, grill plate, plate), MuJoCo 4.2.0, Menagerie commit 75baad42. The stations are those of the Panda folder.

| Measure | Value | Compared with |
|---|---|---|
| Grip | 70 N (own choice, within the 20 to 235 N of the data sheet). Measured on fixed blocks of 30, 44, and 60 mm: one pad presses 68.5, 70.6, and 77.3 N, 8.8 to 9.9 N per unit of tendon force | Pad friction 0.6 (the Menagerie model). Safety factor against slipping 428 for the bacon, 148 for the whole egg, 190 for the fried egg |
| Reach | All 10 stations reached with the fingers down, at the point and 12 cm above it, at yaw 0, ±45°, ±90°. Farthest: the ticket tab, 0.65 m from the base | UR5e reach 0.85 m (data sheet) |
| Grip width | 0 to 85 mm | Bacon 30 mm, egg 44 mm, fried egg 60 mm |
| Where the pads end | 17.1, 15.5, and 12.5 mm below the point between them, on the 30, 44, and 60 mm blocks | The hand stops 19 mm above what it picks (`CLEAR` in `env/kitchen.py`) |
| Speed of the gripper | 10 cm/s (own choice, within the 2 to 15 cm/s of the data sheet) | The Menagerie model snaps shut in under 0.1 s |
| Time for one transfer | 9.3 to 10.7 s of simulated time | 8.1 to 9.6 s with the Panda |
| Holding while carrying | The food moves 0.2 to 0.5 mm in the hand over a carry of about 0.5 m | Lifted 121 to 134 mm, set down within 1 mm of the target |
| Dropped egg | Hits the grill at 1.21 m/s after a fall of 8 cm | Crack speed 1.0 m/s |

## What changed against the Panda folder (2 January 2027)

- `env/arm.py`: the UR5e with the 2F-85 on its flange, a point `tcp` between the pads, a squeeze of 70 N, a servo of the gripper that follows its command, servos of the arm twice as stiff as in the model (with the model's own, the hand lagged 0.2 s behind a moving target), controllers that carry the weight. The same functions as for the Panda: `load`, `down`, `Arm.solve`, `Arm.line`, `Arm.command`, `Arm.finger_gap`.
- `env/kitchen.py`: the wrist camera on the body of the gripper. The gripper command moves at 10 cm/s. After the pull on the drawer the gripper opens only to 3 cm, and when it puts food down only 2 cm wider than the food. The hand stops 19 mm above what it picks.
- `env/rules.py`: the time factor, 1.05, measured with `python -m env.time_factor 20-35`.
- `env/robot_check.py`: the measurements above. `env/get_assets.py`: the two models. `env/look.py`: the name of the point between the fingers.
- The pages that name the robot: `task.json`, README.md, RULES.md, ASSETS.md, and this one.
- Not changed: the scene, the rules, the seeds, the detectors, the plans, and the tests.

## Results (2 January 2027)

- Seeds 0 to 15: `win` served 16 of 16, mean 61.6 s, score 4. `shortcut` 0 of 16, score 1, timed out at 180 s.
- Build seeds 20 to 35: `win` served 16 of 16, 61.5 to 62.1 s. Time factor 1.05 (57.3 s from the ticket to the bell, over 54.5 s).
- With `cooked_first` off, the shortcut is served after 40.6 s on seed 20.
- 37 tests pass.

## Open

- The video of seed 0 and the release `job-simulator-breakfast-ur5e-v1` with the recordings.
- The human hours in the README.

## Failed, and why

- The hand faced backward at the ready pose: the UR5e with its first joint at 0 reaches toward -x. The ready pose was solved again from a first joint at π.
- The servos of the model lagged about 0.2 s behind a moving target, so the drawer stayed open only 13.5 cm and the bacon was grasped too high. The servos of the arm are twice as stiff now.
- The 2F-85 of the model snapped shut in under 0.1 s, because the spring links drive it. The command now moves at 10 cm/s, and the servo of the gripper is stiffer.
- The squeeze was set from a guess of 20 N per unit of tendon force. Measured on fixed blocks, it is 8.8 to 9.9 N, so the tendon force is now 70 / 9.
- Opened all the way after the pull, the linkage pushed the drawer back to 14.9 cm. The gripper opens only to 3 cm there.
- A whole egg set down gently on the grill was knocked over by the pads as they opened all the way, rolled off the counter, and cracked on the floor (`tests/test_actions.py`). When it puts something down, the gripper now opens only 2 cm wider than what it holds.
