# Notes

For the next person or assistant who works on this folder.

## The brief

- **Goal.** A level of R.E.P.O. that a robot can play, made after the museum of the game, Museum of Human Art: a very dark map, where the flashlight gives most of the light.
- **New in it.** Laser beams in the dark. Some go on and off in a fixed rhythm, some never go out, and breaking one calls a creature that hears.
- **Decision being tested.** When to pass a beam, and when to take another way. The losing plan drives through as if the beams were only light.
- **What must stay as it is.** The rules of the game for docks, prices, knocks, and goals, see [RULES.md](RULES.md). All plans share the same skills.
- **What is free.** The rooms, the look of everything, and how the robot moves.

## Measurements of the robot

The times are medians over the 16 winning trials, with the shortest and the longest in brackets.

| Measure | Value | Compared with |
|---|---|---|
| Grip | Each finger presses with 40 N, and the friction of its pad is set to 2.0. Two fingers hold 160 N. The hand allows 70 N, but then the fingers sink into thin handles | The heaviest goods weigh 3.5 kg (the gem burger and the uranium mug), which is 34 N |
| Reach | The lift moves the arm up by 0.30 m | The beams run between 0.30 m and 1.06 m above the floor. The base is lower than all of them, but the column, the mast, and the arm are not |
| Grip width | 80 mm | The widest grasp is the gem burger, 71 mm |
| Speed | The plans drive at 0.70 m/s alone and at 0.55 m/s with the cart. The Listener comes at 0.65 m/s | The base can do 0.8 m/s |
| Time for one grasp | 8.0 s (7.5 to 9.3) | 106 grasps |
| Time to put a thing down | 8.9 s (7.5 to 13.1) | 144 times, into the cart or onto a dock |
| Time to press a button | 6.6 s (6.6 to 6.7) | 32 times |
| Time for a game | 10:13 (9:36 to 10:48) minutes | The limit for the whole round is 3,600 s |

## Done

- The level, its rules, three plans, and the recorder
- Laser beams that feel the arm, the cart, and what the hand holds
- The three checks with 64 trials, and the winning plan on 60 more seeds, see the [README](README.md#results)
- Tests of the rules
- Films of one win and one loss

## Open

- Nobody has compared this level with the original game yet.
- No model and no learned policy has played it. The server in `env/haul/server.py` is ready for that.
- The plans know where everything is. A plan that has to look for the goods would test far more.

## Failed, and why

- **A player that waited beside the Listener.** Before it put a thing into the cart, it waited for the Listener to go away, even when the Listener stood beside it and was deaf after a blow. So it was struck up to three times. Now it does not wait for a Listener that hears nothing.
- **A glass cover without a place.** The player always put the cover down on the same spot. The losing plan lifts it off from another side, and from there this spot is out of reach. Now the player looks for free floor.
