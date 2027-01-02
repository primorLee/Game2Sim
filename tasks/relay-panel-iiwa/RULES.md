# Relay Panel
## Rules

[Minesweeper Online gameplay](https://minesweeper.online/help/gameplay) describes adjacency, flags, chording and clearing. The panel and endgames are original.

## Kept, changed, left out

| Treatment | Rule | Translation |
|---|---|---|
| Kept | Adjacency | Include all eight directions |
| Kept | Win or loss | Reveal every safe cell, hitting a mine loses |
| Kept | Chord inference | Matching flagged count opens remaining covered neighbors |
| Changed | Board | A solvable endgame with four mines, seven clues and five remaining safe cells |
| Changed | Flag | One reusable free marker on a sliding tray. Lifting it off the board removes the flag |
| Changed | Physical access | A hinged guard blocks the standard pickup path. Turning it beyond 1.12 rad by finger contact registers a gate event |
| Changed | Budget | Four unflagged presses, 45-second timeout to expose inefficient choices |
| Left out | Zero cascades | Every safe cell in the bank has a positive clue |
| Left out | Hints and ranking | No UI assistance or online results |

## Scoring, start, and end

The first eight pairs of boards provide 16 starts. Paired seeds have the same opening clues and distinct hazards. The plan sees public clues only. The tray travels 70 mm. The event requires over 63 mm following finger contact. Marker placement needs support on a covered key, center error below 13 mm and speed below 30 mm/s for 100 ms after release. Pressing requires contact and more than 4 mm travel for 12 ms. The switch rearms above minus 1.5 mm. A flagged cell ignores a press. Pressing an open clue with a mismatched flag count spends a press without revealing anything. Matching counts open unflagged neighbors even if the flag was misplaced. A mine ends play immediately and exposes all mine locations. The guard position never changes the chord rule. Clearing takes precedence over the fourth-press cap. Disabling press_limit permits the fifth press. The game score is one for a clear and zero otherwise. Progress counts safe cells revealed since reset. Tool times are identical across robots.
