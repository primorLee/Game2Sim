# Notes

For the next person or assistant who works on this folder.

## The brief

Written by the assistant on 1 January 2027. It is the content of the proposal issue.

- Part: the Gourmet Chef job of Job Simulator, catalog ID `job-simulator`: cook what one customer orders.
- Robot: Franka Panda on a Clearpath Ridgeback, the arm on a 0.30 m column. Simulator: MuJoCo 4.2.0, CPU.
- Winning plan: switch the stove on, lay the patty on the griddle, stay until it is cooked, take it off, then put it, the bun, and the two toppings on the tray, and ring the bell. Losing plan: the same, but it fetches the bun and the toppings while the patty cooks, and the patty burns. Shortcut: serve the patty raw, without cooking.
- Tested rule: food left on the hot griddle burns (`food_burns`).
- Left out: pans, knobs, stacking the burger, the other foods and machines of the kitchen.

This task reuses the robot, the controller, the skills, and the recorder of our earlier task `left-4-dead-2-scavenge`, which was not submitted because another team built that part first.

## Measurements of the robot

| Measure | Value | Compared with |
|---|---|---|
| Grip: finger force × friction × fingers | 35 N × 2.0 × 2 = 140 N | the heaviest food, the patty, 0.09 kg × 9.81 = 0.9 N |
| Payload | Panda 3 kg | 0.09 kg |
| Reach | every target 0.73 m in front of the base centre, 0.58 m from the arm, the hand at 0.92 to 1.08 m. The arm sits on a 0.30 m column, so that it works at the counter height of 0.90 m | inverse kinematics below 0.3 mm for every target of seed 0, and every trial reaches all of them |
| Grip width | 80 mm open | food 58 to 66 mm wide |
| Speed | 0.8 m/s, 0.8 rad/s, 0.5 m/s², 1.0 rad/s² (own limits. Ridgeback: 1.1 m/s) | pantry to pass, about 5 m, in about 10 s |
| One item | about 37 s from the pantry to the tray | the patty burns 30 s after it is cooked, so a plan that fetches even one item while it cooks loses it |

## Done

- Rules, detectors, and layouts with tests that need no simulator. Tests with the simulator: reset, pressing the stove button, the tools alone.
- Trials of 16 seeds, the three checks. New seeds 100 to 115 with the winning plan.
- Recordings of every seed for the winning and the losing plan, videos of a win, a loss, and the shortcut, in the Hugging Face dataset `HanyueShen/job-simulator-gourmet-chef`, tag `v2`.

## Open

- Open the sources of RULES.md, which a second assistant found, or play the job, and check the rules marked *source*.
- Let a model play through `agent/tools.py`.
- More levels: two orders at once on two burners, a second customer, a pan.

## Failed, and why

- The first corner pictures had wall tiles drawn as stripes: MuJoCo lays a 2d texture through the x-y plane of a box. The walls are now turned boxes, as in our earlier task.
- The first button cap rested on the counter, so pressing it pushed into the counter. The cap now stands its travel above the collar.
- Web pages could not be opened in the session, and a research subagent was denied too. Codex, which can search the web, found the sources of RULES.md afterwards. Its first try failed because it was started outside a git folder.
- The action labels of the recording were overwritten by the waits and moves inside each skill, so a recording showed only driving, reaching, tucking, and waiting. Each skill now passes its own label down.
- The head camera on the mast saw mostly the arm. It now sits 1.42 m high and looks down over the arm.
- The first review (Codex, read only, `logs` of the session) found, with synthetic inputs to the trial callback: food held 5 mm above the hot griddle cooked, because heat needed only the height; an item that the fingers closed on again still counted on the tray, and the tray kept an item for 0.3 s after it left; the bell was judged before the clock of the step advanced; the layouts needed numpy, so the tests without the simulator failed; there was no trace of the shortcut with its rule off; and the own points were reported as the score of the game. All were fixed: heat now needs a contact with the griddle, the tray lets go at once, the clock advances first, the layouts use the standard library, the shortcut with `raw_rejected` off is in `results/extra/`, and the points are the benchmark score. Tests were added for the first three, and all trials were played again. The first trials had passed all three checks in spite of these faults.
- The second review (Codex) confirmed these fixes and found that the tools gave a model what only the detectors know: what the hand holds, what lies on the tray, the doneness of the patty, and a segmentation list of the foods in a picture. It also found simulation results labelled as results of the game. The tools now give the picture and the screen only, the segmentation is a separate privileged track, and RULES.md says "simulation". The third review found that the tools still answered at once, without moving, "the hand is empty" or "no food in reach", which a model could use to learn the grip or find food without looking. Now `pick` always moves and reports only the gap of the fingers, and the placing tools move the same way with or without food.

## Other teams

Issue #162 (KeyuZHU19, posted on 1 January 2027 while this task was built) proposes another part of the same job, `job-simulator-soupception`: a nested soup in the pot. This task is the part of the catalog, one ordinary order on the griddle.
