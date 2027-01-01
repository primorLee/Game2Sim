# Notes

For the next person or assistant who works on this folder.

## The brief

- Part: fill a storeroom and its doorway with crates. Ability: thinking ahead. Rules and sources are in `RULES.md`.
- Winning plan: the places in the storeroom first. Losing plan: the nearest place first. Shortcut: block the doorway and pull the crate out again.
- Hard part: a push is final, and the tempting place is the wrong one.
- Left out: undo, restart, and the maps of the game.
- The proposal is not posted yet.

## Measurements of the robot

| Measure | Value | Compared with |
|---|---|---|
| Push | at most 60 N | 39 N for one crate, 78 N for two (16 kg, friction 0.25) |
| Width | 0.5 m | 0.56 m between the posts of the door frame, 0.616 m in the doorway |
| Speed | 0.6 m/s free, 0.3 m/s pushing, 0.25 m/s pulling | cells of 1 m |
| Turning force of the base | 20 Nm | too little to hold its heading while the arm drags a crate sideways |

## Done

- Scene, robot, detectors, three plans, tests, and the results table.

## The look

- `env/look.py` only draws. It hides the plain boxes (group 3) and puts shapes without mass and contact in their place. `build(level, plain=True)` gives the boxes, and `tests/test_look.py` compares the physics of both.
- It is made for Filament, the second renderer of MuJoCo, which knows relief and roughness. The classic renderer shows the same shapes with colors only. `tools/picture.py` draws with Filament. It needs Python 3.12, and without a screen it has to use Vulkan.
- The lamps are the only source of light. Filament computes no light thrown back by walls, so a faint even light stands in for it (`BACK`).
- The fingers and the handles meet boards that lie in the contact faces. The planks between them lie 8 mm deeper.

## Open

- Proposal, authors, and who verified the work.
- The look. One spot is finished: the doorway, the walls and the floor around it, and the first crate. The other walls, crates, and places and the base of the robot are plain boxes. All trials have to be played again with `--again` once the look is done.
- A camera for policies that see pictures.

## Failed, and why

- A straight bay instead of a storeroom behind a doorway: a crate on the front place can be pushed one place deeper, so nothing was final. A search over all pushes found it.
- A doorway without a frame: the robot pushed the crate through and dragged it aside with its fingertips.
- A ceiling over the doorway, so that no arm reaches the top of a crate: with a gap of 2 cm the fingers still got in and dragged the crate back by 2 to 3 cm per stroke. It was taken out. The detector `pulled` stops the trial instead.
- Handles only when the rule is off: then two things change at once, the rule and the crates. Now they are always there.
- Counting steps before pushes in the search: the shortest walk pushed a crate into a dead corner.
- A losing plan that pulls whenever it may: with the rule off it walked inside first and never made the mistake. Now it pulls only where no push helps.
- A detector `pulled` that counted only the way toward the robot: with the hand on the handle the base drove past the side of the crate and dragged it 0.3 m off a wall, and nothing was reported. Counting every motion more than 45 degrees off "away" was not enough either: slanted strokes from two sides in turn carried a crate a whole cell off a wall. Now only motion along the grid, away from a robot in line behind the crate, is a push, and all the rest counts.
- Shortcuts that take a crate across the hall at a slant: pushing at the middle of the face turns the crate, a grip on the handle is too small to stop that, and a press from above turns the base. None completed a slanted way even with `no diagonals` switched off, so they prove nothing.
