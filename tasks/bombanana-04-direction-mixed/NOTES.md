# Implementation and work log

## Who can see and act

| Port | Images and status available | Output |
|---|---|---|
| A, operator | Wrist image converted to masked monochrome edges. Wrist images register the closed case. Six mechanical pin positions are sampled by touch. The cell itself is masked in role images after opening. A sees a ten-segment maintenance gauge, progress, strikes and clock. | Starts the hinge, probes, changes detents, returns the rising handle and presses keys. Reports dot values, receipt or a repeat request to C. Receives a layout, slot and commands from B. |
| B, observer | Color panel, the teammate's wrist and two visible equipment warnings. The six dots are suppressed. The standard teams use a calibrated work-cell camera and wrist camera. Stretch uses the same pan/tilt head camera at two different positions. No incoming speech. | Reports the insert and slot to A, cap color or lamp to C, echoes the decoded gesture to C and sends a confirmed command to A. B can bat a loose ball to clear each disruption. |
| C, reader | Printed handout in a calibrated lectern camera when the reading pose is reached, with short messages from A and B. This is an external scanner, not a simulated eye tracker. | Turns or reaches toward the chart, signals with a luminous cuff, then returns to neutral. C has no outgoing message route. |

The shared clock, strike count, stage counters and completion state are public. The standard script uses a calibrated nominal tool and fixture geometry, a low-level motor controller and a central turn scheduler. It is a deterministic reference controller. It does not implement free-form language or independently trained vision policies. For a new model, send only the role observation from `env.control.JointSession.observe` or `env.interface.ports` to that role. A call with `images=False` still returns proprioception, permitted messages and public status. The full seed, poses, traces and unrestricted spectator camera contain private data. Python callbacks provide an integration boundary, not a secure execution sandbox.

## Registration and control

A starts each trial with the nominal mount coordinates. With the case closed, a coarse handle match from A's own masked camera estimates an XY correction for the end effector. The controller moves its real joints, checks the rim from the new position and updates its estimated coordinate frame. The two references were acquired at the nominal closed case. A [49-position commissioning grid](../bombanana-04-direction/results/self-check/observations/commissioning.csv) was used for coarse calibration on the nominal Panda. The same gains are used on the other operators. Displacements are discretized to the commissioning jig's millimetre grid. The test suite also uses a separate sub-millimetre refit. There is no ground-truth pose correction or free-joint manipulation.

The high-level driver knows the dimensions of the fixture, uses preprogrammed vertical tool paths and a turn scheduler. It remains a calibrated scripted benchmark. It makes no claim about arbitrary furniture, natural language, real force limits or hardware deployment. The actual wall-clock speed of rendering is independent of the game clock.

## How one exchange works

1. B inspects the four neutral caps, selects the insert pattern that matches exactly four distinct colors, and tells A where to find the rising slider. B names a slot to A and that cap's color to C. The reference policy switches to directions after four correct settings. The scoring code also accepts valid directions earlier, as the held-key probe demonstrates.
2. For a direction, A probes six positions in a neighbouring snake path. Each binary reading comes from the median of five sensor samples. An inconsistent pattern is rejected. A reports a number to C then clears the view. B finds the active lamp color using RGB patch votes and reports that color to C.
3. C reads the printed chart again. The reader uses color-header checks and arrow-template correlation. The active camera must be unobscured. The humanoid can move its hand away and resample. Missing inputs elicit a wave.
4. B observes C in 480 by 480 RGB frames every 100 ms. The detector measures the median location of a saturated cuff and looks for a stable displacement plus a neutral return. A sustained stroke gives a direction. Two opposite holds ask for a repeat. Two short upward strokes separated by a return confirm the echo. The intervening arc can dip below the two holds. B never receives the intended token from C.
5. B echoes its reading. After a rejection with a clear channel, a horizontal mismatch can prompt a frame reversal. B sends the command and A acknowledges receipt. The mailbox is cleared on a new attempt. The route table forbids a C transmission or a B inbox. A lost clue cannot be borrowed from the previous epoch.
6. An independent service controller can interrupt A's free time while B or C is active. It returns the physical slider when the visible gauge reaches five segments. A finishes a queued return before starting a conflicting motion. An available arm, a heard message or a gesture earns no points by itself.

A and B have a restricted vocabulary. There is no speech synthesis in the policies or official films. The scheduler knows when a gesture window and a physical skill start and finish. That timing, the registration targets, equipment warnings and hand-crafted vision algorithms simplify the problem. Inputs can be replaced with an external policy without changing the physical success detectors.

## Contact and timing

- The simulated time step is 2.5 ms with an implicit-fast integrator. Each controller update spans four physics steps. Reference trajectories use fifth-order timing. Fixed manipulators use bounded joint servos and vertical-tool inverse kinematics. The duration is increased if the fastest sampled joint would exceed its configured command limit. Those are planned rates, not hardware verification.
- The assisted hinge only receives opening torque after the tab moves. The rising handle is a driven prismatic joint, with no assignment of its position during play. The pads and side plates are springs. Each practice ball has its own free joint. A hit needs a robot-to-ball contact, then a ball-to-plate contact and plate motion. The hand does not weld, carry by constraint or teleport a prop.
- Contact-role memory on the caps and pads expires after 85 ms. The detector latches a stroke until physical release. The controls, balls, tabletop, mounting hardware used in contacts, collision proxies, chassis and riser are physical. Decorative wiring, labels, curtains, light housings, scenery, room surfaces, glass, role signs, fruit, optical bands and most furniture are visual trim. The equipment plates and the device bases have separate contact geometry. Vision uses more geometric detail than collision. The van itself is stationary.
- Panda is bolted to the bench. Stretch has a free base, two wheel velocity actuators, a rear caster, powered lift, four telescope joints and a head camera. The base integrates encoder increments and simulated yaw rate along a short straight aisle. On an unreliable lamp reading it uses image bearing to update its estimate and drives again. The policy never receives the actual base pose. G1 uses 29 position actuators and a free pelvis. The feet stand on a riser. There is no gait, base weld or articulated finger policy. The observer drives for a view and uses a fingertip to move each rigid ball. Its image may be occluded after a transfer.
- Finger apertures are fixed. Bodies and balls are modeled as rigid. Contact friction and compliance approximate the interfaces. No flexible prop is handled. No result demonstrates dexterous manipulation, a full-body walking policy, arbitrary navigation or performance in hardware.
- All four configurations share a 180 s countdown, a 45 s interruption onset and a 10 s self-recovery interval. The optional ball response can end either failure early. A hit after a natural recovery is not counted as a repair. Check `device_restored`, `auto_recovery` and `prop_hit` separately.

## Robot measurements

[Bench](../bombanana-04-direction/results/self-check/observations/bombanana-04-direction-mixed-bench.json) · [Unloaded arm grid](../bombanana-04-direction/results/self-check/observations/bombanana-04-direction-mixed-empty.json) · [Trajectory checks](../bombanana-04-direction/results/self-check/observations/bombanana-04-direction-mixed-integrity.json). Isolated reach measurements use the operator model. The synthetic spring is separate from the game. No equipment was tested on physical hardware.

| Measurement | Result |
|---|---|
| Arm reach | 38 nominal poses on an unloaded three-arm grid. 30 task endpoints, including both inserts and every dot. Minimum computed joint margin 0.417 rad. |
| Tool | Two closed contact pads span 28.40 × 17.00 mm. The rigid probe projects 8 mm below their contact plane. |
| Known load | Each free ball has a 72 g simulated mass. The robot strikes it without a grasp. No loaded grip, lifted payload, high shelf or door-width test applies. |
| Time and stroke | In the nominal mechanism test the cover crosses its threshold at 1.74 s. The unloaded arm presses the synthetic key twice, reaching 5.89 mm. |
| Mobile footprint | The measured lower chassis spans 0.343 m on a 0.532 m treadway. This test uses straight rolling without a load. |
| Observed angular speed | A 2.199, B 5.746, C 2.702 rad/s sampled at 20 Hz. Includes wheel spin where applicable. |
| Winning trajectories | 121.55–126.74 s. Registered returns range from 7 to 8. |

## Evidence and replay

The film displays the live time, current marks, progress by module, return gauge, speaker, actual message history, seed, speed and plan. The elapsed-time clock remains visible. The three right-hand views show A's restricted image, B's active camera and C's lectern camera. The last camera is a spectator view of the scanner even while C is facing away. The controller receives a chart only when aligned. Boxes, trails, translations and the report are overlays for viewers. C's answer is decoded from RGB before appearing as a received sign. No non-simulator scene frames or offline scene lighting are inserted.

Recordings store joint addresses and sizes, positions, velocities, controls, external joint loads, poses of every body, camera positions and matrices, contacts with six-component forces, action and score state, controller events and exact sensor exposure states. Load them with `numpy.load(path, allow_pickle=False)`. Use `capture_t` and `capture_qpos` for image rechecks. Use `t` and `qpos` for the 20 Hz movie. Free-joint quaternion dimensions and velocity dimensions differ. Position snapshots can miss very short contacts. The 100 Hz event stream is the scoring record. The new `motor_commands`, `encoder_before` and `tactile` arrays have one row per 10 ms control tick. The final field names are in the metadata. Only robot references are included in `motor_commands`. The full `ctrl` array in the 20 Hz state contains privileged apparatus commands.

- [Recording audit](../bombanana-04-direction/results/self-check/recording_audit.py) checks channels, epochs, positions, timing, support, scorer outputs, trace equality and the order of contacts.
- [Image replay](../bombanana-04-direction/results/self-check/sensors.py) re-renders individual sensor exposures. Its geometric visibility test is an audit, never a policy observation.
- [Extra controls](../bombanana-04-direction/results/self-check/README.md) test each source of information and the effect of a memorized manual independently of the formal checks.
- [Proposal and scene pictures](https://github.com/primorLee/Game2Sim/issues/226) · [Shared self-check](../bombanana-04-direction/results/self-check.md) · [Fixed dataset](https://github.com/2019wakeup/Game2Sim/releases/tag/field-relay-04-evidence-v1).

## Faults found during development

| Finding | Change and check |
|---|---|
| The open lid blocked the first viewing pose. | Repositioned the calibrated panel view and required A to retract before lamp readings. |
| Fast motion could briefly lose contact on a moving selector. | Bounded contact memory with distinct rearming thresholds. A held key still fires once. |
| A helper could park on the rising mechanism. | The detector checks both contact orderings. The permission rule also covers restraint. |
| The reader's right hand covered the first column. | Reject an unreadable chart, withdraw the hand and take another camera sample. |
| A horizontal hand wave dipped about 29 pixels at mid-sweep. | Check both holds instead of requiring the entire path to be horizontal. Retest mirrored input with and without echo. |
| Sudden wheel demand caused slip. | Limit changes to the wheel velocity demand. Actual base motion and wheel motion remain independently measured. |
| A scene preview showed a reversed badge and cylindrical drapes. | Turn B's badge toward the work surface, cover its back and replace the curtains with continuous patterned meshes. |
| Some repairs occurred after the ten-second recovery. | Expose both causes in the trace. Do not award a device restoration for a late strike. |
| Earlier development used a different clock, staggered interruptions and a varying handout. | Match the three-minute clock and simultaneous faults. The official table now uses one fixed handout as proposed. Varying pages remain a separate test. |

## Measurement reproducibility

Subpixel jitter can shift a cuff centroid by one or two pixels between Filament runs. Earlier single-seed replays produced the same commands but failed strict event comparison when raw pixels were included in the discrete log. The final log keeps gesture decisions, sample times and a track index. The unrounded measurement vectors stay in `cuff_tracks` in every NPZ. The independent sensor audit compares each sample with a two-pixel tolerance, and requires exact decoded tokens. The upstream replay comparison is unmodified.

A mobile camera that stopped about 15 mm short could see a small fragment of a blue lamp. The pilot threshold switched classification at 40 versus 41 pixels in a 169-pixel patch. The mobile team's final detector requires at least half of the patch. The observer then re-approaches on an ambiguous reading. Stationary cameras keep their separate calibration.

In an early mobile use case, a downward wrist stroke overshot to 62 pixels before holding near 49. Normalizing by the one-frame maximum caused a rerender to reject the sustained signal. The mixed team now requires three consecutive samples with small spatial spread. The standard suite, positive controls and clean-copy comparison were repeated after that change.

## Limits and next reviewer

The grade formula, exact game slider acceleration, stop cost and reset scope are unresolved. No formal trial was run on the commercial game, a physical robot, a learned controller or hosted CI. GPU drivers and fonts may change pixels on another computer. The table was measured before Git import and is tied to the source by its code fingerprint. The upstream checker fingerprints the decisions in `env/` and `policies/`. Rerun the full suite with `--again` if these change.
