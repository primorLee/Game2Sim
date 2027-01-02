# Notes

For the next person or assistant who works on this folder.

## The brief

The proposal is [#188](https://github.com/primorLee/Game2Sim/issues/188). The impostor and the four tasks make staying together right, and the reactor makes splitting up right.

## Measurements of the robot

Measured in the simulator with the model of Stretch 3, unless the row says otherwise.

| Measure | Value | Compared with |
|---|---|---|
| Push of the arm | At most 56 N, the limit of the model | 8 N to press a scanner all the way in, 6 N for a button |
| Reach to the side, from the middle of the base to the finger tips | 0.42 to 0.93 m | The robot stands 0.80 m from the wall |
| Height of the gripper | 0.11 to 1.20 m | Buttons at 0.82, 1.00, and 1.18 m, scanners and card at 1.00 m, levers at 1.05 m |
| Size with the arm folded | 0.33 m by 0.40 m. The farthest point is 0.28 m from the middle of the base | Doors of 1.30 m, so two robots can just pass |
| Speed | 0.3 m/s, set by us. The model allows 0.1 m/s, and the software of the real robot 0.3 m/s | 15 m from one end of the ship to the other |
| Time for one task, with the arm out | Card 9 s, breaker 10 s, buttons 12 s, garbage 13 s, in the recordings of seed 0 | 75 s until the meltdown |

Grip and lifting were not measured, because nothing is grasped.

## Done

- The rules and their tests, the scene with its look, the four plans, the extra test, and the way in for a model
- Recordings, and two videos of the finished scene
- Setup on a new computer, tried in a fresh copy with the commands of `task.json`

## Results outside the table

The table is in the [README](README.md#results). These rounds were played on 1 January 2027 with a script outside this folder, to see whether the result holds on other seeds and for other plans.

| Plan | Seeds | Won |
|---|---|---|
| `together`, the winning plan | 700 to 731 | 32 of 32 |
| `apart`, the losing plan | 700 to 731 | 0 of 32 |
| `apart`, the losing plan | 600 to 639 | 1 of 40, by luck |
| `always_together`, the extra test | 0 to 15 | 0 of 16, all by the meltdown |
| `alone`, the shortcut, with the rule `impostor` off | 0 to 15 | 0 of 16, all by the meltdown |
| `by_tools`, the example for a model | 0 to 15 | 16 of 16 |

In 48 rounds of the winning plan, the slowest took 220 s, the reactor was saved within 57 s of the 75 s, and robots touched each other in 3 rounds.

## Open

- The recordings of the winning plan on seeds 0 to 15 exist, and still have to be uploaded to a dataset
- A comparison with the original game
- The factor of 2.5 between the times of the game and ours is a guess

## Failed, and why

- **The crew predicts each other.** In the first version, the losing plan sent both robots to the scanner that they expected the other one to leave. It won 2 of 16 rounds by luck of timing. Now it works alone instead.
- **The breaker fell by itself** after 18 s and gave away a task, because friction alone did not hold it. The levers now have no weight. `tests/test_reset.py` checks that nothing scores while the crew stands still.
- **Levers jammed** when the fingers pressed straight down. They now follow the arc of the lever.
- **Buttons were missed by a few centimeters.** The robot now corrects its place along the wall before it puts the arm out.
- **Witnesses by accident.** Without walls between the rooms, somebody in the mess hall could see the whole aisle, and the losing plan won now and then. Rooms with doors fixed most of it.
- **The impostor changed its mind** between two victims and caught neither. It now stays with one for a while. We compared 3, 6, and 10 s on seeds 600 to 639, and the losing plan won 4, 1, and 2 of 40 rounds.
- **The impostor could not catch anybody who walks.** It follows about 1.1 m behind, and the limit was 0.95 m. It is 1.2 m now.
- **Robots blocked each other at doors,** and one round took 262 s. Green and yellow now leave the doors to the crew and stand aside. Letting the follower back up made it worse: 7 touches in 24 rounds instead of none.
- **With the impostor rule off,** the impostor stood beside its victim and blocked the way to the reactor. It now goes away when nothing happens.
- **Furniture** stopped a robot, because it only kept away from walls. Now it keeps away from both.
- **The pair waited for each other for ever,** if the alarm found red exactly in a door. Blue thought that both had arrived, and red did not. We found this with TIAGo, and repaired it in both folders before the final table.
