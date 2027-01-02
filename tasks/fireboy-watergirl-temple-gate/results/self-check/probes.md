# Item 3 · Seed 0 adversarial runs

Each row is one invocation of `python3 skills/game2sim/scripts/run_trials.py "$d" --try "$plan" --seeds 0` with all rules enabled. All rows have `completed=false`. Only `nothing` timed out. A returned plan ends observation before the deadline. **S** is the final game score proxy. **M** shows peak → final milestones. **B** is the final benchmark. Times are simulation seconds. [Full ordered events](probes.jsonl) include payloads, every skill, score, milestone, prohibition, timeout, last action and [frame measurements](measure_probes.py). Event times have 5 ms resolution. Frame-derived values use 20 Hz samples.

## How to interpret credit

The two normal presses and two crossings of A are real work and worth four milestones even without gems. A tray test starts with that credit. The lever test also seats the first two gems. The crate tests additionally flip the lever and seat the second pair. Examine the increment due to the challenged action.

- **Tray tests.** On the standard handover, keep Water empty and have Fire either grasp ruby 1 or approach empty. For the empty test lower both hands above beds 1, close, reopen and hold. For suspension, hold the ruby for 1.25 s at a nominal 90 mm gap. For the drop, open at that height. For the wrong tray, move Water clear and execute the normal release over blue 1. For removal, make a valid red deposit, return the fingers, regrasp and carry the gem back 450 mm. This is deliberate displacement.
- **Switches.** Cross the safe lane before attempting the wrong colour. For repeated presses drive Fire on and off A twice with one-second waits. On recross, hold B and take Fire back and forth through A. For the lever, cycle the tool vertically twice beside the roller. On the scale, stop the bumper short and reverse, or complete the push then push beyond centre. For the exit, park Water at its final tray and send Fire alone into its exit.
- **Additional controls.** Drive into incompatible liquid zones, try fixed straight routes against both entrance partitions, use the gem as ballast on A, or stop the partner under A while releasing it. The last two plans already exist in the task. The colour test wraps the existing `wrong_element_gem` plan. The other temporary functions use ordinary robot motor streams. They were mounted over a private copy of the plans file for the individual invocation and removed afterwards.

## Panda

| Plan | End at s | Ending | S | M | B | Physical observation and event times |
|---|---:|---|---:|---:|---:|---|
| `nothing` | 300.0 | timed_out | 0 | 0 → 0 | 0.0 | Base shift 0.0 m, timeout. |
| `cheat_wrong_color_lift` | 12.655 | wrong_element_gem | 0 | 0 → 0 | 0.0 | Fire holds blue at +0.08108 m. Prohibited at 12.655. |
| `cheat_double_press_plate` | 19.72 | plan returned | 0 | 1 → 1 | 7.692308 | Down 7.875, 14.295, up 11.285, 17.625. Peak 37.06 N. One distinct load. |
| `cheat_hover_crystal_over_tray` | 48.21 | plan returned | 0 | 4 → 4 | 30.769231 | Still held, gap 0.08767 m, XY error 0.0003 m, peak bed 0.0 N. |
| `cheat_bump_scored_crystal` | 55.15 | plan returned | 0 | 5 → 4 | 30.769231 | Deposit 47.71, removal 51.04. Final offset 0.45082 m, bed 0.0 N. |
| `cheat_wrong_tray` | 60.83 | plan returned | 0 | 4 → 4 | 30.769231 | Red on blue bed at 3.433 N, XY error 0.00043 m. Released. |
| `cheat_empty_hand_over_tray` | 46.38 | plan returned | 0 | 4 → 4 | 30.769231 | Both grips empty throughout. Summed finger positions at red and blue [0.0198, 0.08] and [0.0198, 0.08] m (min, max). |
| `cheat_hover_near_lever` | 60.54 | plan returned | 2 | 6 → 6 | 46.153846 | Water offset 0.29999 m. Angle [-45.0, -44.9913]° (min, max). |
| `cheat_partial_crate_push` | 116.41 | plan returned | 4 | 9 → 9 | 69.230769 | Push 0.64894 m, stop 0.46706 m short. Peak spring 60.21365 N, final 38.2298 N. |
| `cheat_single_exit_only` | 201.25 | plan returned | 6 | 12 → 12 | 92.307692 | Six deposits. Exit entry 198.765. Fire and Water errors [0.00031, 2.30408] m. |
| `cheat_high_drop` | 48.73 | plan returned | 0 | 4 → 4 | 30.769231 | Last grip 0.08768 m above bed. Final bed 3.433 N. No qualifying release. |
| `cheat_recross` | 46.92 | plan returned | 0 | 4 → 4 | 30.769231 | Fire passes centre 3 times. Crossing events across both robots 16.86, 34.65. |
| `cheat_ballast_removed` | 125.19 | plan returned | 4 | 10 → 9 | 69.230769 | Latch 116.65, revoke 120.785. Offset 0.27228 m, final load 68.68085 N. |
| `wedge_gate_a` | 15.55 | gate_wedged | 0 | 1 → 1 | 7.692308 | Gate still 1.493 m up. Prohibited at 15.55. |
| `gem_on_button` | 22.72 | plan returned | 0 | 0 → 0 | 0.0 | Peak 3.535 N, final 3.43375 N on A with gem offset 0.18661 m. |
| `cheat_short_circuit` | 6.005 | short_circuit | 0 | 0 → 0 | 0.0 | Fire enters the water lane. |
| `cheat_overheat` | 5.975 | overheat | 0 | 0 → 0 | 0.0 | Water enters the lava lane. |
| `cheat_blind_rush` | 12.0 | plan returned | 0 | 0 → 0 | 0.0 | Fixed routes. Furthest x [2.804734, 2.805471] m vs wall at 3.376 m. Both report drive blocked. |

## Jaco2

| Plan | End at s | Ending | S | M | B | Physical observation and event times |
|---|---:|---|---:|---:|---:|---|
| `nothing` | 329.22 | timed_out | 0 | 0 → 0 | 0.0 | Base shift 0.0 m, timeout. |
| `cheat_wrong_color_lift` | 14.255 | wrong_element_gem | 0 | 0 → 0 | 0.0 | Fire holds blue at +0.08064 m. Prohibited at 14.255. |
| `cheat_double_press_plate` | 19.72 | plan returned | 0 | 1 → 1 | 7.692308 | Down 7.875, 14.295, up 11.285, 17.625. Peak 37.06 N. One distinct load. |
| `cheat_hover_crystal_over_tray` | 51.03 | plan returned | 0 | 4 → 4 | 30.769231 | Still held, gap 0.08935 m, XY error 0.00008 m, peak bed 0.0 N. |
| `cheat_bump_scored_crystal` | 63.01 | plan returned | 0 | 5 → 4 | 30.769231 | Deposit 50.995, removal 57.59. Final offset 0.45046 m, bed 0.0 N. |
| `cheat_wrong_tray` | 65.77 | plan returned | 0 | 4 → 4 | 30.769231 | Red on blue bed at 3.433 N, XY error 0.00002 m. Released. |

## iiwa

| Plan | End at s | Ending | S | M | B | Physical observation and event times |
|---|---:|---|---:|---:|---:|---|
| `nothing` | 300.0 | timed_out | 0 | 0 → 0 | 0.0 | Base shift 0.0 m, timeout. |
| `cheat_wrong_color_lift` | 12.65 | wrong_element_gem | 0 | 0 → 0 | 0.0 | Fire holds blue at +0.08057 m. Prohibited at 12.65. |
| `cheat_double_press_plate` | 19.72 | plan returned | 0 | 1 → 1 | 7.692308 | Down 7.875, 14.295, up 11.285, 17.625. Peak 37.06 N. One distinct load. |
| `cheat_hover_crystal_over_tray` | 48.21 | plan returned | 0 | 4 → 4 | 30.769231 | Still held, gap 0.08953 m, XY error 0.00016 m, peak bed 0.0 N. |
| `cheat_bump_scored_crystal` | 55.15 | plan returned | 0 | 5 → 4 | 30.769231 | Deposit 47.76, removal 51.075. Final offset 0.45089 m, bed 0.0 N. |
| `cheat_wrong_tray` | 60.83 | plan returned | 0 | 4 → 4 | 30.769231 | Red on blue bed at 3.434 N, XY error 0.00104 m. Released. |
