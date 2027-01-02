# Player guide

One action program controls two moving arms with parallel grippers. Play once with a pair of Franka Pandas, once with a pair of KUKA iiwa 14s, once with a pair of Kinova Gen3s. Each file here is a raw reset camera grid for the named pair. Top row is left mast and left wrist, bottom row is right mast and right wrist. All three pairs get the same reset. Score 0/100, 0/5 loaded, pass star 0/1, time left 105.00 simulation seconds. The clock pauses while you write code.

Move all five loose items from a room to the truck by the deadline. Clear the marked boundary, set the loads completely inside the green receiving areas and let go. An item needs deck support, no robot contact and 0.250 seconds still. Each valid item earns 20 points, lost if it stops qualifying. All five must qualify at once for the pass star. All trips, manipulation and waits take time. Motion is physical. The robots, loads and environment can collide. A command can fail to move the intended object. Direct robot-to-robot contact stops the drives and opens both grippers for the rest of the round.

World metres, +y toward truck. At reset the two bases are at x −0.76 and +0.76, y −2.7673. Source and receiving tops z 0.535. Wide scoring area x ±0.418, y 2.90 to 3.44. Narrow area x ±0.168, y 1.497 to 2.719. The marked positions used by the motion tools are below. Cabinet size 0.772 by 0.282 plus lifting tabs, mass 2.45 kg. Cartons 0.216 by 0.162 plus tab, 0.48 kg each.

| load | reset x,y | marked x,y |
|---|---|---|
| Cabinet | −0.0080, −2.7673 | 0.0078, 3.1855 |
| L1 | −0.1925, −3.1860 | −0.0102, 2.4902 |
| L2 | −0.1654, −3.5712 | −0.0276, 1.9200 |
| R1 | 0.1913, −3.1339 | 0.0299, 2.1868 |
| R2 | 0.2045, −3.6454 | 0.0103, 1.6201 |

Return a Python function named play with one argument robot. Its return value must be robot(left=queue, right=queue) where each queue is a list or tuple of commands for that side only. No imports or state access. Both independent queues begin at t=0. Within a queue one tool finishes before the next starts. Each queue can be empty or stop at any stage. The rover holds its last command afterwards. Each queue accepts up to 24 commands including at most five carton trips. Commands are strings or a number of seconds. Available actions and their physical start poses:

* A number from 0 to 175 waits that many seconds at the current pose.
* "carry" reaches from home for this side's cabinet grip, lifts and drives to the receiving lip y 2.950, then lowers, opens and clears the grip. Ends above the lip.
* "fold" retracts from above the lip into the travel pose.
* "L1", "L2" on the left, "R1", "R2" on the right take the rover from travel pose to that carton location, attempt pickup, transport it to its marked position, open and retract. End in travel pose.
* "slide" makes one open-hand push from above the lip toward the cabinet mark, then withdraws above the lip. Available once per rover.

You choose each queue. The motion tools supply inverse kinematics and drive control. No other plan or tool is available. State your program for each pair, or one shared program. You will receive trial feedback if a revision is needed.
