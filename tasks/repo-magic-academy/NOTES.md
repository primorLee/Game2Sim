# Notes

For the next person or assistant who works on this folder.

## The brief

- **Goal.** A level of R.E.P.O. that a robot can play, made after the school of magic of the game, Swiftbroom Academy: a castle with pits and pools of lava in the floors.
- **New in it.** Goods that move by themselves. Each kind has its own rhythm of moving and resting.
- **Decision being tested.** When and where to reach for a thing that moves by itself. The losing plan reaches for the place where it was when the game began.
- **What must stay as it is.** The rules of the game for docks, prices, knocks, and goals, see [RULES.md](RULES.md). All plans share the same skills.
- **What is free.** The rooms, the look of everything, and how the robot moves.

## Measurements of the robot

The times are medians over the 16 winning trials, with the shortest and the longest in brackets.

| Measure | Value | Compared with |
|---|---|---|
| Grip | Each finger presses with 40 N, and the friction of its pad is set to 2.0. Two fingers hold 160 N. The hand allows 70 N, but then the fingers sink into thin handles | The heaviest goods weigh 3 kg (the cube of knowledge, the goblin head, and the master potion), which is 29 N |
| Reach | The lift moves the arm up by 0.30 m | A resting broom hangs 0.80 m above the floor |
| Grip width | 80 mm | The widest grasp is 70 mm, on the cube of knowledge, the poison chalice, and the red mushroom |
| Speed | The plans drive at 0.70 m/s alone and at 0.55 m/s with the cart. A broom flies at 0.165 m/s on average | The base can do 0.8 m/s |
| Time for one grasp | 7.7 s (6.5 to 11.5) | 128 grasps |
| Time to put a thing down | 9.0 s (7.1 to 9.8) | 128 times, into the cart or onto a dock |
| Time to press a button | 6.6 s (6.5 to 6.7) | 32 times |
| Time for a game | 11:05 (10:16 to 12:16) minutes | The limit for the whole round is 3,600 s |

## Done

- The level, its rules, three plans, and the recorder
- Goods that move by forces, so that things stop them and fingers can hold them
- The three checks with 64 trials, and the winning plan on 60 more seeds, see the [README](README.md#results)
- Tests of the rules
- Films of one win and one loss

## Open

- Nobody has compared this level with the original game yet.
- No model and no learned policy has played it. The server in `env/haul/server.py` is ready for that.
- The plans know where everything is. A plan that has to look for the goods would test far more.

## Failed, and why

- **Goods that stand still were enough.** At first the hall with the bridge also held an hourglass for $6,900 and a glass ball in a bowl for $5,900, and both stood still. Then the goods that stand still were worth more than both docks want, $53,200 against $47,036, so nobody needed the goods that move. We took both out.
- **A place that the robot cannot reach.** At the second perch in the hall for duels, the robot cannot take a broom that points south, because the lava and the wall leave no room behind it. So when a seed lets the broom begin there, it points north.
