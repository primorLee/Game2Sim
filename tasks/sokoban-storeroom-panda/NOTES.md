# Notes

For the next person or assistant who works on this folder.

## The brief

- Part: fill a storeroom and its doorway with crates. Ability: thinking ahead. Rules and sources are in `RULES.md`.
- Winning plan: the places in the storeroom first. Losing plan: the nearest place first. Shortcut: block the doorway and pull the crate out again.
- Hard part: a push is final, and the tempting place is the wrong one.
- Left out: undo, restart, and the maps of the game.

## The robot

A Franka Panda on the wheeled base of the Stanford TidyBot. This folder is a copy of [`sokoban-storeroom`](../sokoban-storeroom), and its `NOTES.md` has the history of the level. What differs is in `env/arm.py`, in three lines of `env/robot.py` that limit the speed of the gripper, in the files of the robot that `env/get_robot.py` downloads, and in the tests and pages that name the robot.

| Measure | Value | Compared with |
|---|---|---|
| Push | at most 60 N, our limit for the motors of the base | 39 N for one crate, 78 N for two (16 kg, friction 0.25). From a standing start against two crates it moves them by less than 5 cm and stops |
| Grip | 49 N per finger on a handle, friction 1.0 as published | 39 N to pull one crate. With the friction lowered in a test, the pull still worked at 0.85 in both trials, at 0.7 in one of two, and at 0.6 in none. The handle slips by about 2 cm in a pull |
| Fingers | at most 5 cm/s, and at most 50 N each | [manual of the Franka Hand](https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf), section 5.1: 5 cm/s, and 30 to 70 N |
| Width | 0.48 m | 0.56 m between the posts of the door frame, 0.616 m in the doorway |
| Height | 1.15 m with the camera | 1.18 m under the rail of the door |
| Reach in front of the middle of the base | 0.32 to 0.80 m at 0.5 m height (pushing), 0.12 to 0.78 m at 0.78 m (handle of a crate), 0.10 to 0.76 m at 0.97 m (handle of the door) | the hand is used at 0.42 to 0.5 m |
| Joints of the arm, over 8 trials | at most 55 N m in joints 1 to 4 and 9 N m in joints 5 to 7, 0.6 rad/s | limits of the published model: 87 and 12 N m |
| Turning force of the base | at most 20 N m, our limit | 8.5 N m was needed |

- The hand may reach at most 0.45 m ahead while the robot pushes. Farther out it drags the open door shut again.
- The gripper command of the task is 0 for open and 255 for shut. The model of the Franka Hand counts the other way round, and `env/arm.py` turns it.
- The camera on the mast is ours, for the reason given in the notes of the first robot.

## Done

- Robot, skills, tests, and the results table. The scene, the rules, the detectors, the plans, and the look are those of the first robot.

## The look

- `env/look.py` only draws. It hides the plain boxes (group 3) and puts shapes without mass and contact in their place. `build(level, plain=True)` gives the boxes, and `tests/test_look.py` compares the physics of both.
- It is made for Filament, the second renderer of MuJoCo, which knows relief and roughness. The classic renderer shows the same shapes with colors only. `tools/picture.py` and `tools/video.py` draw with Filament. They need Python 3.12, and a graphics card with Vulkan.
- The brackets of the rail, the racks, cartons, drums, pallets, and the walls of the hall around the room are only drawn. They stand behind the walls of the level, where nothing gets to.
- The lamps are the only source of light. Filament computes no light thrown back by walls, so a faint even light stands in for it (`BACK`).
- The fingers and the handles meet boards that lie in the contact faces. The planks between them lie 8 mm deeper.

## Open

- The attacks on the detectors that the notes of the first robot list were made with that robot. With this one, a second assistant dragged a crate by its handle backward, sideways, and with the arm alone, and `pulled` was reported each time. It could not get the hand onto the top of a crate so that it drags, so this way is not tested.
- Nobody sells this arm on this base. How the real parts would be bolted together is not worked out: the arm stands 10 cm behind the middle of the plate, and its foot has no screws.

## Failed, and why

- The published spring of the gripper: it holds a bar of 4 cm with about 1 N a finger, and the handle slipped out. Now it is stiffer, with the same limit of force.
- A stiff spring without a limit of speed: the fingers closed at 1.7 m/s, hit the bar with up to 2.8 kN, and sank 12 mm into it. At the 5 cm/s of the real hand they sink 3 mm.
- Fingers slowed by damping in their joints: while the robot pulled a crate they bounced on the handle, 7 to 25 times in a pull of 9 s, and held nothing for about 1 % of the time. The door handle they held without a gap. Now the command of the gripper moves at 5 cm/s and the joints have the published damping. The robot starts to pull while they still close, with 26 N a finger, which holds 52 N at friction 1.0. In six pulls it was never under 40 N after that, and there was no gap.
- The arm in the middle of the plate: it could not fold far enough to push. It stands 10 cm farther back.
- A lower hand while pushing: the flange above it pushed on the handle of the crate, at 0.58 m height.
