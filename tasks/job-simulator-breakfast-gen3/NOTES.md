# Notes

For the next person or assistant who works on this folder. It is the level of [job-simulator-breakfast](../job-simulator-breakfast) with a third robot. The brief of the level, its rules, and how it was built are in the [notes of that folder](../job-simulator-breakfast/NOTES.md). This page is only about the robot.

## Why this robot (2 January 2027)

On 2 January 2027 the repository began to ask for at least three robots of different models in every task ([#218](https://github.com/primorLee/Game2Sim/pull/218)). If the robots are also of different types, such as a gripper and a dexterous hand, the task can earn extra points. We chose:

- [job-simulator-breakfast-ur5e](../job-simulator-breakfast-ur5e): a Universal Robots UR5e with a Robotiq 2F-85 gripper.
- this folder: a Kinova Gen3 with a Wonik Allegro Hand, a hand with four fingers of four joints each. The Allegro Hand was first put on the Panda, but the same arm with another hand is still one model, so it moved to an arm of its own. The Gen3 is an arm of a third maker, with seven joints.

Both models are in MuJoCo Menagerie at the same commit as the Panda, under BSD licenses.

## How the hand holds

The hand pinches: the thumb on one side, the index and middle fingers on the other, the ring finger curled into the palm. `env/arm.py` solves the joints of the hand for openings of 0 to 10.4 cm between the centres of the tips, once, from the hand alone, and `Arm.command(q, grip)` takes one number from 0 to 255 as for the Franka Hand. So the plans stay those of the Panda. The tips are round, 12 mm in radius, and the joints give at most 0.7 N m. Closed with all their force, they roll over a flat strip instead of holding it. So the skill `pick` closes the hand only to 6 mm less than the food is wide, and lifts the food slowly for the first centimetre.

## Measurements of the robot

Measured with `python -m env.robot_check` in an empty scene (counter, grill plate, plate), MuJoCo 4.2.0, Menagerie commit 75baad42. The stations are those of the Panda folder, the base 7 cm further forward.

| Measure | Value | Compared with |
|---|---|---|
| Pinch | Closed to 6 mm less than the food, on fixed blocks of 30, 44, and 60 mm: index and middle 0.8 N each, thumb 3.1 to 3.4 N | Tip friction 1.0 (the Menagerie model). Safety factor against slipping 24 for the bacon, 9 for the whole egg, 11 for the fried egg |
| Reach | All 10 stations reached with the fingers down, at the point and 12 cm above it, at yaw 0, ±45°, ±90°, and 180°. Farthest: the ticket tab, 0.58 m from the base | Gen3 reach 0.90 m (data sheet). From the place of the Panda the Gen3 misses the point 10 cm above the real ticket tab, see RULES.md |
| Opening | 0 to 80 mm between the tips | Bacon 30 mm, egg 44 mm, fried egg 60 mm |
| Time for one transfer | 9.0 to 10.4 s of simulated time | 8.1 to 9.6 s with the Panda |
| Holding while carrying | The food moves 0 to 0.4 mm in the hand over a carry of about 0.5 m | Lifted 140 to 153 mm, set down within 1 mm of the target |
| Dropped egg | Hits the grill at 1.27 m/s after a fall of 8 cm | Crack speed 1.0 m/s |

## What changed against the Panda folder (2 January 2027)

- `env/arm.py`: the Gen3 with the Allegro Hand on a 12 mm adapter, the base 7 cm forward, a point `tcp` where the tips pinch, the table of pinches, the camera `wrist` on the palm, stiffer joints of the hand within 0.7 N m, stiffer contacts of the tips, controllers that carry the weight. Joints 1, 3, 5, and 7 of the Gen3 turn without end. The same functions as for the Panda.
- `env/kitchen.py`: the cabinet 8 cm wider, the bacon and the egg cup moved in the drawer, the bacon 1.5 cm thick (see RULES.md). The skills: the gentle pinch above, the ticket and the dial pinched higher so that the tips clear the printer and the knob, the dial pinched again until it stands at 70°, the drawer handle hooked with the hand turned around, the arm moved by the ready pose or by the ready pose with its last joint turned by half a turn.
- `policies/plans.py`: the bacon is picked from the drawer with the hand open 3.5 cm and slid 3 cm out from under the top of the cabinet once it is 1 cm up. The egg is picked with the hand open 5.5 cm.
- `env/rules.py`: the time factor, 1.1, measured with `python -m env.time_factor 20-35`.
- `env/look.py`: the drawn bacon as thick as the one that touches, the name of the point between the fingers.
- `env/robot_check.py`: the measurements above. `env/get_assets.py`: the two models.
- `tests/test_actions.py`: the bacon is picked from the drawer as in the plans.
- The pages that name the robot: `task.json`, README.md, RULES.md, ASSETS.md, and this one.
- Not changed: the rules, the seeds, the detectors, and the order of the plans.

## Results (2 January 2027)

- Seeds 0 to 15: `win` served 16 of 16, mean 63.8 s, score 4. `shortcut` 0 of 16, score 1, timed out at 180 s.
- Build seeds 20 to 35: `win` served 16 of 16, 63.6 to 64.3 s. Time factor 1.1 (60.1 s from the ticket to the bell, over 54.5 s).
- With `cooked_first` off, the shortcut is served after 39.5 s on seed 20.
- 37 tests pass.

## Open

- The video of seed 0 and the release `job-simulator-breakfast-gen3-v1` with the recordings.
- The human hours in the README.

## Failed, and why

- From the place of the Panda the Gen3 could not reach 10 cm above the ticket tab. A scan of the base from 4 to 10 cm forward: at 4 cm it misses by 7 mm, 6 and 8 cm reach everything, at 10 cm the dial is lost. It stands at 7 cm.
- The solver locked joints 1, 3, 5, and 7: they turn without end and have the range (0, 0) in the model, so clipping to it held them at 0. They are now clipped to nothing.
- The camera `wrist` clashed with the camera of the same name on the bracelet of the Gen3, which looks into the back of the palm. That one is renamed `bracelet`.
- The hand could not hook the drawer handle with a yaw of half a turn while the solver pulled the last joint toward the ready pose. The pull on the last joint is gone, and the mount of the hand was chosen so that the ready pose has yaw 0.
- The thumb hit the wall of the drawer and the egg cup. The cabinet is 8 cm wider, and the food lies further apart.
- Closed with all their force, the round tips touched the 1 cm bacon only at its upper edges, rolled over it, and pressed it into the floor. A close that stopped once the tips stalled came too late on the grill: hits of 15 to 22 N threw the bacon off. The hand now closes to 6 mm less than the food is wide, over 0.4 s, and waits 0.6 s.
- The far end of the bacon caught under the top lip of the cabinet and dragged the drawer. The hand lifts it 1 cm, slides it 3 cm out, then lifts it further.
- A thumb aimed 3 mm lower than the fingers, so that it would not ride up, dragged on the grill instead.
- With the bacon 1 cm thick, no setting served more than 12 of 16 winning trials. We tried a squeeze of 4 to 18 mm, the tips 1 to 3 mm above the support, the thumb 0 to 4 mm lower, tip friction 1 to 2, and slower lifting and carrying. With 1.5 cm, 16 of 16.
- The curled ring finger hit the front of the drawer when the hand picked the egg, and pushed the drawer in. Turning the hand around made the thumb hit the drawer instead. The egg cup stands 2 cm further in.
