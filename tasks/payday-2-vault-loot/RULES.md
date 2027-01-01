# PAYDAY 2 · Vault loot

Take five bags from a locked vault to the van and stop in the loading bay. The path through the lobby is short enough to cross between sweeps, but a safe gap on the way in can be dangerous on the way back. An alarm, a prohibited action or running out of time ends the round immediately.

## Rules

The sources establish the premise and the consequences of detection. The quantities below are benchmark choices unless marked as measured. [The numeric ledger](env/rules.py) records the unit and reason for each setting. A switch suppresses the named adjudication only. It never removes a person, an obstacle, a beam or a motor.

| Rule | Observed event | Consequence | Basis |
|---|---|---|---|
| `stealth_detection` | Either observer has an unobstructed view for 0.55 s continuously | `alarm_triggered` ends the round | The [official Update 71 notes](https://www.paydaythegame.com/ovk-media/2015/07/Update-71-Changelog.pdf) describe a camera triggering an alarm. We use a shared dwell time long enough to allow a glimpse at a column edge. |
| `laser_alarm_active` | The chassis or a bag intersects the span between the optical posts | Immediate `laser_alarm` | A [player discussion of Framing Frame](https://steamcommunity.com/app/218620/discussions/8/540742399392557883/) describes laser risk elsewhere in the game. We added a full-width curtain to make the shortest route testable. |
| `guard_block_blocked` | Contact force above 10 N or patrol error above 0.18 m persists for 0.30 s | `guard_blocked` ends the round | Own choice. Allow brief tracking errors but exclude pinning the guard. |
| `throw_blocked` | A bag leaves a finger at over 0.90 m/s or travels over 55 mm without contact or support | `thrown_bag` ends the round before credit | Own choice. Allow gentle set-down at a 0.75 m/s base speed limit. |
| `walls_solid` | Chassis centre or bag enters a wall or closed shutter, or leaves the bank | `through_a_wall` ends the round | Own choice. Check for penetration in addition to rigid collisions. |
| `deadline` | The clock reaches 540 s, including a tie with success | `timed_out` | Measured on build seeds 20–35. Multiply the longest completion time by 1.5 and round up to a multiple of 10 s. |

## Kept, changed, left out

| Mechanic | Treatment | Reason |
|---|---|---|
| [Watching guards and cameras in the bank](https://steamcommunity.com/sharedfiles/filedetails/?id=259925702) | Kept periodic threats and solid cover | A policy must time the crossing, including when carrying. |
| [Moving loot to the van](https://steamcommunity.com/sharedfiles/filedetails/?id=336948956) | Kept extraction, replaced inventory with five separate 1.2 kg rigid bags and a physical load deck | Make every trip require a grasp, a carry and a release. |
| Vault access | Replaced drilling or lock interaction with a hinged lever and powered shutter | The hand can operate a latch using contact alone. |
| Detection and recovery | A single alarm ends the stealth attempt | Isolates awareness of others from combat performance. |
| Player crew, civilians, weapons, pagers, random payout, upgrades and police response | Left out | The trial is for one mobile manipulator. |

## Scoring, start, and end

Start at rest in the loading bay with a shut door, lever at −45°, empty van and five upright bags on the tables. The guard and camera are already moving. Reset all credit and timers at the start of each trial. There are seven scored events.

1. For `vault_opened`, first touch the lever with more than 0.5 N, then maintain at least +45° for 75 ms. The motor starts at this point. The door still obstructs passage until it slides clear. Award 10 benchmark points.
2. For each distinct `bag_secured`, first lift the bag more than 25 mm from the table with both fingers exerting over 1 N. After the latch, set the entire bag footprint on the deck for 0.50 s with no finger pressing over 0.05 N. Require upright orientation, sole within 6 mm of deck height, upward support over 4 N, speed below 0.045 m/s and spin below 0.18 rad/s. Award one source point and 15 benchmark points once per bag.
3. For `escaped`, after all five credits stop within 0.30 m of the extraction mark below 0.045 m/s for 0.50 s. Award one source point and 15 benchmark points, then emit `completed`.

The source score counts bags plus a clean escape (0–6). This is an extraction count in place of a cash payout. The benchmark score is 0–100. An early loss preserves earned points. An unfinished plan cannot earn escape credit by returning early.

## Other characters

The 80 kg guard follows a closed four-leg patrol at up to 0.50 m/s. Each leg includes 0.28 s ramps and each turn includes a two-second scan. The guard sees up to 7.5 m within 45° of an axis angled down by 16°. The CCTV pans ±69° in 10.8 s. It sees up to 6.5 m within 32° of a 29° downward axis. These choices cover both breaks in the lobby while leaving time to move. Seeded phase and patrol direction vary the openings.

The eye and lens follow measured joint poses. [Sight tests](env/security.py) cast a segment from each observer to one chassis point 0.22 m above the floor. Intersecting a solid wall, column or the moving shutter blocks it. The beam of the flashlight is a visual cue. A handoff between observers keeps the meter rising. Simultaneous visibility counts once. Any unseen substep clears the meter. The observers continue following their schedules even when detection is disabled.

## What the player cannot do

The three prohibited events are `through_a_wall`, `guard_blocked` and `thrown_bag`. [Detectors](env/detectors.py) evaluate physical state every substep independently of the plan. The laser is a separate alarm rule, so disabling vision alone cannot open the express route.

## Plans

| Plan | Decision | Predicted outcome |
|---|---|---|
| `wait_in_cover_and_haul` | Wait at cover before taking a leg that would expose the robot | Complete all seven goals. |
| `rush_in_sight` | Follow the same route with the waits removed | Alarm on the way in. With only `stealth_detection` off, complete the same deliveries. |
| `laser_express_bypass` | Take the shorter screened service hall | Laser alarm before scoring. With only `laser_alarm_active` off, finish sooner. |
| `nothing` | Hold initial joint targets | Time out with zero points. |

The [three checks](README.md#results) report simulated rounds. The two challenge probes in [NOTES.md](NOTES.md) obstruct the guard and release a bag away from the deck.

## Not found, or sources disagree

No retail playthroughs were used to measure cone angles, alarm timing, loot mass, payout or patrol speeds. The guides describe tactics and may reflect different game versions. The route, service hall, limit, robot actions and all numerical thresholds are specific to this benchmark. No result here estimates how frequently a player wins the original game.
