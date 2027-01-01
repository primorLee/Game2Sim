# Dispatch 04 rules

[Team17](https://www.team17.com/games/moving-out-2) describes physics-based moving. The [Game2Sim starter](../../STARTER_IDEAS.md#load-parcels-before-a-deadline) supplies the timed loading abstraction. This is an original room, route and calibration. The commercial game supplies no measured threshold here.

## Rules

| Event | Basis | Simulation and reason |
| --- | --- | --- |
| Pick up a carton | Physical handling | Require simultaneous contacts above 0.002 N on both sides of the gripper and a carton centre above 114 mm. This prevents scoring a push alone. |
| Enter the receiver | Loading a vehicle or bay | The full horizontal bounding box must be inside x 1.18–1.84 m and y −0.83–0.83 m. Centre-only tests allow overhang. |
| Release | Stable delivery in the starter | Require floor load, no robot contact, linear speed below 0.035 m/s and angular speed below 0.22 rad/s for 80 ticks at 240 Hz. One third of a second removes transient crossings. |
| Disturb a delivery | Keep items delivered | Revoke a point immediately if support, release, stability or containment is lost. |
| Finish | Five delivered objects in the starter | Complete when all five live credits coincide. The one-item pilot is a separate smoke test. |
| Run out of time | Timed loading premise | End after 185 simulated seconds with partial credit. On the last tick a completed load has priority. The development procedure is in [NOTES.md](NOTES.md). |
| Bound stalled episodes | Administrative limit | At 335 s end an unfinished trial even with the deadline off. This is a simulator guard. |

## Kept, changed, left out

The reference drives directly with its load. The comparison adds a turn, 0.884 m to the far lane, a turn back, the crossing and a symmetric return to the near lane. Empty returns use the same path. The choices and speeds are controlled by the same [primitives](env/stretch.py). The delivery bay and divider are original. Each 76 × 66 × 80 mm carton weighs 66 g and fits the gripper. The arm cannot manipulate an attached load by teleporting it. There is no breakage, multiplayer handoff, medal scale or other character.

## Scoring, start, and end

Five slightly perturbed starts settle for half a second before the timer. The initial base faces +x. `source_score` counts deliveries, from 0 to 5. Benchmark progress is this count divided by the target, in percent. A submitted partial attempt is incomplete. A deadline or administrative end is a timeout.

`short_route` and `detour_route` both require unloading. Turning off `deadline` keeps the 335 s guard and all contact checks. `carry_without_releasing_last_box` stops in the receiving zone while holding the fifth item. Only the separate `delivery` diagnostic accepts mere entry after a lift and records the prohibited event `unreleased_credit`. `nothing` waits. See [all paired rows](results/trials.csv) for simulated outcomes.
