# Notes

## Done

- Rules as code with tests, and the three plans by the rules alone. That there are two hobs is kept by the scene, not by the rules.
- Both plans serve a finished dish before they put the next steak on. With the other habit, hob first, the result is the same: win 64 of 64, lose 0 of 64, at three paces of the hands. By the rules alone only the orders differ between seeds, and that gives 9 different rounds.
- The final trials on seeds 0 to 15, which were not used for building: all three checks pass, see the README. They were played again after every later change of the code, the last time for the new look of the guests and steaks. After the first time the room got its fourth wall, because the camera of the robot looked past the end of the kitchen into the dark.
- The timer and the speed of the hob measured in recordings of the original, see `RULES.md`.
- The kitchen from plain boxes (`env/scene.py`), the detectors, and `env/trial.py`. Nothing is glued, and no position is written after the reset.
- All four conditions in this kitchen, see the table below.
- The finished look (`env/look.py`): the counter with hobs, steaks, and dishes, the tables under cloths, the guests on their chairs, the walls, and the lamps. It touches nothing: a test compares masses and contact shapes with the plain kitchen, another one finds no plain shape of the kitchen left in the picture, the mast of the camera being the only plain one on the robot, and a third sends random rays and finds something drawn close to what is touched, and the other way round. The guests are of our own design, not those of the game.
- A camera on a mast behind the manipulator, because the cameras of the model look at the floor and at the hand. In front of the counter it sees 1.4 m of the row of things to each side of itself, which is 1.6 m to the left and 1.2 m to the right of the middle of the robot, without what the manipulator hides. The ends of the row can be outside the picture.
- `env/tools.py`, a way in for a model, and a whole round played through it by a script that reads only its answers. For it, `take_back` brings a dish from a table to the counter, `serve` puts a dish only in front of a guest who has none, and which steak lies in which dish is read from where they lie, so it is right after a skill failed or the robot was moved by hand. Left as it is: if a model takes a steak by hand out of a dish on a table, the empty dish blocks the place of this guest, and only `drive`, `hand`, and `grip` can move it.
- The guests were touched as one box each. Of the random rays that met it, about 30 % met nothing drawn within 3 cm, and 15 % nothing within 10 cm. Now they are touched as 32 pieces each, and at most 1.5 % of the rays find a gap over 3 cm.
- `tools/picture.py` and `tools/video.py` draw from the recordings. When the two tables stand close together, as on seed 5001, the label of the far table covers a guest at the near one, even the whole face. By projection this happens to a face on 3 of the seeds 5000-5015 (5001, 5004, 5007) and on none of 0-15.

Seeds 5000 to 5015, which are for building only, code bd7d44a. Nothing was thrown, and no plan stopped:

| Plan | Completed | Coins | Length | How it ended |
|---|---|---|---|---|
| Winning plan | 16 of 16 | 20 | 393 to 481 s | all guests served |
| Losing plan | 0 of 16 | 0 | 281 to 339 s | patience after the first dish |
| Losing plan, `delivery patience` off | 16 of 16 | 20 | 384 to 476 s | all guests served |
| Shortcut: raw steaks | 0 of 16 | 0 | 497 s | patience for the first dish |
| The order of the losing plan, both dishes of a table held back until they are done (`hold_back`) | 16 of 16 | 20 | 377 to 466 s | all guests served |
| All steaks cooked to medium before any order is taken (`cook_ahead`) | 16 of 16 | 20 | 368 to 520 s | all guests served |

Holding back and cooking ahead are allowed in the game, the second one if the steaks are parked on a counter, because a steak on a plate does not cook on there. So the losing plan loses because it also serves at once, as the winning plan does. Cooking ahead is not clearly faster than the winning plan.

Before washing was part of the task (code ad2599c), two more ways were tried on the same seeds:

| Way | Completed | Length | What it means |
|---|---|---|---|
| Raw steaks, `right dish` off | 16 of 16 | 156 to 161 s | The shortcut fails only because guests refuse a raw steak |
| Raw steaks thrown at the tables, `right dish` off | 0 of 16 | 497 s | No throw was served, and 78 were reported. The script is clumsy and got stuck on 15 seeds, so this says little about a better throw |

Pushing a dish to a table was not played: the counter and the tables do not touch.

A scan of seeds 0 to 159 found no layout with a problem.

Tests of the detectors: two independent reviews, and 17 faults put in on purpose. Three of them were not caught, because they changed nothing that could happen in the tests: no check that a dish is upright (its height shows it too), a steak that counts as a support of its dish, and a table twice as large (nothing else stands at its height).

A third review found that a dish standing on a steak was reported as thrown. Looking into it showed the opposite fault too: two things that touch each other in the air held each other up, so a stack that flies was not reported. Now a thing is held up only by what is itself held up or in the hand. Both have a test.

## Rounds played by a model

Claude Sonnet 5.6 through `tools/play.py`, a new player for every robot, with the section "A model as the player" of the README, the help, the answers, and the pictures. Nobody corrected a player, and no round was left out. The calls and answers are in `rounds/` of each folder, without the pictures, and `tools/play_round.py` makes the calls again.

| Robot | Seed | Ended | Cooking |
|---|---|---|---|
| TidyBot | 5024 | completed, 20 coins, 404.70 s | Both steaks of a table together, both in dishes before the first was served |
| Panda | 5025 | completed, 20 coins, 384.42 s | The same |
| UR5e | 5026 | completed, 20 coins, 432.31 s | The same, with the second steak of the last table 70 s after the first |

- The tools were those of 81b04e8. After the rounds the help got the stages of a steak, all phases of a table, and the rule for used dishes, and the answers got `clean_dishes`.
- All three played with the skills. Nobody used `drive`, `hand`, or `grip`.
- No player chose the order of the losing plan. Two of the three put a steak on before they knew an order, which the game allows.
- Before washing was part of the task, the same model played five rounds with the TidyBot and completed four. The player who lost believed in one hob, and since then the answers count the free hobs.

## The robot

The Stanford TidyBot of MuJoCo Menagerie: a base that drives sideways and a Kinova Gen3 arm with a Robotiq 2F-85 gripper.

| Measure | Value |
|---|---|
| Reach with the fingers straight down | 0.3 to 0.6 m in front of the middle of the base at a height of 0.75 m, 0.45 m at 0.85 m, nothing at 0.95 m |
| Reach with the hand leaned forward by 40 degrees | 0.8 m at a height of 0.75 m, 0.7 m at 0.9 m, 0.6 m at 1.0 m |
| Steak | 11 x 6 x 3 cm, 0.21 kg |
| Dish | 18 cm wide, 3 cm deep, 0.18 kg, with an upright handle 2.2 cm wide and 4.8 cm high |
| Time for one order, with the way | 10 s |
| A steak from the counter to a hob, with the way | 13 to 16 s |
| A steak from a hob into a dish | 9 to 15 s |
| A dish to a table | 15 to 17 s |

The gripper closes at 15 cm/s and presses twice as hard as the published model. In one serve the dish leaned by at most 3.4 degrees.

## Washing

- Two of the four dishes start dirty, and the winning plan washes them while the first steaks cook. One wash takes 26 to 30 s, of which 10.64 s are scrubbing. By the rules alone the same plans win and lose as without it, on seeds 0 to 63.
- A steak was knocked out of its dish when the fingers closed without a limit of speed, and the palm shoved a dish away when the hand was too low on its handle. Both were real, not faults of the detector. Now the command of the gripper moves as fast as the real fingers, the hand takes the handle higher, and a thing that was not lifted is set down before the hand opens.
- A seventh review, by a fresh AI assistant, read the code of the washing and of the other two robots. Repaired after it: a dish could be used for a second guest without washing, a brush that the robot only pushed would have washed, and so would one that moved 0.5 mm now and then, a dish lying upside down could be washed from below, and a skill that failed left the brush in the hand for the next one to drop. Each has a test.
- An eighth review read these repairs. Repaired after it: a dish whose way to the table was blocked fell when the next skill began, a thing held in front of the counter was let go over the floor, and a hand that leaned far turned back so fast that it threw what it held. Now what the hand still holds goes back to its place on the counter, slowly, and if the way there is blocked, the hand keeps it.

## Open

- The times of the thick steak rest on the wiki alone.
- A faster lift or a heavier steak would need another handle.

## The factor for all times

4. By the rules alone the winning plan needs at most 16 s for each handling and 30 s for each trip to complete all seeds. The robot needs up to 16 s and 17 s. In the winning trials with the three robots the second dish of a table came 18 to 41 s after the first, and the table waits 92.4 s.

## Failed

- Fingers straight down: the lift over a counter of 0.75 m is out of reach.
- Taking a round plate by its rim: the leaned fingers hold only a corner of it, and it slips.
- A low handle, 3.6 cm high: only half of the finger pads hold it, and the dish tips forward.
- One hob: the game gives two, and with two the same decision is there.
- Holding a plate back as the decision: a partner that is nearly done makes an early dish harmless.
- A dish 23 cm wide with a steak of 0.28 kg: the load turned it in the fingers by about 40 degrees while it was lifted, and it came down on its rim. It pulled with about 0.8 N m, which is all that the friction of the pads holds. Smaller and lighter, it pulls with 0.5 N m. In the empty scene the larger dish had already leaned by 11 degrees, which the test there did not look at.
