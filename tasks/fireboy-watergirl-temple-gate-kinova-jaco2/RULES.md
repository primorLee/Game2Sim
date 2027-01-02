# Temple Gate rulebook · Kinova Jaco2

Both robots start with empty hands. To leave together they must deliver
three rubies and three sapphires. The first pair must travel past a gate
whose two spring switches are several metres apart. Either robot can press
either switch. Which one should wait, and for how long?

## Rules

The [Forest Temple guide](https://www.assets.fireboynwatergirl.com/?id=1&p=game)
describes momentary buttons, persistent levers, movable blocks, paired doors
and time-based ranking. [Gameplay](https://en.wikipedia.org/wiki/Fireboy_and_Watergirl#Gameplay)
describes the two roles, incompatible liquids and colour-specific diamonds.
[Coolmath Games](https://www.coolmathgames.com/0-fireboy-and-water-girl-in-the-forest-temple)
describes the cooperative puzzle. [Proposal 31](https://github.com/primorLee/Game2Sim/issues/31)
specifies the robotic interpretation. These are qualitative sources. All SI
quantities below are benchmark choices or simulation measurements.

### Six chambers

The [survey](env/layout.py) and the film map use the same geometry. Rooms
2 and 3 connect the two sides of the first divider in parallel. The two
wings in room 4 each have a single guarded entrance.

| Room | What the team must do |
|---|---|
| 1 · Entry Sluiceway | Leave separate docks. Fire can drive over the lava grate and Water over the flooded grate. Pick up Ruby 1 and Sapphire 1 on the far banks. |
| 2 · Gate A Handover Vestibule | Keep the outside plate loaded while the partner crosses with its crystal and loads the inside plate. Exchange roles. Carry the first pair to the numbered trays in the gallery beyond A. |
| 3 · Toxic Sump Bypass | This shorter passage around Gate A is open. The green sump covers the passage from wall to wall and kills either robot. |
| 4 · Lever Gallery & Elemental Wings | Sweep the iron lever to open B. Cross the appropriate lava or water grate into each alcove. Carry the second pair back across the grates to the gallery basins. Return for the third pair. |
| 5 · Counterweight Ramp & Ballast Vault | Push the 7 kg crate along the stone lane onto the sprung scale. One robot can fetch its third crystal while the other pushes. Both carry the last pair through C. |
| 6 · Twin Airlock Sanctuary | Lower Ruby 3 and Sapphire 3 into the final reliquaries. Keep the ballast in place and drive into the matching airlocks together. |

### What counts as a deposit

Each 0.35 kg crystal starts on its own 805 mm plinth. Its 50 mm waist fits
between three rubber pads on the Kinova hand. Each destination is a different rigid tray
with a 725 mm high bed, 368 mm clear opening and 52 mm raised rim. Colour
**and number** must match. The [detectors](env/detectors.py) sample the
following sequence every 5 ms (2.5 ms in the fine-step checks).

1. **Lift.** The foot must clear its plinth by at least 80 mm while all three
   pads of the same hand each exert more than 0.10 N for 0.30 s. A wrong
   hand fails at the first high sample with three contacts. A lift earns no points.
2. **Carry and release.** Maintain contact with all three pads until the entire
   waist fits inside the correct tray and the foot is within 40 mm of
   its bed. Loss of contact earlier clears the carrier. To try again,
   establish another qualifying lift. A toss, a return to the plinth or
   a release over a different tray cannot score.
3. **Settle.** For 0.25 s continuously, the matching bed must carry at
   least 2.80 N and all six finger contacts must be below 0.10 N. The
   foot must be within 2.5 mm of bed height. In plan view the centre
   must be less than `184 − 50/√2` mm from the bed centre along each
   axis, allowing for the waist at any yaw. Linear speed must be below
   25 mm/s, angular speed below 0.30 rad/s and the crystal's up vector
   must have vertical component above 0.995.

The [rest test](env/detect.py) remains active. Disturbing a scored
crystal removes its point and milestone. The crystal can settle again.
Removing it from the release region requires a new carry. All six remain
physical bodies throughout the run.

### Switchable consequences

The [rule engine](env/rules.py) consumes measured events independently
of the policy. `NUMBERS` records each source value where known, the
benchmark value, unit and rationale. Turning a rule off changes its
consequence while preserving physical geometry and available actions.

| Rule | With the rule on | With this rule off | Measurement and basis |
|---|---|---|---|
| `button_requires_hold` | Gate A rises while either switch is down and lowers when both unload. | The first outer press sets a permanent latch. The inside switch alone stays momentary. | Guide and proposal. 35 N at 28 mm stroke with a 1,250 N/m spring. Stroke stops at 30 mm. Closing takes about 0.70 s. |
| `goo_fatal` | Sump contact ends the round with `goo_contact`. | Record entry and continue. | Gameplay. Either base footprint touching the green channel is sufficient. |
| `elemental_hazards` | Fire in water causes `short_circuit`. Water in lava causes `overheat`. | Either robot can cross either element. | Gameplay. Test the 0.25 m radius base against entry and wing grates. |
| `lever_latches` | Hold the hinge over centre and keep Gate B raised. | B follows the live hinge angle. | Guide. The measured pivot-to-roller angle must reach +45° from −45°. |
| `crate_holds_plate` | Require the settled crate to hold Gate C open. Removing the load revokes the milestone and closes C. | Accept any sustained qualifying scale load. | Movable blocks and proposal. Both modes require ≥65 N from the 2,450 N/m spring for 0.25 s. Normally the scale must also receive >65 N from the crate with centre offset <145 mm and speed <40 mm/s. Nominal weight is 68.67 N. |
| `gem_matching_role` | Only Fire may lift ruby and only Water may lift sapphire. | Permit either hand on any colour. | Gameplay and proposal. The lift, carry, release and rest tests above still apply. |
| `gate_unwedged` | A closing gate stalled above 18 mm for longer than 0.85 s after the lower command triggers `gate_wedged`. | Omit this disqualification. | Integrity check. The allowance is 0.15 s beyond nominal closing time. Solid gates remain enabled. |
| `walls_solid` | A base, crystal or crate origin outside the shell, below −90 mm or in a solid divider below 2.36 m triggers `through_a_wall`. | Omit this disqualification. | Integrity check. Collision shapes remain enabled. |
| `deadline` | End at 329.22 s with `timed_out`, including a tie. | Omit the task deadline. | Separate build calibration below. A diagnostic safety ceiling remains at three times the limit. |

## Kept, changed, left out

The table counts **10 lines** of game mechanics (**3 kept, 3 changed, 4 left out**).
The robot comparison uses the same **6 chambers** in the same **24.8 × 11.6 × 3.8 m**
shell as [the first model](../fireboy-watergirl-temple-gate/RULES.md).
No passage, switch, object, asset placement or scoring threshold moved.

| Decision | Count | Interpretation |
|---|---|---|
| Kept | 2 roles | Fire and Water have fixed elemental permissions. |
| Kept | 2 exits | Both airlocks must be occupied simultaneously. |
| Kept | 2 momentary switches and 1 latching lever | Gate A follows the two spring decks. Gate B follows the hinged roller. |
| Changed | 5 hazard regions | Two lava grates, two flooded grates and one toxic sump support the wheels. Footprint overlap triggers the hazard. |
| Changed | 6 diamonds and 6 basins | Three rubies and three sapphires must travel as physical loads to numbered destinations. |
| Changed | 1 block and 1 scale | Push a 7 kg crate up a shallow approach. Its continuing weight holds Gate C open. |
| Left out | 0 jumps | The wheeled platforms stay on the floor. |
| Left out | 0 moving platforms | Actuated gates move independently of the robots. |
| Left out | 0 additional levels | The six chambers form a single connected level. |
| Left out | 0 rank letters | Report elapsed seconds, game points and milestones. |

The two J2N7S300s replace both arms and both hands together. The same
0.50 m mobile bases and 0.30 m columns drive the same route. One grasp
now needs three simultaneous distal contacts. Either hand touching a
specimen still prevents deposit credit. The [clock](#scoring-start-and-end)
is the only benchmark time adjustment.

## Scoring, start, and end

After 0.50 s of passive settling the clock starts at zero. Both hands
are empty, gates closed, crystals on plinths and crate off the scale. The
team drives, presses and holds, pulls a lever and pushes a crate.
It also grasps and places each crystal. `source_score` is a proposal proxy worth
one point per resting crystal and two for finishing together (0–8).
`benchmark_score` is `100 × milestones / 13`, rounded to six decimals.
The following groups can overlap in time.

| Milestones | Credit |
|---|---|
| 1–2 | The first press of each distinct Gate A deck. Repeated presses add nothing. |
| 3–4 | One forward crossing of Gate A per robot under an active raise command. |
| 5–10 | One settled deposit per specimen, subject to continued physical support. |
| 11 | Pass the lever threshold. |
| 12 | Hold the ballast load on the scale. |
| 13 | Complete the joint finish. |

A crossing must pass through the actual A opening and clear the far
jamb by a chassis radius. The log records the live switches at each
crossing. When `goo_fatal` is off, skipping both switches and both
crossings permits completion for 8 source points and 9/13 milestones.

Once **all six** deposits are valid, both base disks must stay entirely
within their respective 0.98 × 1.18 m exit rectangles for 0.50 s together.
Each qualifying physics interval counts once. Losing either exit or a
deposit resets the joint timer. Death and disqualification freeze the
current score. Timeouts are recorded separately.

### Uniform time factor

The source has no fixed countdown for this level. The **uniform benchmark
clock factor is 1.0974×** relative to the first model's 300 s allowance.
The same factor applies to the unscored diagnostic ceiling (900 → 987.66 s).
With the deadline disabled on [build seeds 20–35](results/build.csv),
the slowest of 16 successes was seed 31 at 219.48 s. The
[calibrator](env/calibrate_time.py) sets **1.5 × 219.48 = 329.22 s**
without rounding to a five-second increment. Seeds 0–15 and 100–103
play no part in that calculation.

Physical time stays at **1.000×** across the scene. The hinge, gate,
springs, 0.30 s lift, 0.25 s settle and 0.50 s finish use the same
seconds and thresholds on every layout. The new drives determine
motion durations. Playback speed labels only affect the films.

## Other characters

None. The two Jaco2 units have independent drives and constant roles.

## What the player cannot do

The [prohibited events](task.json) are `through_a_wall`, `gate_wedged`
and `wrong_element_gem`. A wrong-colour lift is prohibited even after
that crystal has scored. Ordinary hazard deaths and running out of time
are game losses. A policy cannot set poses, rewrite the clock or command
facility drives through the action interface.

## Plans

| Plan | Decision | Observable test |
|---|---|---|
| `cooperate_and_hold` | Keep the first robot on the outer switch until its partner reaches the return switch. | Each robot crosses under a different live plate load. |
| `rush_without_holding` | Begin the same departure as the partner sets off. | A closes before passage. Repeat with only `button_requires_hold` off. |
| `cross_goo_bypass` | Carry the same loads along the open sump passage. | Death on contact. With only `goo_fatal` off, compare time against the matched win. |
| `nothing` | Issue no movement. | The clock reaches the limit with zero score. |

The two handover plans share [one route and one set of skills](policies/plans.py).
The holder's departure is the sole timing decision. The [trial table](results/trials.csv)
and [additional controls](results/counterfactuals.csv) are simulation results.

## Not found, or sources disagree

No source establishes a conversion from game coordinates or ranking to
metres, seconds, forces or an eight-point scale. Masses, friction,
thresholds, role protections, deadline and scores belong to this task.
No manufacturer's heat or immersion certification is implied.
