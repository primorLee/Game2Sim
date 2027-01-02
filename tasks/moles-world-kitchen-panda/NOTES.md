# Notes

For the next person or assistant who works on this folder.

## The brief

See [primorLee/Game2Sim#76](https://github.com/primorLee/Game2Sim/issues/76), which shows the first version of this kitchen. Since then the rules of the repository ask for three robots, at least three kinds of action without grasping and placing, and a place that a player recognizes. That is why there are three folders, a fridge that has to be opened, and a kitchen arranged as in the game.

This folder is a copy of `moles-world-kitchen` with another arm. Only `env/arm.py`, `env/hand.py`, the files of the robot, `id` in `task.json`, and the pages differ. Change anything else there first, and copy it.

## Measurements of the robot

From `python -m pilot.measure` in this folder, with one pot.

| Measure | Value | Compared with |
|---|---|---|
| Grip | 60 N a side, friction 0.7 | A pot of 0.56 kg, which is 5.5 N. Friction could hold 15 times as much |
| Grip width | 80 mm open | The grip of the handle is 28 mm wide where the fingers close |
| Arm | At most 40.1 Nm in the first four joints, and 12 Nm in the sixth, in a whole round | Limits of 87 Nm in joints 1 to 4, and 12 Nm in joints 5 to 7. The sixth is at its limit in 1.2% of the time |
| Push | The base is held to 300 N and 120 Nm | It pulls the glass door of the fridge 0.42 m to the side, by its handle |
| Reach | The hand works 0.45 to 0.60 m in front of the middle of the base, 0.82 to 1.07 m high | `test_the_arm_reaches_every_place_of_the_hand` checks each place |
| Size and weight of the robot | The base is 0.48 m square, 78 kg in all | The aisle is 0.86 m wide between the stoves and the partition |
| Speed | 0.6 m/s, turns at 1.2 rad/s | The pots, stoves, and tables span 4 m |
| Time for one job | Taking a pot 10.9 s, setting it down 6.9 s, pressing 4.7 s, each with the drive to it | The quickest dish cooks for 7.5 s and stays warm for 37.5 s |

## Done

- Rules, detectors, layouts, plans, and a model without physics (`env/quick.py`), all without a simulator and with tests
- `env/quick.py` gives the same order and the same dishes as the simulator in 320 of 320 rounds, played with the first robot, `python -m pilot.scan`
- The look, drawn over the plain shapes. It has no weight and no contact. What the robot can reach has a plain shape below it
- The tools and the server for a model. `python -m pilot.by_tools 200-215` wins 15 of 16 rounds. In the other one, seed 211, `press` refused two points, because the arm hid the stove. The script stepped aside both times, and the clock ran out
- Recordings of every trial, and the films from them: `python -m pilot.demo win 42`

## Open

- **The cold dish.** Two sources disagree, see [RULES.md](RULES.md#not-found-or-sources-disagree). We follow the guide, which agrees with an author's experience of playing the game
- The seeds of the table were chosen with the first version of the kitchen. 45 of seeds 0 to 159 pass the same test now, and the 16 are among them. They were kept, so that all versions can be compared
- The margins of both plans are in the known limits of [README.md](README.md#work-record). Nothing in the trials is random, so they repeat
- After a `put`, the arm often hides the stove in `room`, and `press` then refuses the point without losing time. Another point on the same stove works, or a step aside
- The videos and recordings of this version are not uploaded yet. The README links version `v2` of the dataset, which has to be there before the pull request is updated
- The sixth joint of the Panda reaches its limit of 12 Nm for moments, and every pot arrives. A heavier pot would need another posture of the arm

## Failed, and why

- **The losing plan still got 96% to 99% of the portions.** The portions of the game are far apart, 8 for a bun and 40 for mushrooms, and the quick dishes are the ones that go cold. The benchmark score now counts warm dishes, and the portions stay as they are in the game.
- **The first kitchen had its stoves along a wall.** They stand in the middle now, as in the game, with the aisle between them and the serving window.
- **Pots turned in the hand of the Panda.** The handle is held before its middle, so the pot leaned by about 8 degrees on the way, swung back when the hand opened, and pushed the handle 2 cm towards the palm. With 60 N a finger and pads like those of the Robotiq gripper it stays upright. See [ASSETS.md](ASSETS.md).
- **Cooking one pot at a time won half of the table, by calculation.** A model that played through the server cooked its quick dishes one by one, and that showed it. The clock went from 400 to 320 s, and seeds on which it still works left the table. It is 330 s now, since one pot waits in the fridge.
- **A copper lamp hid the light of the middle stove, and the numbers did not say that a pot stood on a stove before its button was pressed.** The same model said so. The lamps hang higher now, and the numbers have `pot`.
- **The losing plan won 157 of 160 rounds.** At the first time scale almost nothing went cold. All times are now divided by 4, chosen on seeds 200 to 359 with the model without physics.
- **The handle hit the palm of the gripper, and the pot leaned by 11 degrees.** The gripper now leans down by 10 degrees and holds the near end of the handle, 4 cm before its middle.
- **The onion and the sweet potato rolled up to 15 cm with nobody near.** They stood on their tips at the start. They lie on their side now, and `test_nothing_happens_while_nobody_acts` watches it.
- **The camera at the wrist saw nothing.** Its rays hit its own housing first. The tools skip the robot within 6 cm of a camera, as the picture does.
- **Rounds through the tools, 11 of 16.** A point 2 pixels beside the stove hit the robot, the button was not pressed, and the script never looked again. It now presses again when a stove stays dark. In the new kitchen one round of 16 still stopped, because the arm hid a pot and the script did not point again when `take` refused the point. With the Panda it pointed at the same hidden stove for ever. It now steps aside when a tool refuses a point.
- **The model without physics gave other winners than the simulator.** It started the dish when the button came up again, and not when it went down.
