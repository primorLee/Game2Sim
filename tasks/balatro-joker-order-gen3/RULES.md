# Rules of Balatro, balatro-joker-order-gen3

The player lays down up to five cards that form a poker hand. The hand gives chips and a mult, the cards that score add chips, and Jokers change the mult one after the other. Chips times mult is the score, and it has to reach the blind. In this part one hand is left, three Jokers still have to go into their slots, and the blind is set so that the order of the Jokers decides. The round ends when the hand is played, when a discarded card is laid down, or when the clock runs out.

The sources were found and quoted by a web search of an AI assistant (Codex) on 1 January 2027. Most are pages of one fan site, and two are a fan wiki and a discussion thread. Henry Shen has checked these sources and the task before submission; nothing was checked by playing the game.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `left_to_right` (tested) | The hand is played | The Jokers act one after the other, so mult that is added after a multiplication is not multiplied | | **source**: [General tips and advice](https://www.reddit.com/r/balatro/comments/1aw1t7z/general_tips_and_advice/), "the jokers' effect is applied from left to right." | Same | |
| `left_to_right` off | The same | Every added mult counts before any multiplication | none | **own choice** | | The best order, wherever the Jokers stand |
| Score | The hand is played | The score grows by chips × mult | | **source**: [Score](https://teemo.dev/game-design/balatro/wiki/mechanics/score/), "Chips × Mult, rounded down." | Same | Every number here is whole, so nothing is rounded |
| Poker hands at level 1 | The played cards form a hand | It sets the chips and the mult | High card 5 × 1, pair 10 × 2, two pair 20 × 2, three of a kind 30 × 3, straight 30 × 4, flush 35 × 4, full house 40 × 4, four of a kind 60 × 7, straight flush 100 × 8 | **source**: [Poker hands](https://teemo.dev/game-design/balatro/wiki/poker-hands/) | Same | |
| Chips of a card | A card scores | The chips grow | Its number, 10 for a face card, 11 for an ace | **source**: [Hand detection and scoring order](https://teemo.dev/game-design/balatro/systems/hand-detection-and-scoring-order/), "rank 2 to 10 at face value, face cards 10, Ace 11." | Same | |
| Scoring cards | The hand is played | Only some cards add chips | | **source**: [the same page](https://teemo.dev/game-design/balatro/systems/hand-detection-and-scoring-order/), "Only the cards that form the named hand score." | Same | |
| Joker | It acts | Mult + 4 | + 4 | **source**: [Jokers](https://teemo.dev/game-design/balatro/wiki/jokers/), "+4 Mult" | Same | |
| Jolly Joker | It acts, and the played hand contains a pair | Mult + 8 | + 8 | **source**: [Jokers](https://teemo.dev/game-design/balatro/wiki/jokers/), "+8 Mult" | Same | |
| Zany Joker | It acts, and the played hand contains three of a kind | Mult + 12 | + 12 | **source**: [Jokers](https://teemo.dev/game-design/balatro/wiki/jokers/), "+12 Mult" | Same | |
| The Duo | It acts, and the played hand contains a pair | Mult × 2 | × 2 | **source**: [Jokers](https://teemo.dev/game-design/balatro/wiki/jokers/), "×2 Mult" | Same | |
| The Trio | It acts, and the played hand contains three of a kind | Mult × 3 | × 3 | **source**: [Jokers](https://teemo.dev/game-design/balatro/wiki/jokers/), "×3 Mult" | Same | |
| Containing | Three of a kind is played | It contains a pair too | | **source**: [Three of a Kind](https://teemo.dev/game-design/balatro/wiki/poker-hands/three-of-a-kind/), "Jokers that ask whether the hand \"contains\" another hand also see Pair and High Card." | Same | |
| Cards per hand | Cards are laid down | | 1 to 5 | **source**: [Hands](https://teemo.dev/game-design/balatro/wiki/mechanics/hands/), "A hand may contain 1 to 5 cards." | 1 to 5, there are five places | |
| Hand size and Joker slots | | | 8 cards, 5 slots | **source**: [Controls and hand building](https://teemo.dev/game-design/balatro/systems/controls-and-hand-building-interface/), "8 cards by default", "5 slots by default" | 8 cards, 5 slots, 3 Jokers | |
| Blind | The hand is played | The round is won if the score has reached it | Small blind of ante 1 to 4: 300, 800, 2,000, 5,000. Big blind × 1.5 | **source**: [Blinds and Antes](https://balatrogame.fandom.com/wiki/Blinds_and_Antes), "1x base chips for Small Blind, and 1.5x base chips for Big Blind." | 1,200, 2,000, or 3,000 | The same numbers. Only these three occur, because with them the order of the Jokers decides |
| Losing | No hand is left and the score is below the blind | The round is lost | | **source**: [Hands](https://teemo.dev/game-design/balatro/wiki/mechanics/hands/), "A round is lost when the hands run out before the Score reaches the target." | Same | |
| `hand_only` | A discarded card is laid on a place | The round ends | In the game such a card cannot be reached | **source** that it is out: [Deck](https://teemo.dev/game-design/balatro/wiki/mechanics/deck/), "cards played or discarded are out until the next round." | The round ends | The robot can reach the discard tray, so a rule has to forbid what the screen of the game makes impossible |
| Order of the Jokers | A Joker is laid into a slot or taken out | The order changes | Free at any time before the hand | **source**: [General tips and advice](https://www.reddit.com/r/balatro/comments/1aw1t7z/general_tips_and_advice/), "rearrange the Jokers (by dragging them)." | Same, by hand | |
| Hands left | The round starts | | | **own choice** | 1 | The round starts at the last hand, where one decision counts |
| A card lies on a place | It lies flat on the stand, let go of and at rest | It counts there | | **own choice** | within 12 mm and 8 degrees of the place, at most 4 mm above or below lying on the stand, tilted by less than about 6 degrees, slower than 0.02 m/s, for 0.5 s (`env/detect.py`, `env/trial.py`) | |
| `round_clock` | The clock runs out | The round ends as a timeout | none | **own choice** | 600 s | More than three times what the winning plan needs, so that the clock does not decide |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Poker hands, chips, mult, Jokers from left to right, blinds | Kept | They make the decision |
| Choosing cards and pushing Play Hand | Kept: the robot lays the cards down and pushes a button | |
| Exchanging cards, more than one hand | Left out | One hand is left, and no discards |
| Boss blinds | Left out | Most of them have a special effect |
| Shop, money, planet, tarot, and spectral cards, enhancements, editions, seals, levels of hands | Left out | Hands stay at level 1, and the Jokers are plain |
| Jokers start in their slots | Changed: they lie on a tray, and the robot puts them in | Both plans then move the same things, and differ only in where |
| The other Jokers of the game | Left out | These five are enough for adding and multiplying |

## Scoring, start, and end

- Score of the game: `source_score`, the chips of the hand, chips × mult
- Benchmark score: `benchmark_score`, the share of the blind that the score reaches, from 0 to 100
- Start of a level: eight cards, three Jokers, and one discarded card lie on the side table, the card table is empty, and the robot stands in the middle of the room. The clock runs from the start
- The level is completed when: the played hand reaches the blind
- The level is lost when: the played hand misses the blind, or a discarded card is laid down
- Time limit: 600 s, which we added. If the clock is switched off, the simulation still stops after 900 s of simulated time

## Other characters

None.

## What the player cannot do

Play a card that was discarded. With the rule on it ends the round by `played_discarded_card`. With `hand_only` off the event is in the trace too. `task.json` lists it under `prohibited_events`.

Lay a card into a Joker slot or a Joker on a place for playing. It is `refused` and does not count.

## Plans

| Plan | What it does | Result by the rules alone | Rounds played |
|---|---|---|---|
| Winning | The multiplying Joker goes to the right of the two others, three of a kind is played | The blind is beaten | 120 seeds by the rules, 32 in the simulation |
| Losing | The same Jokers from left to right as they lie on the tray, the same cards | The blind is missed | 120 seeds by the rules, 16 in the simulation |
| Shortcut | The order of the tray, and the discarded fourth card of the rank for four of a kind | The round ends when it is laid down | 120 seeds by the rules, 16 in the simulation |

Example, seed 0: three threes with + 12, + 4, and × 3 give (30 + 9) × (3 + 12 + 4) × 3 = 39 × 57 = 2,223 chips for a blind of 2,000. With + 12, × 3, and + 4 they give 39 × ((3 + 12) × 3 + 4) = 39 × 49 = 1,911.

## The robot of this folder

Three robots of different models play this level, each in a folder of its own and each on the same seeds with the same rules: [`balatro-joker-order`](../balatro-joker-order) with a Franka Emika Panda, [`balatro-joker-order-ur5e`](../balatro-joker-order-ur5e) with a Universal Robots UR5e, and [`balatro-joker-order-gen3`](../balatro-joker-order-gen3) with a Kinova Gen3, all on the same wheeled base. This folder has a Kinova Gen3 with 7 joints and a Robotiq 2F-85 gripper. The folders differ only in `env/robot.py`, `env/assets.json`, `task.json`, and the pages that name the robot.

- Time factor: 1. No time of the level was scaled for this robot. The base drives with the same limits, and the clock of 600 s is the same
- What had to change in the scene: Nothing in the scene, only the column on the base: 0.50 m high in place of 0.30 m, and 0.37 m ahead of the middle of the base in place of 0.15 m, taken over from the Gen3 folder of triple-town-last-piece, where the wrist of the shorter Gen3 came close to its limits on the column of the Panda. The column of the Panda was not tried with this task. The 2F-85 opens fully (85 mm) above a card and to let go of it. Its actuator is that of Menagerie, unchanged, and only its pads are made stiffer and rougher. It aims with the middle of its pads as they hold a card, 138 mm from its base.

## Not found, or sources disagree

The order from left to right rests on a discussion thread and not on an official page. The order in which cards score and Jokers act on single cards does not matter here, because these five Jokers act only after all cards. We did not look for a second source of the numbers.
