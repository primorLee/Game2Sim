# Notes

For the next person or assistant who works on this folder.

## The brief

One fixed arm lays track on a small board so that three numbered cars reach the engine in the order 1, 2, 3, and then starts them all at once. The winning plan compares how long the way of each car is. The losing plan takes the smallest track that links every car.

## Decisions, and why

- **No switch that the hand sets.** The first draft had one. The pages that we could read speak of switches that a car flips by running over a button, and of none that the player sets by hand. So a switch here only joins two tracks.
- **Nobody is fixed as the one who has to wait.** In the first draft, car 2 was always nearer and always had to go around. A player who remembers that wins without looking. Now four wrong orders come up equally often. The fifth, 3, 2, 1, is left out, because hardly any board with it passes the tests.
- **The shortcut lifts cars.** The first draft held one car back with the fingers. Where the order is fully reversed, one hand cannot hold two cars. Lifting them over works for any order, and wins when its rule is off.
- **A habit must not win.** See below.
- **The cars are driven.** Each has a small motor that holds 0.10 m/s, as in a model train. They stand on four steel balls each, which roll. The bogies are low discs between the rails, and the rails push against them. So the track steers a car, and nothing else does.
- **The hand looks once more before it sets a piece down.** A piece slips by 2 or 3 mm in the fingers on the way, and the cells leave 1 mm. So the skill stops 12 mm above the cell, reads where the piece is, and moves over by what is missing. **It reads the true pose from the simulator, and not from a camera.** All plans and the tools of a model use this skill.
- **Switches lie across in the tray.** In half of the other headings, joint 7 could not turn a switch into every cell. Straight pieces and curves lie in any of four headings.

## Habits

Luck alone never won more than 8 % on any board, because the draw asks for that. But at first a player with a fixed habit did much better: "car 1 as far ahead of car 3 as it gets" solved 8 boards of 10. So `env/habits.py` lists 26 things that one can count on a layout, and 98 sums of the three ways. A habit takes the layouts with the least or the most of one thing, and among these the ones with the least or the most of another. That makes 8003 habits. We counted how often each one wins, put the best one on the list of habits that no board may give in to, drew new boards, and counted again, until 22 were on the list.

That looked good and was not. On 67 of 80 boards, the smallest track then brought the cars as 2, 1, 3, and many boards had the same three lengths: the long list had left one kind of puzzle. So now each seed asks for one wrong order, and each wrong order has its own, shorter list, of 6 to 11 habits. Over seeds 300 to 379 there are 43 different pairs of lengths for the smallest right and the smallest wrong track. The best habit wins more than before, 16 % instead of 13 %. We took the boards that differ. Even so, only a few hundred boards pass: seeds 300 to 499 have 143 different ones. With only the first three habits of each list there would be 191, but the best habit would win 21 %, and a player who only avoids crashes 10.5 %. The search in Python was too slow for this, so `fast_draw.c` does the same in C.

## Played against our own rules

Before the tables, we looked for ways to win without comparing the ways of the cars. `tests/test_tricks.py` and `tests/test_luck.py` keep them.

| Try | What came out |
|---|---|
| Fixed habits | See above, and the numbers in README.md |
| Start the cars, see who comes first, and start again | The lever works once, and it cannot be taken back |
| Pull the lever a little and let go | Nothing moves, and nothing is told |
| Lift the cars over (`swap_cars`) | It won as long as the hand was free to. `hands_off` ends the round at the first touch |
| Push a car ahead with the hand | The same |
| Push a car with a piece of track in the hand | **This was open.** The hand touches only the piece. So a car that is 4 mm from its start now counts as pushed |
| Hold on to a piece from before the start | **This was open.** Only a new touch counted. Now every touch does |
| Lay a spare piece across the track, to hold up a car | **This was open.** Now every piece on the board has to lie in a cell |
| Let the cars start before the track is done | They run off the track |
| Read the answer from the tools or from the other camera | `look()` and the answers of the tools name no length, no order, and no score. Both cameras show the same board |

Not tried: pieces that lie as badly as the rules still allow, to slow down one car.

## Failed, and why

- A piece that went back into the tray landed 12 mm beside its place. Close to its own foot the arm needs longer to catch up, and the skill corrected the hand while the piece was still swinging. It now waits until the piece stands still.
- The balls of a car were too large at first. They ground against each other, and the car stood still.
- The fingers came down on the house of a piece and pressed on it, because the arm lagged by 1 cm to the side. It now stops 3 cm above, waits, and goes down slowly.
- The arm hid the tray from the camera above, so a model could not point at pieces. The hand now rests behind the board, and `rest` lifts it there.
- MuJoCo 4.2.0 opens another unseen window on a Mac when the size of the picture changes, and keeps the old one. Another task of ours piled up thousands. So a `View` has one size for its whole life, and `look/windows.py` counts.

## Open

- Nobody has played the original for this task.
- The scripted plans take the board, the tray, and the cars from the simulator, and not from a picture.
- No model has played.
- Only a few hundred boards pass the tests of a puzzle, so seeds share boards. A larger board or more pieces might give more.
