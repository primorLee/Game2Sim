# Wrench relay from workshop to cell

Move the same loose wrench through the vent, return it through the bars between two empty-hand checks, then hand it to the partner in the clear cell. The receiver starts beyond the workshop detector. The two arms exchange roles twice.

## Rules

The Wrench Relay sections of [Shacknews, Chapter 1](https://www.shacknews.com/article/103871/a-way-out---chapter-1-escape) and [Prima Games, Chapter 1](https://primagames.com/NEWS/A-WAY-OUT-CHAPTER-1-ESCAPE) describe the workshop, one player's empty-handed exit, the bin in front of a vent and the partners' exchange of the tool. Both guides describe the pat-down and return pass. Shacknews also describes the pass into a cell free of guards. Both describe the final hiding place. Two independently driven carriages now span three different physical locations. The same wrench stays in the simulation throughout. They give no physical dimensions, timing thresholds or numerical score for this exchange. The quantities below are benchmark choices.

| Event | Evidence in the game | Simulation rule and reason |
|---|---|---|
| Clear the vent | A partner moves the bin in the supply room | The bin moves on a 255 mm guide. Travel over 190 mm clears the grip area and earns one mark. Both comparison plans take this step. |
| Open the grille | Prima describes opening the vent after moving the bin | Slide the 65 g cover along its 260 mm track. More than 235 mm of travel with both fingers on the handle for 30 ms is required. The cover must remain clear. The same preparation is required when testing the scanner with its alarm off. |
| Divert attention | The partner keeps the workshop lookout busy | B must hold an empty hand at the conversation marker for 250 ms, within 35 mm per horizontal axis and 30 mm vertically. A lift outside this interval triggers an alarm. Dialogue is abstracted. |
| Lift the tool | The player inside takes the wrench | Both sender fingers contact a single free body, with its origin above 65 mm and at least 150 mm to the sender's side for eight 100 Hz samples. This separates a lift from nudging the handle. |
| Present at the divider | The workshop has a detector and a vent | The centre enters a 48 mm band across the divider. Either port centre is 162 mm off the midline. The lateral tolerance is 102 mm and the vertical interval is 45–206 mm, bounded by physical posts, a sill and a lintel. A valid presentation follows a lift. The bin and grille must both be clear. |
| Trigger the scanner | The players transfer the metal tool through the vent | On the first crossing, entering the detector opening triggers an alarm. The checkpoint has its own barred opening 1.5 m down the line. This is a rule on tool-centre position. There is no electromagnetic sensor model. Disabling `scanner` removes only this alarm. |
| Hand over | The player gives the wrench to a partner | Both pairs of fingers must contact the unsupported tool in the opening for 12 consecutive samples at 100 Hz. Its origin must be above 76 mm and it must not rest on the sill. A 100 ms unattended sill rest invalidates a direct exchange. These thresholds distinguish deliberate overlap from a brush and from sequential pickup. |
| Pull clear | The receiver leaves with the tool | After each transfer the new holder grips with both fingers for eight consecutive samples, clear of the other fingers, over 155 mm into the receiving side and over 66 mm high. |
| Travel with the wrench | The pair move between locations while one carries the tool | The two force-limited carriages each move 1.5 m twice. A transfer requires both encoders within 15 mm of the active station. Positions come from the live physics state. |
| Pass inspection | The partner without the tool is checked first | While B holds the wrench clear, A must present an empty hand over the inspection mark for 250 ms. The centre must be within 35 mm on each horizontal axis and 30 mm vertically of the target, 190 mm high. Re-entering the divider too early fails. |
| Return through the bars | The waiting partner passes the wrench back | B offers through the barred route. A takes it with the same 120 ms shared support and 80 ms extraction requirements. Then B must clear the other inspection point empty while A holds the tool. |
| Choose the clear cell | One cell is under inspection | The green route is revealed after the return carry. Entering before the second check or using the red route triggers the search alarm. A passes to B under the same physical requirements. |
| Deliver | Hide the wrench after the cell transfer | A tray sits behind a solid cistern. Five sightlines from one fixed point in the aisle to the two grip tops, ring and fork tips must all intersect the cistern face. The wrench must be released, supported by the tray, upright within a vertical dot product above 0.995, centred within 22 mm, and within 2 mm of tray height for 20 samples at 100 Hz. |

## Kept, changed, left out

| In Wrench Relay | In the three stations | Result |
|---|---|---|
| Divert attention from the pickup | B holds the diversion position while A lifts | Changed |
| Find the wrench in the workshop | Pick up the free tool on A’s bench | Kept |
| One partner exits empty-handed through the detector | B starts beyond the detector | Left out |
| Reach the supply room | The supply side starts across the workshop wall | Changed |
| Move the bin blocking the vent | B pushes the bin along its guide | Kept |
| Kick the vent open | A slides the metal cover by its handle | Changed |
| Keep metal out of the detector | Entering the detector with the wrench ends the run | Kept |
| Pass the wrench through the vent | A and B support opposite grips of one tool | Kept |
| Carry it away on the far side | B extracts it alone and carries it to the next station | Kept |
| Keep the tool with the partner waiting at the bars | B holds it while A is checked | Kept |
| Pass the pat-down empty-handed | A presents an unladen gripper over a marked region | Changed |
| Give the tool back through the bars | B offers and A takes the wrench | Kept |
| The other partner can now pass inspection | B presents an empty gripper while A holds the tool | Changed |
| Distract the guards by talking | No dialogue or characters | Left out |
| Find a cell without guards during the search | Choose the free side after the checkpoint | Kept |
| Pass to the partner in that cell | A and B exchange the wrench for a third time | Kept |
| Hide it behind the toilet | B hides it on a support behind a solid cistern, out of view of the aisle probe | Changed |

The guides establish the order of the handovers. In the workshop, B carries the wrench away. After the checkpoint, A carries it to the cell block. Both arms move on rails over the full 3 m. The lamps and hand symbols identify the current role of each port and inspection point. The physical overlap thresholds, inspection zones and colour code are benchmark choices. There is no free walking, spoken conversation or simulated guard AI. The visibility test samples five tool points from one observer, so it does not establish invisibility from every viewpoint.

## Scoring, start, and end

The diversion, open grille, correct station and final concealment are gates. Each completed milestone earns one mark, at most once. The benchmark score is 100 times the mark count divided by twelve, rounded to two decimals. The source objective uses a binary proxy, 1 for a secured wrench and 0 otherwise. The original chapter has no published score for these actions.

| Stage | New marks in order | Running total |
|---|---|---|
| Workshop | `bin_clear`, `sender_lift`, `presented`, `shared_grip`, `receiver_carry` | 5 |
| Checkpoint | `first_clear`, `bars_grip`, `return_carry`, `second_clear` | 9 |
| Cell | `cell_grip`, `cell_carry`, `delivered` | 12 |

A starts above the wrench. B starts beside the bin. Both carriages start at zero. The grille starts closed and the concealed pad is empty. Tool and tray positions vary by up to 6 mm in the transfer direction and by 90 and 84 mm transversely. Each consecutive pair of seeds holds both positions fixed and swaps the workshop routes. The free cell alternates between pairs, independently of the first opening. It is shown only after the second extraction.

The two main plans differ only in their choice of the first opening. Disabling `scanner` removes just that initial metal alarm. Crossing outside the openings, dropping the tool more than 50 mm below the surface, attempting a blocked transfer, or finishing the plan without delivery fails. An incomplete trial times out at 120 simulated seconds. Partial credit is retained after failure.

## Why the shortcut matters

A releases the wrench on the sill and withdraws. B takes it later. With the rule on, the first extraction fails after three marks (25 points). Disabling only `handoff` permits that initial sequential pickup. The later two direct transfers, both inspections and the final release are still mandatory. A successful relaxed run has eleven marks (91.67 points). Two other controls skip the first check or deliberately enter the occupied cell. The second can fail even after both earlier transfers have succeeded.

The source game was not run for this contribution. Physical tolerances and point values were chosen for the benchmark.

## Robot variants

All three folders use the same seeds, physical task layout, rule timers, success thresholds and simulator clock (time factor 1.0). Policy computation pauses that clock. A model can take longer to reach a waypoint. The minimum commanded duration is the larger of the scripted duration and the largest absolute joint displacement times 2.25 s/rad. Gen3 also allows at least 3.8 s per metre of tool travel. The seven-axis arm uses the Menagerie force bounds of 105 Nm on the first four axes and 52 Nm on the remaining three. Continuous joints use a ±4π software window. The joint gains are tuned for position tracking. The controller lengthens large joint moves and Cartesian transfers. The flange carries the Panda parallel hand.
