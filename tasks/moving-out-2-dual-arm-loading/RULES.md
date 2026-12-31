# Moving Out 2 · Two Panda arms at one loading bay

**Ability tested: time pressure.** In a timed move, the team must fit all requested items into a truck. In this tabletop adaptation, two arms first share a long load. Can one arm start work on a carton while the other is still loading, and leave enough room for both to finish in time?

The [Game2Sim starter][starter] changes the route of one mobile robot. [This proposal][proposal] fixes the routes of two arms and changes the start times of their carton transfers. Each plan faces the same geometry, grasping problem and clock.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| Crew | A round starts | One controller commands both movers | 1–4 players. Dual Mover Mode lets one pad control 2 movers | **Source** [Team17][faq], [GamesRadar+][pad], [A-to-J][play]. **Own choice** of hardware | 2 fixed Pandas, 1 controller | Isolate the timing of two manipulators without navigation or network delays |
| Manifest | The seed sets the starting layout | Every required item starts outside the bay | Varies by job. Loads can differ in size and weight | **Source** [SMG Studio][smg], [GamingTrend][gt]. **Own choice** of count | 1 long rail and 4 cartons | The rail allows a shared grasp. Two cartons per arm permit repeated decisions about overlap |
| Delivery | One whole item stays in the bay, supported, released and still for the dwell interval | Add that item to the delivered set once | Packing matters with disappearance on delivery off. Exact detector unknown | **Source** [SMG Studio][smg], [Twinfinite][stars]. **Own choice** of detector | 0.250 s continuously | Reject a fly-through, a held load or a bounce |
| Displacement | An item ceases to qualify before the round ends | Remove its credit immediately and restart its dwell on re-entry | Cargo can roll back out. Exact scoring update unknown | **Source** [A-to-J][play]. **Own choice** of revocation | 0 s grace | Keep early placements physically relevant to later moves |
| Completion | All distinct items qualify together by the last allowed tick | End the round successfully | 1 star for passing a timed job. Pro time has a separate reward | **Source** [Twinfinite][stars], [LadiesGamers][switch], [A-to-J][play] | 1 pass star for 5 of 5 | Isolate the normal pass objective |
| `deadline` | The last allowed tick ends with the manifest incomplete | End with a timed loss | Level-specific. No matching game layout | **Source** [SMG Studio][smg], [GamingTrend][gt]. **Measured** robot times, **own choice** of cutoff | **29 s** | Calibrate to the actual work on this table |
| Administrative cap | The trial reaches the independent simulation limit incomplete | End the trial and record an administrative timeout | No equivalent used | **Own choice** | 40 s | Bound the cost of a stalled policy, including with the deadline off |

### Physical definition of a delivery

**Own choices.** The receiving area is x ∈ [−390, 390] mm and y ∈ [60, 340] mm. At y = 0 two dividers, 24 mm thick and 105 mm high, extend from |x| = 76 to 485 mm. The resulting 152 mm gap fits one 82 mm carton at the reference orientation. The entire horizontal footprint of every collision box of an item must fit inside the marked rectangle, including the rail handles. Visual markings play no role. The deck must support the item and neither arm may be in contact with it. Linear speed must stay below 0.010 m/s and angular speed below 0.10 rad/s. These tolerances admit small residual motion at rest. The dwell spans 125 intervals of 2 ms. Any interruption resets that item's timer. All five timers must qualify on the same tick.

The two low dividers leave a shared opening. The reference plans carry the long rail over the dividers and route the cartons through the gap. These are motion choices. The scorer gives no bonus for a prescribed route, grip, transport order, continuous lift or number of hands. A slid item can qualify after release and settling. A perfectly lifted item can still miss the bay.

## Kept, changed, left out

| Mechanic | Treatment | Reason |
|---|---|---|
| Timed loading with persistent cargo | Kept | Earlier placements take space and can move during later transfers. The optional [delivery removal and time extensions][smg] are off |
| Two movers handling a bulky object, then splitting up | Kept as a strategy | [Heavier items encourage teamwork][smg]. Physics determines whether one gripper can deliver the rail |
| Grab, move and release | Changed | Two-finger contact and friction replace [button controls][smg]. There is no automatic attachment or snap to a target |
| Narrow passage and truck packing | Changed | The [moving and packing problem][play] becomes a shared entrance and one flat receiving area. Direct deck support excludes stacking |
| Solo balancing and additional players | Left out | One-arm tests keep the two-arm scene and masses fixed. [The game can change difficulty with player count][faq] |
| House navigation, destructible obstacles, special moves and other modes | Left out | One loading station isolates scheduling. There is no separate throw command or scripted damage |
| Pro time, side objectives and campaign progress | Left out | Other stars could reward decisions unrelated to passing this job |

## Scoring, start and end

- The **source score** (`source_score`) is the pass component alone, 1 star for completion and 0 otherwise. In a rule-off trial it describes completion under the modified rules. It is never a measured outcome from the commercial game.
- The **benchmark score** (`benchmark_score`) is our progress measure, 20 points per currently delivered item, from 0 to 100. Four valid items at expiry yield 80 points and a loss. Repeated entries cannot earn duplicate points.
- Each seed resets the robot and cargo. No delivery, time or credit carries over. The clock starts after reset and counts simulated time only. One tick is 0.002 s, an implementation choice.
- Check completion on the deadline tick before expiring the clock. A delivery that still needs one more tick loses. Either clock ending the trial sets `timed_out`. The last event distinguishes the timed objective from the administrative cap.
- Switching off `deadline` removes only the timed objective. The same serial plan must then finish with the original detector, motions, layout and cap. On development seeds 3000–3011, the slowest staggered run took 22.596 s and the fastest of both serial orders took 34.586 s. We rounded the midpoint (28.591 s) to the nearest whole second before testing. See [development data](results/diagnostics.csv).

## Other characters

None. The second arm receives commands from the same policy as the first.

## What the player cannot do

The forbidden outcome is **credit for an item that fails the delivery test**. The trace event `invalid_credit` appears in [the prohibited event list](task.json). Merely entering the bay while held is allowed. Counting that entry as a delivery is the error. The diagnostic version that awards credit on first entry tests whether the shortcut would exploit a weaker scorer. It changes the delivery check independently of the clock.

## Plans

| Plan | What it does | Result in the game | Rounds played in the game |
|---|---|---|---:|
| `win` | Carry the rail together, then overlap compatible parts of the carton transfers | Untested | 0 |
| `lose` | Carry the rail together, then run the same carton transfers one at a time | Untested | 0 |
| `shortcut` | Bring the last carton into the bay while keeping hold of it | Untested | 0 |
| `nothing` | Leave the starting layout alone until the clock expires | Untested | 0 |

See [simulation results](README.md#results). No trial in the original game was used for calibration.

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
