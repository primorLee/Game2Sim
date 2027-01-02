# Can one decision rule play both inventories?

[Read the inventory](results/pairs.csv) · [Win](results/media/win.mp4) · [Wrong allocation](results/media/lose.mp4) · [Loss of grip](results/media/slip.mp4)

The rack positions and five percentage readings are identical within each of eight pairs. Both correct Salt Box cells change. A deterministic policy that only sees those positions and percentages and has no seed or identity information gives the same answer to both. It can therefore win at most one of each pair. This bound also applies in expectation to independent random guesses. It does not bound policies that see the names, case art or an identifier leaking the seed.

Run `python "$T/pairs.py"` in the Panda folder. It reads archived panels and physical deliveries, enumerates all ten choices per seed and checks the unique surviving choice at both 0 and 75 s. Food margins decrease linearly throughout packing, so the endpoint checks cover every intermediate duration. The full policy still has to execute the physical actions. Swapping two readings with labels fixed is a second test in [robustness.csv](results/robustness.csv).

## Contact and timing

Median values over the 16 winning trials, except the last line which is a separate grip reduction on seed 100. Each column links to an offline audit.

| Quantity | [Panda](results/audit.json) | [iiwa 14](../dont-starve-together-cold-storage-iiwa14/results/audit.json) | [Gen3 on wheels](../dont-starve-together-cold-storage-gen3/results/audit.json) |
|---|---:|---:|---:|
| Loaded opening, mm | 255.02 | 255.07 | 255.10 |
| Loaded closing, mm | 258.62 | 261.05 | 258.33 |
| Residual gap at departure, mm | 3.59 | 3.61 | 1.44 |
| Peak switch travel, mm | 9.04 | 9.11 | 8.98 |
| Peak switch force, N | 3.42 | 3.44 | 3.41 |
| Drop after reducing the force limit, mm | 131.95 | 132.27 | 131.32 |

All three bodies reached the same verdicts across 64 formal trials each. The mobile Gen3 additionally rolled into position before opening. The [wheel audit](../dont-starve-together-cold-storage-gen3/audit.py) compares unwrapped wheel rotation with measured base travel. Motor torque, mounting and the controller differ across bodies. Their times do not measure an intrinsic ranking of the arms.

## Ten-question self-review

This assessment concerns the perishability and inventory decision in an open-ended game. The reference is the [Salt Box](https://dontstarve.wiki.gg/wiki/Salt_Box) and [Ice Box](https://dontstarve.wiki.gg/wiki/Ice_Box/DST) interaction. The [rule table](RULES.md) cites food lifetimes separately. Times below use the first robot's winning film unless marked otherwise.

| Question | Answer | Evidence or remaining gap |
|---|---|---|
| 1. Recognizable without a title? | Not shown | The early bench view shows separate trays and food types. There was no blind recognition test. |
| 2. Complete original round? | No | [The four-day check](env/rules.py#L122) ends a custom packing round. It omits gathering, building and surviving the trip. |
| 3. Important elements retained? | Yes | Eight of sixteen rows remain. Perishability, inventory limits and different storage rates determine which food rots. See [loss at 44.92 s](results/traces/lose-12000-0.jsonl). |
| 4. Real work? | Yes | The pull registers at 5.69 s. Five two-pad lifts occur at 10.06, 14.66, 19.27, 24.29 and 30.22 s. The lid seats at 40.94 s. The button releases at 45.866 s. [Event log](results/traces/win-12000-0.jsonl) |
| 5. Same scoring? | No | At 45.866 s all five remain edible. The losing meat is short by 0.4268 days. The game has Rot, while the 100-point scale and departure test were added. |
| 6. Materials? | Yes | [Close view](results/media/detail.jpg) shows grain, metal trim, glass and distinct food inserts. The identical cases control grasp difficulty. |
| 7. Lighting? | Yes | [Overview](results/media/overview.jpg) shows window light, cast shadows and highlights. The near side of the arm is dark at some angles. |
| 8. Shapes? | Yes | At 10–12 s the case and opposing pads are visible. Food relief is stylized and cannot deform inside the rigid cases. |
| 9. Finished room? | Yes | At the start the [bench and window](results/media/overview.jpg) have a landscape, shelving, tools and a lamp. The backdrop is static. |
| 10. Same model view? | Yes | [Wrist view](results/media/onboard.jpg) shows handle contact. The inset at 10.06 s uses the same Isaac RTX assets as live observation. |

Level 2/5. Pictures 5/5 by this author-side check. The [iiwa film](../dont-starve-together-cold-storage-iiwa14/results/media/win.mp4) shows more elbow occlusion, and the [Gen3 film](../dont-starve-together-cold-storage-gen3/results/media/win.mp4) opens on the approach. Use the inset to inspect grip when the main view is occluded.
