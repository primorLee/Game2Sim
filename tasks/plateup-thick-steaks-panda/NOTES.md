# Notes

## Done

- Robot, skills, tests, and the results table. The kitchen, the rules, the detectors, the plans, and the look are those of the first robot.

## The robot

A Franka Panda on the wheeled base of the Stanford TidyBot. This folder is a copy of [`plateup-thick-steaks`](../plateup-thick-steaks), and its `NOTES.md` has the history of the level. What differs is in `env/arm.py`, in the files of the robot that `env/get_robot.py` downloads, and in the tests and pages that name the robot.

| Measure | Value |
|---|---|
| Push and turn of the base | at most 60 N and 20 N m, our limits |
| Grip | at most 50 N a finger, held without a gap. The manual gives 30 to 70 N |
| Fingers | 5 cm/s, the speed in the manual |
| Torque of the arm | at most 87 N m in joints 1 to 4 and 12 N m in joints 5 to 7, the limits of the published model |
| Lean of a dish in one serve | at most 0.7 degrees |
| One wash | about 26 s |

@@SEEDS@@

## Open

- Nobody sells this arm on this base. How the real parts would be bolted together is not worked out.
- The times of the thick steak rest on the wiki alone.

## Failed

- The published spring of the gripper: it holds a bar of 4 cm with about 1 N a finger. Now it is stiffer, with the same limit of force.
- Fingers slowed by damping in their joints: they sank into the handle and bounced off it twice a second, and the dish turned each time. Now the command of the gripper moves at the speed of the fingers.
