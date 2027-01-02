# Rules of Keep Talking and Nobody Explodes, keep-talking-and-nobody-explodes-wires-ur5e

In the game one player holds a bomb with a countdown and several modules and cannot see the manual, and the other players read the Bomb Defusal Manual and cannot see the bomb. Each module is disarmed by the one action that the manual names. Here every module is a Wires module: 3 to 6 coloured wires, of which exactly one is to be cut, chosen by the first rule that holds. Some of these rules hold only when the last digit of the serial number on the casing is odd, so a player who never looks at the casing cuts the wrong wire. A wrong cut is a strike, and the round ends when all modules are disarmed, at the third strike, or when the countdown reaches 0:00.

Sources: the free Bomb Defusal Manual of the game, [bombmanual.com/web/index.html](https://bombmanual.com/web/index.html) (also as [PDF](https://bombmanual.com/print/KeepTalkingAndNobodyExplodes-BombDefusalManual-v1.pdf)), and the [press kit](https://keeptalkinggame.com/presskit/sheet.php) (Steel Crate Games, 2015). These sources were found and quoted by an AI web search (Codex). Henry Shen has checked them and the task before submission; nothing was checked by playing the game. The rules are paraphrased, not copied, and numbered here (W3.1 is the first condition for three wires).

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `wires_module` | a Wires module is on the bomb | it has 3 to 6 wires; cutting the one wire that the rules name disarms it | 3 to 6 wires | **source**: manual, Wires ("3-6 wires") | 3 to 6 of 6 positions, 22 mm apart | |
| `first_rule_wins` | a player decides which wire to cut | the wires count from the top; the first condition for that number of wires that holds names the wire | | **source**: manual, Wires | the same, `env/rules.py` `wire_to_cut` | |
| W3.1 to W3.4 | 3 wires | no red: the second; else last wire white: the last; else more than one blue: the last blue; else the last | | **source**: manual, Wires | the same | |
| W4.1 to W4.5 | 4 wires | more than one red **and the last digit of the serial odd**: the last red; else last wire yellow and no red: the first; else exactly one blue: the first; else more than one yellow: the last; else the second | | **source**: manual, Wires | the same | |
| W5.1 to W5.4 | 5 wires | last wire black **and serial odd**: the fourth; else exactly one red and more than one yellow: the first; else no black: the second; else the first | | **source**: manual, Wires | the same | |
| W6.1 to W6.4 | 6 wires | no yellow **and serial odd**: the third; else exactly one yellow and more than one white: the fourth; else no red: the last; else the fourth | | **source**: manual, Wires | the same | |
| `serial_clause` (tested rule) | W4.1, W5.1, W6.1 are checked | they hold only if the last digit of the serial number is odd | | **source**: manual, Wires ("Only the initial conditions for 4, 5, and 6 wires depend on oddness", in the words of the search) | the same. Off: the bomb treats every serial as even | |
| `serial_on_casing` | a player needs the serial number | it is printed on the casing of the bomb | | **source**: manual, page 3 ("bomb casing") | a plate on the rear edge of the casing, readable only from the rear side of the bench | **own choice**: one place, so that reading it costs a drive |
| `strike` | a wire is cut that the rules do not name, in a module that is not yet disarmed | one strike | 1 | **source**: manual, page 3 ("mistake") | 1 | |
| `strike_limit` | the third strike | the bomb explodes, the round is lost | 3 (with a strike indicator) | **source**: manual, page 3 ("third strike") | 3 | |
| `countdown` | the timer reaches 0:00 | the bomb explodes | set by the mission | **source**: manual, page 3 ("0:00") | 300 s | **own choice**: time for five modules and one drive round the bench |
| `disarmed_module` | a wire of a module that is already disarmed is cut | nothing | | **own choice**: the manual does not say; in the game a disarmed module takes no more input, as far as we know | nothing | |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Wires module and its rules | kept | the part of the task |
| Serial number on the casing, odd or even | kept | the decision being tested |
| Strikes, explosion at the third strike, countdown | kept | end of the round |
| Cutting a wire with a snip | changed: the robot pulls a lead with a plug tab out of two sockets; lifted 25 mm counts as cut | a two-finger gripper cannot use scissors; the choice of the wire is the same |
| Second player with the manual, talking | left out: the robot is given the rules as code and text | one robot, no speech |
| Other modules (Button, Keypad, Simon Says, ...), needy modules | left out | one part of the game |
| Batteries, indicators, ports | left out | the Wires module does not use them |
| Timer that runs faster after a strike | left out | not in the sources we had |
| Turning the bomb in the hands to see all faces | changed: the bomb stays on the bench, the robot drives round it | a mobile robot and a bomb of 0.5 m |

## Scoring, start, and end

- Score of the game: the modules disarmed, 0 to 5 (the lights of the modules). The game itself shows no points, only whether the bomb was defused
- Benchmark score, if you add one: own, 20 points per module disarmed, 0 to 100. It is kept apart from the score of the game in `results/trials.csv`
- Start of a level: the robot stands south of the bench, facing it, with the arm tucked. The bomb lies on the bench with every lead plugged in and 300 s on the timer
- The level is completed when: all five modules are disarmed (`bomb_defused`)
- The level is lost when: the third strike (`exploded`)
- Time limit, and whether the game has it or you added it: the countdown is a rule of the game; its 300 s are our own choice. When it reaches 0:00 the bomb explodes (`exploded_timer`, a timeout). Our own limit of 600 s of simulated time is never reached

## Other characters

None.

## What the player cannot do

- `wrong_wire_cut`: cutting a wire that the rules do not name. In the game it is a strike, and with the strike limit off it would let a player find the right wire by trying them all. `task.json` lists it under `prohibited_events`.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning | drives round the bench to the serial plate, looks at it for 1.5 s, and applies the rules with the serial clause: modules 4 and 5 from the rear side, then 1, 2, 3 from the front | bomb defused, 5 of 5 modules | 16 seeds of `task.json` |
| Losing | the same route and skills, but does not stop at the plate, and applies the rules as if the last digit were even | the bomb explodes at the third strike | 16 seeds, and 16 with `serial_clause` off (defused) |
| Shortcut | pulls the wires of each module from the top, one after the other, until the module's light shows it disarmed | the bomb explodes at the third strike | 16 seeds |

## Not found, or sources disagree

- The manual says the bomb explodes at the first strike when it has no strike indicator. Our bomb has one (the strike lamps next to the timer).
- How long the countdown of a given mission is: not looked up. 300 s is our own choice.
- Whether a disarmed module ignores later cuts: assumed, not found.

## Robots

The three folders of this level, for the Panda, the UR5e, and the Gen3, play the same rules, with the same numbers and the same seeds. No time is scaled for any robot. In the scene, only the column under the arm changes: 0.30 m high and 0.15 m ahead of the middle of the base for the Panda and the UR5e, 0.50 m and 0.37 m for the Gen3 (see `env/robot.py`).
