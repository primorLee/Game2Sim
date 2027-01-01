# Book orders

## Rules

The [maintainer confirmed the scope and sub-goal count](https://github.com/primorLee/Game2Sim/issues/25#issuecomment-8276535231). We chose a single arrangement because it lets us compare height, thickness and a distractor on the exact same reset. The two ordering cues come from written accounts of play. The six placements are benchmark progress, with no claim that the original game awards points for partial arrangements.

| Event | Source and original | Here | Why |
|---|---|---|---|
| Finish a book arrangement | [Chapter 1 guide](https://gamepretty.com/a-little-to-the-left-all-puzzles-guide-multiple-solutions-only/) describes height and width. [Community discussion](https://steamcommunity.com/app/1629520/discussions/0/598531396876670108/) corroborates the two cues in a daily puzzle. | Strictly monotone by long spine dimension or visible spine width, in either direction. | Two families of valid solutions. Orientation, direction and the specific edition require gameplay verification. |
| Choose objects | Exact original counts and scale unverified | Six rigid books, lengths 90–150 mm in steps of 12, widths 32–57 mm in steps of 5. Depth 30 mm. A per-scene density of 480–585 kg/m³ gives a theoretical range of 41–150 g. | Own tabletop dimensions to keep finger clearance. |
| Place | Digital position in the game | Each center within 9 mm per axis of a bay and within 1 mm of nominal height. A single book at rest on the surface with no finger contact for 150 ms. Translation ≤8 mm/s and rotation ≤0.08 rad/s. Quaternion absolute scalar or z component above 0.9997. | Reject fly-through, held credit and large tilt. Own thresholds, sampled every 10 ms. |
| Remove | Rearrangement allowed | Revoke that position on invalidation. Reusing one book must never earn duplicate credit. | Prevent six visits masquerading as six distinct books. |
| Submit | Correct pattern completes the puzzle | One automatic submission when a script returns. The cap at 60 simulated seconds is separate. | Own single-attempt evaluation and bounded idle test. |

## Kept, changed, left out

The [Chapter 1 walkthrough, level 7](https://www.trueachievements.com/game/a-little-to-the-left/walkthrough/3) independently describes increasing thickness and increasing height, the two reference scripts used here. A [separate guide](https://www.trueachievements.com/a425442/seeing-in-a-new-light-achievement) describes decreasing height. Both directions are accepted in this adaptation. Descending thickness still needs direct confirmation. The two sorting cues come from the guide. The scene, robot, targets, colors, lighting, seeds, scale, distractor and scoring are original benchmark choices. Six source centers vary ±4 mm laterally and ±6 mm in depth. Heights, thicknesses and palette ranks are permuted. The generator excludes coincident or reversed rankings between attributes. The resulting split is deliberately diagnostic. It cannot estimate how often a natural color ordering would accidentally work. Color rank means a designated dark-to-light palette index, not measured pixel luminance.

No art, stages, characters, hints, other puzzles, progression or files of the commercial game are used. There is no direct gameplay verification of all four accepted orders or the negative control. No equivalence label is claimed.

## Scoring, start, and end

After a 0.5 s settling period the six books start at the rear of the table. The front row is empty. Each unique settled target contributes one reversible sub-goal. Source-style score is binary completion. Benchmark points are 50 × current occupied bays / 6 plus 50 for success. No credit from history. Loss is an invalid submission. An idle or overlong policy ends with simulation_cap, independently of puzzle failure.

The order switch removes only the dimension check. The shortcut moves one book from bay to bay. A separate intentionally defective detector (unique off) credits any six visited bays even with one book. This is a positive control for the shortcut, outside the benchmark. Never enable it for normal scoring.

The four magenta posts, gold bands, survey camera, changing mat, randomized lighting and friction are simulation choices. Neither calibration nor the number of observations changes the score. The display uses the binary completion score. The prohibited events are duplicate_credit and held_credit. The detector requires a unique book per settled bay and no finger contact, and the game checks the final arrangement.
