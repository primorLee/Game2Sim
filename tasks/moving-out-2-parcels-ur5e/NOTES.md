# Development record

## Brief

Transfer all five cartons from the loading rack to the truck bed in 78 seconds. Use a direct shuttle or travel via both ends of the aisle on every loaded trip. Both plans actually deliver. Only the second spends its margin before the fifth delivery. [Rules and sources](RULES.md). The three independent embodiments are Franka Panda, KUKA LBR iiwa 14 and Universal Robots UR5e. They use the same frozen seeds, physical rules and scoring. This directory runs Universal Robots UR5e. A force-limited wheeled carrier travels on a one-dimensional guide. The arm is real, the guide and dolly are abstractions.

## Engineering checks

| Quantity | Value or test |
|---|---|
| Grip | Half gap 1–40 mm. Maximum 14 N per side, pad friction 1.5. Even the 35 mm part gives a nominal 8.1 N per side at 11 mm target. Ideal friction capacity 24 N versus 0.55 N weight, before compliance. This is a design estimate, not a measured force. |
| Loads | Each free input is 56 g. Both pads must contact during a lift. No welds. |
| Reach | Development checks covered source, destination, service switch and handle heights. The reference path goes from 26 mm pickup to 153 mm travel. Floor pickup and overhead shelves are outside this level. |
| Speed | Default Cartesian setpoint 0.31 m/s, slower approaches, 1.4 rad/s nominal joint interpolation bound before 10 ms rounding. Servo and motor limits are in [arm.py](env/arm.py). No physical hardware validation. |
| Access | 84 mm nominal row pitch for five-slot fixtures. Open fingers add 10 mm per side. Motion follows the aisle or pedestal, no turn required. |
| Timing | Mean successful trial 66.00 simulated seconds. The reference grip command takes 0.29 s including dwell. |
| Measured on all 16 wins | At 20 Hz the peak arm-joint rate was 0.875 rad/s and the maximum held centre height was 0.1559 m. Every transported item had at least 88 samples with simultaneous jaw contacts above 103 mm. See [per-seed data](results/grasp_audit.csv). |
| Verification | 64/64 local replays agreed in a clean code checkout. Idle made no progress. Three additional wins on seeds 9300–9302 were checked outside the main table. |

## Failures and limits

The initial 90 s trial budget let the long route win. On development layout 0 with the deadline off the direct trips took 66.72–66.76 s and the detours 89.58–89.60 s. We used the midpoint rounded to a second, 78 s. This is a benchmark choice. We also moved the cab back after link 6 hit it on the last drop. A first mesh reduction split some visual seams. Welding common vertices before reduction corrected the surface. The original custom rendering path was removed. The small cartons, straight aisle and non-spinning wheels simplify a full house move. Machine internals and interlocks use discrete rules. Some ornamental details have no separate collision geometry. An invalid waypoint may be unreachable. No learned policy, physical test or playthrough of the commercial game was run. A live Linux workflow is separate from the Windows checks.

## Ten review questions

1. Recognition: the authoring assistant already knew the title. Blind recognition remains unverified.
2. Complete: one proposed round from reset to the result. This does not reproduce a named retail level.
3. Coverage: the [comparison](RULES.md) counts 5, 6, 3 kept, changed and omitted elements respectively.
4. Work: the robot actuates physical controls, lifts with two contacts and releases onto a supporting surface. Drive the wheeled carrier, depress the dispatch release, push the rack shutter and pull the receiver handle.
5. Score: The counter is the number of cartons currently delivered, from 0 to 5. The benchmark gives 20 per carton. A held or displaced carton earns nothing. At 78 s, take any legal completion first, otherwise keep the partial score. Disabling the deadline retains the 160 s safety cap.
6. Materials: photographic diffuse surfaces on the worktop, walls and floor. Small hardware uses procedural materials.
7. Light: fixed key, fill and shadows with modest headlight fill. The renderer does not simulate full global illumination.
8. Shapes: published robot meshes, detailed props and simplified contact proxies. The small cartons, straight aisle and non-spinning wheels simplify a full house move.
9. Place: The source is a covered shelf. The second work surface is a miniature cargo deck with side rails, a cab and five marked parking spaces. The base has one powered slide along the aisle. The painted wheels have no independent spin, steering or tire dynamics.
10. Observation: [main](results/media/station.png) and [wrist](results/media/wrist.png) use the same MuJoCo cameras as the film. Text labels and the picture-in-picture layout belong only to the presentation layer.

Human review, checking the new scene against the proposal and verifying the release on Linux remain open.
