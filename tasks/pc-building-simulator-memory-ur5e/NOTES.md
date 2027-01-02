# Development record

## Brief

Remove the faulty module, pick a replacement that meets the capacity request, then run the power-on check. The two spares trade clock speed against capacity. One meets the order at 2400 MHz. The 3600 MHz option has half the requested capacity. The faster-clock plan fails the capacity test unless it is disabled. [Rules and sources](RULES.md). The three independent embodiments are Franka Panda, KUKA LBR iiwa 14 and Universal Robots UR5e. They use the same frozen seeds, physical rules and scoring. This directory runs Universal Robots UR5e. A pedestal fixes the arm next to the worktop.

## Engineering checks

| Quantity | Value or test |
|---|---|
| Grip | Half gap 1–40 mm. Maximum 14 N per side, pad friction 1.5. Even the 35 mm part gives a nominal 8.1 N per side at 11 mm target. Ideal friction capacity 24 N versus 0.55 N weight, before compliance. This is a design estimate, not a measured force. |
| Loads | Each free input is 56 g. Both pads must contact during a lift. No welds. |
| Reach | Development checks covered source, destination, service switch and handle heights. The reference path goes from 26 mm pickup to 153 mm travel. Floor pickup and overhead shelves are outside this level. |
| Speed | Default Cartesian setpoint 0.31 m/s, slower approaches, 1.4 rad/s nominal joint interpolation bound before 10 ms rounding. Servo and motor limits are in [arm.py](env/arm.py). No physical hardware validation. |
| Access | 84 mm nominal row pitch for five-slot fixtures. Open fingers add 10 mm per side. Motion follows the aisle or pedestal, no turn required. |
| Timing | Mean successful trial 21.56 simulated seconds. The reference grip command takes 0.29 s including dwell. |
| Measured on all 16 wins | At 20 Hz the peak arm-joint rate was 0.87 rad/s and the maximum held centre height was 0.156 m. Every transported item had at least 30 samples with simultaneous jaw contacts above 103 mm. See [per-seed data](results/grasp_audit.csv). |
| Verification | 64/64 local replays agreed in a clean code checkout. Idle made no progress. Three additional wins on seeds 9300–9302 were checked outside the main table. |

## Failures and limits

The first outer rail jammed an open finger on some spare approaches. The rail moved inboard from 564 to 552 mm. Both spare positions now have clearance. A first mesh reduction split some visual seams. Welding common vertices before reduction corrected the surface. The original custom rendering path was removed. DIMMs are thick sleeved carriers. The monitor has decorative traces and POST is a logical check. Machine internals and interlocks use discrete rules. Some ornamental details have no separate collision geometry. An invalid waypoint may be unreachable. No learned policy, physical test or playthrough of the commercial game was run. A live Linux workflow is separate from the Windows checks.

## Ten review questions

1. Recognition: the authoring assistant already knew the title. Blind recognition remains unverified.
2. Complete: one proposed round from reset to the result. This does not reproduce a named retail level.
3. Coverage: the [comparison](RULES.md) counts 5, 6, 3 kept, changed and omitted elements respectively.
4. Work: the robot actuates physical controls, lifts with two contacts and releases onto a supporting surface. Push the service cover aside, pull the captured socket release and press the case power key.
5. Score: The displayed order pass is binary. Give 20 benchmark points each for release, extraction, return, seating and successful POST. A power stroke ends the attempt even on a failed test. The order must pass while the returned and installed components are both released and stable.
6. Materials: photographic diffuse surfaces on the worktop, walls and floor. Small hardware uses procedural materials.
7. Light: fixed key, fill and shadows with modest headlight fill. The renderer does not simulate full global illumination.
8. Shapes: published robot meshes, detailed props and simplified contact proxies. DIMMs are thick sleeved carriers. The monitor has decorative traces and POST is a logical check.
9. Place: The board, case rails, cooling fans, socket, service guard, sleeved DIMMs and diagnostic screen share one repair bench. The teal handle represents the socket interlock. The cover blocks the top of the faulty part. The boot check is logical, not electrical.
10. Observation: [main](results/media/station.png) and [wrist](results/media/wrist.png) use the same MuJoCo cameras as the film. Text labels and the picture-in-picture layout belong only to the presentation layer.

Human review, checking the new scene against the proposal and verifying the release on Linux remain open.
