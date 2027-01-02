# Notes

For the next person or assistant who works on this folder.

## The brief

Written by an assistant on 1 January 2027 and posted as proposal #180. No person had answered when the task was built.

- Part: one day level on the backyard lawn. Five lanes, one attacker per lane, one kind of shooter plant that costs 100 sun.
- Winning plan: plant the lanes in the order of the threat. Losing plan: plant them in the fixed order 1 to 5. Shortcut: skip collecting sun.
- Tested rule: an attacker that reaches the house ends the level (`house_breach`).
- Left out: lawn mowers, other plants and attackers, seed packets, attackers eating plants, coins, waves.
- The proposal asked whether the raised planter as the house-end cell is acceptable. It is still open.

## Measurements of the robot

| Measure | Value | Compared with |
|---|---|---|
| One planting cycle (collect sun, pick, drive, plant) | about 45 s of simulated time | the margin of 8 to 18 s that a seed leaves the winning plan in each lane |
| Time of the winning plan | 262 s on all 16 seeds | own limit of 420 s |
| Difference of the planting times from the timing model in `env/layout.py` | below 0.4 s on seeds 0 to 15 | the margin of at least 8 s |
| Cell tolerance of the detector | 0.10 m in x and y, upright within about 18 degrees | pot of 0.11 m |
| Grip width | 80 mm open | carrier bar of 16 mm |
| Payload | Panda 3 kg | pot of 0.45 kg |
| Height of the bench and of the planters | 0.90 m | arm on a column of 0.30 m on the base |

## Done

- Rules, detectors, and the level generator with tests that need no simulator. The generator checks every seed with a timing model: the threat order has the margin in every lane, the lane order misses one lane by more than 10 s.
- Trials of 16 seeds for win, lose, lose with `house_breach` off, and shortcut. The three checks.
- The shortcut with `sun_cost` off, on seed 1: it wins, with `planted_without_sun` in the trace (`results/extra/`).
- Recordings of every seed for the winning and the losing plan, and of the shortcut and the lose plan with the rule off on seed 0. Videos of a win, a loss, and the shortcut.
- A way in for a model, `agent/tools.py`, tested by one full cycle on seed 0.

## Open

- Open the pages that RULES.md cites, or play, and check the rules marked as sourced, above all the walking time of the attacker, which comes from a community table.
- Let a model play through `agent/tools.py`, and give `pick` a grasp from the picture in place of the true pose.
- Seeds on which the threat order and the lane order agree for more lanes, and more than one attacker per lane, so that the plan has to watch the lawn during the level, not only at each choice.
- The head camera of the robot sees mostly the wall of the house when the robot works at the bench. A camera on the hand would help a model.

## Failed, and why

- The task was built in two sessions. The first one wrote the scene, rules, skills, and plans, and ran out of time before trials and pages. The second one ran the trials, wrote the tests for this task (the first ones were still those of the scaffold it was copied from), the recorder and renderer, and the pages.
- The fixed camera `player` of the scene stands behind a tree south of the lawn. The videos use a free camera of `tools/render.py` instead; the scene was not changed, so that the trials stay the same.

## Three robots

Added on 2 January 2027, when the repository came to ask for three robot models. The robot now stands in `env/robot.py`: the files of Menagerie, the mount on the base, the joints, the carrying pose, the point between the pads, the gripper commands, and the tuning of the pads. The folders of the Panda, the UR5e, and the Gen3 differ only there, in `env/assets.json`, in `task.json`, and in the pages. `diff -rq` of the folders without `downloads/` and `results/` shows nothing else.

- The carrying pose of each arm was solved by inverse kinematics for the same point of the hand as the Panda's.
- The 2F-85 of Menagerie opens to 85 mm. Its opening was measured in the simulator (pad frames 98 mm apart when open and 15 mm when closed, so 13.3 mm is subtracted).
- Each arm has a column of its own on the base, so that every point of the work lies in its reach (checked by inverse kinematics to within 1 mm): the Panda on 0.30 m, 0.15 m ahead of the middle of the base, the UR5e on 0.45 m, 0.30 m ahead of the middle of the base, and the Gen3 on 0.65 m, 0.30 m ahead of the middle of the base. This is part of the robot, not of the scene.
- Times are not scaled: all three robots use the same skills and speeds.
- Failed first: with the point of the 2F-85 in the middle of its pads, the bar sat between the upper halves of the pads, the adaptive fingers closed around it and let the pot swing loose, and the UR5e lost a pot on seed 9 (15 of 16 wins). With the point 8 mm above the finger tips, as on the Panda, both pads press flat on the bar with about 45 N, and all 16 win.
- Found in a review on 2 January 2027: a pot set into a lane without sun could not count when set into the same lane again, and a plant lifted out of its cell went on shooting. Both are fixed in `env/trial.py` and `env/rules.py`, with tests; no plan of the table lifts a plant, and the trials ended as before.
- Failed next: on the column of the Panda, 0.30 m high, the UR5e could not reach the point where a pot is carried, 1.36 m up, and missed it by about 6 cm. The arm stopped hard at its limit, the pot slipped in the 2F-85, and it was set down off the grid on 5 trials of 64. The Gen3 missed the same point by 3 to 4 cm. With the columns of `env/robot.py` every point of the work lies within 1 mm of the reach of each arm, and every trial ends with the same final event as with the Panda, though not always at the same moment: on seed 3 of the losing plan the UR5e had planted two lanes, not three, when the house was breached. The UR5e is a little slower: its planting times differ from the timing model of `env/layout.py` by up to 1.9 s, those of the Panda and the Gen3 by up to 0.4 s.
- Tried and not kept: less damping in the joint servos of the Gen3, as in `triple-town-last-piece-gen3`. Here the grip on the bar then bounced and the winning plan lost seed 0, so the Gen3 keeps the servos of Menagerie.
