# Complete authored Normal Order: game rules and embodied mechanics

The level is a single complete small regular engine-repair order in the
Car Mechanic Simulator 2021 game mode. It begins before accepting an
offer and ends only on successful Finish Order, with credits paid once.
It is not an exact reproduced source-game seed, a named licensed car,
the first Story Order, or the full commercial game. Real source game
features and the scope comparison are in SOURCE-COMPARISON.md.

## Rules

### Start, native actions, and terminal state

- The JOB terminal starts with a live offer from the Engine repair
  category, initial balance 100 credits, and the part not yet discovered.
  The physical offer expires at 30 simulated seconds if not accepted.
  The full round has an absolute authored 420 s simulated deadline
  measured from reset; it is not an original game time limit.
- Physically depress the spring-loaded, captive JOB cap to accept.
  Open the actual native hinged bonnet and pull two retained
  prismatic slides to mechanically release the housing cover. The
  native hold-open support engages on sustained true bilateral handle
  contact. The lid/housing retaining constraint is not a gripper weld.
- Remove and park the cover, inspect the exposed and supported old
  filter via actual native wrist-camera ray intersection, and remove it
  to the discarded-parts tray. This reveals the Air Filter and its
  measured game condition (12%) in the current order state.
- Install a physically supported qualifying spare from existing
  inventory: 92% and 48% options are drawn into opposite seeded stock
  positions. The authored order minimum is 80%. Park/discard/install
  milestones depend on real support, contact, pose and settling.
- Restore the lid, reseat both slides physically, and press the
  separate captive PROP spring cap to release the actual bonnet support.
  Passive counterbalanced movement closes the bonnet; measured closure
  position and low rate are independently required.
- Finish by pressing JOB again. Actual accepted order, successful
  inspection, unique installed filter, removed worn element, rebuilt
  and locked housing, and actually closed service bonnet are mandatory.
  The source result is 1 only for valid completion, otherwise 0.
  Completion pays exactly 120 authored credits once (220 total).
  Repeating action/submit cannot create more score or payout.

Native mechanic caps: hood revolute range 0–2.02rad; retainers prismatic
travel 0–38mm. Their bounded passive springs/counterbalance, elastomer
stop compliance, and solver rate/position tolerances are independently
audited, not changed by scoring. The two actual captive switch URDFs
have travel −22 to +2mm, spring motor force cap2.2N, native rate cap
0.35m/s and 2mm solver stop-compliance audit tolerance. Their physical
actuation requires measured depression and consecutive native contact.
Model-specific joint rates/torque limits are documented in NATIVE-ROBOT
or native model source. These are authored fixture parameters, not
production vehicle or real service-safety certification.

## Scoring, start, and end

### Source score and thirteen benchmark subgoals

The source score is the actual binary order outcome. Separate benchmark
score equals 100 times the number of unique credited milestones divided
by 13. The thirteen goals are: order accepted; hood opened; left/right
retainers unlocked; lid parked; filter examined; worn filter removed;
spare installed; lid installed; left/right retainers locked; bonnet
closed after service; order complete. Each is credited once.

Opening a real hinge, pulling real guided retainers, and pressing
separate spring controls are three qualifying independent action
kinds; grasping and placing are not counted. Closing/reseating and
repeated pressing are not inflated into additional action kinds.

## Causal controls

The winning and losing plans use the exact same physical service skills
and source scene, choosing just the opposite stock condition. The wrong
stock must remain physically repaired but fails Finish Order on the
80% minimum, awarding no source completion or credits (12/13 milestones).
Turning off only `job_minimum` permits that otherwise completed wrong
order. The shortcut accepts but cannot complete an untouched assembly
(1/13). Supplemental native noop/hover, repeated JOB, attempted locked-lid
lift, incomplete repair with/without minimum and repeat payout remain
independent controls. An incomplete assembly may not pass when only
the minimum is off. No scorer field, time, native pose or other state is
set by a public player. All geometry and game rules match across models;
model-specific motion/kinematic safety adaptations retain the same
physical and score constraints.

## Kept, changed, left out

| Game-mode feature | Status | Current embodied implementation |
|---|---|---|
| A regular service offer is available before acceptance | Kept | Actual JOB terminal begins in Offered state |
| Regular offer expires if not accepted | Kept | Authored 30 s finite offer expiration; exact original source timing not asserted |
| Player selects/accepts offer | Changed | Physical terminal spring press with sustained native contact instead of phone GUI |
| Service car/workbay | Changed | Original partially modeled vehicle, already positioned at workbay rather than complete car transport |
| Engine-related repair category | Kept | One authored normal order in engine category |
| An unknown faulty component appears in the Car Status list | Kept | “Part not discovered” until actual native inspection |
| Examination identifies worn part and durability | Changed | Native wrist camera current exposed part ray; recorded physical condition not guessed |
| Open bonnet for engine access | Kept | Physical native hinge |
| Remove obstructing fasteners/cover first | Kept | Two native retainer slides and actual supported cover dependency |
| Access worn air filter | Kept | Physically remove and set aside worn filter |
| Inventory with part conditions | Kept | Original seeded stock parts and visible percentages |
| New stock purchase / shop UI | Missing | Existing eligible stock is already available; a purchase is unnecessary for this order |
| Install compliant replacement with minimum durability | Kept | Actual seated filter and source-derived minimum requirement |
| Restore parts removed during service | Kept | Native lid, both retainers, and closing bonnet required |
| Finish order only once repair list satisfied | Changed | Actual physical JOB terminal validation instead of radial menu |
| Source credits on completion, no pay if unfinished | Kept | Credits awarded once on native qualified finish; authored amount not an exact game payout |
| Source game XP and broader garage progression | Missing | Credits/terminal outcome reproduced, XP and subsequent order browsing omitted |

11 kept, 4 changed, 2 left out (weighted 13/17 = 76.5%). Full source URLs and actual native whole-order boundary table in SOURCE-COMPARISON.md.
