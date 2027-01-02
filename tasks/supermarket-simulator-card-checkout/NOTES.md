# Development notes

## The brief

[Proposal #36](https://github.com/primorLee/Game2Sim/issues/36) asks whether to transfer the customer's subtotal or the running turnover to a card reader. Change that one choice in a shared policy. Scan six items for two baskets, release them at the exit and key in both purchases. A separate bypass carries all goods too high to read. [RULES.md](RULES.md) identifies the source of each rule and what was left out.

## Measurements of the robot

The gantry is a reduced model of the [igus DLE-RG-0002](https://www.igus.com/product/dle-rg-0002?artnr=DLE-RG-0002) with a [Hand-E style tool](https://assets.robotiq.com/website-assets/support_documents/document/online/Hand-E_Aubo_InstructionManual_HTML5_20190501.zip/Hand-E_Aubo_InstructionManual_HTML5/Content/6.%20Specifications.htm). A fixed station makes the entire workload reachable. The simplified axes have no mobile base, belts, tracking backlash or cable collisions. The vertical shaft is cosmetic. The moving hand and pads collide with the scene. Gravity compensation is ideal.

| Measure | Value | Compared with |
|---|---|---|
| Travel | 400 × 400 × 150 mm, Z offset 17 mm | Manufacturer workspace. All targets fall inside it |
| Payload | 1.07 kg moving hand plus at most 0.12 kg | 2.5 kg gantry limit. Original 36 × 38 × 48 mm cartons and 70–120 g masses are design choices |
| Hand | 50 mm rated stroke, 48 mm open in the plan, 31 mm closing target | A 36 mm carton stops closure by contact. The keypad uses a 2 mm gap |
| Grip | 20 N limit per finger, pad friction coefficient 1.2 | Nominal capacity 48 N versus 1.18 N maximum static weight. This is a force ceiling, not a measured load rating |
| Speed | Seed 0 sampled at 20 Hz reaches 0.330 m/s loaded and unloaded, 0.090 m/s per finger | [Gantry family](https://www.igus.com/robotics/xyz-gantries) up to 0.5 m/s and gripper specification up to 0.15 m/s |
| Transfer | First carton on seed 0 starts closing at 1.514 s and leaves the counter by 1.856 s. Release starts at 4.368 s and placement registers at 4.498 s | The six measured peak centre heights are between 114 and 115 mm. Key travel peaks near 5.17 mm against a 3 mm threshold |

The 0.52 kg X bridge and 0.28 kg Y carriage are design estimates for two nested slides. Only the hand and pads collide with the task objects. The rails and frame show the mechanism without modeling structural contact or exact clearances. Axis force limits of 45 N, slide gains, key stiffness, damping and pad shape are engineering choices. The gripper uses a joint equality between fingers, no equality to an item. Cubic motion profiles limit target speed and acceleration. A 2 ms time step, elliptic cone and stiff pad contacts reduce slip.

## Done

- Layout generator v1 was scanned on seeds 200–359. Three deliberately broken inputs test reach, spacing and hand clearance.
- The first plain scene ran the four conditions on 16 seeds. After adding the surface details and camera changes, all conditions were run again. Compare the submitted table with the included recordings using [audit.py](audit.py).
- On development seed 102, halving the physics step to 1 ms preserved outcomes in all four conditions and in the positive shortcut control. The high route completes only with the scan requirement off. It still earns no scan credit.
- On seed 105, a 60 s idle test checks that contact settling stays below 0.1 mm. A full idle policy times out without a sale.
- The first visual pass obscured the fingers. The wrist camera now sits lower. The 42° station camera covers the frame and moving tool over the joint ranges. A projection check of the 58 mechanical shapes at all 32 joint-limit combinations put their bounding boxes inside the 16:9 view. This checks framing, not occlusion. Both films use three simulated cameras, a 1× time base, a drawn HUD and a 1.5 s final hold. The [preview](https://github.com/primorLee/Game2Sim/issues/36#issuecomment-8276786843) shows the close view and the full station.
- Code 7dbfad5 produced all 72 rows. On the same Windows CPU, a separate local clone at 9dbc4e0 and a fresh Python 3.12 environment with the declared dependencies reproduced all 72 rows and their event traces. The included 16 winning recordings were also checked separately. No cross-platform run is claimed.
- Additional probes outside the table used seeds 806–810. Entering 793 instead of 372 cents for customer two was rejected. Re-entering 372 using the public motion API completed the sale. On the next seed, 389 and 391 failed against a 390-cent bill and 390 succeeded. An out-of-turn carton did not add to the receipt, an offset approach missed a grasp, and a held key registered once.

## Open

Human review of the evidence, scope confirmation, and independent reproduction are outstanding. No comparison to the actual commercial game has been run. Scanning is based on location and contact, with no orientation or optical test.

## Failed, and why

A development probe descended diagonally toward the first carton on seed 101. The fingers disturbed it before the grasp and no lift registered. The reference controller keeps the approach and vertical lowering separate. A wrong card amount remains recoverable. The losing script stops voluntarily, so a rejected payment is not a claim about an irreversible loss in the game.
