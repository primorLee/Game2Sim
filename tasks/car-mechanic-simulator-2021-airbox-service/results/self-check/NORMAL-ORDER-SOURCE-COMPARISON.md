# Source mode and complete-round comparison (engineering candidate only)

**Source scope:** Car Mechanic Simulator 2021, a complete regular/Normal Order from offer to successful Finish Order and credit reward, using one authored small engine-related repair (air-filter replacement), not an exact reproduced source seed, exact named car, or the first Story Order. The earlier submission specifically modeled a component of Story Order 1; that was not a complete Story Order. The actual first Story Order also requires brake pads, fuel pump, oil filter, tires and several fluid services (public [walkthrough](https://www.youtube.com/watch?v=39lT0Gm3XMg), [story guide](https://prodigygamers.com/2021/08/15/car-mechanic-simulator-2021-first-car-luxor-baronne-1977-guide/)). Those are not silently treated as completed.

Source evidence for the new round:
- [Commission types / real gameplay screenshots](https://www.gamepressure.com/car-mechanic-simulator-2021/commission-types/z0ebf3): a regular offer arrives through the order phone; offers vary in complexity and expire before acceptance. The car status exposes the repair list, condition percentage, and undiscovered faults; qualifying parts may be drawn from existing inventory. Finishing the order pays credits; abandoning it does not.
- [Replacing Parts / real gameplay screenshots](https://www.gamepressure.com/car-mechanic-simulator-2021/replacing-parts/z2ebf5): under-hood work can be carried out without raising the car; hood access, disassembly prerequisites, inspection, replacement from stock/shops, and reassembly matter.
- [Diagnostic gameplay video](https://www.youtube.com/watch?v=jGTEEEybFEI): public metadata describes examination and undiscovered parts; [complete Normal Order gameplay video](https://www.youtube.com/watch?v=mRj6f-Kgfmw) identifies a full regular order with a different car. The video streams were not accessible for playback here; the detail list below is based on the published guide text and images, with video metadata only as a cross-check, not a frame-by-frame video proof.
- Existing source [air-filter procedure walkthrough](https://www.youtube.com/watch?v=_H2mf1opD7g&t=342s) identifies filter access/removal, sourcing and fitting by chapter metadata; the complete video stream was not accessible. The new round is a deliberately authored game-mode instance, not a claim that a particular recorded normal job has this exact inventory.
- Additional independent gameplay account [Normal Orders and workshop operation](https://www.italkgames.com/commentary/car-mechanic-simulator-2021-commentary/car-mechanic-simulator/) reports that normal jobs typically involve only a small number of replacements. A real player discussion [undiscovered repair parts](https://steamcommunity.com/app/1190000/discussions/0/3057367774856782005/) specifically mentions air-filter clips and the air filter among common diagnostic components. These support the small repair scope and physical clip access but do not establish an exact one-part recorded job seed. The actual [Story Order 1 gameplay chapter list](https://www.youtube.com/watch?v=RKr7tyrHiWk&t=1871s) locates the air-filter procedure at 31:11 and the final overall order at 36:56; that broader original story job is not claimed here.

| Game-mode feature | Status | Current embodied implementation |
|---|---|---|
| A regular service offer is available before acceptance | Kept | Actual JOB terminal begins in Offered state |
| Regular offer expires if not accepted | Kept | Authored 30 s finite offer expiration; exact original source timing not asserted |
| Player selects/accepts offer | Changed | Physical terminal spring press with sustained native contact instead of phone GUI |
| Service car/workbay | Changed | Original partially modeled vehicle, already positioned at workbay rather than complete car transport |
| Engine-related repair category | Kept | One authored normal order in engine category |
| An unknown faulty component appears in the Car Status list | Kept | “Part not discovered” until actual native inspection |
| Examination identifies worn part and durability | Changed | Native wrist camera current exposed part ray; recorded physical condition not guessed |
| Open bonnet for engine access | Kept | Physical native hinge |
| Remove obstructing fasteners/cover first | Kept | Two native retainer slides and actual supported cover dependency |
| Access worn air filter | Kept | Physically remove and set aside worn filter |
| Inventory with part conditions | Kept | Original seeded stock parts and visible percentages |
| New stock purchase / shop UI | Missing | Existing eligible stock is already available; a purchase is unnecessary for this order |
| Install compliant replacement with minimum durability | Kept | Actual seated filter and source-derived minimum requirement |
| Restore parts removed during service | Kept | Native lid, both retainers, and closing bonnet required |
| Finish order only once repair list satisfied | Changed | Actual physical JOB terminal validation instead of radial menu |
| Source credits on completion, no pay if unfinished | Kept | Credits awarded once on native qualified finish; authored amount not an exact game payout |
| Source game XP and broader garage progression | Missing | Credits/terminal outcome reproduced, XP and subsequent order browsing omitted |

11 kept, 4 changed, 2 missing: weighted 13 /17 = **76.5%** structured feature correspondence, as an independently authored scope-level inventory. This is not evidence that an unviewed specific game video matches the task pixel-for-pixel, and it is not a formal item6 yes yet. Complete-round definition remains subject to independent maintainer judgment. All game artwork and code replaced by original authored physical geometry. Only the current physically qualified source may be used as evidence after native replay and model runs.

## FAQ item 6 / Q2: whole-order boundaries, source anchors and real native replay

The authored scenario is a complete small **regular/Normal Order (Engine
repair)**, as the original game calls this mode, with one authored air
filter work item already supplied by existing stock. It is not a claim
that a particular commercial-game mission seed/car has the same state.
The source anchors below are the published guide sections describing the
original mode, not invented timestamps from unavailable video playback.
The complete regular-order video titled
[Car Mechanic Simulator 2021 Normal Order gameplay](https://www.youtube.com/watch?v=mRj6f-Kgfmw)
corroborates the mode by its public metadata; its video stream was not
available to inspect directly.

| Original game mode / source anchor | Actual native start/state before phase | Current native event and trace/movie reference | Actual native phase end |
|---|---|---|---|
| **Normal Order offer/acceptance**, [Commission types](https://www.gamepressure.com/car-mechanic-simulator-2021/commission-types/z0ebf3): a regular phone offer is accepted before expiry | Live Engine repair offer; unknown part, 100 credits, initially closed/rebuilt housing | KUKA exact `3c7a4a7c64`, seed81, `results/traces/win-81-0.jsonl`: actual JOB cap contact0.0667s and depression13.78mm, `order_accepted` at native6.2667s. This is the same full native win MP4 from reset, not a cropped repair clip. | Accepted order, no payment; list remains unknown until inspection. |
| **Car Status and diagnostic/replacement checklist**, same [Commission types](https://www.gamepressure.com/car-mechanic-simulator-2021/commission-types/z0ebf3) plus [Replacing parts](https://www.gamepressure.com/car-mechanic-simulator-2021/replacing-parts/z2ebf5): expose and identify worn components, then remove obstructing parts | Accepted order, closed engine access, old element hidden in retained housing | Actual native `hood_opened`68.2833s, left/right `unlock`85.2667/99.65s, `lid_parked`119.85s, wrist camera ray `filter_examined`126.7833s (old12%), then `old_removed`140.7167s in the same exact seed81 trace/movie. | Checklist identifies Air Filter, old filter physically removed to discard support. |
| **Replacement and restoration**, [Replacing parts](https://www.gamepressure.com/car-mechanic-simulator-2021/replacing-parts/z2ebf5) and [source airbox clips description](https://steamcommunity.com/app/1190000/discussions/0/3828667551834621262/): choose a qualifying part, restore obstructing components | Worn filter out, two seeded physical stock parts (48%/92%), minimum80%, lid parked | Same native trace/movie `spare_installed`160.1167s (92%), `lid_installed`177.85s, `lock_left/right`191.95/210.9667s, physical `hood_prop_released`224.25s, actual settled `hood_closed_after_service`233.2333s. | A qualifying spare is installed, both retaining guides closed, bonnet physically settled; no payout yet. |
| **Finish Order and credits/end**, [Commission types](https://www.gamepressure.com/car-mechanic-simulator-2021/commission-types/z0ebf3): finish satisfied job to collect reward | Accepted, examined and fully restored work order; credits still100 | Actual second JOB cap press and `order_complete` at239.3167s, contact0.0667s, native condition92, credit120, total220; `trial_end` same instant. Exact native source score1 and benchmark100. The complete native movie maps every native interval, displays actual score/time/credits and ends on the actual accepted terminal state. | Order closed; credits220; actual source1/1 and benchmark13/13; repeat payout is independently rejected. |

**Q2 whole-order boundary verdict (separate from fidelity score):** yes for
this clearly named, authored complete Normal Order instance, from live
offer through diagnostic/repair to Finish Order and credits. It is not
a complete Story Order 1, a reproduced exact commercial-game seed or
full-game replication. The separate weighted source-feature fidelity
audit remains 13/17 (76.5%) for the modeled mode, including the deliberate
lack of a purchase step (eligible existing stock suffices) and broader
XP/garage progression. Source video playback was unavailable, and no
original-game frame timestamps or exact visual match are asserted.
The current exact source-specific raw and whole native movie SHA receipts separately verify these boundaries. The current xArm and Panda exact native traces independently establish the same complete-order phases below.

### Same complete-order boundaries in all three current native source traces

Native simulator time in seconds (not original-game playback timestamps); every trace is the current seed81 winning recorded run. Each begins at t=0 with actual mounted old part, closed retained lid/bonnet, unaccepted offer, credits100 and score0. Each terminates with real source1, credits220, thirteen unique events and actual hardware-bound reference control.

| Exact current robot | Live JOB offer accepted | Diagnostic/repair sequence | Restored and Finish Order |
|---|---|---|---|
| Panda 62a50ed2db | 6.2833s | Bonnet 61.9333s; unlock L/R 104.9000s/118.5833s; cover park 135.7167s; actual wrist inspection 141.2167s; old removed 156.8000s; 92% fitted 177.9833s | Lid 195.7333s; locks L/R 216.9667s/256.3833s; prop 288.9833s; settled bonnet 305.0333s; complete/credits220 311.4833s |
| KUKA 3c7a4a7c64 | 6.2667s | Bonnet 68.2833s; unlock L/R 85.2667s/99.6500s; cover park 119.8500s; actual wrist inspection 126.7833s; old removed 140.7167s; 92% fitted 160.1167s | Lid 177.8500s; locks L/R 191.9500s/210.9667s; prop 224.2500s; settled bonnet 233.2333s; complete/credits220 239.3167s |
| xArm6 4a1f6b91fc | 5.7833s | Bonnet 52.0833s; unlock L/R 97.0167s/112.4500s; cover park 132.1833s; actual wrist inspection 139.1667s; old removed 152.9333s; 92% fitted 172.3667s | Lid 190.1000s; locks L/R 203.0000s/222.2833s; prop 236.5500s; settled bonnet 249.7833s; complete/credits220 256.3500s |

Native trace reference for each robot: results/traces/win-81-0.jsonl in that exact task folder. The Panda source phase witness was independently obtained from immutable actual seed81–82 matrix archive before final native aggregate; the final merged official strict receipt contains the exact same event trace bytes. Native win/loss movies and trace SHA are available through each task README direct links.
