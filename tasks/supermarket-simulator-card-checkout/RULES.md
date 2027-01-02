# Rules of Supermarket Simulator, supermarket-simulator-card-checkout

One robot serves two customers in sequence at a single till. For each customer it scans and packs three cartons and keys in the bill. The task tests whether the cashier starts a fresh receipt after the first sale and settles both bills.

## Rules

Numbers in brackets refer to the sources below. **Own choice** marks a benchmark design decision. Coordinates are in millimetres, with positive y pointing away from the cashier.

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| Basket | Reset | Load A–C for the first customer and D–F for the second | Variable purchases | **Source** [1, 2], **own choice** | 2 baskets of 3, each item 105–159 cents | A second sale tests the receipt reset. Seeded prices vary the answer. |
| `scan_each` | Both fingers hold a lifted carton in the reader volume | A first valid `scan` adds its price to the open receipt | 1 scan per item | **Source** [2, 3], **own choice** for sensing | Centre x = 0 ± 25, y = 103 ± 25, z = 55–95 for 30 ms, inclusive | Replace a click with a sustained physical pass. |
| Handoff | The released carton rests on the counter in its output row | `pack` marks it present. `unpack` removes that status. | No measured placement tolerance | **Own choice** | Centre x = 148 ± 25, y within 22 of its row, speed below 0.03 m/s for 60 ms | Exclude a held carton or one passing through. |
| Keypad | A finger pad depresses a key | Digits append, C clears, OK submits | Enter total and approve | **Source** [2, 4], **own choice** for hardware | At least 3 mm of travel for 12 ms in contact, up to 5 digits in cents | Debounce the physical keys and avoid decimal parsing. |
| `exact_amount` | OK with a scanned and packed basket | A nonempty matching entry pays. A mismatch leaves the sale open for correction. | 0 cents tolerance | **Source** [2, 5, 6] | 0 cents | Same amount check. Clearing the entry on rejection is our choice. |
| Sale | `paid` | Book the basket value, advance the customer and clear the receipt and keypad | 5 Store Points per sale | **Source** [6, 7] | 5 Store Points | Preserve credit per transaction. |
| Watchdog | Simulation time reaches the limit | `benchmark_timeout` ends an unfinished run | No transaction deadline found | **Own choice** | 120 s | Bound idle policies. |

Output rows A–F have y coordinates 157, 95, 33, −33, −95 and −157 mm. Each input starts at x from −169 to −127 mm and within 5 mm of its row. These layout choices vary pickup positions while keeping the two groups distinct. See [layout.py](env/layout.py).

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| First-person checkout, individual scans and card approval | Kept | Preserve the cashier's view and transaction order [1–4]. |
| Clicking items and operating the terminal | Changed | Grasping, scanning, releasing and pressing produce measurable events. |
| Payment method and queue | Changed | Two fixed card customers isolate the receipt change. |
| Cash, change, staff, restocking, self-checkout and multiplayer | Left out | One cashier controls one lane throughout. |
| Business day and queue penalties | Left out | Neither determines the amount owed. |

## Scoring, start, and end

- **Game score** starts at 0 and reaches 10 Store Points after two paid baskets. Sales revenue is a separate sum in cents.
- **Benchmark score** awards 12.5 points per distinct valid scan and per paid basket. Six scans and two payments give 100. Equal weighting is our choice. Packing is required for payment and earns no extra points.
- **Start** with six cartons, an empty receipt and no digits entered.
- **Completion** follows the second payment. An incorrect entry can be corrected without rescanning. Stopping with an unpaid bill ends the run as incomplete (`policy_stopped`). Only the simulation watchdog marks a timeout.

## Other characters

No moving characters. The two baskets represent customers. The first payment activates the second basket.

## What the player cannot do

Scanning out of turn (`wrong_basket`) or twice (`duplicate_scan`) earns nothing. OK checks for unscanned items (`missing_scan`), absent goods (`missing_goods`) and an empty or incorrect amount (`amount_rejected`), in that order. The first failed check blocks payment. These five events are listed in [task.json](task.json).

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning | Enter each customer's own subtotal. | Expected approval of both payments | 0 |
| Losing | Keep a running total across customers. Stop after the second submission without retrying. | Expected rejection of the second amount | 0 |
| Shortcut | Carry goods above the scan volume, pack them and enter the correct bill. | Physical bypass is a benchmark probe | 0 |

The first customer's positive bill guarantees that the running total exceeds the second bill on every layout. With `exact_amount` off, a nonempty entry can settle the bill. Revenue still uses the basket's face value. With `scan_each` off, the shortcut can pay for packed goods without earning the missed scan points. Neither switch changes the robot controller.

## Not found, or sources disagree

The game was not run for this study. The table gives predictions from published accounts. The 21:00 day boundary [2, 7] does not establish a card-entry deadline. Accounts differ on late arrivals and queue penalties [2, 5]. No original contact thresholds, digit limit or automatic clearing behavior were verified.

### Sources checked on 1 January 2027

1. Nokta Games, [Steam game description](https://store.steampowered.com/app/2670630/Supermarket_Simulator/), PC release 19 June 2025.
2. [Player notes, sections 2-3 and 3](https://note.com/iyasaka83/n/nf95803f87bcd?hl=en), Early Access, updated 25 January 2025. Includes correcting a rejected amount.
3. [TheXboxHub review](https://www.thexboxhub.com/supermarket-simulator-review/), 17 November 2025, manual checkout.
4. GameDiOxid, [PC walkthrough description](https://www.youtube.com/watch?v=or0GvkclUeU), 5 March 2024, day-one card tutorial.
5. [yamatAbode FAQ](https://yamatabode.com/blog-entry-3018.html), 29 October 2026, wrong change and card validation.
6. [Game Design Lab, checkout and payment](https://teemo.dev/game-design/supermarket-simulator/systems/checkout-payment-and-change/), PC 1.7.2, October 2026.
7. [ShippoBox guide](https://shippobox.com/archives/3814), updated 6 October 2024, register and Store Points.
