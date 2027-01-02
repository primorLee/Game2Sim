# Notes

For the next person or assistant who works on this folder.

## The brief

One bomb of mission 2.1 of *Keep Talking and Nobody Explodes*, with Wires, the Button, and Memory. A robot turns the bomb to read its sides, cuts a soft wire with real cutters, holds or presses a button, and solves the five stages of Memory. From stage 2 on, the right key depends on keys that were pressed before, and the bomb shows nothing of them. The winning plan keeps notes. The losing plan follows the same manual without notes.

This task replaces an older draft of ours, which was never published. It held only Memory, in a case of our own, with a cover, a bolt, and a key that the game does not have.

## The robots

Limits that the makers publish, and where we read them on 2 January 2027. `env/arms.py` holds the same numbers, and never asks for more.

| | Speed of the joints | Torque of the joints | Load, reach | Source |
|---|---|---|---|---|
| Panda | 2.17 rad/s (joints 1 to 4), 2.61 (5 to 7) | 87 Nm (1 to 4), 12 Nm (5 to 7) | 3 kg, 855 mm | [Control interface](https://frankarobotics.github.io/docs/robot_specifications.html). Load, reach, and hand: [data sheet](https://www.generationrobots.com/media/panda-franka-emika-datasheet.pdf), which allows more speed |
| Hand of the Panda | 50 mm/s for each finger | 70 N for as long as one likes, 140 N at most | stroke 80 mm | the same data sheet |
| UR5e | 180 degrees/s, all six | 150 Nm (1 to 3), 28 Nm (4 to 6) | 5 kg, 850 mm | [Technical sheet](https://a.storyblok.com/f/169662/x/b160692353/ur5e_techsheet_en.pdf), [table of torques](https://www.universal-robots.com/articles/ur/robot-care-maintenance/max-joint-torques-cb3-and-e-series/) |
| Kinova Gen3 with 7 joints | 1.39 rad/s (1 to 4), 1.22 (5 to 7) | 39 Nm (1 to 4), 9 Nm (5 to 7), the soft limits of the manual | 2 kg over the whole reach, with the gripper | [User guide r9.1](https://uploads.unchainedrobotics.de/media/file_upload/EN-UG-014-Gen3-Ultra-lightweight-user-guide-r9.1_18fd91ee.pdf), a copy at a dealer, because the site of the maker was down. The reach of 902 mm we saw only in a search result |
| Robotiq 2F-85 | 20 to 150 mm/s | 20 to 235 N | stroke 85 mm, weighs 925 g | [Manual](https://blog.robotiq.com/hubfs/support-files/2F-85_2F-140_General_PDF_20210623.pdf) |
| Base of the TidyBot++ | 1 m/s, and we use 0.45 | The paper does not name the force of its wheels. We allow 400 N and 150 Nm | carries 60 kg, 50 x 54 cm | [Paper](https://arxiv.org/html/2412.10447v1). 400 N is what tires with a friction of 0.9 can hand to the floor under 46 kg |

- **Grip:** 70 N, both fingers together. The Panda allows it for as long as one likes, and the 2F-85 up to 235 N.
- **Load:** the cutters weigh 0.13 kg, and the robot lifts nothing else.
- **Not found:** the turning mass of the motors of the Gen3. The model of the TidyBot leaves it out, and then the arm is so light that its fingers shake at 25 to 50 Hz and what they hold creeps away. `env/arms.py` puts 0.1 kg m² on each joint. This is the number that MuJoCo Menagerie gives the Panda and the UR5e, and not a measurement of the Gen3. Also not found: whether the 150 mm/s of the 2F-85 are for one finger or for both, and how far its pads stand out below. The second number was measured on the model. The friction of the pads is the one of the models, and for the Panda 1.2, which has no data sheet behind it.

## The wires

- **A wire is two thin elastic rods** of MuJoCo (`flexcomp`, one dimension, four pieces each), which hold together in the middle. They bend, and stay bent. When both blades press on the pieces next to the joint with more than 40 N, the joint lets go and the ends spring apart. Nothing vanishes, and nobody removes anything.
- **Where the 40 N come from.** We chose them. The game has no such number, and we found no measurement of the force that cutters need for such a wire. As a check, we computed one: [AZoM](https://www.azom.com/article.aspx?ArticleID=6834) gives a shear strength of 165 MPa for soft oxygen-free copper (temper OS050). Times 0.25 mm², a common hookup wire, this is 41 N. From 30 to 50 N, the cross section is 0.18 to 0.30 mm². Insulation and the edge of real blades are left out.
- **Does the number matter?** From 30 to 50 N, hardly. [RULES.md](RULES.md) has the counts. The hands of all three robots press with about 52 N, so 50 N leaves nothing to spare.
- **Only the middle can part.** Blades that close near a clamp bend the wire and do not cut it. Our plans aim at the middle.
- **A wire cannot be torn.** The joint holds any pull, so a robot that drags at a wire bends it and does not rip it out.
- **The cutters are held by friction alone.** Their spring opens them. A light grip holds them, and a strong one closes them. The handles turn in the grip only against the friction of a patch (`condim` 4). Without that, the heavier head of the cutters swung in the fingers of the UR5e, because its pads are short.
- **The wires are drawn 1 mm thicker than they are,** 3.2 in place of 2.2 mm.

## Aiming badly

In the first version of the scene, each robot aimed four times at each of these places, always with 1 mm of random error more.

| Aimed beside the wire by | Right wire cut | No wire cut | Neighbor cut |
|---|---|---|---|
| 3.5 mm, up or down | 24 of 24 | 0 | 0 |
| 7 mm up | 0 of 12 | 9 | 3 |
| 7 mm down | 0 of 12 | 12 | 0 |
| 14 mm, which is the next wire | 0 of 12 | 9 | 3 |

So a small error does not matter, and a large one costs time or a strike. A wire that was missed lies bent. The plans then aim at where it lies now.

## Decisions, and why

- **Three strikes, as in the mission.** With them, a player without memory gets three tries at Memory. So each strike brings new numbers, and we only draw rounds that look back. [RULES.md](RULES.md#kept-changed-left-out) has the numbers for both.
- **The sides have to be seen.** `level.look()` leaves out everything that neither of the two cameras really sees at that moment: it follows a ray from the lens to each label, and asks how slanted and how far it is. A front frame of 12 mm hides the sides from every place above the table. So no plan can know the serial number before the bomb has been turned.
- **The order of the modules is free.** The rules take them in any order. Our plans always use the same one, because the order is not what we test.
- **The turntable stands 67 cm from the foot of a fixed arm, and 57 cm from the middle of the TidyBot.** With its hand pointing down, the Panda reaches no closer than 29 cm, and the Gen3 on its base no farther than about 70 cm.
- **All four keys at once** is the shortcut. Each finger lies on two keys. In the game a click hits one key, so we count each key that is down as one press. Three of them are wrong, and that is three strikes.
- **The countdown is a notebook.** A policy may press or hold at chosen moments, and read the time later as a note to itself. That counts as memory, and nothing stops it.

## Failed, and why

- **Joints that raced.** The Panda once asked for 1.2 to 2.0 times the speed of joints 1 and 3, for 2 to 4 control steps at a key of Memory. Joint 2 stood near 0 there, so joints 1 and 3 turned about the same line, and a step of 0.2 mm of the hand made them spin against each other. Now its foot stands 5 cm farther back, and the solver is damped near such poses. `tests/test_ways.py` goes everywhere without physics and looks for this.
- **A hand under the casing.** After a push the hand went straight up, and hit the edge of the leaning bomb with about 97 N. The joints then needed all of their torque. We did not notice at first, because the count of touches left out the turning of the bomb. Now the hand goes out before it goes up, and every action is counted.
- **An arm that wound itself up.** Three small gates failed on the Panda, each time at another place: first joints that raced, then the gesture of all four keys on 3 of 5 seeds, then the way back to the lookout in 12 of the runs. It was one fault. The hand was led along straight lines everywhere, and the solver only went on from the pose in which the arm stood. Between the lookout and the lower row of the bomb, joint 2 of the Panda passes 0, where joints 1 and 3 turn about one line, and near there joints 5 and 7 do the same. On such a line, joints 1 and 3 could turn against each other, each by almost half a turn. How far they did depended on everything that was pressed before, until one of them stood at its end. Our first two repairs changed the way to one place each, and so the fault came out at the next one. The UR5e has no such pair, and the joints of the Gen3 have no end.
  Now only the last 8 cm to whatever is pressed, cut, or taken are a straight line, and the 8 cm back from it. While it turns the bomb, the hand is still led around the turntable. Every other way is led by the joints: they start and stop together, and end in a pose that is looked up for the place and does not depend on the arm. An arm with seven joints can swing its elbow while the hand stands still, so there are many such poses. The search swings it to both sides, follows the straight way that comes next from each pose, and takes the first one that stays away from the ends of the joints and from two joints in one line. On the straight way the arm is drawn back to this pose. Before, it was drawn to one general bent pose, and crept toward it while it cut or held the button. All three robots do this. At the lookout, the joints now stand within 0.003 rad of where they stood the first time, after any order of things. `tests/test_ways.py` does 15 things in a random order without a fresh start. The old movement fails it. It also looks for everything that the arm, the hand, or the cutters come closer to than 5 mm on the curves through the air.
- **An elbow with little room.** When the hand goes back around the bomb, it passes close in front of the arm. Joint 4 of the Panda and of the TidyBot then came within 0.03 and 0.01 rad of its end. Another pose of the arm hardly helps there, because the distance between hand and shoulder sets the elbow. The hand went around 6 cm outside the posts. Now it is 2.5 cm, and the least room is 0.141 rad for the Panda and 0.106 for the TidyBot. We measured this with the table as near as a seed can put it, over the whole range of its other numbers, because nothing else changes it. The test asks for 0.096 in the turns, and for 0.12 everywhere else.
- **A corner that swung past the wrist.** The hand came straight down onto the place beside a post, and on one seed its wrist passed the edge of the leaning bomb with 0.6 mm of air. Nothing touched in any trial, and our first check of the curves did not look at the turns, so a review found it. Now the hand comes down outside the edge and goes in under it, as it already did on the way out. The test asks for 5 mm of air in the turns too. The least that we found is 6.8 mm, with the Panda.
- **A check that looked away.** The first check of what the arm comes close to left out every contact between robot and cutters. So it passed a hand that stood 4.6 mm deep in the handle of the cutters in their stand, and it would have passed blades that poke the arm. Now it leaves out only the hand on the handles, and only while it holds them. Where a part moves more than 8 mm in one step, the check also looks between.
- **Four keys with either hand.** The hand can turn by a quarter to either side, which puts the two fingers onto the same four keys. It takes the side where the last joint has more room.
- **A button that came up too late.** On one seed, the TidyBot decided to let go when the right digit had 0.08 s left. Its button needed 0.20 s to come up, so the next second was already there, and that was a strike. Now the plan watches the countdown change and knows how long the digit will stay. It lets go only if that is long enough for this robot: 0.18 s for the Panda and the UR5e, 0.22 s for the TidyBot, and 0.04 s more. We measured it again with the way that the hand goes now: on 11 or 12 bombs for each robot, with the button in each of its four cells and held for 0.5 to 3.5 s, from the decision to the moment the contact opens. The longest times were 0.16, 0.17, and 0.21 s, and each number is the next control step after that. Otherwise it waits until the digit comes again.
- **An example that lost its first tool.** `by_tools.py` asked for the first turn of the bomb while the robot still counted as busy with its arrival. The tool was refused, and nobody looked at the answer, so the serial number was never read. Now it waits for the robot first, and stops at every refused tool. An arm that is bolted down is no longer busy at the start. The check before the tables plays one round of it with each robot.
- **A pixel that led beside the wire.** The blades are 4 mm wide, so a cut works up to 2 mm beside the middle of a wire. `point()` gave a place 1.6 mm beside the one that the pixel shows, because it took the first spot of the wire within 3 mm of the line of sight. That was enough for a long time. When the arm got its new ways, the cutters lay 0.15 mm farther out in the hand of the TidyBot, and `by_tools.py` pressed with 32 N instead of 52 and did not cut. Now `point()` takes the nearest spot. The plans were never off by this, because they read where the wire lies, and they look and cut again if it still holds.
- **Knuckles on the posts.** The posts were so high that the 2F-85 pushed them with its links. Now they are 34 mm high, and only the ends of the fingers reach them.
- **A wire that sagged.** The two halves of a wire met in a kink, up to 2.8 mm beside the line from clamp to clamp. With an unlucky error of the aim, a blade came down on the wire and bent it inward, and the tips then pressed with only 21 N. Now the wires run straight through their middle, and the robot aims at the wire that it sees.

- The cutters did not fit between the fingers at first, and the lips of their stand caught them.
- The serial number could be read without turning the bomb, from the camera over the table. Now no label is on the lower or the left side, and the frame hides the others.
- The hand that came straight back from a push took the bomb along. It now goes back around the circle.
- Four keys at once did not reach their contacts: four springs push back harder. The hand now goes 4 mm deeper and waits.

## Not done

- The tables have not been played, and no video has been drawn. README.md has the small test before them.
- The rules were not checked in the game for this task, and whether the author has played the game is not recorded. We have not watched the videos that RULES.md names, only their preview pictures.
- No model and no learned policy has played.
- **The scene does not meet the rules of 2 January 2027 yet.** The floor, the walls, the rack, the chest, and the things on them are only drawn and have no contact. Six things on the table have contact and cannot be moved. The scene is being changed.
- The labels are on two sides only. The game can put them on any side.
