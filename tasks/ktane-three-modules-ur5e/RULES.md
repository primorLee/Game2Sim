# Rules

We read these pages on 1 and 2 January 2027. An AI assistant read them. The rules were not checked in the game for this task, and whether the author has played the game is not recorded. We have seen still pictures of these rounds but not the videos themselves.

| Letter | Source | What it says about the rules |
|---|---|---|
| A | [Bomb Defusal Manual, version 1](https://www.bombmanual.com/web/index.html), which the makers of the game give away | The pages on strikes, Wires, the Button, and Memory |
| B | [Wiki, missions](https://ktane.fandom.com/wiki/Missions) | Mission 2.1 "Something Old, Something New": 3 modules, 5:00, 3 strikes. It is the only page that we found on this |
| C | Wiki, [timer](https://ktane.fandom.com/wiki/Timer) and [strikes](https://ktane.fandom.com/wiki/Strikes) | How much faster the countdown runs after a strike. The two pages disagree |
| D | [Video of this bomb](https://www.youtube.com/watch?v=OuMi2v-a9Bs), and [another one](https://www.youtube.com/watch?v=GIN4PpM9Quk) | Mission 2.1 with Wires, the Button, and Memory on one bomb. We have seen the public preview pictures, which show the countdown of the bomb |

## The level

Mission 2.1 draws two of its modules from Keypad, Button, and Wires, and one from Maze, Simon Says, and Memory. **This task is one bomb that the mission can draw: Wires, the Button, and Memory.** Another round of the mission can hold other modules.

## Rules

| Rule | In the game | Here | Source |
|---|---|---|---|
| Modules | 3 | the same | B |
| Countdown | 5:00, and the bomb explodes at 0:00 | the same, for all three robots | A, B |
| Strikes | Each mistake is one. The bomb explodes at the third | the same | A, B |
| Faster countdown | After a strike, the countdown runs faster | 1.25 times as fast after one strike, and 1.5 times after two | C. We took the numbers of the page on the timer. The page on strikes says 1.33 and 2 |
| Wires | 3 to 6 wires. The manual names one of them, by colors, number, and the last digit of the serial number. Any other one is a strike | the same | A |
| Button | Press and let go at once, or hold until the strip lights up and let go while the countdown shows 4, 1, or 5, by the color of the strip | the same | A |
| Memory | Five stages, each with a number on the display and four keys. The manual names a position, a label, or what was pressed in an earlier stage | the same (`earlier_presses_count`) | A |
| A wrong key of Memory | A strike, and Memory begins again at stage 1 | the same, with new numbers | A. That the numbers are new is our reading |
| Solved | The lamp of a module turns green. With all three green, the bomb is defused | the same | A |

| Number that we chose | | Reason |
|---|---|---|
| The strip lights up after the button was down for | 0.5 s | The manual names no time |
| Memory is dark between two stages for | 1.5 s | The same. No key counts meanwhile |
| A wire parts when both blades press on it with more than | 40 N | **Our own number. The game has none**, because there a click cuts. It is near the shear strength of soft copper times the cross section of a thin wire, see [NOTES.md](NOTES.md#the-wires). We also tried 30 and 50 N |
| A key counts when its contact has closed and it is up again | 5 mm of travel, contact at 3.5 mm, 2.5 to 5 N | A light touch does nothing |

**The force that parts a wire, tried out.** With our cutters, the hands press with about 52 N on each blade. In a first version of the scene, each robot cut 20 wires at each force, with a random error of the aim of 1 mm. At 30 N, 58 of the 60 wires parted, at 40 N also 58, and at 50 N 56. No wrong wire was cut at any of the three. Two wires of the same seed failed at every force, because the cutters had bent them away. That came from the shape of the wires, and it is repaired. The other two only failed at 50 N, where the hands have nothing left to spare. So we took 40 N.

**The pace.** A movement takes as long as the arm needs. No joint is asked for more than 95% of its speed limit. All three robots get the same 5:00, as in the game. Only the robot on wheels, whose arm is the slowest, plans its straight movements 1.3 times as long.

**Letting go of the button.** The release counts when the contact opens, and not when the robot decides. This takes up to 0.16 s with the Panda, 0.17 s with the UR5e, and 0.21 s with the TidyBot. Our plans let go only if the digit stays long enough, and otherwise wait for its next turn. The game has nothing like it, because there a click ends at once.

**Where the robots stand.** The middle of the turntable is 0.62 m from the origin, give or take 1 cm. The foot of the Panda and of the UR5e stands 0.05 m behind the origin, and the TidyBot parks with its middle 0.05 m in front of it.

**What the robot may touch.** To turn the bomb, only the ends of the fingers touch the turntable, at one of its posts and the bar under it. They push with up to about 30 N. Nothing of the robot may touch the casing, in no action, and the checks count every touch.

**A wire that did not part.** The robot looks at the wires after each cut. If the wire still holds, it cuts again, up to three times, and the countdown runs on. This is a part of the task, and the game has nothing like it.

**A robot that cannot finish a movement** in several times the usual time ends the round with `robot_failed`. Such a round is not won. It stays in the number of rounds and is listed apart.

## Kept, changed, left out

| | In mission 2.1 | Here | Source |
|---|---|---|---|
| **Kept** | One bomb with three modules in a casing with six bays and a countdown among them. The other bays are closed | the same. Which module sits in which bay differs from seed to seed | B, D |
| **Kept** | 5:00 on the countdown, in red digits | the same | B, D |
| **Kept** | Three strikes, shown as red crosses over the countdown | the same | A, D |
| **Kept** | The countdown runs faster after a strike | 1.25 and 1.5 times | A, C |
| **Kept** | Wires: which one to cut depends on colors, number, and serial number | the same | A, and D at 4:33 on the countdown, where it is already cut |
| **Kept** | The Button: press or hold, a colored strip, and the release at a certain digit | the same | A |
| **Kept** | Memory: five stages, and the later ones ask for keys that were pressed before | the same | A, and D at 4:33 and 2:06 on the countdown |
| **Kept** | A wrong key sends Memory back to stage 1 | the same | A, and D at 2:47 on the countdown, where there is one strike and one stage is lit |
| **Kept** | A green lamp on each solved module | the same | A, D |
| **Kept** | The modules may be solved in any order | the same. Our plans always take Wires, the Button, and Memory | A |
| **Kept** | The serial number, the batteries, and the indicators are on the sides of the casing | the same, on the right side and on the top side only | A |
| **Changed** | The player turns the bomb in the hands | it stands on a turntable, and the robot pushes it around by its posts | D |
| **Changed** | A click cuts a wire | the robot takes cutters from a stand and closes them around a soft wire. If the blades press too little or miss it, the wire still holds, and the robot cuts again | |
| **Changed** | Any display can come up in Memory | **only displays that send the player back to an earlier stage**, and a first key that is at each of its three positions equally often. Each of these rounds can come up in the game too. See below what that does | A |
| **Changed** | A click always hits one key | a hand can push several. Each key that is down counts as one press, so four keys at once are three strikes | |
| **Left out** | One player sees the bomb, and another one reads the manual. They talk | one robot knows the manual and does the work | A |
| **Left out** | Ports on the sides, which other modules ask for | not there. No rule of these three modules needs them | A |
| **Left out** | A small lid over the button, which opens by itself when the player turns to the module | the button is open | |
| **Left out** | The beeps of the countdown, the buzz of a strike, and the music | no sound | |

11 lines are kept, 4 are changed, and 4 are left out. The seconds of a video are missing, because we have only seen its preview pictures.

**What the choice of displays does.** With any display, as the game seems to draw them, a player who remembers nothing solves Memory in 38.9% of the bombs, with three tries and no other mistake. This is the best such player that we found. On our seeds it is 14.8%, and played by the rules alone on 20,000 further seeds the same player solved 14.9%. Somebody who remembers wins all of them in both cases. We draw the harder rounds so that the task measures memory. [luck.py](luck.py) works both numbers out from the rules alone.

## Scoring, start, and end

- **Start.** The bomb stands with its front toward the robot, 5:00 is on the countdown and runs, the cutters stand in their stand, and the hand waits above the table. A robot on wheels starts at some distance and drives to the table while the countdown already runs.
- **Score of the game:** the number of solved modules, 0 to 3. The game itself only knows a defused bomb and an exploded one.
- **Benchmark score:** 100 points in seven equal parts: the wire, the button, and the five stages of Memory. Each one counts once, also when Memory falls back to stage 1, and nothing is taken away.
- **The round is won** when all three modules are solved (`bomb_defused`).
- **The round is lost** at the third strike or at 0:00 (`bomb_exploded`). Only the second one counts as a timeout.

## What a seed decides

The bays of the modules, the number, the colors, and the places of the wires, the color and the word of the button, the colors of its strip, the serial number, the batteries, the indicators, and where they are on the sides, the numbers of Memory for each of three tries, the place and the heading of the turntable, and the place of the stand. Some draws never come up, and `env/layout.py` says which:

- **The sides matter.** On every seed, the serial number, the batteries, or the indicators decide about the wire or the button. So the robot has to turn the bomb.
- **Memory always looks back** from stage 2 on, as described above.
- **The digit on the display never gets through.** This is the plan that loses. Without this filter it would solve one bomb in a few hundred by chance. The filter is the same for the winning plan, which plays the same seeds.
- **The button is never in the upper right bay.** There, the hand on the button would hide the countdown from the camera above.
