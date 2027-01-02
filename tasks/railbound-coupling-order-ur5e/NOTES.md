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
- **Switches lie across in the tray.** In half of the other headings, joint 7 could not turn a switch into every cell. Straight pieces and curves lie in any of four headings.

- **A level of the game, and not only boards like it.** Seed 113 is level 1-13A, see [RULES.md](RULES.md#kept-changed-left-out). We looked at level 1-15 first, the last one of its world without a letter. With its 8 pieces only one complete layout exists, and it is right, so a plan that takes the smallest track wins there. 1-13A has short tracks that are wrong.
- **The hand no longer looks before it sets a piece down.** Until commit `4b54e49`, the skill read the true pose of the piece 12 mm above the cell and moved over by what was missing. Now it trusts its grasp, and the strips between the cells guide the last millimeter. It works because the fingers close at the speed of the data sheet, which is half of what we asked for before, and the hand waits until the piece hangs still.
- **The table is low, 40 cm.** The front of a robot on wheels goes below its top. The two arms that are bolted down stand on a post beside it. In the trials it is a plain box, and the pictures show wood between two plates of steel. The TidyBot parks with the foot of its arm 24 mm from the edge of the table.

## The robots

`env/arms.py` holds all that differs between them, and `env/which_robot.txt` says which one stands here. The skills, the scene, the rules, and the detectors name no joint. All limits below are from the makers, and the code never asks a joint for more speed.

| | Speed of the joints | Torque of the joints | Load and reach | Source |
|---|---|---|---|---|
| Franka Panda | 2.17 rad/s (1 to 4), 2.61 rad/s (5 to 7) | 87 Nm (1 to 4), 12 Nm (5 to 7) | 3 kg, 855 mm | [Page of the control interface](https://frankarobotics.github.io/docs/robot_specifications.html). Load and reach are from the [data sheet](https://www.generationrobots.com/media/panda-franka-emika-datasheet.pdf), which allows more speed |
| Hand of the Panda | 50 mm/s for each finger | 70 N, and 140 N for a moment | opens 80 mm | the same data sheet |
| UR5e | 180 degrees/s | 150 Nm (1 to 3), 28 Nm (4 to 6) | 5 kg, 850 mm | [Data sheet](https://a.storyblok.com/f/169662/x/b160692353/ur5e_techsheet_en.pdf), [table of torques](https://www.universal-robots.com/articles/ur/robot-care-maintenance/max-joint-torques-cb3-and-e-series/) |
| Kinova Gen3, 7 joints | 1.39 rad/s (1 to 4), 1.22 rad/s (5 to 7) | 39 Nm (1 to 4), 9 Nm (5 to 7) | 2 kg with the hand | [User guide r9.1](https://uploads.unchainedrobotics.de/media/file_upload/EN-UG-014-Gen3-Ultra-lightweight-user-guide-r9.1_18fd91ee.pdf), from a dealer. We did not find the reach of 902 mm in a paper of the maker |
| Robotiq 2F-85 | 20 to 150 mm/s. We use 50 mm/s for each finger | 20 to 235 N | opens 85 mm, weighs 925 g | [Manual](https://blog.robotiq.com/hubfs/support-files/2F-85_2F-140_General_PDF_20210623.pdf) |
| Base of the TidyBot++ | at most 1 m/s. We drive at up to 0.5 m/s and 1 rad/s | The paper gives no force of the wheels. We allow 400 N and 150 Nm in all | weighs 34 kg, carries 60 kg, and stands on 50 x 54 cm | [Paper](https://arxiv.org/html/2412.10447v1). The model in MuJoCo Menagerie has a base of 60 kg |

400 N is what tires with a friction of 0.9 can pass on to the floor under 46 kg, which is the base with its arm in the paper. Each finger presses with 20 N. A piece of track weighs less than 0.1 kg.

- **The ends of the 2F-85 move 13.4 mm away from the hand while it closes.** We measured this in the model, the manual gives no number. `Drive` lifts the arm by as much, so the fingertips stay at their height.
- **Softer wrists.** With the stiffness that we had before, the torque of the last three joints of the Panda jumped between both limits. It is 500 Nm/rad now, and 250 Nm/rad for the Gen3.
- **The motors of the TidyBot have a turning mass that we had to choose.** The models of the Panda and the UR5e in MuJoCo Menagerie give each joint 0.1 kg m² for the mass that turns inside its motor (`armature`). The model of the Gen3 in the TidyBot leaves it out. We found no number from Kinova, and took the 0.1 kg m² of the other two. Three lines in `env/arms.py` of the TidyBot do this, and the files of the other two robots do not have them. Why it matters is under [Failed, and why](#failed-and-why).
- **The controller of an arm holds up its weight.** The model does this for nothing, so the code adds the weight again when it compares torques with the limits.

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

- **Four pieces slid between the fingers of the TidyBot.** In its first table, the winning plan won 77 of 80 rounds. On seeds 315, 356, 365, and 369 one piece each did not lie in its cell when the lever was pulled. Each of them had slid along the fingers by about 2 mm while it was carried. It then came down on a strip between the cells and stayed there, 6 degrees askew. The fingers had shaken 25 and 50 times a second, because the model of this arm gives its motors no turning mass, and an arm that is so light follows every small push of its controller. The pads rubbed on the piece with 3 to 4 N, and with the UR5e, which has the same hand, with 0.45 N. With 0.1 kg m² in each joint of the arm, the four pieces slide by 0.2 to 0.4 mm. Smaller masses helped too: 0.01 kg m² was tried on all four pieces, and 0.03 on one. The detector of loose pieces was not loosened, and no seed was taken out or treated in a way of its own. This was the only change, and the whole table of the TidyBot was played again after it.
- **The TidyBot stood still for ever on its way to the farthest cell.** On a Mac it did not get on with the second piece of twenty. We saw the same on a server. Over the cell (4, 4) the elbow of the Gen3 was nearly straight. There the solver jumped from one side to the other, and asked for 1.3 and 5.2 times the speed limit in turn, even for a hand that did not move. The rule that slows the hand down made its pace smaller each time, until it was 0. Now the robot parks 2 cm farther in and 3 cm to the side, and the elbow stays bent. The solver also gets more damping near such poses, a waiting arm keeps its speed limits too, and a movement that takes more than four times as long as it should ends the trial with the event `robot_failed`. Such a trial is not won, it stays in the count, and the tables name it apart. `tests/test_ways.py` carries pieces to the corners of the board and back.
- **The hand pushed the lever before it held it.** It came over the board at a height of 95 mm, and the lever is 115 mm high, so a finger pushed it by 10 to 14 degrees from the side. The cars start at 28. No round was lost by this, but a test that pulls the lever only halfway failed with the UR5e. Now the hand comes from above, and the lever stands still until it is grasped.
- **The arm of the TidyBot shook the track loose.** Its targets jumped every 20 ms, and the Gen3 is light enough to follow each jump. A straight piece hung level at first and 32 degrees askew after one way across the board, so 3 pieces of 20 missed their cell. Now every target runs to its new value within about 30 ms, as in the controller of a real arm, for all three robots. On the same way, the piece turns by 2.7 degrees. It still turns by about 0.2 degrees in each second, also in a hand that stands still, because the contacts of the simulation are soft.
- **Joints were asked for too much speed.** Near its own foot, joint 7 of the Gen3 would have needed twice its limit, came late, and the piece landed beside its cell. Now the hand goes slower wherever a joint comes near its limit.
- **Level 1-15 was our first choice** for a level of the game, and it has no plan that loses. See above.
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
- From where the camera of the videos stands while the robot builds, the numbers on the roofs are only 12 to 16 pixels wide, and the sun washed out number 1. The sun is weaker now, the plates are gray and no longer shine, and the first stop shows the number of each car once more on a tag beside it. So does the stop of the shortcut before the hand touches a car.
- MuJoCo 4.2.0 opens another unseen window on a Mac when the size of the picture changes, and keeps the old one. Another task of ours piled up thousands. So a `View` has one size for its whole life, and `look/windows.py` counts.

## The tables

**Earlier tables.** An earlier version of this task, with the Panda alone, without level 1-13A, and with a hand that looked at the true pose, played 400 rounds on seeds 300 to 379. They are in the history of this repository at commit `6cef686`, with the fingerprint `d992ab9643`, and nobody should compare them with the ones of today. That version won 80 of 80 with the winning plan and lost 80 of 80 with the losing one. We have not deleted that commit.

**The tables of this version** were played on 2 January 2027 on one Mac, 400 rounds for each robot. Those of the Panda and the UR5e were played from an unpacked copy of commit `b54050f`, without git. So their rows say `no-git` under "commit", and the fingerprint under "code" tells the version. In both, every winning round was won, every losing one was lost, and no piece lay badly.

**The TidyBot has played its table twice.** The first time, with commit `b54050f` and the fingerprint `9d1ad6e269`:

| `win` | `lose` | `lose`, order of no matter | `swap_cars` | `swap_cars`, hands allowed |
|---|---|---|---|---|
| 77/80 | 0/80 | 79/80 | 0/80 | 79/80 |

Seven rounds on four seeds had a piece that did not lie in its cell: 315, 356, and 365 with the winning plan, and 369 with all others. Then its arm was changed once, see [Failed, and why](#failed-and-why), and all 400 rounds were played again. README.md shows only the second table. Nobody should add the two up.

**Seeds 380 to 459, for the TidyBot after the change.** No robot had played them before, and only the winning plan plays them. They are not all new boards: 20 of these 80 seeds have a board that is also in the table, each with another tray, and the 80 have 70 different boards among them. They were not untouched either. `luck.py` counts layouts on seeds 300 to 499, and `tests/test_grasps.py` walks through the grasps of these seeds without physics.

The second time was played from an unpacked copy of commit `0852956`, with the fingerprint `718d9e59af`:

| | `win` | `lose` | `lose`, order of no matter | `swap_cars` | `swap_cars`, hands allowed | `win`, seeds 380 to 459 |
|---|---|---|---|---|---|---|
| Won | 80/80 | 0/80 | 80/80 | 0/80 | 80/80 | 80/80 |
| Mean time (s) | 136.7 | 97.4 | 99.2 | 92.1 | 135.0 | 136.5 |

In none of these 480 rounds did a piece lie badly, and every movement was finished. This is how far a piece slid along the fingers, from the grasp to the place, in mm:

| | Pieces | Mean | 90 % below | 99 % below | Most | More than 1.5 mm |
|---|---|---|---|---|---|---|
| First table, without the mass of the motors | 3362 | 0.55 | 1.21 | 1.79 | 2.25 | 150 |
| Second table | 3362 | 0.25 | 0.50 | 0.65 | 0.73 | 0 |
| Seeds 380 to 459 | 905 | 0.23 | 0.49 | 0.66 | 0.77 | 0 |

**A check that did not pass.** The small check of commit `782d80b` on a Mac went well for the Panda and the UR5e, with 20 of 20 movements and 15 of 15 rounds each, and at most 0.01 s away from the server. The TidyBot stood still for ever at its second movement, see [Failed, and why](#failed-and-why). No table was played with that commit.

## Pictures and videos

The pictures in the proposal were drawn on the same Mac with commit `2ee64e1`, from the recordings of the Panda and the UR5e. Four videos were drawn there with the same commit, three of the Panda and one of the UR5e. The TidyBot has no picture and no video yet. All of them show the scene from before the rules of 2 January 2027. It is being built again, because everything that can be seen has to be touchable, and then they will be drawn again.

## Open

- Nobody has compared this level with the running game. ChenYX24 has played the game, and the rules here come from web pages.
- The floor, the walls, the station house, the platform, the trees, and the things in the room are only drawn. No trial knows them.
- The scripted plans take the board, the tray, and the cars from the simulator, and not from a picture.
- No model has played.
- Only a few hundred boards pass the tests of a puzzle, so seeds share boards. A larger board or more pieces might give more.
