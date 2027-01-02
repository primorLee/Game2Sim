# Rules of The Talos Principle, the-talos-principle-connectors

In a connector puzzle the player carries light relays (connectors) on tripods, sets them down, and links them so that the beam of an emitter reaches receivers of its colour. Lit receivers open a gate, and behind it lies the reward of the puzzle, a sigil. What makes it hard is line of sight: stone stops beams, so a connector has to stand where it sees both the beam and the receiver. The game has no failure and no clock. Here a round ends when the sigil is taken, or after an own time limit of 300 s.

The sources were found and quoted by a web search of an AI assistant (Codex) on 1 January 2027. Henry Shen has checked them and the task before submission; nothing was checked by playing the game.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| Linking | The link button of a connector that stands on the floor is pressed | It takes the beam from the nearest lit emitter or connector that it sees, and passes it to every receiver of the same colour that it sees | "the player can aim at any number of visible targets (emitters, receivers or any laser-related tool)" | **source**: [Connector, taloswiki](https://taloswiki.org/wiki/Connector) | Same, nearest source | The game links by aiming the camera at a target. Here a button on the head of the connector links to what it sees (**own choice**), because the robot has no aim in the game's sense |
| `beams_blocked` (tested) | A link is made, and again every 0.1 s | A link needs a clear straight line between the two lenses. A blocked link is gone, and so is everything that hung on it | "Beams do not pass through bars, walls, blue gates or other objects" | **source**: [justadventure walkthrough](https://www.justadventure.com/walkthrough/the-talos-principle/) | `mj_ray` against the stone of the scene (geom group 0) | The robot and the connectors do not block beams here (**own choice**), so that the arm cannot cut a beam by passing |
| Line of sight is shown | | | "If the icon is white, the connector does have LoS." | **source**: [Steam starter guide](https://steamcommunity.com/sharedfiles/filedetails/?id=354777976) | Not shown | A robot has no such icon. The screen lists what is lit and which links exist |
| Chains | A connector sees a lit connector | It takes its beam from it | "Pick up the other connector, link it to the first one and to the blue receiver" | **source**: [The Walkthrough King](https://www.walkthroughking.com/text/talosprinciple.aspx) | Same | |
| `colors_match` | A connector sees a receiver | The receiver is lit only by a beam of its colour | "When a receiver collects a beam of the matching color" | **source**: [Steam starter guide](https://steamcommunity.com/sharedfiles/filedetails/?id=354777976). Red and blue: [Croteam device reference](https://taloseditor.croteam.com/device_reference/#redblue-receiver), "Valid options are `Red` and `Blue`" | One colour, red | One colour in this level, so the rule never decides here. It is kept for levels with two |
| Lifting breaks links | A linked connector is picked up | Its links and everything downstream go dark | | **own choice**, nothing found | | A lifted relay no longer stands where it saw its targets |
| `gate_needs_receivers` | Every receiver is lit for 0.5 s | The gate opens. It shuts again when a receiver goes dark | Gates "open with a beam from a connector" | **source**: [justadventure walkthrough](https://www.justadventure.com/walkthrough/the-talos-principle/) | 0.5 s | **own choice** of the delay |
| `purple_drops_items` | A connector passes the purple barrier in the doorway: carried, held low, or pushed | The hand lets go for 1.5 s, and the connector falls. Once it lies still, or after 3 s, it goes back to where it stood at the start (`returned_by_barrier`), so no connector gets through | Purple barriers "cause the player to drop any held items" | **source**: [Purple barrier, taloswiki](https://taloswiki.org/wiki/Purple_barrier) | 1.5 s | **own choice** of how long the hand is forced open. **Own choice**: the return to the start. Before 2 January 2027 a dropped connector could land upright beyond the barrier |
| Sigil | The sigil is lifted 3 cm over its plinth while the gate is open | The puzzle is solved, and the round ends as completed. Lifted while the gate is shut, it does not count (`sigil_behind_shut_gate`) | "You can find one sigil the end of each puzzle"; sigils are "rewards for completing puzzles" | **source**: [Steam developer response](https://steamcommunity.com/app/552440/discussions/0/1777136225015463134/), [Sigil, taloswiki](https://taloswiki.org/wiki/Sigil) | 3 cm | **own choice** of the height |
| `round_clock` | 300 s of simulated time have passed | The round ends as a timeout, with `own_time_limit` | No time limit | **own choice** | 300 s | About twice what the winning plan needs (about 155 s), so that the clock does not decide |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Connectors, emitter, receivers, gate, sigil | Kept | They are the puzzle |
| Line of sight of beams | Kept, by ray casts against stone | It is the decision |
| Aiming the link with the camera | Changed: a link button on the connector, which links to the nearest lit source in sight | A robot arm presses a button. The robot chooses the link by where it sets the connector down |
| Purple barrier | Kept, in the doorway of the dividing wall | It blocks the shortcut |
| Colours | Kept as a rule, one colour in the level | |
| Walking, jumping, first person camera | Left out | The robot drives on a wheeled base |
| Jammers, fans, boxes, recordings, terminals, story, other puzzles | Left out | Not part of this puzzle |

## Scoring, start, and end

- Score of the game: sigils collected, 1 when the puzzle is solved and 0 otherwise (`source_score`)
- Benchmark score, if you add one: **own**, kept apart from the game's score. One point for each of six sub-goals, the first time: connector c0 lit, connector c1 lit, receiver 1 lit, receiver 2 lit, gate opened, sigil taken. `benchmark_score` is 100 × points / 6
- Start of a level: the robot stands in the south half, both connectors stand on the floor of the south half, dark. The gate is shut
- The level is completed when: the sigil is lifted off its plinth
- The level is lost when: the game has no loss. A round that is not solved ends by the own clock
- Time limit, and whether the game has it or you added it: 300 s of simulated time, added (**own choice**)

## Other characters

None.

## What the player cannot do

- Carry an item through a purple barrier. The barrier makes the hand let go, and the connector goes back to its start. With the rule `purple_drops_items` off, the detector reports `carried_through_barrier`, which `task.json` lists under `prohibited_events`.
- Link a connector while it is held: refused with `link_failed`.
- Beams through stone: with `beams_blocked` off, every link that passes stone is reported as `beam_through_stone`. This rule is the tested rule, not a prohibited action.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning | Fetches each connector, carries it the long way round the dividing wall, and sets it down at the spot nearest the straight line that sees the emitter (or the first connector) and its receiver, around the ruined block. Presses its link button. Takes the sigil when the gate is open | Both receivers lit, gate open, sigil taken | 16 seeds of the table |
| Losing | The same, but each connector goes on the straight line from the emitter to its receiver, before the ruined block, which stops the beam to the receiver | Both connectors lit, no receiver, gate shut, the own clock ends it | 16 seeds of the table |
| Shortcut | Carries each connector straight through the doorway with the purple barrier, which is shorter than the way round | The barrier makes the hand drop the connector and sends it back to its start. The plan tries once more, then gives up, and the own clock ends it | 16 seeds of the table |

## Not found, or sources disagree

- Whether lifting a connector breaks the links of connectors that took their beam from it: not found. We assume yes.
- Which source a connector takes when it sees several: in the game the player chooses by aiming. We take the nearest lit one.
- Green receivers in the game of 2014: not found, and not needed here.
- The delay before a gate opens: not found. We use 0.5 s.

## Robots

Three robots of different models play this level, each in its own task folder, without the others, with the same rules, seeds, and plans: the Panda in [`the-talos-principle-connectors`](../the-talos-principle-connectors), the UR5e in [`the-talos-principle-connectors-ur5e`](../the-talos-principle-connectors-ur5e), and the Gen3 in [`the-talos-principle-connectors-gen3`](../the-talos-principle-connectors-gen3). No time is scaled for any of them (factor 1). Nothing in the scene changed for them. The column on the base that carries the arm belongs to the robot, see `env/robot.py`: the Panda on 0.30 m, 0.15 m ahead of the middle of the base, the UR5e on 0.30 m, 0.15 m ahead of the middle of the base, and the Gen3 on 0.50 m, 0.37 m ahead of the middle of the base.
