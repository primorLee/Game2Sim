# Notes

For the next person or assistant who works on this folder.

## The brief

Written by the assistant on 1 January 2027 and posted as proposal #195. No person had answered when the task was built.

- Part: the last hand of one blind of Balatro. Eight cards, three Jokers to place, one hand to play.
- Winning plan: the multiplying Joker to the right of the two that add. Losing plan: the order of the tray. Shortcut: a fourth card of the rank from the discard tray.
- Tested rule: Jokers act from left to right (`left_to_right`).
- Left out: shop, money, discards, boss blinds, and everything that changes cards or levels.

## Measurements of the robot

The rows marked "measured with the Panda" were not measured again with this robot.

| Measure | Value | Compared with |
|---|---|---|
| Where a card lies after it was placed (measured with the Panda) (measured with the Panda) (measured with the Panda), from the middle of its place | 0.3 mm on average, 0.5 mm at most, 96 cards of the winning plan | 12 mm of the detector |
| Aim error that the winning plan bears (measured with the Panda) (measured with the Panda) (measured with the Panda) | 6 and 10 mm: 8 of 8. 14 and 18 mm: 0 of 8 | |
| Grip width | 85 mm open (2F-85) | card of 60 mm |
| Payload | Gen3 4 kg | card of 0.08 kg |
| One card from the side table to its place (measured with the Panda) | about 29 s | the clock of 600 s |

## Done

- Rules, detectors, and layouts with tests that need no simulator. The plans by the rules alone on 120 seeds. Tests with the simulator: the start, a card held over its place, and a whole round by the tools.
- Trials of 16 seeds, the three checks, and new seeds 100 to 115 with the winning plan. The shortcut with its rule off on 16 seeds.
- Recordings of every seed for the winning and the losing plan and of the shortcut, and a video of a win. The videos of a loss and of the shortcut were made only with the Panda, in `balatro-joker-order`.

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
- The port to the Gen3 (2 January 2027): the folder is a copy of `balatro-joker-order` in which only `env/robot.py`, `env/assets.json`, `task.json`, and the pages that name the robot differ. The Gen3 with a Robotiq 2F-85 of MuJoCo Menagerie stands on a column of 0.50 m, 0.37 m ahead of the middle of the base, taken over from the Gen3 folder of another task of the same author (triple-town-last-piece-gen3), where the wrist came close to its limits on the column of the Panda. The column of the Panda was not tried with this task. The point that the hand aims with was first the middle of the pad boxes of the 2F-85 (0.1306 m from its base); it was moved to 0.138 m, the middle of the pads as they hold a card of 60 mm, because the pads move about 8 mm along the fingers as they close (commit c8ae5a1). `PAD_OFFSET` (13.3 mm), the distance of the two pad frames when the pads touch, was taken over from the same folders of triple-town-last-piece, where it was measured. The gripper actuator and the joint servos of Menagerie are unchanged, and no grip force was measured. After that, all trials won and lost as with the Panda.
