# Notes

## Done

- Rules as code with one test for each, and the three plans by the rules alone.
- Both plans serve a finished dish before they put the next steak on. With the other habit, hob first, the result is the same: win 64 of 64, lose 0 of 64, at three paces of the hands.
- The timer and the speed of the hob measured in recordings of the original, see `RULES.md`.
- The robot in an empty scene: it takes a steak from a hob, lays it into a dish, takes the dish by its handle, drives 2.3 m to a table, turns around on the way, and puts it down. 20 of 20 tries, with the steak and the dish up to 1 cm off and the steak turned up to 6 degrees. One try takes 44.5 s.

## The robot

The Stanford TidyBot of MuJoCo Menagerie: a base that drives sideways and a Kinova Gen3 arm with a Robotiq 2F-85 gripper.

| Measure | Value |
|---|---|
| Reach with the fingers straight down | 0.3 to 0.6 m in front of the middle of the base at a height of 0.75 m, 0.45 m at 0.85 m, nothing at 0.95 m |
| Reach with the hand leaned forward by 40 degrees | 0.8 m at a height of 0.75 m, 0.7 m at 0.9 m, 0.6 m at 1.0 m |
| Steak | 12 x 6 x 3.5 cm, 0.28 kg |
| Dish | 23 cm wide, 3 cm deep, with a handle of 2.2 x 4.8 cm in cross-section |
| From the hob into the dish | 9 to 12 s. From the dish to the table: 18 s |

## Open

- Scene with two tables, two hobs, raw steaks, and dishes. Taking an order by a press. Detectors. Trials.
- Factor of 4 for all times: check it against the real times of the robot in the scene. By the rules alone the winning plan completes 64 of 64 seeds with 16 s for each handling and 30 s for each trip, 60 of 64 with 18 and 36 s, and 54 of 64 with 20 and 40 s. What fails then is the wait of the second table for its first dish. If the robot is slower than 16 and 30 s, the factor has to grow.

## Failed

- Fingers straight down: the lift over a counter of 0.75 m is out of reach.
- Taking a round plate by its rim: the leaned fingers hold only a corner of it, and it slips.
- A low handle, 3.6 cm high: only half of the finger pads hold it, and the dish tips forward.
- One hob: the game gives two, and with two the same decision is there.
- Holding a plate back as the decision: a partner that is nearly done makes an early dish harmless.
