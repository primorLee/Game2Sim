# Notes

For the next person or assistant who works on this folder.

## The brief

Written by the assistant on 1 January 2027 and posted as proposal #195. No person had answered when the task was built.

- Part: the last hand of one blind of Balatro. Eight cards, three Jokers to place, one hand to play.
- Winning plan: the multiplying Joker to the right of the two that add. Losing plan: the order of the tray. Shortcut: a fourth card of the rank from the discard tray.
- Tested rule: Jokers act from left to right (`left_to_right`).
- Left out: shop, money, discards, boss blinds, and everything that changes cards or levels.

## Measurements of the robot

| Measure | Value | Compared with |
|---|---|---|
| Where a card lies after it was placed (measured with the Panda), from the middle of its place | 0.3 mm on average, 0.5 mm at most, 96 cards of the winning plan | 12 mm of the detector |
| Aim error that the winning plan bears (measured with the Panda) | 6 and 10 mm: 8 of 8. 14 and 18 mm: 0 of 8 | |
| Grip width | 85 mm open (2F-85) | card of 60 mm |
| Payload | UR5e 5 kg | card of 0.08 kg |
| One card from the side table to its place (measured with the Panda) | about 29 s | the clock of 600 s |

## Done

- Rules, detectors, and layouts with tests that need no simulator. The plans by the rules alone on 120 seeds. Tests with the simulator: the start, a card held over its place, and a whole round by the tools.
- Trials of 16 seeds, the three checks, and new seeds 100 to 115 with the winning plan. The shortcut with its rule off on 16 seeds.
- Recordings of every seed for the winning and the losing plan, videos of a win, a loss, and the shortcut.

## Open

- Play the game and check the rules marked *source*, above all the order of the Jokers.
- Let a model play through `agent/tools.py`, and give `pick` a grasp from the picture in place of the true pose.
- Seeds where the order does not matter, or where another hand than three of a kind is the best, so that a fixed habit does not win.
- A second hand before this one, so that the first decides what the second can reach.

## Failed, and why

- Boss blinds were in the first list of blinds, because their numbers (1,600 and 4,000) fit as well. They were taken out before the first trial, because most of them change the rules in some way.
- Another Joker of the game, which adds 20 to the mult for hands of at most three cards, was left out of the plan: it does nothing when four cards are played, so the shortcut would have failed for a reason that has nothing to do with the discarded card.
- The review by Codex found that a card which came to rest in the same step as the button went down was not played. The button is now read last. No trial had been in the table yet.
- The pages of the fan wiki for single Jokers and for the poker hands did not open for the web search, so those numbers come from another fan site.
