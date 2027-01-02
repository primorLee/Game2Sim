# Notes

For the next person or assistant who works on this folder. It is the copy of `../raft-first-day` for the second robot, a Franka Emika Panda on the wheeled base of TidyBot. The last section lists what differs.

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

**Robots.** Stanford TidyBot with Kinova Gen3 and 2F-85 first. Then two other arms of other models on a wheeled base, one of them with a dexterous hand.

**Left out.** Fighting the shark, building more foundations, crafting menus, islands, sailing, sleeping, research.

## The parts of the code and who calls whom

All places are in the *drawing* of `env/scene.py`, and `at` and `turned` turn them into the world. One control step is 0.02 s, one physics step 0.002 s.

| File | What it gives |
|---|---|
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

## Measurements of the robot

Measured in the simulator with the model of the Panda on wheels, unless the row says otherwise.

| Measure | Value | Compared with |
|---|---|---|
| Grip | 70 N for each finger, and 140 N while it hammers | The data sheet of the hand allows 70 N all the time and 140 N at most. The heaviest thing is the hammer with 0.67 kg |
| Torque that the grip holds on the hammer | 2.0 Nm with 70 N, 3.9 Nm with 140 N. The friction between the pads and a handle is 1.0 | The hammer needs 1.0 Nm where the hand takes it, 7 cm closer to the head than its grip, and 1.4 Nm at the grip |
| Opening of the hand | 80 mm, at 50 mm/s for each finger | The potato is 56 mm wide, and every handle 26 to 28 mm |
| Reach | The hand points straight down and works 0.5 to 0.7 m in front of the middle of the base, from 0.15 m below the deck to 0.8 m above it | The sea is 0.12 m below the deck, and the cup is filled over the edge |
| Blows for one nail | 3, and 4 for a few, at 1.1 m/s down and 1.5 m/s toward the robot | A nail needs 45 N to move. With 10 N, the arm could push it in without a blow |
| How far the blows move a plate | 15 to 20 mm | It may lie 70 mm off its place |
| Speed of the joints | At most 1.09 times the limit of the data sheet, for a moment in joint 3. It is told 0.8 to 0.9 times the limit, and the full limit for a blow | 2.175 rad/s for joints 1 to 4, 2.61 rad/s for 5 to 7 |
| Distance of the base from open water | At least 0.35 m while it works | It falls in at 0.20 m |

Seconds for each skill, from tests of the single skills on seeds 0 to 15. The way there is part of it.

| Skill | Mean | Slowest |
|---|---|---|
| `take_cup`, `scoop` | 3.6, 8.1 | 4.9, 8.4 |
| `pour` into the purifier, into the canteen | 7.6, 7.2 | 7.7, 7.2 |
| `set_cup` | 3.6 | 3.6 |
| `take_plate`, `lay_plate` | 5.5, 6.0 | 7.4, 7.2 |
| `take_hammer`, `nail`, `put_hammer` | 5.4, 11.4, 5.2 | 6.3, 12.6, 6.0 |
| `take_hook`, `put_hook` | 4.0, 2.7 | 4.4, 2.7 |
| `take_potato`, `grill_potato`, `lift_potato`, `serve_potato` | 3.2, 4.0, 2.1, 4.4 | 4.4 |

`catch_barrel` takes 6 s when the barrel is there, and waits for it otherwise. No skill takes longer than with the first robot by more than a second, so the table `TIMES` of the plans stays as it is.

With a robot that only takes time (`env/flat.py`), the winning plan still completes 100 of 100 days when every skill takes 1.2 times as long, 97 at 1.3 times, and 66 at 1.4 times.

## Done

- The rules with their sources and tests, the raft, the skills, the plans, the look, the recorder, and the way in for a model, with TidyBot, in the first folder
- The Panda: its model, its postures, its skills, and tests of every skill on seeds 0 to 15

## Open

- The proposal, and the uploads of the recordings and videos
- The second half of the day repeats itself: the winning plan drinks seven or eight cups

## For another arm

Only `env/panda.py` and `env/arm.py` know this arm. Change the start postures and the small corrections there (`READY`, `LIKED`, `AHEAD`, `TILT`, `AXLE`, `POUR`, `HOLDS`, `LIFT`, `BLOW`, `FALL`, `SOONER`). `env/robot.py` asks for a place and a direction of the hand, and needs a site `tip` between the fingers.

## Failed, and why

- **Three days without the shark were lost.** When the shark bit, the robot let go of everything and drove away. Over the canteen, the cup fell into the sea. Now the cup stays in the hand.
- **The grill never sank.** Two legs of the table stood on the foundation beside it and held it up. They pass through each other now.
- **The hammer slipped out of the hand** during the second nail. The targets of the joints have to go on from where they were last, without a jump.
- **The hook landed on top of the barrel** and pulled nothing in. It reaches over and behind it now.
- **The robot drove into the sea** after the hammer, which had sunk, or because its base kept its last speed when a plan had ended.
- **A cup gave 25 points of thirst,** and the losing plan could drink three before the first bite and survive. It gives 18 now.
- **The nails sank by themselves,** because friction alone holds a light thing badly. They have no weight now.

With the Panda:

- **It did not reach the sea** while it stood upright on the base. Joint 2 stops 11 degrees below the horizon. The arm leans forward by 45 degrees now, on a wedge.
- **It could not hold the tools as the first robot does,** with the hand 40 degrees down. Joint 6 lets the hand bend up by only 35 degrees from the forearm, and close to the floor the forearm is steep. The hand points straight down now, and tips the cup by swinging to the side.
- **The hand hit the rim of the purifier** when it lay on its side to pour. It is 0.2 m wide, so it pours from 8 cm above the rim.
- **The cup hit the spout from below** after it was taken. The postures `level` and `high` are no farther in front than the place where the cup comes out.
- **Everything crept out of the hand,** up to 15 mm in one round with the cup. A grip with the force of the data sheet trembled on fingers that weigh 0.1 kg, and the motors of the model hold the arm so stiffly that the contact could not follow. The fingers have the weight of a gear now, and the motors are softer.
- **The hammer fell out of the hand** after 10 to 15 blows. At its grip, its weight alone needs 1.4 of the 2.0 Nm that 70 N hold. It is taken closer to the head now, the hand closes with 140 N for the blows, the arm lifts it at half its speed, and it stops a little before the nail. The hammer still creeps down by about 1 mm with each blow, and 12 blows leave it 15 mm lower. It falls out at about 25 mm.
- **The robot forgot the hammer in its hand** in a day with the tools for a model. Just after the last blow, one finger had lost the handle for a moment, so the hand seemed to be empty. `nail` ends only when both fingers hold it again.
- **The cup was lost when the shark bit in the middle of pouring.** The arm came down before the base had left, into the purifier or against the canteen. From the posture `high`, it always comes down only after the base has backed off. The first folder sets this only at the end of `pour`, so it can happen there too.
- **Softer pads made the hammer creep more,** and so did a grip right behind the head, where the arm hits with less speed.

## What differs from the first folder

| File | What and why |
|---|---|
| `env/panda.py` | In place of `env/tidybot.py`: the model of this robot |
| `env/arm.py` | The postures and the small corrections of this arm. Every joint has an end, so nothing turns the short way around. It is told at most 0.9 times the speed limit, but for blows |
| `env/robot.py` | It takes a thing at the place in `HOLDS`, pours from the height `POUR` about the line `AXLE`, and clenches the hand for the blows. A blow begins 0.22 s before the nail, and stops early by `SOONER` instead of by how the hammer has turned. After the last one, it waits until both fingers hold the hammer. After `pour`, even one that was stopped, the arm comes down only when the base has backed off |
| `env/scene.py` | One import |
| `task.json`, `ASSETS.md`, `NOTES.md` | The name, the download, the license, and the measurements of this robot |

The scene, the rules, the seeds, the score, the plans with their times, the look, and the tests are the same files.
