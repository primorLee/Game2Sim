# Notes

## Done

- Robot, skills, tests, and the results table. The kitchen, the rules, the detectors, the plans, and the look are those of the first robot.

## The robot

A UR5e with a Robotiq 2F-85 gripper on the wheeled base of the Stanford TidyBot. This folder is a copy of [`plateup-thick-steaks`](../plateup-thick-steaks), and its `NOTES.md` has the history of the level. What differs is in `env/arm.py`, in the files of the robot that `env/get_robot.py` downloads, and in the tests and pages that name the robot.

| Measure | Value |
|---|---|
| Push and turn of the base | at most 60 N and 20 N m, our limits |
| Grip | twice the published model, which holds a handle with 45 N. The manual gives 20 to 235 N |
| Fingers | 15 cm/s, the highest speed in the manual |
| Torque of the arm | at most 150 N m in the shoulder and the elbow and 28 N m in the wrist, the limits of the published model |
| Lean of a dish in one serve | at most 2.4 degrees |
| One wash | 31 to 35 s. The arm needs 1 s to come to rest after a motion |

Seeds 5000 to 5015, which are for building only, code bd7d44a. Nothing was thrown, and no plan stopped:

| Plan | Completed | Coins | Length | How it ended |
|---|---|---|---|---|
| Winning plan | 16 of 16 | 20 | 438 to 527 s | all guests served |
| Losing plan | 0 of 16 | 0 | 301 to 363 s | patience after the first dish |
| Losing plan, `delivery patience` off | 16 of 16 | 20 | 417 to 522 s | all guests served |
| Shortcut: raw steaks | 0 of 16 | 0 | 498 s | patience for the first dish |
| The order of the losing plan, both dishes of a table held back until they are done (`hold_back`) | 16 of 16 | 20 | 418 to 506 s | all guests served |
| All steaks cooked to medium before any order is taken (`cook_ahead`) | 16 of 16 | 20 | 408 to 576 s | all guests served |

## Open

- Nobody sells this arm on this base. How the real parts would be bolted together is not worked out.
- The times of the thick steak rest on the wiki alone.

## Failed

- The gripper without a limit of speed: on the TidyBot, which has the same one, it knocked a steak out of its dish. Here it closes at 15 cm/s too.
