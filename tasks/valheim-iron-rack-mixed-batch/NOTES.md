# Implementation notes

## The brief

[Proposal #74](https://github.com/primorLee/Game2Sim/issues/74) asks whether delaying the first boar pickup loses the meal despite successful manipulation. The maintainer confirmed that the proposed five sub-goals, three action types and Stretch 3 fit the standard time-pressure scope. Visual confirmation remains separate.

## Measurements of the robot

The following are simulation measurements, with no claim of calibration against a physical unit. For the speed and force checks, seed 0 was replayed with a 10 Hz probe. The contact estimate sums normal force times the reported friction coefficient over the active fingertips. It is a proxy for available friction.

| Measure | Observation | Comparison |
|---|---|---|
| Grasp | Minimum sampled friction estimate of 57.85 N during horizontal carries | A 0.135 kg portion weighs about 1.32 N. The simulated margin is large and needs a hardware check. |
| Push | No pushing is required | A push alone cannot satisfy the carry detector |
| Reach | The deepest raw centre is at most 0.639 m from the base travel line | The mapping subtracts 0.121 m, giving at most 0.518 m for a 0.520 m arm target limit |
| Grip width | Open pad centres were 127–129 mm apart during approach | A cut is 76 mm wide. All ten seed 0 transports kept two fingertip contacts. |
| Passage | Straight, open approach along the bench | No door or loaded turn. Floor and shelf reach have not been measured. |
| Speed | Median absolute base velocity along the bench was 0.091 m/s both on approach and under load | The shared travel schedule budgets distance at 0.093 m/s plus settling time |
| Time | Lower, close and lift take 3.45 s combined. Lower, release and clear take 3.55 s. | The second boar in the seed 0 win has 4.28 s of heat margin left. |

## Done

- The source commit is `974fc2cf1d19d741ea6c31759004bd055e858524`. The trial fingerprint is `9afb30f250`. Only documentation, images and results were added after that run.
- One controller serves all conditions. The winning and delayed scripts each perform ten free carries on each of 16 layouts. Playback at 20 Hz stores contacts, action, camera pose, joint and object configuration, score and phase. The 100 Hz event log preserves threshold crossings.
- All 64 recordings were checked locally against their event logs. The archive contains one winning recording for every seed and the paired loss on seed 0. Raw control, pose and heat sequences were compared across all 16 loss and rule-off pairs.
- The [layout scan](results/layouts.csv) is a spacing check. It does not establish reachability or dynamic stability. The controller runs provide that evidence for the paired suite.
- Use `RACK_DATA=recordings` to record each plan and seed separately. Set `RACK_TRACE` only for a single file. The recorder writes one file per condition and seed, so use a fresh directory for each repeat.

## Open

The two required videos, direct in-game checks, comparison of the model limits with the physical platform and independent contributor sign-off remain open. No policy has been trained. The camera is an offline render and small scenic props are decorative. The room and cooking task are original simulation assets. AI assistance covered programming, testing, visuals and writing. The human time log has not been supplied. The project team provided scope feedback.

## Failed, and why

The first five-portion schedule delivered every cut physically but let the second boar heat for 58.01 s on seed 0. The win yielded four, the delay yielded three, and the direct-to-tray shortcut yielded zero. The revised second batch uses bays 0, +2 and +1 in load order and shorter approach and clearance moves. The second boar now leaves the grate after 45.72 s of accumulated contact on seed 0. The thresholds, time limit, object masses and actuator limits stayed fixed. No final trial was discarded.
