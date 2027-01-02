# Bilge watch · Ridgeback + Franka Panda

A solo sailor has to leave one leak open while working elsewhere. Bailing buys time and a plank prevents further ingress. Waiting too long for either can cost the ship.

## Rules

[Xbox Wire](https://news.xbox.com/en-us/2018/03/16/sea-of-thieves-controls-feature-xbox-one-windows-10/) describes repairing damage and bailing to avoid sinking. The [Xbox New Player Guide, version 1.0, page 14](https://news.xbox.com/en-us/wp-content/uploads/sites/2/2020/06/Sea_of_Thieves_Player_Guide-1.pdf#page=14) also identifies wooden planks as the repair tool. We have no timed captures from the original game. All dimensions, coefficients, rates, thresholds and the clock below are design choices for an original repair exercise.

| Rule | Trigger | Effect and reason for the adaptation |
|---|---|---|
| `inflow` | Advance a physics step with open holes | Add each open rate times the step. A total rate of 0.540 units/s and 6 spare units give 11.11 s to act. Turning this rule off changes only the increment |
| Sinking | The new level reaches 36 | Terminate immediately, even if a ball or a board would score on this step. This preserves the consequence of a full hull |
| Repair | Travel reaches 55 mm and stays there or deeper for 240 ms, with a qualifying push | Close that leak only. Apply a retaining force. Travel falling below 48 mm afterward ends play. The dwell and hysteresis reject taps and chatter |
| Fill | The current nine ball centres lie inside the upright pail for 80 ms | Arm that load. The three upper drawers open one at a time after release. All 36 balls exist from reset |
| Tip | Reach 60° on a loaded rocker, with a qualifying push | Enable catch detection. Turning the rocker alone removes no water |
| Discharge | A ball from this load stays inside the outboard box for 120 ms | Subtract one unit once per identity, capped at the water left. A future leak cannot use up stored credit |
| Release | Retreat at least 205 mm from peak root x since triggering, get behind the service line and break contact with the active fixture for 120 ms | Require x ≤ station x − 0.775 m and the pail within 4° of upright for a tip. Complete the stroke and free the next load. A tip with no receipts fails |
| `both_patches` | Check completion after release | Require both boards sealed, level ≤ 8 and no pending release for 200 ms. Waiving the two-board test is a separate shortcut probe. Eight units keep the faster three-load route viable on some decks |
| Bell | 64 s of simulated time | Stop incomplete work. [Calibration](results/build.csv) on separate layouts gave a slowest reference finish of 59.024 s across the three machines. We kept the proposed common budget and its 4.976 s margin |

**Qualifying push.** A board needs 24 mm and a bucket 18° of signed hand-driven progress. Both also need 18 ms of accumulated hand contact and 0.04 N·s of summed impulse magnitudes. A measured hand impulse above 0.000001 N·s opens a 4 ms response window. Overlaps count once and backward travel subtracts. Contact time and impulse include only actual hits. [Per-stroke data](results/actions.csv) include the narrower same-tick measurement. The window allows a link to move away from the hand after a contact impulse.

The hand and finger links qualify. The arm presses with a closed or nearly closed gripper. Holding an object is unnecessary. Other body contact on a fixture above 0.05 N·s accumulated since its last release ends the run. The [detector](env/trial.py) reads [contact reports](env/rack.py), mechanism coordinates and ball centres independently of the plan.

## Dynamics and limits

All three robots use [the same fixtures](env/course.py) in Isaac Sim 4.5.0 with CPU PhysX TGS, gravity 9.81 m/s², a 2 ms step and 20 ms commands. The [1 ms checks](results/dynamics.csv) leave the command rate and time thresholds fixed. The values here describe the benchmark. We have no physical sloop measurements.

| Part | Settings | Reason and limit |
|---|---|---|
| Two planks | Each 0.76 kg, 47 × 625 × 227 mm, free travel 126 mm. Return stiffness 88–110 N/m, damping 8 N·s/m | Spread hand load across a guide and give taps a way to fail. After the latch engages, a 300 N/m detent pushes towards 140 mm, capped at 17 N. It can lose the latch |
| Bucket | 0.44 kg rocker, 103° hard stop, return stiffness 0.540–0.615 N·m/rad, damping 0.183 N·m·s/rad | The robot must overcome the return force. A lip and two cylindrical pegs transfer contact |
| Reload | Three 0.145 kg drawers, travel 166 mm, damping 4 N·s/m. A released drawer receives up to 9 N towards 174 mm | A physical opening releases the next nine balls. The [local drives](env/rack.py) never apply task forces to the robot |
| Load | 36 rigid spheres, each 12 g and 19 mm radius. Static and kinetic friction 0.20 and 0.16, restitution 0.015 | Make a spill observable. The count sets the change in recorded water. There is no hydrodynamic force |
| Return-load probes | Multiply both plank spring constants and the bucket spring constant by 0.70 or 1.30. Keep mass, damping, controller and scoring fixed | A coupled sensitivity check. It cannot separate the two changes. Standard loads alone enter the formal table |
| Ridgeback | 185.838 kg chassis proxy, four driven contact hubs, 75.9 mm wheel radius and 11.5 N·m torque limit per hub | The rolling contact model retains wheel reaction torque and slip. It omits the small impacts of separate Mecanum rollers |

A commanded visit has no direct effect on the score. There is no grasp constraint between hand and fixture. The spring, latch and drawer forces act on their own links. The [coverage check](results/surface.json) samples 1,200 rays on each of four working surfaces. The largest gap to a visible face is under 0.36 mm. Raised trim can stick out about 3 mm. This check does not cover moving edges or the decorative hull. The scenery outside the supported operating region does not model ship motion.

## Kept, changed, left out

The comparison covers one solo damage-control episode on a sloop, from finding open breaches to getting the flooding under control or losing the hull. No named campaign level is claimed.

| In the game | Status | In this exercise |
|---|---|---|
| A solo sailor handles the emergency | Kept | One mobile robot works alone |
| Open hull breaches admit water | Kept | Two open inlets accumulate continuously |
| A hull that fills sinks | Kept | The upper line ends play immediately |
| A plank closes an individual breach | Kept | Each board stops just its own inlet |
| Patching alone leaves accumulated water | Kept | Only retained discharges decrease the level |
| Repeated bucket loads take water out | Kept | Each outboard load contributes separately |
| Water can keep coming in during a bail | Kept | Motion, pouring and release all take time |
| The sailor can alternate the two jobs | Kept | Any service order is allowed |
| Below-deck space and access to the side | Changed | A single aisle separates the two leaks and an outboard chute so all three bodies can navigate |
| Reading flooding from the hold | Changed | A calibrated column and two inlet dials expose exactly the variables needed for the choice |
| Equipping and applying a loose plank | Changed | Spring-guided planks put both hands and grippers to work on the same hardware |
| Scooping, carrying and throwing water | Changed | Push a hinged pail. Rigid loads make a spill observable without a fluid model |
| Keeping the ship afloat | Changed | We end the exercise at two secure patches and a low level, with a 64 s cap for comparison |
| Restocking wood and equipment | Left out | Fixtures are provisioned before reset |
| Steering, sails, wind and waves | Left out | The hold is level and stationary |
| Incoming attacks and other ship damage | Left out | The encounter begins after the hit. No further impact can obscure the effect of job order |

Eight kept, five changed, three left out. The review rubric weights a change by one half, giving 10.5/16 (65.6%) on this list. The selection of the episode and its boundaries is ours.

## Scoring, start, and end

- **Start.** The robot faces the near board. Both holes are open, the level is 30, the lower bucket is loaded and the other three loads are held above it. The rates sum to 0.540 units/s. Adjacent even and odd seeds exchange the rates only.
- **Game outcome.** The source game has no numerical repair score in the cited material. `source_score` encodes survival of this exercise as 1 and any other outcome as 0. A timeout is a benchmark failure even if the hull still floats.
- **Benchmark.** The displayed score is `20 × sealed + floor(40 × caught / 36)` until rescue, which earns 100. The maximum partial score is 80. Partial credit remains on failure. A caught ball scores even when removal clips at zero. The reference order, number of jobs and number of loads are never checked by the judge.
- **Termination.** In a tick the rim check precedes work, release and rescue. Rescue takes precedence over the bell. Physical failures include a lost patch, empty discharge, illegal body strike, fall or leaving the operating area. At 50 Hz a root below 0.04 m, an upright-axis cosine below 0.82, x outside [−1.28, 1.48] m or a lateral distance over 2.31 m from the pail stops play. If a custom script returns while unfinished it gets `stopped`. A timeout alone has `timed_out=true`.

On seed 40000 the [reference](results/traces/win-40000-0.jsonl) finished at 56.576 s with 5.70824 units. [Reversing the decision](results/traces/lose-40000-0.jsonl) sank the ship at 11.602 s. [Removing inflow](results/traces/lose_rule_off-40000-0.jsonl) let that order finish in 49.336 s. [The shortcut](results/traces/shortcut-40000-0.jsonl) bailed enough water but left a breach open.
