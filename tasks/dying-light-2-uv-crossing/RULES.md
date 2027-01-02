# Night crossing

## Rules

The reference is the decision to spend limited time outside UV at night. [Gamepressure's immunity guide](https://www.gamepressure.com/dying-light-2/immunity-how-does-it-work/z9f487) describes the darkness timer, changes to its capacity and recovery in UV light. [Pro Game Guides](https://progameguides.com/dying-light-2/how-to-increase-and-manage-immunity-in-dying-light-2/) describes rapid health loss on depletion. Both are secondary sources. Neither specifies a fixed cap and refill rate for this course.

| Mechanic | In the game | Here | Reason |
|---|---|---|---|
| Night exposure | Time outside UV drains a variable immunity reserve | Start full at 13.4 s. Subtract one second per second of darkness | A single charge is too short for this crossing at the tested speeds |
| UV | Being in UV restores immunity | The horizontal projection of the floating base must be inside the marked disk, including the boundary. Restore 7 s per second up to 13.4 s | A lateral detour has a measurable travel cost and a bounded benefit |
| Depletion | The character rapidly loses health after the timer runs out | Health starts at 1. Each second of darkness beyond the reserve costs 1 health, including the fraction of a tick after depletion. UV halts this loss without healing | Preserve the recovery window and separate the two meters |
| Traversal | Routes and hazards depend on the location | Two tread plates, two hinged booms and a stable stop | The physical checkpoints make a walk around the fixtures distinguishable from a valid crossing |

## Kept, changed, left out

The two guides above cover the night mechanic. Reference scope is an outdoor trip between safety and a UV refuge. No guide specifies this invented maintenance deck. The last column identifies the implementation or the omission.

| Element | Status | In the task |
|---|---|---|
| Night street and roof traversal | Kept | A dark rooftop trip under a visible skyline |
| Immunity as time left | Kept | Seconds on the player HUD |
| Darkness consumes immunity | Kept | Exposure advances with simulation time |
| A finite reserve | Kept | Recovery stops at capacity |
| Restoring immunity in UV | Kept | Enter a violet pool to recharge |
| Taking a longer route for safety | Kept | Leaving the centreline costs walking or driving distance |
| Health after depletion | Kept | Damage starts when the reserve runs out |
| Death from continuous exposure | Kept | Zero health ends the attempt |
| Capacity, refill and damage rates | Changed | Fixed at the values above for all three models |
| Map, route and traversal | Changed | A single deck replaces the open city and parkour |
| Required obstacles | Changed | Two loaded treads and two hand-operated gates |
| Finish and points | Changed | A supported stop at a shelter line plus a 100-point diagnostic |
| Consumable immunity boosters | Left out | No inventory |
| Progression and inhibitors | Left out | No level or upgrades |
| Infected and combat | Left out | No enemies |
| Daylight and interior hazards | Left out | No daybreak or chemical zones |

Eight kept, four changed and four left out. The clock models one resource decision. The layout, fixtures and point scale are original to this benchmark. A verified match to a named mission remains open.

The scene, course dimensions, scoring thresholds and all numeric timer constants are benchmark choices. The level keeps the night travel decision and UV recovery. It uses a flat maintenance roof with rails. Climbing, jumps, enemies, progression, consumables, chemicals, combat and daylight are outside this task. The highlighted area is a game zone. Its radius comes from the same map as the detector. RTX brightness has no effect on the clock.

The winning and losing plans share their gait, motor limits, departure, intermediate forward targets, speeds, dwell and brake. Only the first lateral waypoint differs. `win` aims at the marked bay while `lose` stays on the centreline. Both request 1.55 s of dwell, rounded to 50 Hz ticks. `dark_decay` off suspends reserve and health loss in darkness. The shortcut stays off centre to pass beside the second plate, slows to recover the centreline, pushes both gates and stops. `second_plate` off waives that one requirement. This separate control leaves the first plate and both gates active. The `sprint` control skips the initial wait and the UV dwell and requests 1 m/s on open stretches. The `bump` control runs the detour with the deliberate reach and hand opening disabled. Neither control can override the contact detector.

## Scoring, start, and end

Layout version 2 places the robot near x = 0 on a 17 × 4.4 m deck. In metres, x for the first plate and gate varies over [1.15, 1.45] and [2.37, 2.60], and for the second pair over [8.11, 8.40] and [10.41, 10.65]. Bay x is in [5.80, 6.12], absolute y in [0.87, 1.12], radius in [0.45, 0.55]. Even seeds use negative y. The mirror control reverses this sign at unchanged seed. Coordinates are rounded to 0.1 mm.

| Scored event | Physical evidence required |
|---|---|
| Each plate, once | A foot must stay in contact for at least 6 ms, deliver at least 0.05 N·s over that contiguous interval, exceed 25 N for a step and depress the tread by more than 1.2 mm. Sum all sole shapes on the same step. A break resets the interval |
| Each gate, once | The left hand or wrist must press the sprung face with at least 0.50 N·s cumulative impulse, 6 ms of continuous contact and at least 2 mm peak compression. Wrist advance must reach 60 mm relative to the floating base. The boom must rotate past 25° |
| Landing | For 12 consecutive 20 ms ticks, x ≥ 12.7 m, absolute y < 0.70 m, horizontal speed < 0.16 m/s and summed foot load > 120 N. All required fixtures must have registered |

The gate score requires every condition. Wrist advance uses the minimum forward position in the 26 latest control samples at first touch and the maximum increase within 240 ms of touch. The hand can release before the boom finishes swinging. More than 0.10 N·s of accumulated non-left-hand impulse on a boom or its panel before clearance ends the trial as `body_push`. Later brushes are recorded separately. A push on the bar away from the face earns no contact credit. This fixture uses a designated left-hand lane. A right-handed solution would require a separately evaluated detector.

The benchmark awards 20 points per registered fixture and 100 for a valid finish. An invalid arrival earns fixture points only. `source_score` reports the remaining immunity in seconds. The original game has no point reward for this course. Waiving the second plate still awards 100 on a valid finish.

PhysX advances at 2 ms and collects contact impulses at every substep. Forces reported for a fixture sum contact-point impulse magnitudes divided by the substep. Vertical foot loads and the hand signal to the policy are means over 20 ms. The game clock, fall, swing and stop tests run every 20 ms. A base below 0.52 m or projected gravity z above −0.60 ends as `fallen`. Zero health ends as `exhausted`. This and the 46 s `safety_timeout` set `timed_out`. An arrival without a required gate or plate ends as `missed_gate` or `missed_plate`. An early policy return ends as `stopped`. Only `escaped` succeeds.

## Mechanics of the crossing

| Component | Specification in the experiment | Rationale |
|---|---|---|
| Floating robot | 9.81 m/s² gravity, self-collisions on, 1 mm contact offset, 0 mm rest offset. Static and dynamic sole friction coefficients 1.0 and 0.95. Sole restitution 0 | Keep balance and traction in the dynamics. These are assumed coefficients |
| Tread | 840 × 830 × 2 mm, 1 kg, vertical stroke 2.8 mm, spring 48,000 N/m, damping 210 N·s/m | Small sag under gravity, visible travel under a step |
| Beam | Hollow 6061 aluminium section, 2.14 m long, 36 × 160 mm outside, 1.2 mm wall, 2.685 kg excluding the moving panel | The [Nedal 6061 data sheet, p. 1](https://nedal.com/images/Files__pdfs/legeringen/nedal_datasheet_6061.pdf#page=1) gives 2,700 kg/m³. Subtract the inner prism from the outer one for both mass and diagonal inertia |
| Hinge | Vertical at y = −1.07 m, z = 0.975 m, 0–112° clockwise, 0.003 N·m/degree, damping 0.005 N·m/(degree/s) | The USD angular drive returns toward closed. There is no motor command to open the barrier |
| Moving face | 550 × 165 × 28 mm, 0.120 kg, 26 mm of travel, 1,850 N/m, 22 N·s/m | A sprung backing makes the contact displacement measurable separately from the hinge angle |

The geometry, contact thresholds, drive settings and friction are engineering choices. Only the tube density is taken from a material reference. Keep physics fixed for the matched route comparisons. Use 0.8 and 1.8 mm walls and a 1 ms physics step in separate stress tests. The cylindrical hinge and exterior markings are visual details. The collision model uses a box for the boom and another for its sliding face. No part can fracture or plastically deform.

[Clock and reset](env/rules.py) · [Contact and termination](env/trial.py) · [Fixture joints](env/course.py) · [Independent recording audit](audit.py)
