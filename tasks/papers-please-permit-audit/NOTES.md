# Notes

For the next person or assistant who works on this folder.

## The brief

Not shown to a maintainer yet. The proposal is a draft, and it waits for the owner of the task.

## Single rounds while building

One round each, on one CPU core. They show that the parts work and nothing more. Their recordings are in `results/first_rounds/`. `table.py` in that folder reads them and writes `rounds.csv`, which holds every number below. `computer_time.csv` tells how long the computer took for each round. None of them took more than 64 MB of memory.

| Plan | Rules | Seed 1 | Seed 2 | Seed 3 |
|---|---|---|---|---|
| Winning plan | all on | won, 128.5 s | won, 127.4 s | won, 126.3 s |
| Losing plan | all on | lost, 2 citations | lost, 3 citations | lost, 4 citations |
| Losing plan | `permit_must_agree` off | won, 79.0 s | won, 78.8 s | won, 78.8 s |
| Shortcut: all red | all on | lost, 3 citations | lost, 2 citations | lost, 1 citation |
| Shortcut: all red | `no_false_denial` off | won, 73.4 s | won, 73.4 s | won, 73.3 s |
| The best guess | all on | lost, 4 citations | lost, 4 citations | lost, 2 citations |
| Permit only | all on | lost, 1 citation | lost, 1 citation | lost, 1 citation |
| Both stamps on every passport | all on | lost, 3 citations | lost, 2 citations | lost, 1 citation |
| All green | all on | lost, 3 citations | lost, 4 citations | lost, 5 citations |

No camera saw any printed part of a permit while its passport lay on it. `rounds.csv` has this for all of these rounds, and `tests/test_reset.py` checks it for one traveller. An earlier version of the task had five travellers, and there the same plans ended in the same way on seeds 1 to 3.

## Done

- The shifts of seeds 0 to 399 have no fault by `env/layout.py`: every permit lies below its passport, and every shift has the mix of travellers that the shortcuts need
- `tests/` has tests for the rules, the draw of the flaws, the detectors, the reset, the tools for a model, the film, and the windows of the renderer
- The full scene was drawn on 2 January 2027 on a Mac with an M5 Pro, eight pictures of 1920 x 1080 in 4.5 s, and the process never had more than two windows. That was the version with five travellers
- Before the table was played, we looked for ways to win without looking at a permit, and found none. `tests/test_opponent.py` keeps them
- The props on the desk have contact shapes, and no plan touches one on seeds 1 to 3

## Open

- A model that plays with `interface.py`
- A person who checks the rules in the game, the pictures, and the videos

## The tables

- They were played with commit `5960198` and the fingerprint `a583b416fb`. The Mac had this code from a package and not from git, so it wrote `no-git` into the column `commit`. The commit was put in by hand afterwards, in both tables, and nothing else in them was changed. The package was compared with the commit file by file before the first trial. `check_task.py` goes by the fingerprint
- While they were played and while the pictures and videos were drawn, the windows were counted twice a second. The trials opened none, and the drawing never more than two

## For a next version

These lie in `env/`. A change there gives the code a new fingerprint, and all 720 trials would have to be played again. So they are only written down, in the README:

- `World.detect` could ask for a passport that lies with its printed side up, and work out the corners of a turned stamp
- The event `permit_uncovered` could come as soon as a camera can read the permit, and not after 0.3 s with nothing above it

## Tried after the check of 2 January 2027

One traveller each, on seed 3, with the server and the code of the tables. They wrote no recordings.

- **Side by side.** The robot took the passport aside, the program moved the permit 66 mm towards the robot, and the robot set the passport down in its place, stamped it, and pushed the drawer. The traveller took the papers and was judged right
- **A passport turned by 42 degrees.** The middle of the stamp came down in the middle of the visa page, and the stamp counted
- **A quick peek.** The passport was lifted by 20 or 30 mm, moved along y, and brought back at once. At the acceleration of our skills, 2.2 m/s2, 131 mm was the first distance with the event, and the permit could be read from 134 mm on. So every peek that could read left an event. At 3.3 m/s2 and 134 mm, the permit could be read for 0.04 s, and at 5.5 m/s2 and 150 mm for 0.16 s, both without an event
- `--try nothing` on seed 300 ends after 420 s with `shift_too_long` and no score

## Failed, and why

- On a Mac, MuJoCo 4.2.0 leaves a hidden window behind whenever the size of the viewport changes, even if the canvas stays the same. Our first repair drew small pictures into a corner of one large canvas, which caused just that: the second picture on a Mac brought a third window, and the program stopped itself. The reason is in `FilamentContext::ValidateSwapChains`. Now every picture fills the canvas, small ones are made from large ones, `tests/test_one_window.py` copies the rule of MuJoCo and counts, and `look/windows.py` counts on the Mac. The new repair ran on a Mac with two windows from the first picture to the last
- With five travellers, a good guess won too often. The best one is to let in the first traveller whose passport looks good, and to turn away all others. It has a clean shift 7 times in 36, or 19 %. We found this only after the pictures were drawn. Now there are six travellers, the wrong permits are drawn so that every combination is equally likely, and the best guess wins 4 %
- The plate of the drawer looked white from above, however dark its color was. It was made of bare metal in the pictures, and metal mirrors the ceiling. Now it is dark paint
- The fingers hit the passport hard enough to push it through the drawer. The motor of the gripper now follows a target that moves at 0.10 m/s, and contacts of the papers are stiffer
- The arm at rest stood between the ceiling camera and the papers, so nothing could be read. It now rests to the left
- The camera at the wrist sat inside its own case and saw only that. It moved 14 mm forward
- The first draft of the idea moved the passport to a stamp, which uncovers the permit for everybody. Now the stamp comes to the passport, and uncovering is a movement of its own
