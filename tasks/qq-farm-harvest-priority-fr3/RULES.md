# QQ Farm · Protect the harvest

> Each fruit hangs 114 mm above the soil at reset, measured at the centre. A point constraint at the end of its 35 mm stem resists gravity. A downward constraint reaction exceeding 1 N during an upward pull releases just that fruit. This threshold is an experimental setting. Detachment alone gives no credit. Harvest requires a detached crop held on both sides above 151 mm for six samples.

## Rules

This is an original physical experiment about harvest order. The references describe the older QQ Farm. Exact numerical settings below are benchmark choices, not an assertion about a particular live server.

| Event | Effect | Basis |
|---|---|---|
| Harvest a ripe plot | Protect its remaining produce. Stem detachment, two-sided contact and a crop centre above 151 mm for six consecutive 10 ms samples are required. | [Gameplay overview](https://www.maigoo.com/citiao/239103.html) describes timely harvesting and storage. The lift detector is our physical adaptation. |
| A friend visits | Take one unit once from each exposed plot at 14.10 s, before testing a simultaneous lift. Other plots keep their yield. | [Contemporary report](https://www.chinanews.com/cj/cj-cfgs/news/2009/12-16/2020177.shtml) describes the usual limit per ripening and an exception due to a bug. The overview reports a 40% cap. We choose one of five units (20%) in a single visit. The visitor has no simulated body. |
| Deposit | Credit the protected yield once in the matching compartment. Revoke credit immediately on exit, renewed finger contact, loss of support or excess speed. A fresh 150 ms dwell restores credit. | Storage is from the overview. A compartment replaces the warehouse. Passing through or holding a crop is insufficient. |
| Value | The two red plots yield 2 value units per item. The other three yield 1. | The overview describes market prices. This fixed 2:1 ratio is experimental. |

## Kept, changed, left out

| Feature | Status | Treatment |
|---|---|---|
| Ripe plots | Kept | Five mature crops are visible from reset. |
| Harvest order | Kept | The robot chooses any bed first. |
| Visit exposure | Kept | Only unprotected plots can lose yield. |
| Protection | Kept | A harvested plot keeps its remaining units. |
| Crop value differences | Kept | Premium produce is more valuable. |
| Picking | Changed | A physical pull and lift replace selecting a plot. |
| Storage | Changed | Each bed has a receiving compartment. |
| Friend | Changed | A timed inventory event replaces the visiting player. |
| Payout | Changed | We use a fixed price ratio and threshold for comparison. |
| Growing and watering | Left out | The episode begins at maturity. |
| Sale and reinvestment | Left out | The episode ends at storage. |

The player can see ripe crops and choose their harvest order. Each fruit stands for the remaining produce of one plot. A visitor changes the ledger and the visible quantity, not the body's physical mass. This keeps both plans on identical handling dynamics. Growth, planting, watering, sale transactions, guard dogs and other visitors are outside this task. No level or assets were copied.

## Scoring, start, and end

Start at the near end of the aisle with five mature plots, five units each, nothing delivered. The source metric is units delivered. The separate benchmark score is their normalized value, initially zero with a ceiling of 35. With two premium harvests protected before the visit, the remaining three plots each lose one ordinary unit. That makes 32 achievable. With only one or no premium harvest protected the value is 31 or 30. This reasoning assumes two harvests at the visit, not a rule forcing two.

Win on five deliveries worth at least 32. Five deliveries below 32 end in a loss. A returned policy with an incomplete set gives up. An independent 60 s watchdog stops stalled policies. All times use the simulation clock. The delivery detector requires the crop centre within 100 and 32 mm of the compartment centre in x and y respectively and between 16 and 48 mm above its floor. It requires 150 ms of floor contact without fingers and a generalized speed norm below 0.04 (linear m/s and angular rad/s components).

## Counterfactuals

- Disable only `visit` to replay row order without losses. Watchdog and clock stay on.
- The shortcut holds the last fruit against the tray bottom. Switching off `release` allows the fingers to stay in contact. It still requires a valid lift, containment, floor support and 150 ms at low speed. Each credit with the fingers touching emits `unreleased_credit`. This ablation can also credit the earlier fruit before the fingers open.
- Seeds 9000–9099 put both premium plots first. This is a separate control where a row sweep is also appropriate. Evaluation seeds use the remaining nine pairs, deliberately testing disagreement between the orderings.

The source material supports the motivation. No matched runs in the commercial game or tests on hardware have been performed.

## Station controls

At the first dock the hand pushes a passive guard along its guides, travels back to the exposed key and presses it. The 155 g cover must travel at least 112 mm and the 60 g spring key more than 6 mm. The 1.76 s sequence includes retraction and counts against the visit clock. A stem can break during closure when upward load exceeds 1 N. Detachment and lifting are both part of picking and earn no extra action type. These physical interfaces are additions to the benchmark. Neither grasping nor placing is counted as an action kind.
