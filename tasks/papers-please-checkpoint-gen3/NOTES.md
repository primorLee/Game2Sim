# Notes

For the next person or assistant who works on this folder.

## The brief

Written by the assistant on 1 January 2027 and posted as proposal #179. No person had answered when the task was built.

- Part: one shift at the inspection booth of Papers, Please. Six entrants, one passport each, approve or deny with a rubber stamp.
- Winning plan: deny a banned nationality or a passport that expired before the calendar date, approve the rest. Losing plan: check only the nationality. Shortcut: press both stamps on every passport.
- Tested rule: expired passports are denied (`expired_denied`).
- Left out: other documents, fingerprints, searches, interrogation, the story, the family.

## Measurements of the robot

| Measure | Value | Compared with |
|---|---|---|
| Grip width | 85 mm open (Panda 80 mm) | passport 70 mm wide across the fingers, stamp handle 32 mm, tab of the stamp bar 16 mm |
| Payload | Gen3 4 kg (Panda 3 kg) | passport 0.05 kg, stamp 0.15 kg |
| Height of the passport | 10 mm | the tips of the fingers stop 2.5 mm over the desk and hold 7.5 mm of its edge |
| Drive speed along the desk | 0.8 m/s at most, 0.5 m/s^2 (own, below the Ridgeback's 1.1 m/s) | 1.13 m from the inbound to the return tray |
| One entrant from tray to tray, winning plan | about 50 s of simulated time | the shift clock of 480 s |
| Whole winning shift | about 300 to 330 s of simulated time | 480 s |

## Done

- Rules, detectors, and layouts with tests that need no simulator. Tests with the simulator: the start, and a short stretch with nothing moving.
- Trials of 16 seeds for the win, the lose, the lose with the tested rule off, and the shortcut. The three checks.
- Recording of every seed for the winning plan, videos of a win and a loss.

## Open

- Open the pages that RULES.md cites, or play, and check the rules marked *source*.
- Give `pick` a grasp from the picture in place of the true pose.
- More rules of the day and more documents (entry permits, ID cards), so that the rule that decides changes from seed to seed.

## Failed, and why

- The first session of the assistant stopped at a usage limit after the code was written and the plans had run once on one seed. A second session committed the folder, ran the table, and wrote the pages, the recorder, and the renderer for this scene (they had been copied from the kitchen task and still named its food and buttons).

- A plan that denies every entrant, and one that checks only the expiry date, completed the shift: each seed has only one or two valid (or banned) entrants, and the first two citations are warnings. An independent review found it on 2 January 2027. The rule `day_costs` (the wages must cover 30 credits of rent, food, and heat, as in the game) closes it; all trials of the three robots were played again after this change.

## Three robots

Since 2 January 2027, CONTRIBUTING.md asks for three robot models. The robot now stands in `env/robot.py`, and three folders play the same level: the Panda (`papers-please-checkpoint`), a Universal Robots UR5e with a Robotiq 2F-85 (`-ur5e`), and a Kinova Gen3 with 7 joints and a 2F-85 (`-gen3`). Only `env/robot.py`, `env/assets.json`, `task.json`, and the pages differ. The measurements above are those of the Panda.

- The UR5e stands on the Panda's column of 0.30 m, 0.22 m ahead of the middle of the base and 0.15 m to its right, so that the arm leaves the view of the head camera free. Its carrying pose puts the finger point where the Panda's is, solved by inverse kinematics.
- The Gen3 stands on a column of 0.45 m, 0.30 m ahead and 0.15 m to the right, 15 cm higher than the Panda's, so that the wrist keeps away from its joint limits.
- The 2F-85 opens to 85 mm. Its finger point is taken 9 mm from the tips of the pads, as for the Panda.
- The position servos of the Gen3 in Menagerie have much damping (kv 100 and 50), and its joints trail their targets by 50 to 100 ms. `env/robot.py` lowers it to 20 and 10, with the same stiffness and torque limits, as the real arm follows its targets closely.
- `env/robot.py` imports numpy only where the simulator runs, so that the tests of `check.yml`, which run without numpy, can import `env/world.py`.
- All three tables have the same outcomes in every condition. The UR5e is about 4 s slower per shift than the Panda and the Gen3, from its carrying pose. The winning plan also completed the new seeds 100 to 115 with each robot. No time factor. Recordings and videos of the three robots were first uploaded as tag `v2` of the dataset; tag `v1` holds those of the Panda alone, from the code before the move to `env/robot.py`.
- Later on 2 January 2027 the licenses in `env/assets.json` of the UR5e and Gen3 folders were corrected (BSD-3-Clause for the arm, BSD-2-Clause for the 2F-85), which changes the code hash. Their trials were played again and came out the same to the last digit. The recordings and videos of all three robots are tag `v3` of the dataset.

## The self-check of 3 January 2027

What the [self-check](../papers-please-checkpoint/results/self-check.md) found, and what was changed for it. All trials, recordings, and videos were made again, tag `v4` of the dataset.

- The passport was a stiff block of 28 mm. Now it is a booklet of 10 mm that bends, made of five strips with sprung hinges.
- The look had no contact: glass, window bars, roof, lamp, shelf, rims of the trays, people, and the mast of the robot. Now every visible shape has contact or lies within 1 cm on one that has. The large links of the UR5e touch with their visible shells, because the capsules of Menagerie lie up to 26 mm deeper.
- The calendar stuck out of the wall like a shelf, so nobody could read it. It stands on the desk now.
- The people outside were pawns that never moved. Now they walk with motors of limited force.
- A stamp counted when any part of it touched any passport, also when nobody held it. Now it has to be held upright and pressed with 5 N.
- The stamp marks were only in the videos. Now every camera sees them from the moment of the stamp.
- The near plane of the cameras lay at 0.3 m, so the robot saw through its own arm. The camera stands at the left rear corner of the base now.
- New: the stamp bar, as in the game. Pulling it out is the third kind of action.
- 30 strips of parked passports made a trial seven times slower. The sleep of MuJoCo (`<flag sleep="enable"/>`) rests what does not move and brought it back to about one minute.
