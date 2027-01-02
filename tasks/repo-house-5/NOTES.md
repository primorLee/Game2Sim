# Notes

For the next person or assistant who works on this folder.

## The brief

- **Goal.** A level of R.E.P.O. that a robot can play, and where the margin decides who wins.
- **Decision being tested.** Whether to hold a thing until it stands in the cart, or to let it fall first. On the floor it is easy to reach, and most things look the same after the fall.
- **What must stay as it is.** The rules of the game for rooms, docks, prices, knocks, and goals, see [RULES.md](RULES.md). All plans share the same skills.
- **What is free.** The furniture, the look of the goods, and how the robot moves.

## Measurements of the robot

The times are medians over the 16 winning trials, with the shortest and the longest in brackets.

| Measure | Value | Compared with |
|---|---|---|
| Grip | Each finger presses with 40 N, and the friction of its pad is set to 2.0. Two fingers hold 160 N. The hand allows 70 N, but then the fingers sink into thin handles | The heaviest goods weigh 3 kg (the radio), which is 29 N |
| Reach | The lift moves the arm up by 0.30 m | Goods stand between the floor and 0.90 m |
| Grip width | 80 mm | The widest grasp is 70 mm, on the clown |
| Speed | The plans drive at 0.70 m/s alone and at 0.55 m/s with the cart | The base can do 0.8 m/s |
| Time for one grasp | 7.9 s (6.8 to 11.6) | 247 grasps |
| Time to put a thing down | 8.8 s (7.3 to 9.9) | 246 times, into the cart or onto a dock |
| Time to press a button | 6.6 s (6.5 to 6.7) | 80 times |
| Time for a game | 23:47 (21:02 to 27:29) minutes | The limit for the whole round is 9,000 s |

## Done

- The level, its rules, three plans, and the recorder
- 160 houses, and a scan that looks for rooms without a way in, furniture in the way of the cart, things that the robot cannot stand in front of, things inside each other, and too little worth for the docks. It finds none of that. A plan that lets every thing fall once and is careful with everything else
- The three checks with 64 trials, and the winning plan on 60 more houses, see the [README](README.md#results)
- Tests of the rules, and houses that are spoiled on purpose to see whether the scan notices
- Films of one win and one loss

## Open

- Nobody played the shortcut with the rule switched off that stops it. The button in the truck does nothing before all docks are done, and `tests/test_rules.py` checks that, but the code has no switch for this rule. We tried no other shortcut.
- Nobody has compared this level with the original game yet. With a copy of the game, one can time the countdown of an extraction point and see what a fall costs.
- No model and no learned policy has played it. The server in `env/haul/server.py` is ready for that.
- The plans know where everything is. A plan that has to look for the goods would test far more.

## Failed, and why

- **A losing plan that was bad at everything.** At first a hasty script was meant to lose. It bumped into things, dropped some, and missed others, so nobody could say which rule beat it. The losing plan of today does the same work as the winning one, with one fall for each thing.
- **Scanned models that the code could not find.** We shortened the list of surfaces to what one sees. One pot gets our own enamel, so none of its own pictures is ever seen, and its shape was gone from the list, too. Then no house with that pot could be drawn. The list is now made from what the code reads while it builds all 160 houses.
