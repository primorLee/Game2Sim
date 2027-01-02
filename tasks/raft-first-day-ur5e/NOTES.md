# Notes

For the next person or assistant who works on this folder.

## The brief

**Part.** The first day on the raft of four foundations in Raft (Redbeet Interactive), from the morning to the sunset. A purifier, a grill, and a bench with tools stand on it, and a shark circles it. Raft has no levels, so one day is one round.

**What makes it hard.** The shark bites one foundation after another that has no armor, and everything built on it is lost with it. There is metal for two armor plates, and the raft has four foundations.

**Ability.** Thinking ahead: no single move is wrong, but the one who armors the wrong foundations has no water or no food later.

| Plan | What it does | How it ends |
|---|---|---|
| `protect`, wins | Armors the foundations under the purifier and under the grill | The shark takes the bench and the spare foundation. Water and food last until the sunset |
| `nearest`, loses | Armors the two foundations that are closest to the plates, and does everything else the same | The shark takes the purifier and the grill. The castaway dies of thirst or hunger |
| `loose`, the shortcut | Lays the plates on the right foundations and never drives the nails in | A loose plate does not stop the shark |

**Tested rule.** `shark`. With it off, `nearest` completes too.

**The robot's work.** Drive, scoop sea water with a cup, pour it into the purifier, pour the fresh water into the canteen, hammer nails, pull a barrel in with a hook, and grill a potato. Kinds of action without grasping and placing: driving, scooping, pouring, hammering, pulling.

**Scored sub-goals of the winning plan.** Two foundations armored, seven or eight cups drunk, one barrel in, one potato cooked, one meal eaten, the sunset.

**Robots.** Stanford TidyBot with Kinova Gen3 and 2F-85 first, in `tasks/raft-first-day`. Then two other arms of other models on a wheeled base. This folder has the one with a dexterous hand: a Universal Robots UR5e with an Allegro hand.

**Left out.** Fighting the shark, building more foundations, crafting menus, islands, sailing, sleeping, research.

## The parts of the code and who calls whom

All places are in the *drawing* of `env/scene.py`, and `at` and `turned` turn them into the world. One control step is 0.02 s, one physics step 0.002 s.

| File | What it gives |
|---|---|
| `env/ur5e.py`, `env/arm.py` | The model of this robot with its three grasps, and how the arm and the hand move. Nothing else knows this robot |
| `env/scene.py` | `layout(seed)`, `build(plan, look)`, all sizes and names |
| `env/robot.py` | `Robot(model, data, plan, game)` with the skills below. Each skill is a generator that yields once per control step |
| `env/rules.py` | `Game(off)`: `happen(event, **facts)`, `tick(dt)`, `thirst`, `hunger`, `score`, `lost` (foundations), `armoured`, `over`, `completed`, `timed_out`, `events`, `number` |
| `env/water.py` | `Water`: what is in the cup, from the place and the tilt of the cup. No liquid is simulated |
| `env/shark.py` | Where the shark swims, as a function of the game |
| `env/trial.py` | `run(plan, seed, rules_off, watch)`, `describe(seed)` |
| `env/look.py` | `dress(spec, plan)` adds what is seen. Contact shapes are in group 3 then |
| `env/picture.py`, `env/film.py`, `env/eyes.py` | The renderer, the recordings and videos, the cameras of the robot |
| `policies/plans.py` | `protect`, `nearest`, `loose`, `nothing`, each a generator that gets the robot |

Skills of `Robot`, in the words of the plans:

    take_cup()  scoop()  pour("purifier" | "canteen")  set_cup()          the cup stands under the spout of the purifier
    take_plate(n)  lay_plate(tile)  take_hammer()  nail(tile)  put_hammer()
    take_hook()  catch_barrel()  put_hook()
    take_potato()  grill_potato()  lift_potato()  serve_potato()          tray, grill, grill, dish
    wait(seconds)  leave(tile)                                             leave: off this foundation if the robot is on it

## The hand, and how it holds

The hand has four fingers with four motors each. **A bracket of our own holds it on the flange, turned by 45 degrees,** so that a bar in the hand lies 45 degrees away from the axis of the last joint. For a bar that lies and points ahead, the palm looks down. For a bar that stands, the palm looks ahead. Between the two, only the last joint turns, by half a turn, and the arm comes from behind and above both times.

The site `tip` is the middle of a bar in the hand: x along the bar, y from the fingers to the heel, z into the palm. An open hand leaves a thing along z. The table `HOLD` in `env/arm.py` says how it takes each thing, and `env/ur5e.py` has the three grasps:

| Grasp | For | What the fingers do |
|---|---|---|
| `AROUND` | the plates, the hook, the potato | Three fingers go beside the bar and then around it, and the thumb closes over them. Only the index finger goes around the potato |
| `ALONG` | the hammer | The same, and the thumb lies along the handle, where it does not hit the deck |
| `BESIDE` | the cup | Two bent fingers press on one side of the flat handle, and the bent thumb on the other |

`robot.hand.goal` is 0 for open and 1 for closed, and the goals of all 16 motors move there in half a second. When the hand is closed, most motors cannot reach their goal and push with all the torque they have.

**The torque is 0.35 Nm at each joint.** This is half of the 0.70 Nm that [its maker](https://www.allegrohand.com/sub/product/p.php?idx=1) names as the most, for version 4 of the hand. The page has no number for what the motors can do all the time. Every skill works with 0.70 and 0.35 Nm on seeds 0 to 15, and with 0.25 Nm on seeds 0 to 3. With 0.17 Nm on the same four seeds, the hammer, the plates, and the hook still work, and the cup and the potato slip on some.

**All sides of the fingers and the palm are rubber,** with a friction of 1.0 and the same stiff contact as the pads of the 2F-85 in Menagerie.

## Measurements of the robot

Measured in the simulator with the model of this robot, unless the row says otherwise.

| Measure | Value | Compared with |
|---|---|---|
| Force on a bar | 13 to 20 N at each finger tip, and as much at the root of the index and the ring finger | The heaviest thing is the hammer with 0.67 kg |
| Pull that the grip holds on the hammer | More than 80 N along the handle, and at least 37 N across it | |
| Torque that the grip holds on the hammer | 6.9 Nm when the head is pushed down, and more than 8 Nm when it is pushed up | A nail needs 45 N at 0.24 m, which are 11 Nm, so the arm cannot press it in without a blow |
| Pull and torque that the grip holds on the cup | 10 N and 0.3 Nm | The cup has 0.17 kg, which are 1.7 N and 0.15 Nm |
| Reach with the palm down, or ahead | 0.45 to 1.0 m in front of the middle of the base, and 0.46 to 0.80 m in the sea. It works at 0.60 to 0.66 m | The sea is 0.12 m below the deck, and the cup is filled over the edge |
| Blows for one nail | 3 to 5, at 1.56 m/s, 9 to 17 mm each on seed 0 | A nail needs 45 N to move |
| Fastest joint of the arm | 3.1 rad/s | 3.14 rad/s. Its motors have 150 Nm and 28 Nm, as in Menagerie |
| Distance of the base from open water | At least 0.35 m while it works | It falls in at 0.20 m |

Seconds for each skill, from tests of the single skills on seeds 0 to 15. The way there is part of it.

| Skill | Mean | Slowest | First robot, mean |
|---|---|---|---|
| `take_cup`, `scoop` | 4.0, 7.0 | 5.4, 7.3 | 3.7, 8.9 |
| `pour` into the purifier, into the canteen | 7.5, 7.1 | 7.5, 7.2 | 8.3, 7.7 |
| `set_cup` | 3.7 | 3.7 | 4.1 |
| `take_plate`, `lay_plate` | 5.2, 5.7 | 7.5, 7.4 | 4.6, 5.8 |
| `take_hammer`, `nail`, `put_hammer` | 5.7, 10.7, 5.6 | 6.4, 12.8, 6.1 | 6.0, 12.7, 5.7 |
| `take_hook`, `put_hook` | 4.6, 3.1 | 4.9, 3.1 | 4.4, 2.9 |
| `take_potato`, `grill_potato`, `lift_potato`, `serve_potato` | 4.0, 4.3, 2.4, 4.7 | 4.7 | 3.8, 4.0, 2.0, 4.4 |

`catch_barrel` takes 6 s when the barrel is there, and waits for it otherwise. The plans use the same table `TIMES` as for the first robot.

With a robot that only takes time (`env/flat.py`), the winning plan still completes 100 of 100 days when every skill takes 1.2 times as long, 97 at 1.3 times, and 66 at 1.4 times.

## Done

- The rules with their sources and tests, the raft, the skills, the plans, the look, the recorder, and the way in for a model, from the first folder
- This robot: the model, the grasps, all skills, and the trials on seeds 0 to 15. `protect` completes all 16 days, `nearest` none, and `nearest` without the shark all 16. The plan `by_tools` completes all 16 too, and the shortcut `loose` 9 with fewer points

## Open

- The uploads of the recordings and videos
- The hand cannot take a hammer, a hook, or a cup that lies on the deck, because its fingers do not get under it. It leaves them there. No plan needed it on seeds 0 to 15
- At the last blow on a nail, the backs of the fingers touch the deck for about 0.02 s on some seeds. In the plan `loose`, the fingers brushed the table for about half a second in all, and a joint of the arm reached 3.5 rad/s for a moment
- The second half of the day repeats itself: the winning plan drinks seven or eight cups

## What is different from `tasks/raft-first-day`

| File | Why |
|---|---|
| `env/ur5e.py` | In place of `env/tidybot.py`: the model, its limits, the three grasps, the camera `wrist` |
| `env/arm.py` | The postures of this arm, `AHEAD`, `HOLD`, `BACK`, and `DIP`. The class `Hand` opens and closes the hand. Six joints have no posture to prefer, so `LIKED` is gone |
| `env/robot.py` | The skills ask `HOLD` how to take a thing. An open hand leaves along z and needs 0.15 m. The cup is rolled the other way. `holding` leaves out fingers that touch each other, and goes on while a blow lifts the thing off one side. The hand does not reach out while the base still turns. It takes the cup out from under the spout before it lifts it, and leaves the basin before it lowers it, also when the shark has stopped the work. It does not take what is still in the hand, or what lies on the deck. If the robot comes late, the pole of the hook points up to 0.35 m further down the current, and it tries a second time when the barrel gets away. The hand turns at most 35 degrees for a potato |
| `env/scene.py` | Only the name of the file that it takes the robot from |
| `task.json`, `ASSETS.md`, `NOTES.md` | The robot and its parts |

The scene, the rules, the seeds, the score, the plans, the look, and the tests are the same files.

## Failed, and why

- **Three days without the shark were lost.** When the shark bit, the robot let go of everything and drove away. Over the canteen, the cup fell into the sea. Now the cup stays in the hand.
- **The grill never sank.** Two legs of the table stood on the foundation beside it and held it up. They pass through each other now.
- **The hammer slipped out of the hand** during the second nail. The targets of the joints have to go on from where they were last, without a jump.
- **The hook landed on top of the barrel** and pulled nothing in. It reaches over and behind it now.
- **The robot drove into the sea** after the hammer, which had sunk, or because its base kept its last speed when a plan had ended.
- **A cup gave 25 points of thirst,** and the losing plan could drink three before the first bite and survive. It gives 18 now.
- **The nails sank by themselves,** because friction alone holds a light thing badly. They have no weight now.

With this hand:

- **The cup crept out of the hand while the arm moved,** by 3 cm on the way to the sea, although the fingers pushed hard enough. The contact of the rubber was too soft. It has the stiffness of the pads of the 2F-85 now.
- **The cup slid out of fingers that curled as far as they could.** All motors were at their limit, so nothing held the place of the cup. The second joint of the fingers has a goal that it almost reaches now.
- **The straight thumb pressed on the wall of the cup,** and the hand could not open without pushing the cup over. The thumb is bent now and stays on the handle.
- **The robot laid down a plate that it had,** because two fingers touched each other and counted as the thing in the hand.
- **The wrist turned around once with a full cup.** Each posture exists twice, a full turn apart, and the robot had come to the other one. It always takes the same one now.
- **The thumb hit the deck at every blow,** and then the fingers did. The thumb lies along the handle now, and the hammer points down by 6 degrees when it hits.
- **The robot took the hammer a second time** and lost it, because the last blow had lifted it off one side of the hand for a moment. `holding` goes on for such a moment now.
- **The thumb pushed the cup under the spout,** and then the cup hit the spout. The arm had reached out as soon as the base was near, while the base still had to turn.
- **The cup was lost at the basin and at the spout when the shark stopped the work there.** The next skill lifted or lowered the hand on the spot. It draws the cup back first now. The plan `by_tools` found both.
- **The first hand position on the hammer was too far forward.** The swing pulled the hammer 1.3 cm through the hand, up to the knob at its end. The hand begins at the knob now.
- **The hook was lost on another computer** in one of 64 trials, because the robot pulled a late barrel in along a line too close to the rest of the hook, and the hand got stuck there. The hand stays on the middle line now, and only the pole turns. It catches every barrel that is not more than 0.20 m past that line when the hook is in the hand.
