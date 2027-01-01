# Temple Gate rulebook

Two operators have different permissions and a common finish. Both can load
a spring switch. The first operator to leave one unattended can strand the
team on the wrong side of a closing portcullis. The comparison asks whether
a controller can keep an opening available for **its partner**.

## Rules

The [Forest Temple guide](https://www.assets.fireboynwatergirl.com/?id=1&p=game)
describes momentary buttons, persistent levers, movable blocks, paired doors
and time-based ranking. [Gameplay](https://en.wikipedia.org/wiki/Fireboy_and_Watergirl#Gameplay)
describes the two roles, incompatible liquids and colour-specific diamonds.
[Coolmath Games](https://www.coolmathgames.com/0-fireboy-and-water-girl-in-the-forest-temple)
describes the cooperative puzzle. [Proposal 31](https://github.com/primorLee/Game2Sim/issues/31)
specifies the robotic interpretation. These are qualitative sources. All SI
quantities below are benchmark choices or simulation measurements.

The [rule engine](env/rules.py) accepts measurements from the
[200 Hz detectors](env/detectors.py). It never selects a plan. Each entry of
`NUMBERS` gives the known source value (null where none is known), task value,
unit and provenance. Each switch removes one consequence, keeping the rest
of the scene, controllers and physics fixed.

| Rule | Measurement | Consequence with the rule on | With this rule off | Basis and threshold |
|---|---|---|---|---|
| `button_requires_hold` | Either Gate A deck reaches the load threshold | Raise the gate while at least one deck is down. Lower when both unload. | The first outer press also sets a persistent latch. The inner switch alone stays momentary. | Guide and proposal. 35 N inferred from 28 mm travel at 1,250 N/m. The 30 mm stop limits travel. Closing takes about 0.70 s. |
| `goo_fatal` | Either base footprint touches the sump | End immediately with `goo_contact`. | Report the entry and keep moving. | Gameplay. No surviving duration and no elemental immunity. |
| `elemental_hazards` | A footprint intersects a thermal or flooded grate | Fire tolerates lava and fails in water with `short_circuit`. Water tolerates water and fails in lava with `overheat`. | Both bases may traverse both grates. | Gameplay, applied to a 0.25 m radius disk. No thermal or fluid integration. |
| `lever_latches` | Measured pivot-to-handle angle reaches +45° from a −45° reset | Raise the middle gate and engage a physical holding drive on the hinge. | The gate follows the current angle. | Guide. Chosen angle gives a 90° working stroke and a clear detent. |
| `crate_holds_plate` | Final deck loaded for 0.25 s with >1 N crate contact, centre offset <0.145 m and planar speed <0.04 m/s | Latch Gate B for the rest of the episode. | Any sustained 35 N deck load suffices. | Movable blocks in the guide. The proposal uses a plate as the destination. A 7 kg crate distinguishes sustained ballast from a 0.35 kg specimen. |
| `gem_matching_role` | Both pads of one hand each exert >0.1 N while a specimen base clears its plinth by at least 0.08 m | The wrong role loses at the height threshold. The matching role earns one collection after 0.30 s continuously aloft. | Either hand may collect either colour under the same height, contact and time test. | Gameplay and proposal. Opposed contact rejects a knock or bounce. A break resets dwell. |
| `gate_unwedged` | A lowering gate remains over 18 mm above its closed position after 0.85 s without a new raise command | Disqualify for `gate_wedged`. | Omit this disqualification. | Benchmark integrity. Allow 0.15 s beyond the nominal closing time. The gate is a solid driven body in both cases. |
| `walls_solid` | A base, crystal or crate origin leaves the room, drops below −0.09 m or enters the solid portion of a divider below 2.36 m | Disqualify for `through_a_wall`. | Omit this disqualification. | Benchmark integrity. The physical colliders remain present. |
| `deadline` | The simulation clock reaches 125 s | End with `timed_out`. The deadline wins a tie with another event. | Omit the benchmark deadline. | Added for the benchmark. A separate runner ceiling of three times this limit prevents a stuck diagnostic process from running forever. |

## Kept, changed, left out

| Mechanic | Decision | Interpretation |
|---|---|---|
| Fixed roles and simultaneous arrival | Kept | One team policy drives two independent bases. No role transfer. |
| Buttons, levers, moving obstacles | Kept | Plate stroke, hinge rotation and gate height are measured separately. A command to open does not move the base across a door. |
| Elemental liquid and lethal common route | Changed | Floor recesses are crossed on load-bearing grates. Entry is tested against the horizontal footprint. |
| Diamonds | Changed | A specimen remains a free rigid body after it scores. The plan puts it back on its plinth. Each identity counts once. All four are required. |
| Movable block | Changed | The base pushes an iron-bound crate onto a weighbridge. The settled load releases a permanent latch. |
| Platforms, jumping, multiple levels and rank letters | Left out | The experiment isolates planar navigation, contact and mutual gate access. |

## Scoring, start, and end

The game tracks completion, time and diamonds. This task reports a **proposal
proxy** in `source_score`, one point per distinct specimen plus two for the
joint finish (0–6). It does not reproduce an official rank formula. The
benchmark awards 12.5 points for each of eight milestones.

| # | Credit |
|---|---|
| 1–2 | Collect the first red and first blue specimens, one milestone each. |
| 3–4 | Each distinct robot clears the actual Gate A opening in the forward direction while the open command is active. |
| 5 | Drive the lever past its over-centre angle. |
| 6–7 | Collect the second red and second blue specimens. |
| 8 | Latch the ballast plate **and** finish at the matching exits. |

A Gate A crossing requires entry through the doorway and clearance of its
far jamb by one chassis radius. The log records which decks were loaded at
each crossing. This also scores passage through the ablated latched gate.
A legal bypass with `goo_fatal` disabled can complete for 6 source points and
75 benchmark points. It skips two crossings. Neither score grants access
through a closed gate.

Each episode starts after 0.50 s of passive settling. Doors are closed,
specimens are on their plinths, the crate is off the plate, and all scores
are zero. After all four collections, both footprints must stay entirely
within their own 0.98 × 1.18 m exit rectangles for 0.50 s continuously.
Each qualifying 5 ms interval counts once. Losing either exit restarts the
joint timer. Death and disqualification freeze the accrued score. A timeout
is recorded separately from those losses.

The [build split](results/build.csv) used seeds 20–35 with the deadline
disabled. The slowest of 16 successes took 82.155 s. Rounding
1.5 × 82.155 = 123.2325 s upward to a multiple of five gives 125 s.
The 16 comparison seeds and the four additional test seeds did not set it.

## Other characters

None. The two Panda units have separate drives and constant roles.

## What the player cannot do

The three prohibited events in [task.json](task.json) are
`through_a_wall`, `gate_wedged` and `wrong_element_gem`. The last one fires on
a wrong-colour lift even if that specimen was already counted. Ordinary
hazard deaths and running out of time are losses under the game rules.
Neither is a physics exploit. A resolver may not set poses, rewrite the
clock or command facility drives through the policy interface.

## Plans

| Plan | Decision | Observable test |
|---|---|---|
| `cooperate_and_hold` | Load the outer switch until the partner reaches the return switch. | Two separate crossings, then lever, collection, ballast and a joint finish. |
| `rush_without_holding` | Immediately leave the outer switch after pressing it. | The gate closes before passage. Repeat the identical plan with only `button_requires_hold` off. |
| `cross_goo_bypass` | Use the open sump passage and skip Gate A. | Death on contact. Repeat with only `goo_fatal` off and compare time against the matched win. |
| `nothing` | Issue no movement. | The clock runs to the limit at zero score. |

The [trial table](results/trials.csv) and [additional controls](results/counterfactuals.csv)
are simulation results. No commercial-game rounds were played.

## Not found, or sources disagree

No source establishes a conversion from the game's coordinates or ranking
to metres, seconds, forces or a six-point score. The chosen object masses,
friction, switch thresholds, role protections, deadline and scoring belong to
this robotic task. Neither Panda is asserted to carry a manufacturer's heat
or immersion certification.
