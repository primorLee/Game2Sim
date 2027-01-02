# Development record

## Brief

Unpack the memo pad, folder, pencil tin, sketchbook and journal. Save the wide outline for the folder. The memo pad can use the first or second space. The folder can only use the first. First-free assigns them in arrival order. Reserve swaps the first two assignments and keeps the remaining three. [Rules and sources](RULES.md). The three independent embodiments are Franka Panda, KUKA LBR iiwa 14 and Universal Robots UR5e. They use the same frozen seeds, physical rules and scoring. This directory runs Universal Robots UR5e. A pedestal fixes the arm next to the worktop.

## Engineering checks

| Quantity | Value or test |
|---|---|
| Grip | Half gap 1–40 mm. Maximum 14 N per side, pad friction 1.5. Even the 35 mm part gives a nominal 8.1 N per side at 11 mm target. Ideal friction capacity 24 N versus 0.55 N weight, before compliance. This is a design estimate, not a measured force. |
| Loads | Each free input is 56 g. Both pads must contact during a lift. No welds. |
| Reach | Development checks covered source, destination, service switch and handle heights. The reference path goes from 26 mm pickup to 153 mm travel. Floor pickup and overhead shelves are outside this level. |
| Speed | Default Cartesian setpoint 0.31 m/s, slower approaches, 1.4 rad/s nominal joint interpolation bound before 10 ms rounding. Servo and motor limits are in [arm.py](env/arm.py). No physical hardware validation. |
| Access | 84 mm nominal row pitch for five-slot fixtures. Open fingers add 10 mm per side. Motion follows the aisle or pedestal, no turn required. |
| Timing | Mean successful trial 39.36 simulated seconds. The reference grip command takes 0.29 s including dwell. |
| Measured on all 16 wins | At 20 Hz the peak arm-joint rate was 0.876 rad/s and the maximum held centre height was 0.156 m. Every transported item had at least 29 samples with simultaneous jaw contacts above 103 mm. See [per-seed data](results/grasp_audit.csv). |
| Verification | 64/64 local replays agreed in a clean code checkout. Idle made no progress. Three additional wins on seeds 9300–9302 were checked outside the main table. |

## Failures and limits

An early carton rim caught a jaw. Widening the box prevented this. The first UR5e controller missed the sketchbook bay on seed 4209 by roughly 0.07 mm beyond the 6 mm tolerance. Both the winning and relaxed runs failed. A slower descent alone did not resolve it. The revised UR5e uses 0.15% of nominal lateral travel as feed-forward, capped at 0.30 mm. No seed exception, tolerance change or observed object coordinates. The development results were used for tuning. See the separate unseen check. A first mesh reduction split some visual seams. Welding common vertices before reduction corrected the surface. The original custom rendering path was removed. The flat outlined organizer and thick book spines are abstractions. Pages and the cardboard do not deform. Machine internals and interlocks use discrete rules. Some ornamental details have no separate collision geometry. An invalid waypoint may be unreachable. No learned policy, physical test or playthrough of the commercial game was run. A live Linux workflow is separate from the Windows checks.

## Ten review questions

1. Recognition: the authoring assistant already knew the title. Blind recognition remains unverified.
2. Complete: one proposed round from reset to the result. This does not reproduce a named retail level.
3. Coverage: the [comparison](RULES.md) counts 6, 5, 3 kept, changed and omitted elements respectively.
4. Work: the robot actuates physical controls, lifts with two contacts and releases onto a supporting surface. Depress the carton release, slide the cover away by pushing and pull the captive organizer handle.
5. Score: The visible count is the number of valid possessions out of five. Each gives 20 benchmark points. It can decrease. There is no game deadline. Removing fit permits a wrong outline but still requires a released and settled item. Fit compares nominal footprint classes against the bay size, with a separate centre tolerance. It is not a pixel-overlap test.
6. Materials: photographic diffuse surfaces on the worktop, walls and floor. Small hardware uses procedural materials.
7. Light: fixed key, fill and shadows with modest headlight fill. The renderer does not simulate full global illumination.
8. Shapes: published robot meshes, detailed props and simplified contact proxies. The flat outlined organizer and thick book spines are abstractions. Pages and the cardboard do not deform.
9. Place: A moving box beside a lamp and books opens onto a wood desk. Five footprints have different lengths and widths. The tray release is a spring key, and the small cyan handle is the physical organizer interlock.
10. Observation: [main](results/media/station.png) and [wrist](results/media/wrist.png) use the same MuJoCo cameras as the film. Text labels and the picture-in-picture layout belong only to the presentation layer.

Human review, checking the new scene against the proposal and verifying the release on Linux remain open.

## UR5e placement error, seed 4209

[Before and after on all 64 paired trials](results/development/tracking.csv) gives the signed sketchbook centre offset along y, in millimetres, from the last recorded 20 Hz pose. Poses are rounded to 0.01 mm. The gate is applied to unrounded physics states. Match by condition, seed and start hash. Both controllers used the same horizontal seating limit of 6 mm. The controller adjustment affects every nominal transfer, with no branch on the seed.

The initial [reserve trace](results/development/initial-win-4209-0.jsonl) and [relaxed first-free trace](results/development/initial-lose_rule_off-4209-0.jsonl) both lack the fourth object's seat. Compare the revised [reserve](results/traces/win-4209-0.jsonl) and [relaxed first-free](results/traces/lose_rule_off-4209-0.jsonl) traces. The older data are diagnostic only and do not count in the final scores.
