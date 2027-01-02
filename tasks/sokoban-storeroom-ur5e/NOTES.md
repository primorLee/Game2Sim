# Notes

For the next person or assistant who works on this folder.

## The brief

- Part: fill a storeroom and its doorway with crates. Ability: thinking ahead. Rules and sources are in `RULES.md`.
- Winning plan: the places in the storeroom first. Losing plan: the nearest place first. Shortcut: block the doorway and pull the crate out again.
- Hard part: a push is final, and the tempting place is the wrong one.
- Left out: undo, restart, and the maps of the game.

## The robot

A UR5e with a Robotiq 2F-85 gripper on the wheeled base of the Stanford TidyBot. This folder is a copy of [`sokoban-storeroom`](../sokoban-storeroom), and its `NOTES.md` has the history of the level. What differs is in `env/arm.py`, in the files of the robot that `env/get_robot.py` downloads, and in the tests and pages that name the robot.

| Measure | Value | Compared with |
|---|---|---|
| Push | at most 60 N, our limit for the motors of the base | 39 N for one crate, 78 N for two (16 kg, friction 0.25). From a standing start against two crates it moves them by less than 5 cm and stops |
| Grip | 50 N per finger on a handle, friction 0.7, both as published | 39 N to pull one crate. With the friction lowered in a test, the pull still worked at 0.5 in both trials and at 0.4 in none. The handle slips by about 2 cm in a pull |
| Width | 0.48 m | 0.56 m between the posts of the door frame, 0.616 m in the doorway. The arm stays within the width of the base while it pushes |
| Height | 1.15 m with the camera | 1.18 m under the rail of the door |
| Reach in front of the middle of the base | 0.28 to 1.04 m at 0.5 m height (pushing), 0.28 to 0.94 m at 0.78 m (handle of a crate), 0.34 to 0.90 m at 0.97 m (handle of the door) | the hand is used at 0.41 to 0.5 m |
| Joints of the arm, over 8 trials | at most 64 N m in the shoulder and the elbow and 19 N m in the wrist, 0.6 rad/s | limits of the published model: 150 and 28 N m |
| Turning force of the base | at most 20 N m, our limit | 9.8 N m was needed |

- The palm of the gripper rests on the handle of the door while the fingers hold it, with up to 17 N. It touches nothing else.
- The arm has no spare joint. The search for joint angles starts at a pose with the elbow out to the side, where the camera sees past it.
- The hand may reach at most 0.45 m ahead while the robot pushes. Farther out it drags the open door shut again.
- The gripper command of the task is 0 for open and 255 for shut. The model of the gripper counts in the same way.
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
- Nobody sells this arm on this base. How the real parts would be bolted together is not worked out: the gripper sits 4 mm off the flange, where the real one has a coupling, and that coupling has no mass here.

## Failed, and why

- A hand that leads by more than 0.45 m: it dragged the open door shut again on the way through.
- A width measured at the corners of a box around each round part: 0.267 m to the side, and the arm seemed too wide for the door frame. Measured at the round outline itself it fits.
