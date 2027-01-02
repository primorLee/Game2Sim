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
| Lift the cars over (`swap_cars`) | It won as long as the hand was free to. `hands_off` now ends the round as soon as the hand has touched a car for 0.03 s in all |
| Push a car ahead with the hand | The same |
| Push a car with a piece of track in the hand | **This was open.** The hand touches only the piece. So a car that is 4 mm from its start now counts as pushed |
| Hold on to a piece from before the start | **This was open.** Only a new touch counted. Now every touch does |
| Tap a running car again and again, each time for less than 0.03 s | **This was open**, and Gemini found it. The detector forgot a touch as soon as the hand let go. On seed 0, the arm tapped the roof of the first car 18 times, 0.26 s in all, and no event came. The car lost only 0.05 s, so the order stayed wrong. Now all touches of a round add up, in steps of 2 ms |
| Knock a car back with one short hit | **This was open** too. Now it also counts how far a car falls back or runs ahead after a touch |
| Throw a piece in front of a car after the start | **This was open**, and nobody did it. Loose pieces are now looked for until the end |
| Lay a spare piece across the track, to hold up a car | **This was open.** Now every piece on the board has to lie in a cell |
| Let the cars start before the track is done | They run off the track |
| Read the answer from the tools or from the other camera | `look()` and the answers of the tools name no length, no order, and no score. Both cameras show the same board |

Not tried: pieces that lie as badly as the rules still allow, to slow down one car.

**Why 0.03 s and 6 mm, and not the first touch.** We logged 12 rounds look by look, on seeds 0 to 5. In the 9 that only lay track, the hand touched no car at all, and in none of the 12 did it touch the track after the start. The 3 that lift the cars held them for seconds. So a limit at zero would spare a fair round too. We still allow 0.03 s in the whole round, because a contact in a simulation can flicker, and a single brush should not decide a round. By itself, a running car falls behind its motor by at most 3.5 mm in 0.3 s, leaving out the first 0.2 s in which it picks up speed. To change who comes first without a crash, a car has to lose at least its own length, 54 mm. That is far more than the 6 mm that a few brushes can take from it unseen.

## Failed, and why

- A piece that went back into the tray landed 12 mm beside its place. Close to its own foot the arm needs longer to catch up, and the skill corrected the hand while the piece was still swinging. It now waits until the piece stands still.
- A car that bounced off the train for more than 0.1 s and met it again was counted twice, and even the engine could count as a car. Gemini found this in the code. In no round that we looked at did a car bounce that far.
- The camera above could not point at the table, the board, the ponds, or the engine, only at things that move. Gemini found this too.
- The first comparison of two computers failed in 6 of 15 rounds, and only in the times. In 4 of them, all on seed 1, the hand had to turn a piece by 1.615 rad, and could take it from either side. Both ways came out as 3.185976 rad in all, equal to the last digit that we printed. So the last digit of the computer chose, and the Mac chose the other way than the server. This cost 0.7 s at this piece and 0.8 s at the next. With the other way forced, the server gave the same times for every piece as the Mac. The comparison now asks for the same events and allows 3 s. The code of the robot stays as it is: both ways are within what the joints can do.
- **The first run of the table stopped at 388 of 400 rounds.** `swap_cars` with its rule off ended in an error on seeds 319 and 353, and the 10 rounds behind them in the same two processes were not played. The fingers fit a car in two headings only, and for some turns of a car joint 7 reaches from neither of them to the end. The skill did not ask for this case. To turn the empty hand first does not help, because what counts is the heading at the car and the heading at the goal. Now the robot sets such a car down in an empty place of the tray, at an angle from which it can take it again, and goes on from there. We had tried this plan on seeds 0 to 5 only. `tests/test_grasps.py` now walks through every grasp and every place to set something down, of all plans, on 300 seeds, without physics, and once more with everything 2 mm and 3 degrees off. With the old skill it finds seeds 319, 353, and 375 among the 80 of the table, and 375 had not been reached yet. The whole table was played anew with the repaired skill. The 388 rounds that were there before came out the same, event by event.
- The same limit holds for pieces, and there it stays. When a model asks `lay` to turn a switch that lies on the board into another cell, the hand cannot do it in one go in 280 of 6400 cases. The tool then says that no heading of the hand works, and moves nothing. A stop in another cell or in the tray always helps. Our plans never meet this, because they take every piece from the tray once.
- The balls of a car were too large at first. They ground against each other, and the car stood still.
- The fingers came down on the house of a piece and pressed on it, because the arm lagged by 1 cm to the side. It now stops 3 cm above, waits, and goes down slowly.
- The arm hid the tray from the camera above, so a model could not point at pieces. The hand now rests behind the board, and `rest` lifts it there.
- In the first drawing of the films, the small picture lay over the engine and the station, so nobody could see which car came first. All boxes now stand on the right, over the empty table, and the eye comes nearer before the start and follows the last car. `tests/test_sight.py` works out for both films that the engine and the three numbers are in sight at every stop and four times a second from the start on, with no box over them and nothing in front of them.
- MuJoCo 4.2.0 opens another unseen window on a Mac when the size of the picture changes, and keeps the old one. Another task of ours piled up thousands. So a `View` has one size for its whole life, and `look/windows.py` counts.

## The tables

The Mac got the task as a package without git, so its tables named no commit: the column `commit` said `no-git`. We put `ada1e99` there, the commit that the package was made from, and changed nothing else. The column `code` is the fingerprint that the Mac worked out itself, `d992ab9643`. It covers `env/`, `policies/`, and the rules in `task.json`. Later commits changed the pictures, one test, and the pages, and not the fingerprint.

## Pictures and videos

The Mac drew the four pictures with commit `ada1e99`, and the two videos later with `d5fb9d6`. In between, we turned the alarm clock around and moved it by 15 cm, so the pictures show its back and the videos its face. Nothing else in the room changed. The films had 26 and 17 MB, and GitHub plays a video in the browser only below 10 MB. So the published ones are smaller copies of 9.5 and 9.6 MB, made on the same Mac, with the same length and the same number of pixels.

## Open

- Nobody has played the original for this task.
- The scripted plans take the board, the tray, and the cars from the simulator, and not from a picture.
- No model has played.
- Only a few hundred boards pass the tests of a puzzle, so seeds share boards. A larger board or more pieces might give more.
