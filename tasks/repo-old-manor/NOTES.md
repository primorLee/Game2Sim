# Notes

For the next person or assistant who works on this folder.

## The brief

- **Goal.** A level of R.E.P.O. that a robot can play, made after the manor of the game, Headman Manor: small rooms, narrow passages, and big valuables that are hard to get through them.
- **New in it.** Pieces that nobody can lift. The robot pushes them by a bar, turns them in narrow passages, and has to bring all of each one into the press.
- **Decision being tested.** When to stop pushing. The losing plan stops as soon as the dock counts the piece, and its end still lies across the edge.
- **What must stay as it is.** The rules of the game for docks, prices, knocks, and goals, see [RULES.md](RULES.md). All plans share the same skills.
- **What is free.** The rooms, the look of everything, and how the robot moves.

## Measurements of the robot

The times are medians over the 16 winning trials, with the shortest and the longest in brackets.

| Measure | Value | Compared with |
|---|---|---|
| Grip | Each finger presses with 40 N, and the friction of its pad is set to 2.0. Two fingers hold 160 N. The hand allows 70 N, but then the fingers sink into thin handles | The heaviest piece weighs 40 kg (the piano). Nobody lifts it: a push of about 17 N keeps it rolling |
| Reach | The lift moves the arm up by 0.30 m | The bars of the big pieces are 0.80 m above the floor |
| Grip width | 80 mm | The bar is 24 mm thick |
| Speed | The plans drive at 0.70 m/s alone and push a big piece at up to 0.55 m/s | The base can do 0.8 m/s |
| Time to press a button | 6.6 s (6.6 to 6.7) | 32 times |
| Time for a game | 7:18 (7:13 to 7:25) minutes | The limit for the whole round is 3,600 s |

## Done

- The level, its rules, three plans, and the recorder
- Big pieces on castors that a robot can push, turn, and bump into things
- The three checks with 64 trials, and the winning plan on 60 more seeds, see the [README](README.md#results)
- Tests of the rules
- Films of one win and one loss

## Open

- Nobody has compared this level with the original game yet.
- No model and no learned policy has played it. The server in `env/haul/server.py` is ready for that.
- The plans know where everything is. A plan that has to look for the goods would test far more.

## Failed, and why

- Nothing that changed the level is on record.
