# Silo rules and limits

## Kept, changed, left out

Checked on 1 January 2027. This is an isolated order at a receiving station. It is possible to recover from a full silo in the full game. The station has no market, planting, upgrades, cancellation or discard actions.

## Rules

| Mechanic | Evidence | Simulation and rationale |
|---|---|---|
| Crop storage differs from finished goods | [Supercell, storage](https://support.supercell.com/hay-day/en/articles/expanding-storage.html) | Only crops occupy the silo. Four usable units including the preload are an experimental choice. |
| Ordinary two-unit lot | [Crop example](https://www.imore.com/hay-day-top-six-tips-tricks-and-cheats?pg=2), [harvest and storage guide](https://www.farmgamehub.com/en/guides/hay-day/beginner) | Each sealed packet adds two units of a single crop. No bonus yields. Whole-lot admission is a task convention. The comparison never attempts to receive two units with only one space left. |
| Chicken feed | [Recipe](https://www.supercheats.com/hay-day/walkthrough/feeding-your-animals) | Each order consumes two wheat and one corn. Four wheat lots and two corn lots supply exactly four orders. |
| Production queue | [Supercell, products and refunds](https://support.supercell.com/hay-day/en/articles/products.html) | Returning ingredients on cancellation motivates debiting at admission. Four available queue positions and a target of four are choices. The trial ends at order admission, before timed production and collection. |

## Scoring, start, and end

The silo starts with one two-unit lot. Five packets remain in the workcell. Both plans first take the missing type, then wheat twice. They press as long as the display shows a complete recipe. At the last choice, storage holds two wheat. Corn makes another order possible and frees space. Wheat fills the silo with four wheat and blocks the last corn forever within the available actions. Waiting cannot help. Disabling only capacity lets the last corn enter and then two separate presses consume two recipes.

The source measure is orders queued, not finished bags, coins or XP. The benchmark gives 25 per admitted order. A full order book wins. No legal intake and no recipe is a deadlock. A policy that returns early stops without winning. A 120 s simulation watchdog is separate from both outcomes and is not a game deadline.

## Physical events

- A 44 × 44 × 60 mm, 80 g lot must be held between both fingers above a 95 mm centre height for 30 ms. A shove across the bench cannot earn credit.
- The scale needs support contact, horizontal centre offsets within 35 and 32 mm, speed below 20 mm/s and angular speed below 0.3 rad/s for 80 ms with neither finger touching. Intake consumes the whole released packet once, parking its body in a bin under the bench. Interior processing is abstracted. A held packet must never earn `unreleased_credit`. Switching off `release` is a diagnostic only.
- A finger must depress the sprung key by 6 mm for 20 ms. A new order needs a return below 2 mm without finger contact. Holding the key cannot repeat an order. Insufficient inventory gives no credit.
- Each 80 g sack uses a rigid 44 × 44 × 60 mm contact box. Curved cloth, woven print, folded seams and stitches are visual geometry only. The simulation does not model cloth deformation or individual grains.
- Mechanical tolerances and the watchdog are design choices. The controller drives the unmodified Panda actuators, including their force limits. No grasp constraints attach packets to the hand.
