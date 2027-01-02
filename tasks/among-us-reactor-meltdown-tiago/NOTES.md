# Notes

For the next person or assistant who works on this folder. The level itself is described in the [notes of the first folder](../among-us-reactor-meltdown/NOTES.md).

## What differs from the folder of Stretch 3

| File | What it is |
|---|---|
| `env/tiago.py` | New. Puts TIAGo and the Hey5 hand together |
| `env/arm.py` | New. Moves the arm from posture to posture, or the hand along a line |
| `env/robot.py` | The size of the robot, its skills at the wall, and how robots give way to each other |
| `env/scene.py`, `env/ship.py` | Only the lines that put the robots and their hard hats in |
| `env/eyes.py`, `env/film.py`, `env/tools.py` | TIAGo has one camera, in its head |
| `tests/test_robot.py` | New |

Everything else is the same file in both folders, above all `env/rules.py`, `env/others.py`, `env/trial.py`, and `policies/plans.py`.

## Measurements of the robot

Measured in the simulator with the model of TIAGo, unless the row says otherwise.

| Measure | Value | Compared with |
|---|---|---|
| Width of the base | 0.54 m, by [PAL](https://docs.pal-robotics.com/edge/hardware/tiago/mobile-base). The folded arm stays inside | Doors of 1.30 m, so two robots can just pass |
| Reach with the hand straight to the wall | Every height from 0.82 to 1.18 m and 0.4 m to each side, if the robot stands 0.80 m or more from the wall | It stands 0.90 m away |
| Torque at a knuckle | 0.25 Nm, our estimate from the [0.23 Nm](https://docs.pal-robotics.com/sdk/23.12/hardware/tiago/end-effector_hey5_palGripper.html) that PAL gives for the thumb and the index finger | 6 N for a button. A straight finger holds that, because the arm pushes along it |
| Speed | 0.3 m/s, set by us. The real robot can drive at 1 m/s | Stretch 3 drives at 0.3 m/s |
| Time for one task, with the arm out | Card 10 s, breaker 9 s, buttons 10 s, garbage 13 s | Stretch 3 needs 9, 10, 12, and 13 s |

## Results outside the table

The table is in the [README](README.md#results). These rounds were played on 1 January 2027 with a script outside this folder.

| Plan | Seeds | Won |
|---|---|---|
| `together`, the winning plan | 700 to 731 | 30 of 32. The two lost rounds, 707 and 708, showed a fault of the plan, and with the repair 704 to 711 are 8 of 8 |
| `apart`, the losing plan | 16 to 39 and 700 to 731 | 2 of 56, by luck |
| `always_together`, the extra test | 0 to 15 | 0 of 16, all by the meltdown |
| `alone`, the shortcut, with the rule `impostor` off | 0 to 15 | 0 of 16, all by the meltdown |
| `by_tools`, the example for a model | 0 to 15 | 16 of 16 |

All but the 8 rounds were played before that repair. It only matters when the alarm finds a robot in a door.

## Open

- The recordings of the winning plan on seeds 0 to 15 exist, and still have to be uploaded to a dataset
- A third robot of another model
- A comparison with the original game

## Failed, and why

- **The hand went under the lever** and got stuck there, because the arm moved from joint to joint without looking. Every posture in `env/arm.py` now comes from a search that also checks the way in.
- **The wrist pressed the scanner** and not the hand. The fingers now lean to the wall by 16°.
- **The forearm hid the hand from the camera** at the card, the buttons, and the levers. The hand now points to the left at these places, so the forearm comes from the right.
- **The elbow caught on the doors,** and one of 16 rounds was lost. PAL folds the arm so that it sticks out 1 cm over the base. Another way to fold it stays inside.
- **Robots touched in 14 of 48 rounds,** because TIAGo is wider than Stretch 3. A robot now brakes and turns before it meets another one.
- **The crew blocked itself at a door.** When the alarm turned the pair around, the one that follows stood in the way of the one that leads, and one of 32 rounds was lost. The follower now leaves the door. With Stretch 3, a similar rule had made things worse.
- **The pair waited for each other for ever.** The alarm found red exactly in a door, so blue thought that both had arrived, and red did not. This was in `policies/plans.py`, and both folders have the repair.
