# Notes

For the next person or assistant who works on this folder.

## The brief

Written by the assistant on 1 January 2027 and posted as proposal #181. No person had answered when the task was built.

- Part: one level of Pipe Mania. A 5 x 5 board, a fixed start and end piece, a queue of tiles that fits one route, a countdown, and the flooz.
- Winning plan: build outward from the start piece. Losing plan: the same tiles in the same order, each into the matching cell nearest the end piece. Shortcut: move the fixed end piece next to the start piece.
- Tested rule: the flooz starts by itself when the countdown ends (`flooz_countdown`).
- Left out: the large board, random pieces that do not fit, replacing a piece, cross pieces, bonus and reservoir pieces, later levels.

## Measurements of the robot

| Measure | Value | Compared with |
|---|---|---|
| One tile from the rack into its socket | about 15 to 18 s (8 tiles and the valve in 159 to 164 s, 10 in 178 to 182 s) | 20 s per piece of the flooz, 25 s countdown |
| Where a tile must rest | within 15 mm of the socket's centre, turned by less than 20° | 80 mm between sockets, tiles of 54 mm |
| Grip width | 80 mm open, 70 mm when it lets go | tile of 54 mm |
| Payload | Panda 3 kg | tile of 0.06 kg |
| Height of a carried tile over the bench | 0.12 m | start and end piece, tiles of 24 mm |
| Drive limits of the base | 0.8 m/s, 0.5 m/s², 0.8 rad/s | Ridgeback 1.1 m/s, 2 rad/s |

## Done

- Rules, detectors, and layouts with tests that need no simulator, including the plans by the rules alone on 40 seeds. Tests with the simulator: the start repeats, and nothing moves or scores before the flooz starts.
- Trials of 16 seeds and the three checks.
- Recordings of every seed for the winning and the losing plan, videos of a win, a loss, and the shortcut.

## Open

- Open the pages that RULES.md cites, or play, and check the rules marked *source*.
- Let a model play through `agent/tools.py`.
- Queues with pieces that do not fit the route, so that the robot also has to choose where to put a spare piece, and cross pieces.
- Trials with an error in where the plan aims. (The winning plan has been played on new seeds 16 to 31.)

## Failed, and why

- Found in a review on 2 January 2027: with `no_turning` off, a turned tile set onto a taken cell stopped the rules with a TypeError. Fixed in `env/rules.py`, with a test. Not fixed: a piece pushed along the board without a grasp is not detected.

- A first session of the assistant stopped at a usage limit after the code and one recording. A second session filled in task.json, the tests, and the pages, and played the trials. No code of env/ or policies/ was changed between the two sessions other than a comment.
- The first test of the losing plan by the rules alone laid all tiles at once, before the flooz started, and so the losing plan won there. The test now lets 10 s pass per tile, as the robot needs about 15 s.

## Three robots

Added on 2 January 2027, when the repository came to ask for three robot models. The robot now stands in `env/robot.py`: the files of Menagerie, the mount on the base, the joints, the carrying pose, the point between the pads, the gripper commands, and the tuning of the pads. The folders of the Panda, the UR5e, and the Gen3 differ only there, in `env/assets.json`, in `task.json`, and in the pages. `diff -rq` of the folders without `downloads/` and `results/` shows nothing else. With the robot moved into `env/robot.py`, the Panda repeats the trials of the first version with every number the same.

- The carrying pose of each arm was solved by inverse kinematics for the same point of the hand as the Panda's.
- The 2F-85 of Menagerie opens to 85 mm. Its opening was measured in the simulator (pad frames 98 mm apart when open and 15 mm when closed, so 13.3 mm is subtracted). The point between its pads is 8 mm above the finger tips, as on the Panda.
- Each arm has a column of its own on the base: the Panda and the UR5e on 0.30 m, 0.15 m ahead of the middle of the base, and the Gen3 on 0.50 m, 0.37 m ahead of the middle of the base. This is part of the robot, not of the scene.
- Times are not scaled: all three robots use the same skills and speeds.
