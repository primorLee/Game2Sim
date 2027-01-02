# Notes

For the next person or assistant who works on this folder.

## The brief

Written by an assistant on 1 January 2027 and posted as proposal #183. No person had answered when the task was built.

- Part: one connector puzzle in an original stone courtyard. One red emitter, two red receivers hidden behind a ruined block, a gate, a sigil, two connectors.
- Winning plan: set each connector down where it sees its source and its receiver, around the block. Losing plan: on the straight line from the emitter to the receiver, before the block. Shortcut: carry the connectors through the purple barrier.
- Tested rule: stone stops beams (`beams_blocked`).
- Left out: walking and jumping, aiming the link with the camera, jammers, fans, boxes, recordings, the story, all other puzzles.

## Measurements of the robot

| Measure | Value | Compared with |
|---|---|---|
| Connector | 0.86 m mast on a round foot of 0.16 m radius, lens at 0.70 m, handle with a link button on top | the hand reaches the handle from the arm on its 0.50 m column |
| Where a connector is set down | within about 1 cm of the chosen spot in the trials of seed 0 | the good spots keep a margin from the stone, so 1 cm does not change a line of sight |
| Base speed | 0.8 m/s empty, 0.5 m/s carrying (own choice) | Ridgeback 1.1 m/s |
| Gripper | the 2F-85 servo of Menagerie, about 45 N on each pad | connector and sigil of well below 4 kg, the payload of the Gen3 |
| One connector from the south half to its spot | about 40 s of simulated time | the own clock of 300 s |
| Wall time of one trial | 10 to 30 s on one CPU core | |

## Done

- Rules with tests that need no simulator, layouts for 16 seeds that the generator checks (the emitter never sees a receiver, the straight spots never see one, a good spot exists for each receiver, every leg of every plan has a route).
- Trials of the 16 seeds for all four conditions, check_task with all three checks passing.
- Recordings of every seed for the winning and the losing plan, videos of a win, a loss, and the shortcut.
- `agent/tools.py`, a tool interface for a model, and one test that links the first receiver by the tools alone.

## Open

- Open the pages that RULES.md cites, or play, and check the rules marked *source*.
- Let a model play through `agent/tools.py`. `pick` and `press_link` aim with the true pose of the item.
- A level with two colours, where `colors_match` decides, and seeds where one connector suffices.

## Failed, and why

- In the first table the winning plan completed only 8 of 16 seeds. On the way to the first connector, the base pushed the second connector over, because routes kept clear only of stone. Routes now keep a box of 0.24 m half size clear around every connector that stands on the floor (`layout.item_boxes`), and all 16 seeds complete.
- Found in a review on 2 January 2027: the barrier only opened the hand, and the dropped connector could land upright beyond it, where a plan could pick it up again. A connector held below the 3 cm of `picked_up`, or pushed, passed without any event. Now every connector that passes the plane goes back to its start, and the shortcut tries twice. The sigil also counts only while the gate is open.
- The first shortcut asked the router for a way "through the doorway", which only allowed it. On three seeds the router took the way round and the shortcut completed without touching the barrier. The shortcut now drives straight north through the doorway, where the barrier always makes it drop the connector.
- With `purple_drops_items` off, the shortcut completed on 12 of 16 seeds with the Panda (played with `--try`, not in the table, before the barrier fix of 2 January 2027, which changes nothing while the rule is off; not played with the Gen3), each with `carried_through_barrier` in its trace. On the other four, the router finds no way from the doorway to the good spot while carrying, or back.

## Three robots

Added on 2 January 2027, when the repository came to ask for three robot models. The robot now stands in `env/robot.py`: the files of Menagerie, the mount on the base, the joints, the carrying pose, the point between the pads, the gripper commands, and the tuning of the pads. The folders of the Panda, the UR5e, and the Gen3 differ only there, in `env/assets.json`, in `task.json`, and in the pages. `diff -rq` of the folders without `downloads/` and `results/` shows nothing else.

- The carrying pose of each arm was solved by inverse kinematics for the same point of the hand as the Panda's.
- The 2F-85 of Menagerie opens to 85 mm. Its opening was measured in the simulator (pad frames 98 mm apart when open and 15 mm when closed, so 13.3 mm is subtracted).
- Each arm has a column of its own on the base, so that every point of the work lies in its reach (checked by inverse kinematics to within 1 mm): the Panda on 0.30 m, 0.15 m ahead of the middle of the base, the UR5e on 0.30 m, 0.15 m ahead of the middle of the base, and the Gen3 on 0.50 m, 0.37 m ahead of the middle of the base. This is part of the robot, not of the scene.
- Times are not scaled: all three robots use the same skills and speeds.
- The 2F-85 grips the handle with the point of the hand 8 mm above its finger tips, as on the Panda, so that both pads press flat. A reach check found every point of the work within 0.2 mm of the reach of each arm. The Gen3 keeps the joint servos of Menagerie.
