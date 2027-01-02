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
| Connector | 0.86 m mast on a round foot of 0.16 m radius, lens at 0.70 m, handle with a link button on top | the hand reaches the handle from the arm on its 0.30 m column |
| Where a connector is set down | within about 1 cm of the chosen spot in the trials of seed 0 | the good spots keep a margin from the stone, so 1 cm does not change a line of sight |
| Base speed | 0.8 m/s empty, 0.5 m/s carrying (own choice) | Ridgeback 1.1 m/s |
| Gripper | 70 N limit, as the continuous force of the real hand | connector and sigil of well below 3 kg, the payload of the Panda |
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
- Winning plan on held-out seeds: not played yet.

## Failed, and why

- In the first table the winning plan completed only 8 of 16 seeds. On the way to the first connector, the base pushed the second connector over, because routes kept clear only of stone. Routes now keep a box of 0.24 m half size clear around every connector that stands on the floor (`layout.item_boxes`), and all 16 seeds complete.
- The first shortcut asked the router for a way "through the doorway", which only allowed it. On three seeds the router took the way round and the shortcut completed without touching the barrier. The shortcut now drives straight north through the doorway, where the barrier always makes it drop the connector.
- With `purple_drops_items` off, the shortcut completes on 12 of 16 seeds (played with `--try`, not in the table), each with `carried_through_barrier` in its trace. On the other four, the router finds no way from the doorway to the good spot while carrying, or back.
