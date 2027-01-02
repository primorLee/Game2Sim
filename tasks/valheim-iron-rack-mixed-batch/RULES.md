# Valheim · One mixed batch at an iron cooking station

One player already has a built station, firewood, two boar cuts and three lox cuts. The goal is to collect all five cooked portions while each is still edible. Valheim is a sandbox. This is a bounded cooking order with an original physical station, no named campaign level and no native points table.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| Fire | A fire burns below the station | A slot can cook | Fire below, no separate rack fuel | [Station](https://valheimdb.com/building/iron-cooking-station), [processing](https://valheim.source.gs/processing/) | Same dependency | One ignition lasts for this batch |
| Occupancy | A piece is on a free hot bay | Its own cooking clock advances | 5 slots | [Five-slot station](https://valheimwiki.net/en/buildings/iron-cooking-station) | 5 | Each can take a single portion |
| Boar | The cut reaches the first threshold | Edible cooked boar | 25 s | [Boar recipe](https://valheimcheats.com/item/rawmeat) | 25 s | Unscaled |
| Lox | The cut reaches the first threshold | Edible cooked lox | 60 s | [Lox recipe](https://valheimcheats.com/item/loxmeat) | 60 s | Unscaled |
| Burn boar | Leave even a cooked cut on the hot grate | It becomes coal | 50 s total | [Boar timing](https://valheimcheats.com/item/rawmeat) | 50 s | Count from the start of heating |
| Burn lox | Leave the larger cut too long | It becomes coal | 120 s total | [Lox timing](https://valheimcheats.com/item/loxmeat) | 120 s | Count from the start of heating |
| Stock | Reset the order | Load the prep board | Player's choice | Benchmark choice | 2 boar, 3 lox, 1 log | Fits one full rack. No spare portion |
| Access | Pull the loaded drawer | Enable use of the fuel | Inventory | Benchmark choice | Finger contact below 40 mm and above 100 mm of rail travel | A physical store for wood |
| Feed | Lift the log, set it down, then push it along the feed | The firebox holds the fuel | Interact with the fire | Benchmark choice | Over 93 mm travel, at least 5 finger contact samples | Excludes a direct drop at the target |
| Ignite | Press the bellows after the log settles | Fire starts | Fire already available or fueled | Benchmark choice | Over 16 mm, rearm below 9 mm | Physical ignition step |
| Collect | A carried portion rests on the platter | Credit edible food until disturbed | Item in inventory | Benchmark choice | 0.40 s stable, all five together | Visible unambiguous collection |
| Budget | Time reaches the limit without an earlier terminal result | Timeout | No order deadline | Benchmark choice | 360 s | Stalls terminate. The heat windows create the actual pressure |

## Kept, changed, left out

| Area, thing, or mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Iron cooking station | Kept | Supports both boar and large lox cuts |
| Fire underneath | Kept | A cold grate never cooks |
| Five independent slots | Kept | Up to five simultaneous clocks, one occupant per bay |
| Separate wood supply for the fire | Kept | Fuel goes to the firebox. The rack consumes no wood |
| Raw boar meat | Kept | Cooks at 25 s |
| Raw lox meat | Kept | Cooks at 60 s |
| Cooked boar | Kept | Edible before 50 s of total heat |
| Cooked lox | Kept | Edible before 120 s of total heat |
| Coal | Kept | Irreversible loss of food, still a collectable object |
| Timing of retrieval | Kept | Removing the cut stops further heat |
| Inventory and load size | Changed | A board holds a fixed order of five, without spares |
| Lighting and tending the fire | Changed | One log and a bellows stroke last the whole attempt |
| Loading and unloading | Changed | Real contact on grates replaces an interaction with a hanging slot |
| Cooking feedback | Changed | Visible browning, char and a per-cut numeric display. No sound |
| Pickup | Changed | A stable platter holds the collected items in place of an inventory |
| Character and viewpoint | Changed | One robot with two RGB views in an original timber hall |
| Environment effects on the fire | Left out | Sheltered station, no rain, wind, smoke injury or fuel exhaustion |
| Using or eating the results | Left out | The order ends at collection |

10 kept, 6 changed, 2 left out. With a half for each change this is 13/18, about 72% of this activity. The selected batch starts with supplies at an existing station. Mining, hunting, construction and fighting are outside it.

## Scoring, start, and end

- The source measure is edible yield, 0–5. It counts distinct cooked portions currently settled on the platter after a verified lift. Moving one away removes its credit. Replacing the same portion cannot duplicate it. Coal and raw meat count zero.
- The benchmark gives 20 per edible portion. A fire, all five portions on the platter, a clear hand and 100 points complete the order. Five plated portions with a coal or a raw delivery normally end it unsuccessfully. The losing plan finishes the work so all five outcomes are visible. The 100-point scale, simultaneous collection, 360 s guard and final outcome names are benchmark conventions.
- At reset the drawer is closed, fire off, all counters zero, every cut raw. At a control tick the simulation updates fuel and fire, then exposure, then the platter, then timeout. If completion occurs on tick 36,000 it takes precedence. A policy that returns early fails. Game time advances by 0.01 s per command. Image reads and inference do not advance time.
- Exposure counts only valid contact ticks, including the first. At 2,500 ticks on heat a boar cut is cooked. At 5,000 it is coal, even if gripped. The lox limits are 6,000 and 12,000. When coal appears the display stops that clock. Removal pauses heat and recontact resumes it at any bay. Exact contact and tie handling are simulator conventions. [Boundary tests](tests/test_rules.py#L43) cover both species.

## Evidence of a physical operation

The [detector](env/detect.py) reads the last contact solve in each control interval. A verified lift needs both pads, no non-finger support and a center above 812 mm. A cut's center is the mean of its 27 contact vertices. The 714 mm deck supports the prep board, platter and grate. The carriage and bellows operate on real slide joints.

- **Log.** The split log starts in the drawer. Its center must reach the feed mouth supported only by the bench, above y = −447 mm. Travel starts on supported finger contact above y = −448 mm. It must stay within 40 mm of the feed centerline, within 2 mm of deck height plus 24 mm, upright with the local up dot world up above 0.994, and move at most 5 mm per sample along the lane. The last push sample needs support. The log then rests on the bench alone within 42 mm of y = −581 mm. A squared norm below 0.0025 on its six-component velocity is a numerical rest test combining angular and linear terms.
- **Grate.** Only one contacted grate can qualify. The center must be less than 52 mm laterally and 49 mm longitudinally from that bay's center. Two qualifying occupants cancel heat on that bay. A finger can still touch a cut while it heats. The five clocks are independent.
- **Platter.** The pan must be the only contact. The center must be within 269 mm horizontally and 43 mm front-to-back of the pan center, within 5 mm of expected height, and move by less than 0.38 mm on each axis per control step for 40 consecutive ticks. A clear hand requires the fingertip midpoint above 812 mm. No specific plate position is required by the score.

## Other characters

None. This is a single-player activity.

## What the player cannot do

The public policy sends actuator targets. It cannot set a pose, change a cooking state or submit a plate through the action interface. A lift, a hot bay and a settled plate all require physical evidence. During a reference transport, loss of exclusive two-sided pad contact emits `lost_grip` and ends the run. The reference labels its transport interval for this diagnostic. An external policy has no phase flag and must still satisfy the common physical and scoring gates.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| `win` | Load B1 and L1. Take B1 when it cooks. Then collect L1. Load L2, B2 and L3 and retrieve B2, L2, L3 | Five edible portions | 16 matched + 16 extra per model |
| `lose` | Use the first lox as the first cue. Keep every other decision the same | B1 becomes coal. Four edible | 16 per model |
| `lose_rule_off` | Repeat the delayed plan with `burn` disabled | Counterfactual five edible | 16 per model |
| `shortcut` | Light the fire and serve all raw portions directly | No edible portions | 16 per model |
| Extra diagnostic | Disable `food_only` only for the shortcut | A faulty benchmark gives 100 for five objects even though edible yield is zero | Seed 0 outside the table |
| `nothing` | Hold still | Timeout with zero | Seed 0 outside the table |

[Simultaneous ignition](results/stress.json) also tests all five slots occupied at once. The [paired motion test](results/pairs.json) compares both delayed runs at each recorded tick. The [timing test](results/timing.json) separately moves a fixed wait across a retrieval and probes the last edible tick. See [NOTES.md](NOTES.md) for the measured boundary on Hello Robot Stretch 3.

## Not found, or sources disagree

Checked 2 January 2027. The [station reference](https://valheimdb.com/building/iron-cooking-station) labels its data Valheim 1.0.20. Its capacity and both cooking times agree with the recipe links. [Hourglass Timer's station table](https://old.thunderstore.io/c/valheim/p/ZAP/Hourglass_Timer/v/1.0.0/) independently describes burning at twice the cooking time. It is a secondary guide for a timing display. The task has no dependency on it. [The station overview](https://valheimwiki.net/en/buildings/iron-cooking-station) also describes coal on overcooking. This is a comparison with published references. No game binary, timing capture from a particular client, exact original slot geometry or matching five-portion playthrough was available. The controller tick, resuming interrupted exposure, loading sequence, physical tolerances and order boundary are implementation choices.
