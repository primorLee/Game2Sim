# Work record · 2027-01-01

## What was measured

A single station isolates slot assignment. At the first press a correct multiset can still be rejected. Swapping destinations 2 and 3 is the only planning change. There is no need to follow a particular pickup chronology. The test suite accepts all 24 arrival orders for a correct final assignment and enumerates all distinct four-cup assignments for both requests.

The fixed arm reaches every source, seat and switch. The maximum horizontal target radius in the development scan was 0.42247 m. An analytic top-down branch is checked against the Bench forward transform and simulation limits. Cubic joint targets are bounded at 0.49 rad/s and 0.029 m/s per finger. Gravity compensation and limited position actuators are idealizations. At 4 N per finger and nominal friction 1.2, the ideal two-sided friction bound is 9.6 N against about 0.44 N of portion weight. This is a simulation estimate. A full gap of 69 mm opens around a 38 mm cup.

State-based plans use the measured cup centre. The public `rgb` example projects the nominal rack grid onto a calibrated image and segments berry colours. It has no access to object state through its tool interface. Counting scores uses support, attitude, motion, finger contact and switch travel in the simulation, independently of the reference plan's calls to the Bench lift and placement diagnostics.

## Problems found while building

- The original package uses package-relative URDF paths. The loader supplies the original STL bytes in memory. The convex hull of each entire finger overlaps the other rack inside the palm. The simulation keeps both visible meshes and uses four colliders per finger for the exposed mount, shank, neck and pad. Base and first link overlap at their permanent bearing and are masked from each other. The cup's square body and three top spheres approximate its envelope. Smaller fruit, grip ridges and trim are visual.
- Early pilots used appearance changes only at replay. The final implementation constructs one model for all observers. The arm originally hid two cups on reset. Parking it to the left clears the rack. The optional renderer test compares two live wrist poses and their logged reconstructions exactly, allowing small OpenGL colour differences between contexts (maximum 3 levels, mean below 0.01 per channel).
- An earlier 64-run development table on 200–215 preceded the reservoir and a clock fix. A new RGB trial stalled during its processing wait. For example, a 59.02 s press plus five seconds could fall just beyond the rounded simulation clock. Rounding the deadline to the same precision and bounding the wait fixed it. Tests cover 501 adjacent press times and the episode boundary. The final evaluation used a fresh declared range with no dropped seeds.
- An existing Bench installation lacked a matching notice file. The independent public checkout with its manifest is the supported path. No private runtime or dataset is needed.

## Reproduction checks

- The 160 development layouts in [layouts.csv](results/layouts.csv) passed spacing and radial checks. A 60 s hold test checks resting drift. With no action the 180 s safety limit ends the trial at score zero.
- Run `python ../../skills/game2sim/scripts/run_trials.py . --try shortcut --off live_occupancy --seeds 0` to see the two-cup exploit succeed with the deliberately faulty counter. On the same seed, `--try wrong_color --off slot_order` still fails with `wrong_ingredients`. An empty press and repeated identities are separate negative tests.
- All 16 tests passed with rendering enabled. The RGB example completed seeds 0–5 using the public tools. This is a calibrated colour heuristic with no learned component. Optional graphics tests skip on the headless path.
- The final [table](results/trials.csv) uses commit `b12a86d`, code hash `d39372ea3b`. All 256 transfer attempts passed the release diagnostic, including the 64 in the losing condition. The largest reported offset was 0.32 mm. Every loss was `wrong_order` and every shortcut ended on an incomplete tray. The log audit covered 76,524 samples across 64 trials. The public archive covers 23,603 samples across 19 trials.
- A new checkout and Python 3.12 environment on macOS arm64 ran the repository's `.github/replay.py play` locally. The idle policy timed out and all 64 trials matched exactly. A second Linux x86-64 CPU replay of seeds 300–301 matched all eight trials. The contributor's tests do not constitute independent review.
- Two 1280×720 silent films show seed 300 at 20 fps. Ordinary movement runs at 5× with 1× around grasps, seating, switch activation and completion. Inspect [the scene](https://github.com/zijianzhang30/Game2Sim/tree/62af4e73f0613cf68b06f6dfa58173698d9a63b7/scene) for the station, close-up, grip and wrist.

## Scope and review

The contributor chose Rust and the use of the existing R5 benchmark. AI assisted with research, implementation, tests and evidence preparation. Human hours were not logged separately. No core-team engineering support was used. Category, sub-goal count and visual fidelity are for the maintainers to assess. No physical calibration, real-game replay or equivalence of difficulty is claimed.
