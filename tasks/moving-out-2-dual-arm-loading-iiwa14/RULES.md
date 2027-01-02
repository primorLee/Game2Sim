# Moving Out 2 · Two mobile movers at a timed loading bay

**Ability tested** Time pressure. The question is whether two movers can overlap trips without obstructing the single-file receiving area. The [starter][starter] asks one robot to choose a route. This [task][proposal] varies when the second mover starts its return to the pickup bench. All scored plans use the same scene, mechanics, and controller.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| Crew | A round starts | One controller operates both movers | 1–4 players. Dual Mover Mode supports 2 movers on one controller | [Team17][faq], [GamesRadar+][pad], [A-to-J][play] | 2 identical mobile arms per run | Own choice to retain coordinated handling and travel without network timing |
| Manifest | The layout resets | All required items start outside the truck | Job-specific objects of different sizes and weights | [SMG Studio][smg], [GamingTrend][gt] | 1 cabinet and 4 cartons | Own choice to require one common lift in the reference plans and two subsequent trips per side |
| Handling | A load is lifted or pushed | Physics determines its motion | Heavy loads can benefit from help. Exact mechanics unknown | [SMG Studio][smg], [LadiesGamers][switch], [A-to-J][play] | 2.45 kg cabinet and 0.48 kg cartons with tabs | Own choices for frictional grasps, with no attachment or required hand count |
| Delivery | An item is inside, supported, released and still | Add one distinct delivery after a dwell | Packing matters when items remain present. Exact trigger unknown | [SMG Studio][smg], [Twinfinite][stars] | 0.250 s continuously | Own detector rejects an overhang, a held object and an airborne pass |
| Displacement | An item ceases to qualify | Revoke immediately and reset its dwell | Cargo can fall back out. Exact scoring transition unknown | [A-to-J][play] | 0 s grace | Own choice to keep placed loads physically relevant |
| Completion | All items qualify together | End in success | 1 star for passing the timed job. Pro time has a separate reward | [Twinfinite][stars], [LadiesGamers][switch], [A-to-J][play] | 1 pass star for 5 of 5 | Test the normal pass only |
| Deadline | The last tick ends short of the goal | End in timed loss | Job-specific. Exact limit not verified | [SMG Studio][smg], [GamingTrend][gt] | 105 s | Whole-second benchmark cutoff checked against separate development layouts |
| Administrative cap | An uncapped attempt stalls | Stop and label it separately | No equivalent used | Own choice | 175 s | Bound compute with the tested rule disabled |

### Physical definition of a delivery

[Detector](env/detect.py) uses a conservative local box around each item. The cabinet half-extents are 386, 141 and 140 mm, including lifting cleats. Cartons use 108, 81 and 131 mm, including the tab. Project the rotated box onto world X and Y. All edges must lie within one marked receiving zone, including the boundary. The marked part of the wide stand measures 836 × 540 mm and the narrow one 336 × 1222 mm. Both tops are 535 mm high. The source stand, floor, truck bed and other cargo cannot supply delivery support.

Every 2 ms the item must exert a positive normal contact force above 0.00001 N on the same stand and have no robot contact above that threshold. Its free-joint speed norms must be below 0.010 m/s and 0.10 rad/s. The start and end samples must be 125 consecutive time intervals apart. Losing any condition restarts the timer. The two scored surfaces and the pickup locations are defined in [layout.py](env/layout.py). Nominal destination points are planner waypoints. An alternative policy may choose any qualifying spot.

**Separate supported push.** The wide stand has a physical top from y = 2.730 to 3.440 m. Only the last 540 mm, starting at the stripe at y = 2.900 m, can score. At release the cabinet is centred around y = 2.950 m. Its rear edge still overhangs the stripe. Both hands leave the top grips, descend behind the cabinet and push it across the deck with open jaws. This adapts the [packing and rearrangement][stars] problem. There is no reward or trigger for the push, and a controller that can place the cabinet directly inside may do so. [No-push control](results/controls.csv).

## Kept, changed, left out

The reference is the **main timed moving job of Billie's Bungalor**, the first Packmore home. Compare the route and pass condition in [the published playthrough description][video], [this level guide][home] and [the list of optional objectives][extras]. The first link describes a co-op run. For the comparison, one player uses [Dual Mover Mode][pad]. The cabinet, architecture, lighting and robot tools are original. We model the entire mandatory move as a smaller manifest in a single room with one exit, a transfer lane and a shared truck. This does not reproduce the map, optional stars or a particular recording.

| In the reference job | In this adaptation | Result |
|---|---|---|
| Required goods start in a home [1][home] | All five loose items begin inside the furnished room | kept |
| Remove goods through a doorway [2][home] | The main exit has two solid jambs and 2.26 m of clear width | kept |
| Cross from the home to the parked truck [3][extras] | Wheel across the short apron into a level-loading body | kept |
| Carry multiple loads and return for more [4][play] | Two return trips per rover | kept |
| A limited truck must fit all required cargo [5][stars] | One wide zone and a narrow single-file shelf constrain placement | changed |
| Small things and large furniture [6][video] | Five distinct loads of two sizes replace a larger mixed household manifest | changed |
| Furniture can be moved together [7][smg] | Both grippers can support the long item | kept |
| One person can command two movers [8][pad] | Independent mobile manipulators take tool queues or joint commands | changed |
| A player can slide and reposition items [9][video] | Open hands push the case while the stand supports it | kept |
| Loaded cargo can be displaced [10][play] | Physical displacement can remove credit | kept |
| Progress depends on loading [11][stars] | Require containment, release, support and 250 ms of rest | changed |
| The ordinary timed move earns a pass star [12][stars] | All goods have to count at once before time expires | kept |
| Other rooms, walls and alternative routes [13][home] | Only one extraction room and one exit | missing |
| Throw through a breakable window [14][home] | No window shortcut or throwing tool | missing |
| Sink, breaker and oven objectives [15][extras] | No optional-objective interactions | missing |
| Faster time reward and assist settings [16][switch] | Only the main timed pass | missing |

Eight kept, four changed and four missing give (8 + 4 × 0.5) / 16 = **62.5%**. The comparison concerns the main move only. The level review is an assessment by the contributors, and the reviewers decide whether compressing the rooms and manifest preserves the level.

## Scoring, start, and end

1. Build a new world state, reset the arms above the cleats, settle for 0.35 s and start at zero. All conditions share the seed and start digest. The controller has no right to edit the physical state after reset.
2. [Game.tick](env/rules.py) grants and revokes distinct credits. The benchmark score equals 100 times the fraction currently delivered. The game score is the timed pass star, 1 for a complete job and 0 otherwise. Each missing load costs 20 benchmark points.
3. Evaluate completion before the clock on the same tick. A fifth credit exactly at 105.000 s wins. Otherwise the trace ends with `deadline` and a list of missing items. Both the deadline and the separate `administrative_cap` set `timed_out`. They have different final events.
4. In `lose_rule_off` the same serial plan runs with `deadline` disabled. The cap stays on. The independent diagnostic `--off delivery` latches XY entry alone. It records `invalid_credit` for any credit lacking full validation. This is the only prohibited event. Waiting, collisions, dropping, solo handling and unconventional paths are legal. Their consequences follow from the physics and the clock.

**Calibration.** The 105 s cutoff is a design choice for the longer drive, fixed before the full run. On the eight development layouts 5400–5407, both plans were also tested with the deadline off. The slowest staggered completion across the three models was 79.076 s and the fastest serial one 126.214 s. [Controls](results/controls.csv) report all attempts. The shared planner allows extra time for alignment, lowering, lifting, landing, clearing and tucking on every model (1.48 times the nominal durations, rounded up to 20 ms). The same motions and layout are used throughout. The clock and contact checks run in simulation time.

**Contact protection.** At the first positive-force contact between the robots, both drives brake, the arms hold their measured joint targets and both grippers open. This applies to every driver. The clock keeps running, and goods can still fall, settle or lose credit. Robot-to-load and load-to-load contacts alone do not trigger it. This actuator safeguard is specific to the simulation. It neither awards points nor ends the trial.

**Detector probes.** With `delivery` relaxed the held-carton shortcut wins with invalid credits. With just the clock removed it still fails. [Tests](tests/test_rules.py) cover settling, lost credit, the last tick and the cap.

## Evidence and limits

These sources describe *Moving Out 2* around release and in the publisher's later FAQ. None establishes a build-specific detector, a timing tie-break or an in-game time for this original layout. The designer describes [items intended for several movers][smg]. [GamingTrend][gt] distinguishes solo and cooperative handling, while [A-to-J][play] describes dragging and faster handling with help. We therefore measure the effect of a second grasp without declaring solo delivery impossible. The cited accounts describe grabbing, releasing and cargo falling out, but leave the exact moment of credit unresolved.

The original source review was on 31 December 2026. The Packmore comparison and simulation changes were reviewed on 2 January 2027. No game files were used. The comparison uses the published description and guides. We have not verified frame timings or a particular game build. Timings and low-level tests come from the simulator.

- [Dave Lockman, lead designer at SMG Studio][smg], 2 June 2023, Assist Mode and grab controls.
- [Team17 support FAQ][faq], 4 June 2025, multiplayer and difficulty.
- [GamesRadar+ local co-op guide][pad], August 2023, Dual Mover Mode.
- [Chris Jecks, Twinfinite][stars], Xbox Series X, 10 August 2023, stars and packing.
- [James Luff, LadiesGamers][switch], Switch, 16 August 2023, Heavy Lifting.
- [Manuel, A-to-J Connections][play], Switch, 17 August 2023, cargo, shared handling and scoring.
- [Noah Rigsby, GamingTrend][gt], 30 August 2023, timed delivery and solo versus co-op.

[starter]: https://github.com/primorLee/Game2Sim/blob/main/STARTER_IDEAS.md#load-parcels-before-a-deadline
[proposal]: https://github.com/primorLee/Game2Sim/issues/17
[smg]: https://news.xbox.com/en-us/2023/06/02/moving-out-2-accessibility/
[faq]: https://support.team17.com/en/articles/317003-moving-out-2-faqs
[pad]: https://www.gamesradar.com/moving-out-2-crossplay/
[stars]: https://twinfinite.net/ps4/moving-out-2-review/
[switch]: https://ladiesgamers.com/moving-out-2-review/
[play]: https://a-to-jconnections.com/gaming/moving-into-the-multiverse-a-moving-out-2-review
[gt]: https://gamingtrend.com/reviews/moving-out-2-review-i-like-to-move-it-move-it/

[video]: https://www.youtube.com/watch?v=b_hqkFfntlY
[home]: https://familygamesquad.com/moving-out-2-achievements-packmore/
[extras]: https://www.powerpyx.com/moving-out-2-all-optional-objectives/
