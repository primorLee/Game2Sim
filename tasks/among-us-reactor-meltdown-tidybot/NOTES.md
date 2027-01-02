# Notes

For the next person or assistant who works on this folder. The level itself is described in the [notes of the first folder](../among-us-reactor-meltdown/NOTES.md).

## What differs from the folder of Stretch 3

| File | What it is |
|---|---|
| `env/tidybot.py` | New. Loads TidyBot and changes how its base is driven |
| `env/arm.py` | New. Moves the arm from posture to posture, or the gripper along a line |
| `env/robot.py` | The size of the robot, its skills at the wall, and how robots give way to each other |
| `env/scene.py`, `env/ship.py` | Only the lines that put the robots and their hard hats in |
| `env/eyes.py`, `env/film.py`, `env/tools.py` | The cameras on the wrist and on the base |
| `tests/test_robot.py` | New |

Everything else is the same file in all three folders, above all `env/rules.py`, `env/others.py`, `env/trial.py`, and `policies/plans.py`.

## Measurements of the robot

Measured in the simulator with the model of TidyBot, unless the row says otherwise.

| Measure | Value | Compared with |
|---|---|---|
| Size of the base | 0.48 m by 0.48 m. The folded arm stays inside | Doors of 1.30 m, so two robots can just pass |
| Reach | Every button, lever, and scanner, if the robot stands 0.75 m from the wall. At 0.85 m it cannot reach all buttons with the gripper straight | It stands 0.75 m away |
| Speed of the arm | 1.39 rad/s for the first four joints and 1.22 rad/s for the others, the limits that we set for the Kinova Gen3 | |
| Speed of the base | 0.3 m/s, set by us | Stretch 3 drives at 0.3 m/s |
| Time for one task, with the arm out | Card 12 s, breaker 8 s, buttons 11 s, garbage 12 s | Stretch 3 needs 9, 10, 12, and 13 s |

## Results outside the table

The table is in the [README](README.md#results). These rounds were played on 1 January 2027 with a script outside this folder.

| Plan | Seeds | Won |
|---|---|---|
| `together`, the winning plan | 16 to 31 | 16 of 16 |
| `by_tools`, the example for a model | 0 to 15 | 16 of 16 |

## Open

- The recordings of the winning plan on seeds 0 to 15 exist, and still have to be uploaded to a dataset
- A comparison with the original game

## Failed, and why

- **The arm pushed its own robot away from the scanner.** The motors of the base only kept the speed at zero, so the spring of the plate moved it back by 3 cm, and 3 of 16 rounds were lost. A robot that stands still now holds its place.
- **The camera of the base saw only the floor,** because the published model tilts it down by 45°. It now looks ahead.
- **The crew was hard to tell apart from above.** TidyBot has no head for a hard hat, so the hat lies on the base, and the top plate has the same color.
