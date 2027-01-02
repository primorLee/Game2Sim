# Notes

For the next person or assistant who works on this folder.

## The brief

The proposal is [issue #259](https://github.com/primorLee/Game2Sim/issues/259). No maintainer has answered it yet.

## Two versions

Up to commit `72e4719`, this folder held another level: a shift of six travellers without a clock, with an entry permit for everybody, one robot, and "no citation" as its goal. Its tables of 720 trials, recordings, and pages stand in the history of these files, with the fingerprint `a583b416fb`. Since then the Skill asks for a real level of the game and for three robots, so the level is now day 4 as it is in a recording of the game. Nothing that was measured with the old version is used for the new one.

## Limits of the robots

[env/arms.py](env/arms.py) keeps the joints below these speeds and torques. `tests/test_arms.py` checks the models.

| | Joint speed | Joint torque | Payload and reach | From |
|---|---|---|---|---|
| Panda | 2.17 rad/s (joints 1 to 4), 2.61 (5 to 7) | 87 Nm (1 to 4), 12 Nm (5 to 7) | 3 kg, 855 mm | [Control interface](https://frankarobotics.github.io/docs/robot_specifications.html), and for payload, reach, and hand the [data sheet](https://www.generationrobots.com/media/panda-franka-emika-datasheet.pdf). The data sheet allows joint speeds of 150 and 180 degrees/s, which is more |
| Hand of the Panda | 50 mm/s for each finger | 70 N all the time, 140 N at most | 80 mm wide | The same data sheet |
| UR5e | 180 degrees/s, all six | 150 Nm (1 to 3), 28 Nm (4 to 6) | 5 kg, 850 mm | [Technical sheet](https://a.storyblok.com/f/169662/x/b160692353/ur5e_techsheet_en.pdf), [torques](https://www.universal-robots.com/articles/ur/robot-care-maintenance/max-joint-torques-cb3-and-e-series/) |
| Gen3, 7 joints | 1.39 rad/s (1 to 4), 1.22 (5 to 7) | 39 Nm (1 to 4), 9 Nm (5 to 7), the soft limits | 2 kg at full reach and 4 kg in the middle, with the gripper | [User guide r9.1](https://uploads.unchainedrobotics.de/media/file_upload/EN-UG-014-Gen3-Ultra-lightweight-user-guide-r9.1_18fd91ee.pdf), a copy at a dealer, because the site of the maker was down. The reach of 902 mm was seen in search results only |
| Base of the TidyBot | 1 m/s, and we use 0.5 | The paper gives no force of the wheels. We allow 400 N and 150 Nm | 34 kg, carries 60 kg, 50 x 54 cm. The base of the model weighs 60 kg | [Paper on TidyBot++](https://arxiv.org/html/2412.10447v1) |
| Robotiq 2F-85 | 20 to 150 mm/s | 20 to 235 N | 85 mm wide, 925 g, 5 kg by friction | [Manual](https://blog.robotiq.com/hubfs/support-files/2F-85_2F-140_General_PDF_20210623.pdf) |

- The manual of the 2F-85 does not say whether 150 mm/s is for one finger or for both. We take it for both, and use 50 mm/s for each finger.
- 400 N is what tires with a friction of 0.9 pass on to the floor under 46 kg, the base and the arm in the paper.
- The model of the TidyBot in MuJoCo Menagerie leaves out the turning mass of the motors of its arm (`armature`), and those of the Panda and the UR5e have 0.1 kg m² at each joint. We give the TidyBot the same 0.1. This is taken from the other two models and not measured on a Gen3: we found no number from Kinova. So `env/arms.py` and `tests/test_arms.py` in the folder of the TidyBot are a little longer than in the other two.
- All motors follow a target that is smoothed over 30 ms. Without this, a light arm shakes what it holds.
- Where a straight path would ask a joint for more than 95 % of its speed, the hand goes slower. This happens to the Gen3 close to its foot. If even a very small step asks for more, the hand stands still until the arm has caught up. A movement that takes more than four times as long as it should, and five seconds more, ends the day with `robot_failed`.
- `tests/test_ways.py` works out every way of the plans and of the tools without the physics, and looks at the speed of each joint and at how near the hand comes to its goal.
- Friction at the fingertips: 1.2 for the Panda, our own choice without a source. The 2F-85 uses the values of its model, 0.7 and 0.6.

## Measurements of the robot

On the desk of this level. A speed or a torque is the highest share of its limit that any joint used. The torque includes the weight of the arm.

| Robot | Highest speed | Highest torque | Steps in which a joint went above a limit |
|---|---|---|---|
| Panda | 92 % | 54 % | none |
| UR5e | 50 % | 24 % | none |
| TidyBot with the Gen3 | 93 % | 56 % | none |

This comes from 20 days for each robot, which were played before the table with the same code: seeds 1 to 3 with the winning and the losing plan, seed 1 with the tested rule off, with the shortcut with and without its rule, and with the tools for a model, and seeds 1 to 5 with two players that guess or look at half of the papers. The TidyBot played its 20 days twice, and these numbers are from the second time, with the turning mass of its motors. On these days of the Panda and the UR5e, and on the three winning ones of the TidyBot, every press of the horn, every stamp, every push of the drawer, and every lift of the plans came off at the first try.

## Done

- The days of seeds 0 to 399 have no fault by `env/layout.py`: every second paper lies below its passport, and nobody wins by treating all alike
- `tests/` has tests for the rules, the draw of the papers, the detectors, the reset, the tools for a model, the robots, the film, and the windows of the renderer
- Before the table was played, we looked for ways to win without looking at a second paper. `tests/test_opponent.py` keeps them

## Open

- A model that plays with `interface.py`
- A person who checks the rules in the game. The author has watched the videos and looked at the pictures of this version, and both have to be looked at again after the changes below
- The newest rules of the project: a weight and contact for the travellers, the walls, and everything at the walls and outside, papers that bend, two models that play, and the seven items of the self-check

## Failed, and why

- With the whole desk in front of the robot, the arm stood on the desk and had no place for a column. The desk now has a gap in front of the inspector's place. A robot on wheels parks there
- The desk was 0.76 m high. The foot of an arm on wheels is only 0.335 m above the floor, so the Gen3 would not have reached the stamps. The desk is now 0.55 m high for all three robots, as for somebody who sits low
- The hand hit the frame of the window when it pushed the drawer all the way. The edge that it pushes is now nearer to the robot, the drawer is shorter in its way, and the hand comes down more slowly
- A push that started close to the base asked the joints for more speed than they have. It now starts further out
- The bare steel of the drawer and the dark paint of the stamps looked like one flat color. The drawer is now a worn painted sheet with an edge and screws, and the handles are painted wood with a grain
- A day that pays 5 credits for each right verdict and asks for 50 lets somebody win who treats all alike, on some lines, because a fair coin does not always fall evenly. The seed draws such a line again
- A hand that had to go slower went slower with each step, until it stood still for ever, or went on faster than a joint may. That came from the way in which the angles of the joints are solved where an arm is nearly straight. The solver now gives way there, and a movement that does not end is a failure of the robot
- With that check in place, the Panda failed at its first press of the horn: its wrist was at the end of its range, and the hand stayed 16 mm too high. Until then the program had gone on without a word, and the button had sounded all the same. The hand now turns by 0.4 rad over the horn, which is round. It turns on the way there: at the rest, the wrist of the Gen3 was at the end of its range as well
- Without the turning mass of its motors, the arm of the TidyBot was so light that its fingers shook. The author of `railbound-coupling-order` found this, after three pieces of track had crept out of place. Here, a passport crept by 1.1 to 1.7 mm between the grasp and the letting go, in the first four lifts of seed 1. With 0.1 kg m² it is 0.8 to 1.1 mm, and with the UR5e, measured the same way, 0.8 to 1.0 mm. No trial of ours had failed because of it, but the days that the TidyBot had played before do not count any more
- The pane of the window had a nearly white color, so the lamp lit it up like fog and washed out the coats behind it. It is now nearly black and thinner, and only its reflections are left. The travellers had no mouths and round shoulders like dolls. They now have lips, a chin, ears and short hair below the cap, and the scarf ends at the chin. The pictures from the Mac then showed three more things. The holes to speak through were rings that hung in the pane like a target, and are now a round metal plate with small holes. The corners of the paper face looked out below the clock, because the renderer paints the clear part of a picture too, so the face is now cut round. And the picture of what a model sees put two moments side by side under one time, and now takes one
- At first, one passport a day was bad, a robot served 16 travellers, and one person in three was a citizen. By the rules alone, a plan that never asked whether the passport itself is good then won 100 % of 4000 days, and one that never looked at ID cards 94.8 %, if both stopped at 50 credits. Now three passports are bad, there are days with mostly citizens and days with mostly foreigners, and travellers take longer, so that 13 are served, as in the recording. The two plans win 0 and 47.5 %. The price: who never looks at the papers of foreigners wins 63.3 % and not 51.6 %, and a coin 16.1 % and not 8.6 %
- We first raised only the share of citizens, to 60 %. Leaving out the ID cards then still won 64 %, and leaving out the papers of foreigners 88 %. Then we fixed the number of wrong second papers among the first twelve, four of one kind and at most one of the other. That stopped both plans, but it gave the answer away: somebody who never lifted a passport and only counted the slips won 53 % of 2000 days. With a coin for each paper it is 29 %
- At first the game's clock was left out, and the goal was a shift without any citation. That is harder than the game, which forgives two a day. Now the day ends by its clock, and it has to pay for itself
- On a Mac, MuJoCo 4.2.0 leaves a hidden window behind whenever the size of the viewport changes, even if the canvas stays the same. Our first repair drew small pictures into a corner of one large canvas, which caused just that: the second picture on a Mac brought a third window, and the program stopped itself. The reason is in `FilamentContext::ValidateSwapChains`. Now every picture fills the canvas, small ones are made from large ones, `tests/test_one_window.py` copies the rule of MuJoCo and counts, and `look/windows.py` counts on the Mac. The new repair ran on a Mac with two windows from the first picture to the last
- The arm at rest stood between the ceiling camera and the papers, so nothing could be read. It now rests to the left
- The camera at the wrist sat inside its own case and saw only that. It moved 14 mm forward
- The first draft of the idea moved the passport to a stamp, which uncovers the permit for everybody. Now the stamp comes to the passport, and uncovering is a movement of its own
