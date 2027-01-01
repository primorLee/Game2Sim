# Moving Out 2 · Two mobile movers at a timed loading bay

**Ability tested** Time pressure. The question is whether two movers can overlap trips without obstructing the single-file receiving area. The [starter][starter] asks one robot to choose a route. This [task][proposal] varies when the second mover starts its return to the pickup bench. All scored plans use the same scene, mechanics, and controller.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| Crew | A round starts | One controller operates both movers | 1–4 players. Dual Mover Mode supports 2 movers on one controller | [Team17][faq], [GamesRadar+][pad], [A-to-J][play] | 2 mobile Pandas | Own choice to retain coordinated handling and travel without network timing |
| Manifest | The layout resets | All required items start outside the truck | Job-specific objects of different sizes and weights | [SMG Studio][smg], [GamingTrend][gt] | 1 cabinet and 4 cartons | Own choice to require one common lift in the reference plans and two subsequent trips per side |
| Handling | A load is lifted or pushed | Physics determines its motion | Heavy loads can benefit from help. Exact mechanics unknown | [SMG Studio][smg], [LadiesGamers][switch], [A-to-J][play] | 2.45 kg cabinet and 0.48 kg cartons with tabs | Own choices for frictional grasps, with no attachment or required hand count |
| Delivery | An item is inside, supported, released and still | Add one distinct delivery after a dwell | Packing matters when items remain present. Exact trigger unknown | [SMG Studio][smg], [Twinfinite][stars] | 0.250 s continuously | Own detector rejects an overhang, a held object and an airborne pass |
| Displacement | An item ceases to qualify | Revoke immediately and reset its dwell | Cargo can fall back out. Exact scoring transition unknown | [A-to-J][play] | 0 s grace | Own choice to keep placed loads physically relevant |
| Completion | All items qualify together | End in success | 1 star for passing the timed job. Pro time has a separate reward | [Twinfinite][stars], [LadiesGamers][switch], [A-to-J][play] | 1 pass star for 5 of 5 | Test the normal pass only |
| Deadline | The last tick ends short of the goal | End in timed loss | Job-specific. No matching layout | [SMG Studio][smg], [GamingTrend][gt] | 75 s | Measured on separate development layouts, with a whole-second cutoff chosen here |
| Administrative cap | An uncapped attempt stalls | Stop and label it separately | No equivalent used | Own choice | 112 s | Bound compute with the tested rule disabled |

### Physical definition of a delivery

[Detector](env/detect.py) uses a conservative local box around each item. The cabinet half-extents are 386, 161 and 140 mm, including pulls and lifting cleats. Cartons use 108, 81 and 131 mm, including the tab. Project the rotated box onto world X and Y. All edges must lie within one receiving stand, including the boundary. The wide stand measures 836 × 540 mm and the narrow one 336 × 1222 mm. Both tops are 535 mm high. The source stand, floor, truck bed and other cargo cannot supply delivery support.

Every 2 ms the item must exert a positive normal contact force above 0.00001 N on the same stand and have no robot contact above that threshold. Its free-joint speed norms must be below 0.010 m/s and 0.10 rad/s. The start and end samples must be 125 consecutive time intervals apart. Losing any condition restarts the timer. The two scored surfaces and the pickup locations are defined in [layout.py](env/layout.py). Nominal destination points are planner waypoints. An alternative policy may choose any qualifying spot.

## Kept, changed, left out

| Kept | Changed for embodied control | Left out |
|---|---|---|
| Team relocation under a clock, variable loads and a shared truck | Two physical arms on force-limited planar mobile bases. One task controller commands both | Networking, animated movers and other jobs |
| Assistance on a bulky object | Two end grips are useful. A one-handed policy is legal and has no score penalty | Assist settings, explicit grab links and automatic attachment |
| Cargo remains present and can be displaced | Free six-degree-of-freedom objects, lifting tabs and two level stands, one single-file | Item disappearance, damage and breakage |
| Travel between pickup and truck | Original dock geometry, randomized pickup positions and nominal slots | A particular map, character, artwork or asset from the game |
| Passing a timed job | Calibrated deadline, release detector, tie-break and secondary progress score | Pro time, optional tasks and campaign progression |

## Scoring, start, and end

1. Build a new world state, reset the arms above the cleats, settle for 0.35 s and start at zero. All conditions share the seed and start digest. The controller has no right to edit the physical state after reset.
2. [Game.tick](env/rules.py) grants and revokes distinct credits. The benchmark score equals 100 times the fraction currently delivered. The game score is the timed pass star, 1 for a complete job and 0 otherwise. Each missing load costs 20 benchmark points.
3. Evaluate completion before the clock on the same tick. A fifth credit exactly at 75.000 s wins. Otherwise the trace ends with `deadline` and a list of missing items. Both the deadline and the separate `administrative_cap` set `timed_out`. They have different final events.
4. In `lose_rule_off` the same serial plan runs with `deadline` disabled. The cap stays on. The independent diagnostic `--off delivery` latches XY entry alone. It records `invalid_credit` for any credit lacking full validation. This is the only prohibited event. Waiting, collisions, dropping, solo handling and unconventional paths are legal. Their consequences follow from the physics and the clock.

**Calibration.** The eight uncensored pairs in [controls.csv](results/controls.csv) on seeds 5400–5407 gave a slowest staggered completion of 55.218 s and a fastest serial completion of 95.578 s. Their midpoint is 75.398 s. We rounded to 75 s and fixed it before the evaluation. With `delivery` relaxed the held-carton shortcut wins. With just the clock removed it still fails. [Tests](tests/test_rules.py) cover settling, loss of credit, the last tick and the cap.

## Evidence and limits

These sources describe *Moving Out 2* around release and in the publisher's later FAQ. None establishes a build-specific detector, a timing tie-break or an in-game time for this original layout. The designer describes [items intended for several movers][smg]. [GamingTrend][gt] distinguishes solo and cooperative handling, while [A-to-J][play] describes dragging and faster handling with help. We therefore measure the effect of a second grasp without declaring solo delivery impossible. The cited accounts describe grabbing, releasing and cargo falling out, but leave the exact moment of credit unresolved.

Sources checked 31 December 2026 (UTC).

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
