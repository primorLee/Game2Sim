# Notes

For the next person or assistant who works on this folder.

## The brief

Written by the assistant on 1 January 2027. It is the content of the proposal issue.

- Part: the Gourmet Chef job of Job Simulator, catalog ID `job-simulator`: cook what one customer orders.
- Robot: Franka Panda on a Clearpath Ridgeback, the arm on a 0.30 m column. Simulator: MuJoCo 4.2.0, CPU. Since 2 January 2027 a UR5e and a Kinova Gen3, each with a Robotiq 2F-85, play the same level in folders of their own (`job-simulator-gourmet-chef-ur5e`, `job-simulator-gourmet-chef-gen3`), as the list of what a task needs now asks.
- Winning plan: switch the stove on, lay the patty on the griddle, stay until it is cooked, take it off, then put it, the bun, and the two toppings on the tray, and ring the bell. Losing plan: the same, but it fetches the bun and the toppings while the patty cooks, and the patty burns. Shortcut: serve the patty raw, without cooking.
- Tested rule: the patty, left on the hot griddle, burns (`food_burns`).
- Left out: pans, knobs, stacking the burger, the other foods and machines of the kitchen.

This task reuses the robot, the controller, the skills, and the recorder of our earlier task `left-4-dead-2-scavenge`, which was not submitted because another team built that part first.

## Measurements of the robot

| Measure | Value | Compared with |
|---|---|---|
| Grip: finger force × friction × fingers | Panda: the gripper squeezes with up to 70 N in all, 35 N on each finger (measured on the patty), so 35 N × 2.0 × 2 = 140 N. 2F-85 of the UR5e and the Gen3: the actuator of Menagerie, unchanged, pressed each pad on the patty with 51 N (measured with the UR5e), so 51 N × 2.0 × 2 = 204 N | the heaviest food, the patty, 0.09 kg × 9.81 = 0.9 N |
| Payload | Panda 3 kg, UR5e 5 kg, Gen3 4 kg (data sheets) | 0.09 kg |
| Reach | every target 0.73 m in front of the base centre, the hand at 0.92 to 1.09 m, and the switch of the stove 0.38 m to the side. Panda and UR5e: the arm on a 0.30 m column 0.15 m ahead of the middle of the base, 0.58 m from the targets. Gen3: on a 0.45 m column 0.30 m ahead, 0.43 m from the targets | inverse kinematics within 1 mm in position for every target, for all three. The Gen3 on the column of the Panda missed the high points over the pantry and the tray by up to 88 mm, with its wrist at its limits; on the column of 0.45 m, 0.30 m ahead, every joint keeps 0.55 rad or more from its limits |
| Grip width | Panda 80 mm, 2F-85 85 mm open | food 58 to 66 mm wide |
| Speed | 0.8 m/s, 0.8 rad/s, 0.5 m/s², 1.0 rad/s² (own limits. Ridgeback: 1.1 m/s) | pantry to pass, about 5 m, in about 10 s |
| One item | about 37 s from the pantry to the tray | the patty burns 30 s after it is cooked, so a plan that fetches even one item while it cooks loses it |

## Done

- Rules, detectors, and layouts with tests that need no simulator. Tests with the simulator: reset, pressing the stove button, the tools alone.
- Trials of 16 seeds, the three checks. New seeds 100 to 115 with the winning plan.
- Recordings of every seed for the winning and the losing plan, videos of a win, a loss, and the shortcut, in the Hugging Face dataset `HanyueShen/job-simulator-gourmet-chef`, tag `v2`. Tag `v3` has them again for the code with `env/robot.py`, and for the UR5e (`ur5e/`) and the Gen3 (`gen3/`) a video of a win and the recordings of every seed. Tag `v4` has all of them again for the code after the review of 2 January (commit `bd6a2e4`), with the same results.
- The UR5e and the Gen3 (2 January 2027): the robot moved into `env/robot.py`, with the arm attached by MjSpec instead of an `attach` element in the MJCF. Seeds 0 to 3 of the Panda replayed the same afterwards. The copies exchange only `env/robot.py`, `env/assets.json`, the id in `task.json`, and the pages. The trials of a table may name different commits: the `code` hash, not the commit, says which code played them, and it is the same for every row of a table. The robot of each folder was taken from our task `triple-town-last-piece`, with two changes: the point between the pads, and the carrying pose. All trials of the three folders were played again.

## Open

- Play the job and compare the rules marked *source* with the game. Henry Shen reviewed the task and its sources before submission, but nobody played the job for this task.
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

## The three robots

- The point that the skills aim with is 9 mm above the tips of the finger pads on all three (0.1034 m from the Panda hand, 0.1405 m from the base of the 2F-85). Our Triple Town task puts it 25 mm above the tips of the 2F-85, which here would push the tips into the counter under the lowest foods, whose tops the skills grip 16 mm down.
- The carrying pose of each robot was solved by inverse kinematics, pointing down. The Gen3 carries at the point of the Panda, 0.53 m ahead of the middle of the base and 1.07 m up. The UR5e did so too at first, and its first table passed all three checks, but `tests/test_tools.py` failed: at every place of the pantry its forearm hid all the foods in front of the base from the head camera, so a model could not have seen them. A search over carrying points, counting the pixels of each food in the segmentation of the head camera, found 0.35 m ahead and 1.15 m up, where every food shows at least 32 pixels of 320 × 180, as many as with the Panda (32 to 45), and the Gen3 15 to 23. All trials of the UR5e were played again with this pose, and the first table was dropped.
- The test of a patty held 5 mm over the hot griddle (`tests/test_reset.py`) failed with the UR5e at first: the 2F-85 holds the patty about 5 mm lower in the hand than the Panda does, so the test, which assumed the grip of the Panda, put it onto the griddle. The test now measures how the patty sits in the hand, in all three folders.
- The joint servos of the Gen3 in Menagerie are damped strongly (kv 100 and 50), so that the joints trail their targets. As in our Triple Town task, `env/robot.py` lowers this to 20 and 10.
