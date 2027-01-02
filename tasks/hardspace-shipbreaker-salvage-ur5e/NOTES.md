# Notes

For the next person or assistant who works on this folder.

## The brief

Written by the assistant on 1 January 2027 and posted as proposal #178. No person had answered when the task was built.

- Part: the end of the job on one section of a ship: six loose parts to sort into the Furnace, the Processor, and the Barge within one shift.
- Winning plan: sort each part by its scanner label, the fuel tank to the Barge. Losing plan: the same, but the fuel tank by its metal into the Furnace. Shortcut: drop everything into the Processor.
- Tested rule: a volatile fuel tank explodes in the Furnace (`volatile_explodes`).
- Left out: zero gravity, the grapple, cutting, depressurisation, reactors, oxygen, debt.

## Measurements of the robot

| Measure | Value | Compared with |
|---|---|---|
| Distance from the base to a part it picks | 0.73 m (`REACH` in env/layout.py), checked for every layout by `describe()` | reach of the Panda, 0.855 m |
| Height of the work table and the machines | 0.90 m | arm on a column of 0.30 m on a base of 0.30 m |
| Depth of an intake well | 0.10 m | parts of 36 to 64 mm high |
| Grip width | 80 mm open | parts whose narrow side is 56 to 62 mm |
| Payload | Panda 3 kg | parts of 0.05 to 0.15 kg |
| Speed of the base | 0.8 m/s, 0.5 m/s² (own limits) | Ridgeback 1.1 m/s |
| One part from the table to a well | about 34 s of simulated time | the shift of 900 s |

## Done

- Rules, detectors, and layouts with tests that need no simulator. Tests with the simulator: the reset, the tools, and whole rounds.
- Trials of 16 seeds, the three checks, and new seeds 100 to 115 with the winning plan.
- Recordings of every seed for the winning plan, videos of a win, a loss, and the shortcut.

## Open

- Open the pages that RULES.md cites, or play, and check the rules marked *source*, above all what the Furnace does to a fuel tank.
- Let a model play through `agent/tools.py`, and give `pick` a grasp from the picture in place of the true pose.
- Seeds with more than one volatile part, or with parts whose material is not on the label, so that a fixed habit does not win.
- The gentler rule of the game for wrong parts in the Barge.

## Failed, and why

- The first build lost its session to a usage limit after the first trials. A second session committed the tests and tools, played the trials again where the code had changed, and wrote the pages.
- The partial results of the new seeds 100 to 115 were deleted with stale lock files of the killed run, and were played again.
