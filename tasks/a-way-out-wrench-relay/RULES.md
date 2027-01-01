# Workshop wrench relay

The goal is to transfer one tool to a partner on the far side of the workshop partition. The benchmark starts after the receiver has already moved to the other side.

## Rules

The Wrench Relay sections of [Shacknews, Chapter 1](https://www.shacknews.com/article/103871/a-way-out---chapter-1-escape) and [Prima Games, Chapter 1](https://primagames.com/NEWS/A-WAY-OUT-CHAPTER-1-ESCAPE) describe the workshop, one player's empty-handed exit, the bin in front of a vent and the partners' exchange of the tool. These sources support the sequence. They give no physical dimensions, timing thresholds or numerical score for this exchange. The quantities below are benchmark choices.

| Event | Evidence in the game | Simulation rule and reason |
|---|---|---|
| Clear the vent | A partner moves the bin in the supply room | The bin moves on a 255 mm guide. Travel over 190 mm clears the grip area and earns one mark. Both comparison plans take this step. |
| Lift the tool | The player inside takes the wrench | Both sender fingers contact a single free body, with its origin above 65 mm and at least 150 mm to the sender's side for eight 100 Hz samples. This separates a lift from nudging the handle. |
| Present at the divider | The workshop has a detector and a vent | The centre enters a 48 mm band across the divider. Either port centre is 162 mm off the midline. The lateral tolerance is 102 mm and the vertical interval is 45–206 mm, bounded by physical posts, a sill and a lintel. A valid presentation follows a lift. The vent requires the bin to be clear. |
| Trigger the scanner | The players transfer the metal tool through the vent | Entering the amber opening triggers the alarm immediately. This is a rule on tool-centre position. There is no electromagnetic sensor model. Disabling `scanner` removes only this alarm. |
| Hand over | The player gives the wrench to a partner | Both pairs of fingers must contact the unsupported tool in the opening for 12 consecutive samples at 100 Hz. Its origin must be above 76 mm and it must not rest on the sill. A 100 ms unattended sill rest invalidates a direct exchange. These thresholds distinguish deliberate overlap from a brush and from sequential pickup. |
| Pull clear | The receiver leaves with the tool | For eight consecutive samples only the receiver grips the tool, its origin is over 155 mm into the receiving side and over 66 mm high. |
| Deliver | The tool has reached the far side in the partner's possession | A tray makes completion observable. The wrench must be released, supported by the tray, upright within a vertical dot product above 0.995, centred within 22 mm, and within 2 mm of tray height for 20 samples at 100 Hz. |

## Kept, changed, left out

| Element | Treatment |
|---|---|
| Cooperative roles | The same rigid wrench changes hands in a single MuJoCo world. No ownership flag, kinematic attachment, teleportation or automatic alignment moves it. |
| Route choice | Two tabletop openings replace the walk between the detector and the vent. Adjacent seeds exchange their positions and the bin follows the vent. Cyan trim identifies the vent. Yellow striping marks the detector. |
| Robot adaptation | The catalog's humanoid suggestion is for the shaft climb. This part needs two fixed workspaces, two grippers and one physical exchange. The 42 g tool is a light replica with two raised grip blocks. The 360 g bin slides along a guide. |
| Direct contact | The published walkthroughs specify passing the tool. The precise overlap requirement is our operational definition. Disabling `handoff` permits sequential pickup. It still requires a receiver-only carry and a released placement. |
| Story and locomotion | The grate starts open. The game also has movement between rooms, distractions, other checkpoints and subsequent uses of the tool. Those are outside this level. |

## Scoring, start, and end

The score for the source objective is a binary proxy, 1 only on successful delivery and 0 otherwise. The six distinct marks are `bin_clear`, `sender_lift`, `presented`, `shared_grip`, `receiver_carry` and `delivered`. Benchmark score is 100 times the number of earned marks divided by six, rounded to two decimals. No mark repeats. In the diagnostic allowing sequential pickup, a successful run without a shared grip earns 83.33.

The sender starts above the wrench. The receiver starts beside the obstruction. The tray is empty. The bin and tray belong to the receiver side. The initial wrench centre and tray vary by up to 6 mm along the transfer axis and by 90 and 84 mm across it, respectively. Each seed pair holds both positions fixed. The two scripts make one different decision, which opening to use.

The alarm ends a run immediately. Crossing outside the port bands (`outside_port`), falling more than 50 mm below the surface (`tool_lost`), or parking the tool at the destination without a qualifying handover (`no_handoff`) fails. A plan returning before completion also fails. A separate watchdog times out at 120 simulated seconds.

## Why the shortcut matters

In the shortcut, the sender releases the wrench onto the sill and retracts. The receiver picks it up later and physically deposits it on the same tray. It can satisfy the final pose test. The absence of a shared hold is the reason it fails. The extra experiment switches off only `handoff` to confirm this.

The source game was not run for this contribution. The controls establish what this simulation measures. The assignment of a numerical score and the direct grip requirement are open to review.
