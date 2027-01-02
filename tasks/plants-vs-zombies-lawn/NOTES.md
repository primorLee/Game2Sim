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
