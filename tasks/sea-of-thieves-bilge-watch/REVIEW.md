# Self-review · Unitree G1

**Level 2/5. Pictures 4/5.** On our inventory of a solo flooding incident, eight lines are kept, five changed and three missing. That gives 10.5/16 (65.6%). A whole voyage would score lower.

**Robots.** [Unitree G1](../sea-of-thieves-bilge-watch/) walks with two Dex3-1 hands. [OmniPick](../sea-of-thieves-bilge-watch-panda/) pairs a Ridgeback with a Panda and Franka Hand. [Gen3](../sea-of-thieves-bilge-watch-gen3/) uses a Ridgeback and a Franka Hand. Each ran all 64 combinations of condition and seed alone. The [Dex3-1 exchange](../sea-of-thieves-bilge-watch-gen3/HAND.md) on Gen3 is supplementary.

**What works.** On 40000 this robot saved the hull in 58.098 s. The reversed order sank it at 11.792 s. Removing only the inlet flow let that order finish at 45.476 s. The [paired audit](results/audit.csv) and [common prefix](results/prefix.csv) check the decision independently of the video.

**Change first.** The guided plank and the bank of blue balls in the [close view](results/media/detail.jpg) simplify the most recognizable tools. A closer adaptation would require carrying wood, drawing actual liquid and discharging it over the rail. A separate test with people who do not know the title could establish recognition.

| Question | Answer | Evidence |
|---|---|---|
| 1. Recognizable without a title? | Not shown | The [hold](results/media/deck.jpg) suggests a wooden ship. The author knew the title before looking. There was no blind viewer |
| 2. A complete game level? | No | This is a constructed incident. [Rules](RULES.md#kept-changed-left-out) exclude sailing and further attacks. The incident itself runs from reset to a terminal event |
| 3. Essential parts present? | Yes | For this incident the [inventory](RULES.md#kept-changed-left-out) covers rising water, continued leaks after bailing, permanent repairs and sinking. See [the loss](../sea-of-thieves-bilge-watch/results/media/lose.mp4) at 11.792 s on G1 |
| 4. Real physical work? | Yes | At 8.382 s the hand loads the rocker. At 19.302 s the far plank seals after 240 ms. [Contact records](results/actions.csv) and the [win](results/media/win.mp4) show six withdrawals. No tool is attached to a hand |
| 5. Scores as in the game? | No | The HUD ends at 100 at 58.098 s. The 80-point partial scale, low-water target and bell are local. [Outcome rules](RULES.md#scoring-start-and-end) |
| 6. Materials? | Yes | [Deck](results/media/deck.jpg) and [equipment](results/media/detail.jpg) show different grain on boards, rope, metal edges and worn paint |
| 7. Light? | Yes | In [the working view](results/media/work.jpg), window light crosses the floor and lamps illuminate the timber. Shadows under the mechanism have readable edges |
| 8. Shapes? | No | The spheres in [the close view](results/media/detail.jpg) are rigid payloads. The liquid column shows a balance. The display does not capture liquid motion |
| 9. Finished place? | Yes | [Whole scene](results/media/deck.jpg) has beams, barrel hoops, ropes and a visible exterior beyond the windows |
| 10. Same camera scene? | Yes | The [live sample](results/media/online.jpg) and [head view](results/media/head.jpg) show the hand approaching the mechanism. Both clients use Isaac RTX through [capture.py](capture.py) |

**Other faults.** A lighter fixture led to a [hip strike](results/media/contact.mp4) at simulation time 32.098 s on 40003. Two of 120 extra references also ended in body contact. [Support bounds](results/ground.json) show up to 6.52 mm of visible overlap with the deck. The fixed, instrumented fixtures replace loose tools. Swapping only the inlet rates separates the two reference orders. Other successful [orders](results/alternatives.csv) rule out a claim that only one first move works.

**Inventory gap.** No additional terminal condition was identified for the chosen incident. Its scope omits the wider game. **Not checked.** No calibrated game timing, hydrodynamics, external replication, vision-only play or real robot.

## Route comparison

Read B as one bucket, N as the near patch and F as the far patch. The [16-seed panel](results/alternatives.csv) gave 4/16 saves with `BNBBBF`, 0/16 with `BFNBBB` and 8/16 with a three-load plan. Going straight to the far breach saved none. These are extra orders on the scored seeds.

Next we fixed two orders and ran each at both inlet assignments on 60 additional layouts, 41000–41119. This follow-up was chosen after observing the first panel. Each cell gives rescues in 60 attempts. The [G1](../sea-of-thieves-bilge-watch/results/routes.csv), [Panda](../sea-of-thieves-bilge-watch-panda/results/routes.csv) and [Gen3](../sea-of-thieves-bilge-watch-gen3/results/routes.csv) tables include the failed prefixes. No outcome was discarded.

| Order | Faster inlet | G1 | Panda | Gen3 |
|---|---|---:|---:|---:|
| `BNBBBF` | near | 45 | 23 | 24 |
| `BNBBBF` | far | 0 | 0 | 0 |
| `BFNBBB` | near | 0 | 0 | 0 |
| `BFNBBB` | far | 0 | 60 | 60 |

In the first row all three succeeded on 23 paired starts, G1 alone on 21 and G1 and Gen3 on one. All failed on 15. In the last row G1 ran out of time on every attempt. The two middle rows all sank. The result compares whole robot-controller combinations. Changing the chassis, end effector, timing and control law together does not isolate the cause.

We found one discrepancy between the mobile arms across the 240 matched runs. On 41110 both caught 36. Gen3 sealed the fast inlet 22 ms sooner and the slow one 42 ms sooner. The water saving is 0.488 × 0.022 + 0.052 × 0.042 = 0.01292. Their 2 ms final levels were 7.99588 and 8.00880. A [post hoc step check](results/boundary.csv) used both 41110 and 41111. At 1 ms Gen3 reached 7.99808 and Panda 8.02230 on 41110. This single pair cannot establish a general ranking.
