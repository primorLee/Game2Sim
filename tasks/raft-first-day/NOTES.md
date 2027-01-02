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

**Scored sub-goals of the winning plan.** Two foundations armored, three cups drunk, one barrel in, one potato cooked, one meal eaten, the sunset: 9.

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

| Measure | Value | Compared with |
|---|---|---|

## Done

## Open

## Failed, and why
