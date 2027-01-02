# Silo rules and limits

## Kept, changed, left out

Sources checked on 1–2 January 2027. The client version was not independently verified. This is an isolated order at a receiving station. It is possible to recover from a full silo in the full game. The station has no market, planting, upgrades, cancellation or discard actions.

| Feature in the crop and feed cycle | Status | Treatment |
|---|---|---|
| Separate storage for crops | Kept | Both grains draw on one silo. |
| Full silo stops intake | Kept | No additional lot can enter without space. |
| Wheat and corn recipe | Kept | Each start consumes two wheat and one corn. |
| Repeated mill orders | Kept | Each admission debits ingredients once. |
| Inventory visibility | Kept | Lamps and the fill needle report stock. |
| Transfer after harvest | Changed | Sealed, indivisible two-unit tins permit physical pickup and weighing. |
| Free capacity | Changed | A four-unit window isolates the choice between crops. |
| Mill controls and objective | Changed | A push button admits batches. Four admissions finish the experiment. |
| Wait and collect | Left out | The experiment ends at the queue. |
| Sell or plant to free space | Left out | These would provide a separate way around the storage constraint. |

## Rules

| Mechanic | Evidence | Simulation and rationale |
|---|---|---|
| Crop storage differs from finished goods | [Supercell, storage](https://support.supercell.com/hay-day/en/articles/expanding-storage.html) | Only crops occupy the silo. We set four usable units including the preload so that only one of the last two lots fits before the next press. |
| Ordinary two-unit lot | [Crop example](https://www.imore.com/hay-day-top-six-tips-tricks-and-cheats?pg=2), [harvest and storage guide](https://www.farmgamehub.com/en/guides/hay-day/beginner) | Each sealed packet adds two units of a single crop. No bonus yields. Whole-lot admission is a task convention. The comparison never attempts to receive two units with only one space left. |
| Chicken feed | [SuperCheats](https://www.supercheats.com/hay-day/walkthrough/feeding-your-animals), [WebTech360](https://www.webtech360.com/detail/how-to-use-a-feed-mill-in-hay-day-124150.html) | Each order consumes two wheat and one corn. Four wheat lots and two corn lots supply exactly four orders. |
| Production queue | [Supercell, products and refunds](https://support.supercell.com/hay-day/en/articles/products.html) | Returning ingredients on cancellation motivates debiting at admission. We give the mill four free queue positions for four batches so that the queue itself cannot block the order. The trial ends at order admission, before timed production and collection. |

Both recipe guides give the same ingredient counts. SuperCheats lists five minutes for production and WebTech360 also describes a four-minute upgraded mill. Neither duration affects the order of intake or the score here.

## Scoring, start, and end

The silo starts with one two-unit lot. Five packets remain in the workcell. Both plans first take the missing type, then wheat twice. They press as long as the display shows a complete recipe. At the last choice, storage holds two wheat. Corn makes another order possible and frees space. Wheat fills the silo with four wheat and blocks the last corn forever within the available actions. Waiting cannot help. Disabling only capacity lets the last corn enter and then two separate presses consume two recipes.

The source measure is orders queued, not finished bags, coins or XP. The benchmark gives 25 per admitted order. A full order book wins. No legal intake and no recipe is a deadlock. A policy that returns early stops without winning. A 120 s simulation watchdog is separate from both outcomes and is not a game deadline.

## Physical events

- A 44 × 44 × 60 mm, 80 g lot must be held between both fingers above a 95 mm centre height for 30 ms. A shove across the bench cannot earn credit.
- The scale needs support contact, horizontal centre offsets within 35 and 32 mm, speed below 20 mm/s and angular speed below 0.3 rad/s for 80 ms with neither finger touching. Intake consumes the whole released packet once, parking its body in a bin under the bench. Interior processing is abstracted. A held packet must never earn `unreleased_credit`. Switching off `release` is a diagnostic only.
- A finger must depress the sprung key by 6 mm for 20 ms. A new order needs a return below 2 mm without finger contact. Holding the key cannot repeat an order. Insufficient inventory gives no credit.
- Each sealed 80 g metal tin uses a rigid 44 × 44 × 60 mm collision box. Its crimped edges and screw cap share this body. Lids never open and the grain stays inside. No soft object is handled.
- Mechanical tolerances and the watchdog are design choices. The controller uses bounded arm actuators. The Allegro configuration adds 16 bounded finger actuators. A thumb and another digit must oppose each other for a lift. No grasp constraints attach packets to the hand.

## Station controls

At the first take, the closed hand pushes the scale cover away and pulls the switch guard toward the base. Both have 144 mm of travel. The receiver and order key require at least 110 mm of clearance on their respective slides. The handle and its top trim transmit force through contact. The rails and guides are fixed. These physical interfaces are additions to the benchmark. Neither grasping nor placing is counted as an action kind.
