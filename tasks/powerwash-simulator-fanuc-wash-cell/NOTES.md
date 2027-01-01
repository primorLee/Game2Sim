# Work notes

First-corner preview available. The user chose FANUC. A real-model fixed base is a scope adaptation, not yet confirmed by the maintainer. All benchmark-specific sizes, angles, times and scoring are identified in RULES.md.

The initial physical feasibility study used the published FANUC + Robotiq models in MuJoCo. Physical lift measured 0.1401–0.1408 m over 16 layouts. Direct cross-fixture transfer caused the nozzle to drop; retracting to x=0.29 m before lateral movement resolved it. Using the same aim controller from the initial side leaves the far-side spray obstructed. A geometric ablation permits rays through the obstruction to isolate that mechanism. These are simulated results, not claims about actual hardware.

Remaining before ready-for-review submission: obtain required first-corner and fixed-base scope review, ensure hosted checks execute and contributor verifies work record/AI disclosure. Do not present prototype replay as a real-machine or original-game comparison.

Additional numerical sensitivity check: on seed 0, halving the physics step from 2 ms to 1 ms gave the same completion and cell counts for all four conditions (54, 27, 54, 0), with zero monitored fixture contacts. Compared seed-0 original preview replay frames with official-run telemetry: all 690 winning and 576 losing frames were identical.

Full 20 Hz simulator evidence published separately: [64 recorded trials](https://github.com/AnasBedr/Game2Sim/tree/281613dc5e30a441b4449e6ae356c62a704ad256), immutable commit `281613dc5e30a441b4449e6ae356c62a704ad256`.
