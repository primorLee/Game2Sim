# The fourth-day check

## Rules

The question comes from *Don't Starve Together*. Given two different preservation rates and limited space, which portions most need salt? The following secondary sources describe the unmodified game. The robot, workstation and departure test are original benchmark choices.

| Rule | Source value | Implementation and rationale |
|---|---|---|
| Normal raw lifetime | [Berries](https://dontstarve.wiki.gg/wiki/Berries/DST), [meat](https://dontstarve.wiki.gg/wiki/Meat) and [monster meat](https://dontstarve.wiki.gg/wiki/Monster_Meat/DST) each last 6 days. [Carrot](https://dontstarve.wiki.gg/wiki/Carrot/DST) and [pumpkin](https://dontstarve.wiki.gg/wiki/Pumpkin/DST) last 10 | Keep these values. Different denominators make freshness percentage alone misleading |
| Spoilage | [Food](https://dontstarve.wiki.gg/wiki/Food/DST) deteriorates until it turns to Rot | Show an integer percentage. Positive life counts as edible, including stale food. Texture and nutrition penalties are omitted |
| Salt | The [Salt Box](https://dontstarve.wiki.gg/wiki/Salt_Box) accepts the raw foods used here at 25% of normal spoilage | Preserve the rate. Give the robot only two free spaces so the choice is consequential |
| Ice | The [Ice Box](https://dontstarve.wiki.gg/wiki/Ice_Box/DST) slows spoilage to 50% | Three free spaces take the rest. Each physical container occupies one place |
| Time | A standard full [day](https://dontstarve.wiki.gg/wiki/Time) lasts 480 seconds | Keep that unit. Inspect after four full days measured from reset. Compute the journey analytically to avoid waiting 32 minutes |

## Kept, changed, left out

The open station applies normal inventory decay during packing. The destination rates start together when a valid switch is released. This added seal rule prevents the order of loading from determining the answer. For starting percentage `p`, raw lifetime `L` in days, elapsed packing time `t` in seconds and destination multiplier `r`, the remaining days are

```text
margin = L * p / 100 - t / 480 - r * (4 - t / 480)
```

Round the result to seven decimal places. A margin at or below zero means Rot. For seed 0 the inventory reads monster meat 28%, meat 31%, berries 78%, pumpkin 22%, carrot 53%. The two shortest lifetimes are 1.68 and 1.86 days. The pumpkin has 2.20 days left. If it takes the meat's place in salt, the meat expires 0.1705521 days before inspection.

`win` sorts by remaining days. `lose` sorts by raw percentage. They visit the same cells in the same order with the same motion, force and speed settings. Only the assignment changes. Disabling `ice_penalty` makes ice as effective as salt while keeping the losing plan and its entire trajectory. The shortcut skips the longest-lived portion, which survives on the rack at rate 1. Disabling `full_load` permits this omission but still checks spoilage and rejects duplicate slots. Other changes such as cooking, seasons, wetness, stacking, eating, damage, characters and crafting are excluded.

## Scoring, start, and end

Each seed shuffles the five names along a rack with 70 mm spacing, offsets the starting centres by up to 4 mm in x and 8 mm in y and varies the freshness panel. A paired control changes the panel alone. The geometry, nominal cell centres and [constants](env/rules.py) are public. The actual offsets stay inside the environment. Every portion has the same 42 × 38 × 48 mm rigid case of mass 45 g. This controls for grasp shape and isolates the storage choice.

- **Lift.** A case centre must clear 115 mm while both fingers report contact above 0.01 N. Merely sliding an item into a slot earns no credit.
- **Five deliveries.** After a lift the centre must lie within 22 mm of a slot centre and within 5 mm of the 62 mm nominal height. Its up-axis projection must exceed 0.985, speed must stay below 0.012 m/s and spin below 0.18 rad/s. Contact with the correct tray must exceed 0.02 N, and summed fingertip contact must be at most 0.001 N. Sustain this for 100 ms, with checks every 10 ms. Moving out revokes credit.
- **Departure.** The spring switch has a 12 mm joint limit. Finger contact above 0.05 N and travel above 7 mm must overlap for three successive 2 ms steps. Record the load then require at least 150 ms, return below 1 mm and contact below 0.01 N. The assignment at release must equal the assignment at press.
- **Reject.** The prohibited endings are `disturbed_storage` for changed assignments, `invalid_storage` for invalid or duplicate cells, and `incomplete_storage` for an omitted portion. No spoilage credit is available in those cases. Returning without completing the operation ends as `stopped`. The 75 s watchdog includes homing. Only `safety_timeout` sets `timed_out`.
- **Score.** `source_score` counts unrotted portions at the checkpoint, a resource measure. `benchmark_score` is 20 times this count. All five must survive a valid departure to end as `preserved`. Otherwise a valid departure ends as `rotted`. The departure is a mandatory sub-goal, with no independent bonus.

The physical detectors are in [env/trial.py](env/trial.py). [audit.py](audit.py) checks the evidence independently of the simulator.
