# Notes

For the next person or assistant who works on this folder.

## The brief

Written by the assistant on 1 January 2027 and posted as proposal #181. No person had answered when the task was built.

- Part: one level of Pipe Mania. A 5 x 5 board, a fixed start and end piece, a queue of tiles that fits one route, a countdown, and the flooz.
- Winning plan: build outward from the start piece. Losing plan: the same tiles in the same order, each into the matching cell nearest the end piece. Shortcut: move the fixed end piece next to the start piece.
- Tested rule: the flooz starts by itself when the countdown ends (`flooz_countdown`).
- Left out: the large board, random pieces that do not fit, replacing a piece, cross pieces, bonus and reservoir pieces, later levels.

## Measurements of the robot

| Measure | Value | Compared with |
|---|---|---|
| One tile from the rack into its socket | about 15 to 18 s (8 tiles and the valve in 159 to 164 s, 10 in 178 to 182 s) | 20 s per piece of the flooz, 25 s countdown |
| Where a tile must rest | within 15 mm of the socket's centre, turned by less than 20° | 80 mm between sockets, tiles of 54 mm |
| Grip width | 80 mm open, 70 mm when it lets go | tile of 54 mm |
| Payload | Panda 3 kg | tile of 0.06 kg |
| Height of a carried tile over the bench | 0.12 m | start and end piece, tiles of 24 mm |
| Drive limits of the base | 0.8 m/s, 0.5 m/s², 0.8 rad/s | Ridgeback 1.1 m/s, 2 rad/s |

## Done

- Rules, detectors, and layouts with tests that need no simulator, including the plans by the rules alone on 40 seeds. Tests with the simulator: the start repeats, and nothing moves or scores before the flooz starts.
- Trials of 16 seeds and the three checks.
- Recordings of every seed for the winning and the losing plan, videos of a win, a loss, and the shortcut.

## Open

- Open the pages that RULES.md cites, or play, and check the rules marked *source*.
- Let a model play through `agent/tools.py`.
- Queues with pieces that do not fit the route, so that the robot also has to choose where to put a spare piece, and cross pieces.
- Held-out seeds for the winning plan, and trials with an error in where the plan aims.

## Failed, and why

- A first session of the assistant stopped at a usage limit after the code and one recording. A second session filled in task.json, the tests, and the pages, and played the trials. No code of env/ or policies/ was changed between the two sessions other than a comment.
- The first test of the losing plan by the rules alone laid all tiles at once, before the flooz started, and so the losing plan won there. The test now lets 10 s pass per tile, as the robot needs about 15 s.
