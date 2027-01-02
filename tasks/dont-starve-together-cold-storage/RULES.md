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

| Element | Status | Implementation |
|---|---|---|
| Perishable inventory | Kept | Track each type and remaining fraction separately |
| Food-specific lifetime | Kept | The six- and ten-day values above |
| Normal passage of time | Kept | 480 simulated seconds per day |
| Food expiring into Rot | Kept | Zero or negative remaining life |
| Raw food eligibility | Kept | All five types can enter either store |
| Competition for inventory space | Kept | A case can occupy only one free slot |
| Salt preservation | Kept | 0.25 of the normal rate |
| Ice preservation | Kept | 0.50 of the normal rate |
| Visible freshness | Changed | An exact integer percentage replaces the approximate indicator |
| Free slots and stacks | Changed | Two salt and three ice cells, one sealed case in each |
| Loading interaction | Changed | A guided lid, rigid cases and physical transfers replace inventory clicks |
| Departure and scoring | Changed | Begin preservation at switch release, then inspect at the end of day four |
| Nutrition and penalties | Left out | Stale counts as edible while positive |
| Cooking and recipes | Left out | No conversion to a new food |
| Seasons, wetness and temperature | Left out | One baseline spoilage rate |
| Gathering, construction and enemies | Left out | Begin at the prepared workbench |

Eight kept, four changed and four left out. This is a complete inventory decision within an open-ended survival game. The bench, daylight scene, exact gauges and departure test are original. No named level or official score is asserted.

### Which two portions need salt?

For lifetime D in days, initial percentage p, button release at t seconds and store rate r, compute

```text
remaining days = D × p / 100 − t / 480 − r × (4 − t / 480)
```

Round to seven decimal places. Positive life survives. During packing all food ages normally. From departure onward a rack item ages at full rate. The solver advances the quiet interval analytically. No object moves by script.

| Rack cell | 1 | 2 | 3 | 4 | 5 | Salt |
|---|---|---|---|---|---|---|
| Seed 12000 | Pumpkin 23% | Monster meat 25% | Berries 77% | Carrot 31% | Meat 27% | 2 and 5 |
| Seed 12001 | Monster meat 23% | Pumpkin 25% | Berries 77% | Meat 31% | Carrot 27% | 1 and 4 |

The shortest lives in the first row are 1.50 and 1.62 days. Pumpkin at 23% still has 2.30 days. Choosing the two smallest numbers sends meat to ice. It expires before inspection. Both plans visit the five rack cells in order and both must operate the lid and switch. Turning off `ice_penalty` gives ice the salt rate while leaving every physical event, tool call and elapsed second intact.

Adjacent seeds share rack offsets and all five readings. Four names exchange positions between short- and long-lived food, giving disjoint correct pairs. Exactly one pair works across the packing window. Each low band draws two distinct readings from 22–25% and 26–32% respectively. The reserve portion draws 76–94%. A separate `twin` check holds the names and poses fixed and exchanges two percentages. The shortcut leaves the longest-lived item out. Disabling `full_load` allows the rack item to age normally.

## Scoring, start, and end

Each seed shuffles the five names along a rack with 70 mm spacing, offsets the starting centres by up to 4 mm in x and 8 mm in y and varies the freshness panel. A paired control changes the panel alone. The geometry, nominal cell centres and [constants](env/rules.py) are public. The actual offsets stay inside the environment. Every portion has the same 42 × 38 × 48 mm rigid case of mass 45 g. This controls for grasp shape and isolates the storage choice.

- **Pull open.** The 190 g inspection cover rides a passive 275 mm prismatic guide. The 114 × 230 × 10 mm slab and 44 × 32 × 42 mm grip form one rigid body. The guide has a 9 N·s/m damper limited to 35 N and zero spring stiffness. Count net opening travel only while both finger contacts on the lid assembly exceed 0.10 N. At least 160 mm of that travel and a displacement of at least 255 mm register an opening. The load channel identifies the assembly, without resolving grip versus slab.
- **Lift.** A case centre must clear 115 mm while both fingers report contact above 0.01 N. Merely sliding an item into a slot earns no credit.
- **Five deliveries.** After a lift the centre must lie within 22 mm of a slot centre and within 5 mm of the 62 mm nominal height. Its up-axis projection must exceed 0.985, speed must stay below 0.012 m/s and spin below 0.18 rad/s. Contact with the correct tray must exceed 0.02 N, and summed fingertip contact must be at most 0.001 N. Sustain this for 100 ms, with checks every 10 ms. Moving out revokes credit.
- **Push closed.** The return needs at least 160 mm net closing travel under a pad load above 0.05 N with a finger gap below 12 mm. The seal registers below 8 mm residual travel. Opening beyond 14 mm breaks it. Storage assignments at seal, press and release must agree.
- **Departure.** The spring switch has a 12 mm joint limit. Finger contact above 0.05 N and travel above 7 mm must overlap for three successive 2 ms steps. Record the load then require at least 150 ms, return below 1 mm and contact below 0.01 N. The assignment at release must equal the assignment at press.
- **Reject.** The prohibited endings include `open_box` for a missing opening or seal, `broken_seal` for reopening, `disturbed_storage` for changed assignments, `invalid_storage` for invalid or duplicate cells, and `incomplete_storage` for an omitted portion. No spoilage credit is available in those cases. Returning without completing the operation ends as `stopped`. The 75 s watchdog includes homing. Only `safety_timeout` sets `timed_out`.
- **Score.** `source_score` counts unrotted portions at the checkpoint, a resource measure. `benchmark_score` is 20 times this count. All five must survive a valid departure to end as `preserved`. Otherwise a valid departure ends as `rotted`. The departure is a mandatory sub-goal, with no independent bonus.

The physical detectors are in [env/trial.py](env/trial.py). [audit.py](audit.py) checks the evidence independently of the simulator.
