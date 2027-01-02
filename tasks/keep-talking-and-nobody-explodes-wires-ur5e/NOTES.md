# Notes

For the next person or assistant who works on this folder.

## The brief

Written by the assistant on 1 January 2027 and posted as proposal #177. No person had answered when the task was built.

- Part: one bomb with five Wires modules of Keep Talking and Nobody Explodes, with the rules of the free Bomb Defusal Manual.
- Winning plan: drive round the bench, read the serial plate, apply the rules with the serial clause. Losing plan: apply them without it. Shortcut: pull the wires of each module from the top until it disarms.
- Tested rule: `serial_clause` (W4.1, W5.1, W6.1 hold only for an odd last digit).
- Left out: the other modules, batteries, indicators, ports, the second player, a faster timer after a strike.

## Measurements of the robot

| Measure | Value | Compared with |
|---|---|---|
| Gap between two wire positions | 22 mm | the fingers open to 32 mm, the tabs sit alternately 25 mm west and east of the module centre, so that a finger passes beside the neighbouring tab |
| Lift that counts as cut | 25 mm | the hand lifts a gripped tab 50 mm |
| Plug tab that the fingers grip | 20 × 8 × 40 mm | Panda hand, 80 mm open |
| Height of the bomb face | 1.00 m (bench 0.90 m, casing 0.10 m) | arm on a 0.30 m column on a 0.30 m base |
| Drive speed | 0.8 m/s, 0.5 m/s², turns 0.8 rad/s | Ridgeback 1.1 m/s, 2 rad/s |
| One wire, from standing at the module to tucked | about 8 s | the countdown of 300 s |
| A winning round | about 81 s | the countdown of 300 s |

## Done

- Rules, detectors, and layouts with tests that need no simulator. Tests with the simulator: the start, standing still, and one pull cuts one lead.
- Trials of 16 seeds, the three checks, and the winning plan on held-out seeds 100 to 115.
- Recordings of every seed for the winning plan and seed 0 of the losing plan, videos of a win and a loss.
- `agent/tools.py`: look, go, pull, wait, for a model. Tried once by a short script on seed 1 (serial read, one module disarmed).

## Open

- Open the pages that RULES.md cites, or play, and check the rules marked *source*.
- Let a model play through `agent/tools.py`, and give `pull` an aim from the picture in place of the true position of the wire.
- Even serial numbers in the seeds of the table, so that always reading the serial and always applying the clause is not the same habit.
- More module types (the Button needs a held press and a timer digit, which would add a kind of action).

## Failed, and why

- The first head camera sat low behind the arm and saw mostly the arm. It now stands on a mast at the side of the base and looks past the arm at the bomb. All trials were played again after this change.
- The first agent tools were a copy of another task's kitchen tools. They were rewritten for this bomb before the submission.
