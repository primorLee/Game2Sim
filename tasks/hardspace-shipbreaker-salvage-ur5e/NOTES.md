# Notes

For the next person or assistant who works on this folder.

## The brief

Written by the assistant on 1 January 2027 and posted as proposal #178. No person had answered when the task was built.

- Part: the end of the job on one section of a ship: six loose parts to sort into the Furnace, the Processor, and the Barge within one shift.
- Winning plan: sort each part by its scanner label, the fuel tank to the Barge. Losing plan: the same, but the fuel tank by its metal into the Furnace. Shortcut: drop everything into the Processor.
- Tested rule: a volatile fuel tank explodes in the Furnace (`volatile_explodes`).
- Left out: zero gravity, the grapple, cutting, depressurisation, reactors, oxygen, debt.

## Measurements of the robot

| Measure | Value | Compared with |
|---|---|---|
| Distance from the base to a part it picks | 0.73 m (`REACH` in env/layout.py), checked for every layout by `describe()` | reach of the Panda, 0.855 m |
| Height of the work table and the machines | 0.90 m | arm on a column of 0.30 m on a base of 0.30 m |
| Depth of an intake well | 0.10 m | parts of 36 to 64 mm high |
| Grip width | 80 mm open | parts whose narrow side is 56 to 62 mm |
| Payload | Panda 3 kg | parts of 0.05 to 0.15 kg |
| Speed of the base | 0.8 m/s, 0.5 m/s² (own limits) | Ridgeback 1.1 m/s |
| One part from the table to a well | about 34 s of simulated time | the shift of 900 s |

## Done

- Rules, detectors, and layouts with tests that need no simulator. Tests with the simulator: the reset, the tools, and whole rounds.
- Trials of 16 seeds, the three checks, and new seeds 100 to 115 with the winning plan.
- Recordings of every seed for the winning plan, videos of a win, a loss, and the shortcut.

## Open

- Open the pages that RULES.md cites, or play, and check the rules marked *source*, above all what the Furnace does to a fuel tank.
- Let a model play through `agent/tools.py`, and give `pick` a grasp from the picture in place of the true pose.
- Seeds with more than one volatile part, or with parts whose material is not on the label, so that a fixed habit does not win.
- The gentler rule of the game for wrong parts in the Barge.

## Failed, and why

- The first build lost its session to a usage limit after the first trials. A second session committed the tests and tools, played the trials again where the code had changed, and wrote the pages.
- The partial results of the new seeds 100 to 115 were deleted with stale lock files of the killed run, and were played again.

## Three robots

Since 2 January 2027, CONTRIBUTING.md asks for three robot models. The robot now stands in `env/robot.py`, and three folders play the same level: the Panda (`hardspace-shipbreaker-salvage`), a Universal Robots UR5e with a Robotiq 2F-85 (`-ur5e`), and a Kinova Gen3 with 7 joints and a 2F-85 (`-gen3`). Only `env/robot.py`, `env/assets.json`, `task.json`, and the pages differ. The measurements above are those of the Panda; the UR5e reaches 0.85 m and carries 5 kg, the Gen3 reaches 0.90 m and carries 4 kg, so the parts of 0.05 to 0.15 kg and the reach of 0.73 m suit all three.

- The UR5e stands on the Panda's column of 0.30 m, 0.22 m ahead of the middle of the base and 0.15 m to its right, so that the arm leaves the view of the head camera free. Its carrying pose puts the finger point where the Panda's is, 0.53 m ahead and 1.07 m up, solved by inverse kinematics.
- The Gen3 stands on a column of 0.45 m, 0.30 m ahead and 0.15 m to the right, 15 cm higher than the Panda's, so that the wrist keeps away from its joint limits. The same carrying point, with the elbow out of the view of the head camera.
- The 2F-85 opens to 85 mm and closes on the narrow sides of the parts, 56 to 62 mm. Its finger point is taken 9 mm from the tips of the pads, as for the Panda.
- The position servos of the Gen3 in Menagerie have much damping (kv 100 and 50), and its joints trail their targets by 50 to 100 ms, so the fingers dragged what they held. `env/robot.py` lowers it to 20 and 10, with the same stiffness and torque limits, as the real arm follows its targets closely.
- Failed first: `env/robot.py` imported numpy at the top, so the tests of `check.yml`, which run without numpy, could not import `env/world.py`. numpy is now imported only where the simulator runs. All trials of the three robots were played after this change.
- All three tables have the same outcomes in every condition, with mean times within 0.3 s of each other. No time factor. Recordings and videos of the three robots were first uploaded as tag `v2` of the dataset; tag `v1` holds those of the Panda alone, from the code before the move to `env/robot.py`.
- Later on 2 January 2027 the licenses in `env/assets.json` of the UR5e and Gen3 folders were corrected (BSD-3-Clause for the arm, BSD-2-Clause for the 2F-85), which changes the code hash. Their trials were played again and came out the same to the last digit; their recordings and videos are tag `v3` of the dataset.
