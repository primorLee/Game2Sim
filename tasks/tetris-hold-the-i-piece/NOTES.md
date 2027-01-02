# Notes

For the next person or assistant who works on this folder.

## The brief

Written by the assistant on 1 January 2027 and posted as proposal #184. No person had answered when the task was built.

- Part: one puzzle round of Tetris with the modern rules. Five pieces, one hold place, a goal of 800 points.
- Winning plan: hold the I piece and play it last. Losing plan: play it when it is dealt. Shortcut: play the later pieces first and leave the I piece on the rack.
- Tested rule: lines that clear together are worth more (`lines_at_once`).
- Left out: falling, levels, drop points, T-spins, combos, back-to-back.

## Measurements of the robot

| Measure | Value | Compared with |
|---|---|---|
| Error of the hand when it places | below 0.5 mm in the trials of seed 0 | 4 mm of room on each side between two pieces, 6 mm of the detector |
| Error of a piece in the hand when it is placed | up to 0.8 mm in the trials of seed 0 | the same |
| Aim error that the winning plan bears | 2 mm: 8 of 8. 4 mm: 4 of 8. 6 mm: 0 of 8 | |
| Height of a carried piece over the table | 0.11 m | blocks and rim of 0.036 m |
| Grip width | 80 mm open | knob of 28 mm |
| Payload | Panda 3 kg | piece of 0.10 kg |
| One piece from the rack to the well | about 30 s | the clock of 600 s |

## Done

- Rules, detectors, and layouts with tests that need no simulator. The plans by the rules alone on 300 seeds. Tests with the simulator: the start, a piece held over the well, and a whole round by the tools.
- Trials of 16 seeds, the three checks, and new seeds 100 to 115 with the winning plan.
- Recordings of every seed for the winning and the losing plan, videos of a win, a loss, and the shortcut.

## Open

- `env/robot.py` holds `GRIP_LOOSE`, which this task does not use, and comments that speak of pegs. They were left so that the code of the trials stays the same.
- Open the pages that RULES.md cites, or play, and check the rules marked *source*.
- Let a model play through `agent/tools.py`, and give `pick` a grasp from the picture in place of the true pose.
- Seeds where holding is wrong, or where another piece than the I piece decides, so that a fixed habit does not win.
- A well that stands upright or leans, so that pieces slide down by themselves.

## Failed, and why

- The first generator drew random column heights and searched for four pieces that fill the rest. It did not finish within two minutes. It now starts from a full block and lifts pieces off, which always works.
- The first piece that had to be turned stopped at 30 degrees. The hand was taken to be straight when its fingers open to the left of the base, but they open to the right, so the turn went the long way and the last joint met its limit. `Skills.straight()` now has the right side, and turns run within the range of the joint.
- The camera on the mast saw mostly the arm. It now stands 0.30 m to the side and looks past it.
- The review by Codex found two faults. A piece could come back from hold in the same turn, which the game forbids: it is refused now, and all trials were played again with the same outcomes. And `pick` of the tools aims with the true pose: this is kept, and the README and the tool say so.
