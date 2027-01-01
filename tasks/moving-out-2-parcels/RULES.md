# Rules and sources

The Game2Sim [parcel starter](../../STARTER_IDEAS.md#load-parcels-before-a-deadline) uses the moving and timed loading premise of Moving Out 2. [Team17's game page](https://www.team17.com/games/moving-out-2) describes physics-driven grabbing and moving furniture. We used the starter as the source for the timed-loading abstraction. We did not verify any particular mission, timer, medal threshold, or outcome in the original game.

## Rules

| Physical event | Effect | Origin |
|---|---|---|
| A parcel's entire horizontal AABB enters the marked bay, floor contact supports it, no robot link touches it, and it stays below 0.035 m/s and 0.22 rad/s for 40 ticks at 120 Hz | Score one delivered parcel | Adapted from the starter's stable-delivery rule. Body and speed thresholds are benchmark choices. |
| A credited parcel leaves the bay, moves above the thresholds, loses support or contacts the robot again | Remove its point until it qualifies again | Benchmark choice. Parcels must remain settled until completion. |
| All five parcels have delivery credit simultaneously | Complete; raw score is the number of credited parcels, 0 to 5 | Five scored deliveries follows the starter's contribution scope. The one-box smoke test uses the same rule with target 1. |
| 60.0 simulated seconds elapse without completion | Time out with current score, event `deadline` | Benchmark choice. Calibration used seeds 0–7; reported seeds are 200–215. Completion on the exact final tick takes precedence. |
| 150.0 simulated seconds elapse without completion | Stop with `administrative_timeout` | Safety cap for rule-off runs, separate from the benchmark deadline. |
| A carried box enters the bay without release | No point. With the delivery safeguard switched off, whole-box entry alone counts and the trace emits `unreleased_credit`. | Shortcut test; the relaxed detector is an ablation only. |

## Kept, changed, left out

The robot drives at a reference speed of 1.05 m/s, moves its lift, and closes its force-limited jaws. Boxes are 0.18 m cubes of mass 0.25 kg. These are task choices, not measurements from the game. The two routes share pickup, carrying height, box order and release; the only intentional difference is the route under load. There are no game bonuses, breakage, player characters, or multiplayer mechanics in this task.

## Scoring, start, and end

Five seeded parcel positions reset on the floor and the robot starts with open jaws facing the pickup row. The clock starts after initialization settles. The score is the count of boxes with live delivery credit. The episode ends at five simultaneous deliveries or at the applicable time limit.
