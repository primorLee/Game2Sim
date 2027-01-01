# Notes

For the next person or assistant who works on this folder.

## The brief

- **Goal.** A level of R.E.P.O. that a robot can play, made after the western map of the game, Sunstone Valley Resort: an old mine for tourists, with a minecart.
- **New in it.** A horse that charges through the only way to the second dock, and a wagon that takes the goods there.
- **Decision being tested.** When to cross the tunnel. The losing plan drives through as if there were no horse.
- **What must stay as it is.** The rules of the game for docks, prices, knocks, and goals, see [RULES.md](RULES.md). All plans share the same skills.
- **What is free.** The rooms, the look of everything, and how the robot moves.

## Measurements of the robot

The times are medians over the 16 winning trials, with the shortest and the longest in brackets.

| Measure | Value | Compared with |
|---|---|---|
| Grip | Each finger presses with 40 N, and the friction of its pad is set to 2.0. Two fingers hold 160 N. The hand allows 70 N, but then the fingers sink into thin handles | The heaviest goods weigh 3.2 kg (the gold ore), which is 31 N |
| Reach | The lift moves the arm up by 0.30 m | The rim of the wagon is 0.72 m above the floor |
| Grip width | 80 mm | The ore is up to 70 mm wide where the hand takes it |
| Speed | The plans drive at 0.70 m/s alone and at 0.55 m/s with the cart. The horse charges at 3 m/s | The base can do 0.8 m/s |
| Time for one grasp | 8.4 s (6.8 to 11.7) | 160 grasps |
| Time to put a thing down | 9.5 s (7.6 to 10.4) | 160 times, into the cart or onto a dock |
| Time to press a button | 6.6 s (6.6 to 8.0) | 48 times |
| Time for a game | 10:26 (10:24 to 10:26) minutes | The limit for the whole round is 3,600 s |

## Done

- The level, its rules, three plans, and the recorder
- A wagon and a horse that are heavy bodies, so they push what is in their way
- The three checks with 64 trials, and the winning plan on 60 more seeds, see the [README](README.md#results)
- Tests of the rules
- Films of one win and one loss

## Open

- Nobody has compared this level with the original game yet.
- No model and no learned policy has played it. The server in `env/haul/server.py` is ready for that.
- The plans know where everything is. A plan that has to look for the goods would test far more.
- Where the horse begins does not decide anything for our plans, because it is back and watches before the robot gets to the tunnel. It matters to somebody who goes there first.
- Dock B can also be filled without the wagon. The nugget and the quartz in the tunnel and the amethyst behind the chasm are worth enough together. Our plans do not try it.

## Failed, and why

- **A losing plan that won by luck.** It took a nugget from a niche on its way back and stood there just when the horse came by. So it was hit only once, and it won all 16 games. A hit also cost only 40 health then, so even two hits left 20. Now a hit costs 50, which is the least with which two hits are the end, and both plans leave that nugget alone.
- **A horse that got stuck.** With odd seeds the horse starts the wrong way around and has to turn. It leaned by 10 degrees and got stuck in the tunnel. Two weights inside its frame keep it upright. It weighs 60 kg as before.
