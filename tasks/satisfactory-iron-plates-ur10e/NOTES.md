# Reproducing the iron plate trial with Universal Robots UR10e

The arm operates alone. Its gripper opens to 80 mm. The ore has a 42 mm contact width and a modeled mass of 94 g. Each finger drive is limited to 32 N. The two-pad static friction estimate with the lower of the two material coefficients (1.05 for ore, 1.65 for rubber) is 67.2 N at peak drive force, compared with 0.92 N of ore weight. This is an upper-bound engineering estimate. The contact solver can produce less force. The recordings show whether both pads actually kept contact during transport.

Run `python -m tests.check_paths` to check the planned motion on all seeds. Run `python -m tests.visibility --trace recordings/standard-win-normal-0.json.gz` for camera ray checks on the measured first carry pose. A clear ray tests geometric visibility at one instant. It cannot establish recognition accuracy.

## Design and failures

- The first workcell had one robot and two switches. With grasping and placing excluded, that left one action kind. Two contact-driven interlocks now govern feeding and startup. Repeated presses and releases of the same item cannot add credit.
- The initial stock looked too uniform. Each specimen now has a different fractured surface and oxide pattern. PhysX may reduce convex collision detail during cooking, so the visible and collision surfaces differ slightly.
- A camera running in the physics process previously replaced the active stage. Each live observation now has its own rendering process. It blocks the action loop. This is a limitation for frequent closed-loop observations.
- The UR asset trees contained unused end-effector joints. They were deactivated at the scene level to avoid conflicting with the mounted hand. The published arm geometry is unchanged.
- The task covers one production order. Belts, mine logistics, factory design and fuse recovery are outside the trial. There is no comparison to a human performance distribution. No mechanism simulates metallurgical material transformations.
- The original Panda asset disabled self-collision. All three arms now enable it. A repeat on seed 0 gave the same events but changed some poses. The final evidence uses the new recording.

## Measured checks

Each measurement below averages 16 successful runs, one per seed. Times use the simulation clock. Seed 0 and the other layouts start with both interlocks disengaged.

| Observation | Mean |
|---|---:|
| First feed latch activation from reset | 4.721 s |
| Power connection from reset | 10.433 s |
| First pickup approach to first delivery | 6.258 s |
| Interval between deliveries | 7.591 s |
| Time between button activations | 15.896 s |
| Four plates from reset | 88.963 s |
| Travel under contact when the feed latch triggers | 40.05 mm |
| Travel under contact when power connects | 40.09 mm |

The travel values are measured at the first accepted simulation step. The slider can move farther after that step. Travel under contact is measured at 240 Hz. The companion recordings sample poses at 20 Hz.
