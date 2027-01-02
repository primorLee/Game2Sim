# Factorio · Universal Robots UR5e

## Rules

Sources: [Factorio](https://wiki.factorio.com/Transport_belt) and [Iron plate](https://wiki.factorio.com/Iron_plate) and [Iron gear wheel](https://wiki.factorio.com/Iron_gear_wheel). The room and fixture are original. The sources describe the activity, not the exact layout. All geometry, thresholds and scoring conversions below are benchmark choices unless identified as recipe data.

One accepted ore becomes one iron plate after 3.2 s. Two plates become one gear after 0.5 s. One gear and one plate issue two belt pieces after another 0.5 s. Inputs are debited on request, the next action waits for the machine, and the output servo is capped at 1 N. The two rigid pieces must rest on the tray for eight checks after crossing y = 0.27 m. Four feeds demonstrate the competing recipe. A valid batch using three is also legal.

| Evidence | Test and purpose |
|---|---|
| Cover | Finger contact while the shutter travels over 75 mm. The panel initially obstructs a top grasp. |
| Handle | Both jaws on the handle near its start (under 13 mm travel) and again past 43 mm. A single poke is insufficient. |
| Button | Finger contact above 0.005 N with travel over 6 mm. Re-arm under 2 mm, so holding is one stroke. |
| Lift | Require the two jaws on the same dynamic object above 103 mm after the interlocks. A tabletop shove is insufficient. |
| Seat | Body centre within 6 mm per horizontal axis and 2 mm of the nominal height, upright cosine above 0.992, translation components below 0.018 m/s and angular components below 0.15 rad/s. Require direct surface support, no other body contact, and eight 50 Hz samples. This excludes flyovers and drops still in motion. |
| Loss | Losing a seat revokes its live credit. An accepted furnace feed cannot be spent twice. |

Push back the feed guard, grasp and pull the feeder engagement lever, then press the mill and assembly keys. Both mechanical interlocks must register before a lift can count. A spring button or sliding handle can move without earning credit. Sensors use measured geometry and contact, never the plan name. No attachment constraint carries a prop.

## Kept, changed, left out

One ordinary round reduced to the proposed part. Counts in order: 6, 5, 3.

| Element | Treatment |
|---|---|
| Iron ore input | Kept |
| One plate per ore | Kept |
| Two plates per gear | Kept |
| Base crafting times | Kept |
| Belt ingredient competition | Kept |
| Two belts per craft | Kept |
| Limited stock | Changed |
| Parallel powered smelting | Changed |
| Physical feed guard and keys | Changed |
| Mechanical output tray | Changed |
| Single bench scale | Changed |
| Mining | Left out |
| Power network | Left out |
| Research and combat | Left out |

## Scoring, start, and end

Spend a batch of four ore on an iron gear and two transport belts. Leave at least one plate for final assembly. Start with a closed guard, no completed stages, free objects on the table and the tool above the cell. The displayed source score is the issued belt count (0 or 2). Benchmark progress is 100 times (smelts finished + first gear stage + supported output pair) / 6. After an authorized assembly the tray advances and both pieces must reach the outlet supported and nearly still. They are preloaded surrogates for machine output. No two belts means no win. The plan `reserve` competes with `all_gears` under the same seed. Only `plate_cost` is removed in the diagnostic. The shortcut misses the assembly key by stopping above it. Pressing repeatedly cannot mint additional plate stock. Explicit submission without meeting the goal ends incomplete. An administrative limit of 160 s catches stalled trials. Time factor across arms is 1.0. The video speed label changes playback only.
