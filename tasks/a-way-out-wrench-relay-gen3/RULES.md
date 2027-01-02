# Workshop wrench relay

The goal is to transfer one tool to a partner on the far side of the workshop partition. The benchmark starts after the receiver has already moved to the other side.

## Rules

The Wrench Relay sections of [Shacknews, Chapter 1](https://www.shacknews.com/article/103871/a-way-out---chapter-1-escape) and [Prima Games, Chapter 1](https://primagames.com/NEWS/A-WAY-OUT-CHAPTER-1-ESCAPE) describe the workshop, one player's empty-handed exit, the bin in front of a vent and the partners' exchange of the tool. These sources support the sequence. They give no physical dimensions, timing thresholds or numerical score for this exchange. The quantities below are benchmark choices.

| Event | Evidence in the game | Simulation rule and reason |
|---|---|---|
| Clear the vent | A partner moves the bin in the supply room | The bin moves on a 255 mm guide. Travel over 190 mm clears the grip area and earns one mark. Both comparison plans take this step. |
| Open the grille | Prima describes opening the vent after moving the bin | Slide the 65 g cover along its 260 mm track. More than 235 mm of travel with both fingers on the handle for 30 ms is required. The cover must remain clear. The same preparation is required when testing the scanner with its alarm off. |
| Lift the tool | The player inside takes the wrench | Both sender fingers contact a single free body, with its origin above 65 mm and at least 150 mm to the sender's side for eight 100 Hz samples. This separates a lift from nudging the handle. |
| Present at the divider | The workshop has a detector and a vent | The centre enters a 48 mm band across the divider. Either port centre is 162 mm off the midline. The lateral tolerance is 102 mm and the vertical interval is 45–206 mm, bounded by physical posts, a sill and a lintel. A valid presentation follows a lift. The bin and grille must both be clear. |
| Trigger the scanner | The players transfer the metal tool through the vent | Entering the amber opening triggers the alarm immediately. This is a rule on tool-centre position. There is no electromagnetic sensor model. Disabling `scanner` removes only this alarm. |
| Hand over | The player gives the wrench to a partner | Both pairs of fingers must contact the unsupported tool in the opening for 12 consecutive samples at 100 Hz. Its origin must be above 76 mm and it must not rest on the sill. A 100 ms unattended sill rest invalidates a direct exchange. These thresholds distinguish deliberate overlap from a brush and from sequential pickup. |
| Pull clear | The receiver leaves with the tool | For eight consecutive samples only the receiver grips the tool, its origin is over 155 mm into the receiving side and over 66 mm high. |
| Deliver | The tool has reached the far side in the partner's possession | A tray makes completion observable. The wrench must be released, supported by the tray, upright within a vertical dot product above 0.995, centred within 22 mm, and within 2 mm of tray height for 20 samples at 100 Hz. |

## Kept, changed, left out

| In the workshop exchange | In the two work areas | Result |
|---|---|---|
| Locate a wrench in the workshop | Pick the loose tool from the sender's bench | Kept |
| One partner walks through the detector empty-handed | The receiver starts on that side | Left out |
| Walk to the supply room and find the vent | Two fixed workspaces share a divider | Changed |
| A bin blocks access | Push a guided bin away from the vent | Kept |
| Kick the cover open | The sender slides a handled metal grille aside | Changed |
| Keep the wrench out of the metal detector | The striped opening triggers an immediate alarm | Kept |
| Coordinate the two sides of a vent | Both arms must reach a common opening | Kept |
| Pass the wrench through the opening | Both hands hold one unsupported tool during transfer | Kept |
| Receiver takes the wrench away | Receiver alone carries the wrench clear | Kept |
| Get the wrench out of the workshop | A released delivery on a marked tray ends this segment | Changed |
| Avoid attention from guards | No characters, dialogue or distractions | Left out |
| Subsequent window exchanges and cell inspection | The later checkpoints are outside the workshop | Left out |

The scope ends with delivery past the workshop detector. This is one exchange in Wrench Relay. It does not include the subsequent route back to the cells. The source specifies a handover but gives no numerical time for it. Disabling `handoff` permits a sequential pickup and still requires a receiver-only carry and a released delivery.

## Scoring, start, and end

The score for the source objective is a binary proxy, 1 only on successful delivery and 0 otherwise. The six distinct marks are `bin_clear`, `sender_lift`, `presented`, `shared_grip`, `receiver_carry` and `delivered`. Benchmark score is 100 times the number of earned marks divided by six, rounded to two decimals. No mark repeats. In the diagnostic allowing sequential pickup, a successful run without a shared grip earns 83.33.

The sender starts above the wrench. The receiver starts beside the obstruction. The grille starts closed. The tray is empty. The bin and tray belong to the receiver side. The initial wrench centre and tray vary by up to 6 mm along the transfer axis and by 90 and 84 mm across it, respectively. Each seed pair holds both positions fixed. The two scripts make one different decision, which opening to use.

The alarm ends a run immediately. Crossing outside the port bands (`outside_port`), falling more than 50 mm below the surface (`tool_lost`), or parking the tool at the destination without a qualifying handover (`no_handoff`) fails. A plan returning before completion also fails. A separate watchdog times out at 120 simulated seconds.

## Why the shortcut matters

In the shortcut, the sender releases the wrench onto the sill and retracts. The receiver picks it up later and physically deposits it on the same tray. It can satisfy the final pose test. The absence of a shared hold is the reason it fails. The extra experiment switches off only `handoff` to confirm this.

The source game was not run for this contribution. The controls establish what this simulation measures. The assignment of a numerical score and the direct grip requirement are open to review.

## Robot variants

All three folders use the same seeds, physical task layout, rule timers, success thresholds and simulator clock (time factor 1.0). Policy computation pauses that clock. A model can take longer to reach a waypoint. The minimum commanded duration is the larger of the scripted duration and the largest absolute joint displacement times 2.25 s/rad. Gen3 also allows at least 3.8 s per metre of tool travel. The seven-axis arm uses the Menagerie force bounds of 105 Nm on the first four axes and 52 Nm on the remaining three. Continuous joints use a ±4π software window. The joint gains are tuned for position tracking. The controller lengthens large joint moves and Cartesian transfers. The flange carries the Panda parallel hand.
