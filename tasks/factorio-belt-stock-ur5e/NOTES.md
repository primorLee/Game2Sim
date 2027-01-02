# Development record

## Brief

Spend a batch of four ore on an iron gear and two transport belts. Leave at least one plate for final assembly. Each ore feeds one smelt. Reserve mills one gear. All-gears mills two and leaves no plate for the assembly recipe. Turning off only the final plate cost restores production. [Rules and sources](RULES.md). The three independent embodiments are Franka Panda, KUKA LBR iiwa 14 and Universal Robots UR5e. They use the same frozen seeds, physical rules and scoring. This directory runs Universal Robots UR5e. A pedestal fixes the arm next to the worktop.

## Engineering checks

| Quantity | Value or test |
|---|---|
| Grip | Half gap 1–40 mm. Maximum 14 N per side, pad friction 1.5. Even the 35 mm part gives a nominal 8.1 N per side at 11 mm target. Ideal friction capacity 24 N versus 0.55 N weight, before compliance. This is a design estimate, not a measured force. |
| Loads | Each free input is 56 g. Both pads must contact during a lift. No welds. |
| Reach | Development checks covered source, destination, service switch and handle heights. The reference path goes from 26 mm pickup to 153 mm travel. Floor pickup and overhead shelves are outside this level. |
| Speed | Default Cartesian setpoint 0.31 m/s, slower approaches, 1.4 rad/s nominal joint interpolation bound before 10 ms rounding. Servo and motor limits are in [arm.py](env/arm.py). No physical hardware validation. |
| Access | 84 mm nominal row pitch for five-slot fixtures. Open fingers add 10 mm per side. Motion follows the aisle or pedestal, no turn required. |
| Timing | Mean successful trial 43.37 simulated seconds. The reference grip command takes 0.29 s including dwell. |
| Measured on all 16 wins | At 20 Hz the peak arm-joint rate was 0.87 rad/s and the maximum held centre height was 0.1559 m. Every transported item had at least 29 samples with simultaneous jaw contacts above 103 mm. See [per-seed data](results/grasp_audit.csv). |
| Verification | 64/64 local replays agreed in a clean code checkout. Idle made no progress. Three additional wins on seeds 9300–9302 were checked outside the main table. |

## Failures and limits

The original tray touched the worktop. Static friction stopped it after about 9 mm despite accepted stock. A 3 mm clearance and a lower force cap fixed this without moving the pieces by code. A first mesh reduction split some visual seams. Welding common vertices before reduction corrected the surface. The original custom rendering path was removed. The visual ore facets use simple contact hulls. The furnace and gear production are discrete inventory transitions. Machine internals and interlocks use discrete rules. Some ornamental details have no separate collision geometry. An invalid waypoint may be unreachable. No learned policy, physical test or playthrough of the commercial game was run. A live Linux workflow is separate from the Windows checks.

## Ten review questions

1. Recognition: the authoring assistant already knew the title. Blind recognition remains unverified.
2. Complete: one proposed round from reset to the result. This does not reproduce a named retail level.
3. Coverage: the [comparison](RULES.md) counts 6, 5, 3 kept, changed and omitted elements respectively.
4. Work: the robot actuates physical controls, lifts with two contacts and releases onto a supporting surface. Push back the feed guard, grasp and pull the feeder engagement lever, then press the mill and assembly keys.
5. Score: The displayed source score is the issued belt count (0 or 2). Benchmark progress is 100 times (smelts finished + first gear stage + supported output pair) / 6. After an authorized assembly the tray advances and both pieces must reach the outlet supported and nearly still. They are preloaded surrogates for machine output. No two belts means no win.
6. Materials: photographic diffuse surfaces on the worktop, walls and floor. Small hardware uses procedural materials.
7. Light: fixed key, fill and shadows with modest headlight fill. The renderer does not simulate full global illumination.
8. Shapes: published robot meshes, detailed props and simplified contact proxies. The visual ore facets use simple contact hulls. The furnace and gear production are discrete inventory transitions.
9. Place: The two furnaces, input pads, toothed conveyor borders, pipes and ejection tray represent a compact production line. Ore collision envelopes are boxes with visual mineral facets. Machine internals are a stock ledger, not a thermal simulation.
10. Observation: [main](results/media/station.png) and [wrist](results/media/wrist.png) use the same MuJoCo cameras as the film. Text labels and the picture-in-picture layout belong only to the presentation layer.

Human review, checking the new scene against the proposal and verifying the release on Linux remain open.

## Stock audit across all layouts

[Material balance for every trial](results/stock.csv) is reconstructed from the time-stamped feed, mill, stroke and issue events in the traces. Each of four distinct feeds must mature for 320 controller ticks before it can supply a plate. Each milling operation takes two available plates and blocks the machine for 50 ticks. The last column is the score after physical delivery, not a count of button strokes.

| Plan | Milled gears | Ready plates before assembly | Assembly strokes | Plate cost | Delivered belts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reserve | 1 | 2 | 1 | 1 | 2 |
| All gears | 2 | 0 | 1 | 1 | 0 |
| All gears, plate cost removed | 2 | 0 | 1 | 0 | 2 |
| Miss assembly | 1 | 2 | 0 | 1 | 0 |

All 16 layouts agree. The losing plan reaches and presses the key. It lacks a plate. The shortcut has a plate but misses the key. The two failures have the same output count for different reasons.
