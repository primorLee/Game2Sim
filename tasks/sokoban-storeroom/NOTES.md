# Notes

For the next person or assistant who works on this folder.

## The brief

- Part: fill a storeroom and its doorway with crates. Ability: thinking ahead. Rules and sources are in `RULES.md`.
- Winning plan: the places in the storeroom first. Losing plan: the nearest place first. Shortcut: block the doorway and pull the crate out again.
- Hard part: a push is final, and the tempting place is the wrong one.
- Left out: undo, restart, and the maps of the game.

## The robot

The Stanford TidyBot of MuJoCo Menagerie. It is the simplest robot I found that can do the work: the cells are narrow, so the base has to drive sideways, and a gripper is enough for the handles. Stretch 3 and the one-armed TIAGo cannot drive sideways. PandaOmron can, but its base is 0.7 m long, and it was not needed.

| Measure | Value | Compared with |
|---|---|---|
| Push | at most 60 N, our limit. The published model has none | 39 N for one crate, 78 N for two (16 kg, friction 0.25). From a standing start against two crates it moves them 1 cm and stops. With a run-up it moves the second one by up to 14 cm, and `pushed two at once` reports it |
| Grip | 52 N per finger on a handle, friction 0.7, both as published | 39 N to pull one crate. By these numbers the grip gives way at 73 N. In a test it held 61 N |
| Width | 0.48 m | 0.56 m between the posts of the door frame, 0.616 m in the doorway |
| Height | 1.15 m with the camera | 1.18 m under the rail of the door |
| Reach | the fingertips get to 0.36 m (pushing), 0.78 m (handle of a crate), and 0.97 m (handle of the door), each from 0.36 to 0.7 m in front of the middle of the base | the hand is used at 0.42 to 0.5 m |
| Speed of the base | 0.6 m/s free, 0.3 m/s pushing, 0.25 m/s pulling | 1 m/s, the top speed that the paper on its successor [TidyBot++](https://arxiv.org/abs/2412.10447) gives. I found no number for the TidyBot itself |
| Joints of the arm, over 352 trials | at most 50 N m and 0.6 rad/s in joints 1 to 4, 22 N m and 1.0 rad/s in joints 5 to 7 | [user guide of the Gen3](https://csis.pace.edu/robotlab/papers/Gen3Manual.pdf), actuator specifications: 54 N m at the peak, 32 N m all the time, 1.36 rad/s. Small joints 34, 13, and 2.6. The published model allows 105 and 52 N m |
| Turning force of the base | at most 20 N m, our limit | too little to hold its heading while the arm drags a crate sideways |

- The camera under the wrist sticks out. With the hand pointing nearly straight down it touches the crate before the fingertips do. At a lean of 40 degrees the fingertips lead by 2 cm.
- The published model has two cameras. One looks at the floor in front of the base, the other at the hand, which pushes against a crate. Neither shows the way, so there is a third one on a mast.
- The gripper counts the other way round than that of the Panda: 0 is open, 255 is shut.

## Done

- Scene, robot, detectors, three plans, tools for a model, tests, the finished look, and the results table.

## The look

- `env/look.py` only draws. It hides the plain boxes (group 3) and puts shapes without mass and contact in their place. `build(level, plain=True)` gives the boxes, and `tests/test_look.py` compares the physics of both.
- It is made for Filament, the second renderer of MuJoCo, which knows relief and roughness. The classic renderer shows the same shapes with colors only. `tools/picture.py` and `tools/video.py` draw with Filament. They need Python 3.12, and a graphics card with Vulkan.
- The brackets of the rail, the racks, cartons, drums, pallets, and the walls of the hall around the room are only drawn. They stand behind the walls of the level, where nothing gets to.
- The lamps are the only source of light. Filament computes no light thrown back by walls, so a faint even light stands in for it (`BACK`).
- The fingers and the handles meet boards that lie in the contact faces. The planks between them lie 8 mm deeper.

## Open

- The link to the proposal, and the dataset with the recordings.
- Attacks on the detectors with the TidyBot, with no rule enforced. Blocked doorway, seeds 900-959: random strokes freed the crate in 60 of 60 levels, each time after `pulled` was reported. Two crates at once, seeds 700-779: it happened in 57 of 80 trials and was reported in all of them. Past the side of a crate, seeds 740-779: 40 of 40, all reported before 10 cm. Across the grid by 15 cm, seeds 740-779: 14 of 40. `moved diagonally` reported 12. In the other two the crate stayed within the 12 cm that it allows, and `pulled` was reported.

## Failed, and why

- A Franka Panda on a box of our own, the first robot: no such robot exists, so it was replaced.
- A camera mast of 1.35 m: it went through the rail of the door, which was only drawn, so nothing stopped it. Now the mast is lower, and the rail can be touched.
- A hand that could not come back: from about a quarter of the poses that a policy can send it to, the search for joint angles got stuck on the way to the pushing pose. Now it starts again from the home pose.
- Two or three crates and no door: too short, with 3 or 4 sub-goals and only driving and pushing.
- A door handle at 0.56 m: the lowered hand ran into it whenever the robot stood before the open door. At 0.97 m it is above the handles of the crates and above the hand.
- A straight bay instead of a storeroom behind a doorway: a crate on the front place can be pushed one place deeper, so nothing was final. A search over all pushes found it.
- A doorway without a frame: the robot pushed the crate through and dragged it aside with its fingertips.
- A ceiling over the doorway, so that no arm reaches the top of a crate: with a gap of 2 cm the fingers still got in and dragged the crate back by 2 to 3 cm per stroke. It was taken out. The detector `pulled` stops the trial instead.
- Handles only when the rule is off: then two things change at once, the rule and the crates. Now they are always there.
- Counting steps before pushes in the search: the shortest walk pushed a crate into a dead corner.
- A losing plan that pulls whenever it may: with the rule off it walked inside first and never made the mistake. Now it pulls only where no push helps.
- A detector `pulled` that counted only the way toward the robot: with the hand on the handle the base drove past the side of the crate and dragged it 0.3 m off a wall, and nothing was reported. Counting every motion more than 45 degrees off "away" was not enough either: slanted strokes from two sides in turn carried a crate a whole cell off a wall. Now only motion along the grid, away from a robot in line behind the crate, is a push, and all the rest counts.
- Shortcuts that take a crate across the hall at a slant: pushing at the middle of the face turns the crate, a grip on the handle is too small to stop that, and a press from above turns the base. None completed a slanted way even with `no diagonals` switched off, so they prove nothing.
