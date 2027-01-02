# Implementation and work log

## Team and observations

This team has three fixed Universal Robots UR5e arms with Robotiq 2F-85 grippers. A operates the case, B moves between the panel and the signal pose and can strike the balls, and C gestures with its wrist.

Each role sees the clock, strikes, progress, status and its own proprioception. The filters in [optics.py](env/optics.py) suppress the six-dot cell in the role views after opening. The unmasked seat view and full recording contain private information.

| Role | Private observations | Actions and communication |
|---|---|---|
| A, operator | Local wrist contours with the cap and clue colors neutralized, probe force in N and a ten-segment handle gauge. | Opens the case, feels six pins, sets selectors, presses keys and returns the handle. Receives B’s layout, slot and movement packets. Sends C a digit, acknowledgement, progress or repeat request. |
| B, observer | Color panel, C’s cuff and explicit lamp and radio warnings. B uses a fixed calibrated station camera for the panel and a wrist camera for signals. | Reports the insert and slot to A, cap or lamp color to C and a decoded command to A. Can bat each ball. B has no inbox. |
| C, reader | A fixed lectern camera gated by the reading pose, plus packets from A and B. The hand must come within 32 mm of the calibrated reading point. | Reads the chart and moves a luminous wrist marker. C has no outgoing packet route. |

## Reference plan

1. A compares its 480 × 480 closed-case edge image with the handle crop, moves, then checks the rim. [Registration](env/registration.py) converts pixel offsets to millimeters. A adjusts its estimated frame in whole millimeters. The simulation keeps the original mount.
2. A lifts the cover and withdraws. B matches four distinct colors against two possible neutral insert layouts, sends the layout and reports each slot. The reference order is red, yellow, green, blue. The scorer permits either module first.
3. For each direction A probes the six pins in the order 0, 1, 2, 5, 4, 3. Five force samples determine each bit. A sends a valid digit to C and clears the view. B reads a 13 × 13 RGB patch and reports the lamp color. The [panel decoder](env/read_panel.py) rejects ambiguous colors.
4. C checks the printed color headers and matches arrow templates in the [chart image](env/read_chart.py). B tracks the median position of C’s colored cuff in 480 × 480 RGB frames at 10 Hz. A sustained direction needs a peak displacement of at least 35 pixels and at least three samples near that peak. Opposite strokes ask for a repeat. Two short lifts confirm an echo.
5. B echoes the decoded sign to C. A rejected horizontal echo can prompt B to reverse its interpretation and retry. On confirmation B tells A how to move. A acknowledges to C. The [message channel](env/relay.py) accepts only designated routes and vocabulary. A fresh exchange clears old packets. The radio fault can drop a packet during delivery.
6. The [reference plan](policies/plans.py) can queue a return while B or C is working when the gauge reaches five segments and A is free. A finishes any pending return before a conflicting move. A hit during an active fault can shorten it. Check `device_restored`, `auto_recovery` and `prop_hit` separately.

## Model-written schedules and external control

The two model experiments use separate Python programs written against [`env.player.Pad`](env/player.py). Each program schedules all three roles. `play_astra` echoes the observed gesture and waits for confirmation. `play_luna` can forward a decoded direction immediately. Both can retain C’s decoded chart for later lookups. The supplied skills handle registration, image decoding, tactile sampling and motion control. The simulator runs the programs without calling a model on individual frames. These experiments are separate from the registered reference trials.

A schedule calls `Pad(team)` once, then uses only the public methods. A uses `probe()` and `service()`. B uses `caps()`, `lamp()` and `seen()`. C uses `page()` and `show()`. A return must be requested explicitly, optionally with `background=True`. B must face C during a gesture for `seen()` to receive the frames. The call consumes that observation. `send()` and `hear()` use the same channel as the reference. The schedule must keep private variables local to their roles. The Python wrapper cannot enforce that separation within one function. Review generated programs before execution.

For separate controllers, forward only each role’s dictionary from [`ports`](env/interface.py) or [`JointSession.observe`](env/control.py). `images=False` retains authorized measurements and packets. `specs(role)` reports the actuator units. `tick(commands)` advances the team together by 10 ms, holding omitted references. The six plunger controls stay private. Never give a role the evaluator state, complete team instance, seed, trace or movie display.

## Motion and contact

MuJoCo 4.0.1 uses the implicit-fast integrator at 400 Hz. [Run.advance](env/runtime.py) steps physics four times before each rule update. Fixed arms use inverse kinematics with the tool pointing down and fifth-order timing. For this operator the planner samples 33 poses and increases motion duration to target at most 2.74 rad/s per joint and 0.88 m/s at the tool. Actual servo response can exceed these planning rates. The runtime uses link shells for the UR5e and keeps calibrated pad boxes on its closed gripper. An exclusion covers the overlapping base and shoulder bearing.

The jaws stay closed. A carries a rigid probe with one touch sensor. The cover receives opening torque only after initial rotation. A recessed deck and separate bezels leave room for 9 mm key travel. The guide bores allow 7.2 mm pin motion. Only the case commands the pins. Contact and measured travel determine all scoring inputs. See [the physical thresholds](RULES.md#physical-inputs). No task action grasps a payload, welds a ball to a hand or writes the pose of a free object.

| Furnishing | Mechanical model and intended limits |
|---|---|
| [Van and workbench](env/interior.py) | Stationary shell, supports, clipped tools, filters and fixtures with contact geometry. Three bench drawers slide 142 mm, three rack drawers 145 mm, five locker doors 233 mm. Two shelf dials turn ±2.6 rad and have no effect on the radio fault. |
| [Curtains](env/drapes.py) | Four hanging panels each have seven hinged bands under gravity with damping and restoring torque. The hinges allow ±0.57 rad. |
| [Lid cables](env/fixtures.py) | Three cable loops each use six contact capsules with ±0.72 rad bending hinges. The first link pivots on the cover and a point constraint seats the other end. |
| [Fruit and tray](env/props.py) | Three loose bananas of 146, 130 and 115 g rest in a fixed tray. Each has four ±0.18 rad bending hinges, two sprung center halves with 3 mm travel each and a free root. |
| [Recovery devices](env/fixtures.py) | Two free 72 g balls roll or fall from separate ledges. A valid strike needs the matching spring plate to deflect. The paired piston and housing are excluded from mutual collision so the piston can slide inside the guide. |

The compliant parts approximate bending and compression with articulated rigid sections. Their material constants are simulation choices. Convex hulls can smooth folds and seams. Flush markings, optical indicators and selected trim share underlying surfaces. The landscape beyond the windows is a skybox. Passive furnishings earn no points. The [object checks](../bombanana-04-direction/results/self-check/objects/) distinguish joint ranges and load tests from what a robot actually reaches in play.

## Measurements for this configuration

The unloaded check uses A alone at its nominal mount. For each target, solve [`Arm.ik`](env/arms.py), reset the isolated joints, call `mj_forward` and compare the tool site with the target. The 30 points comprise 16 selector approaches (both sides at ±52 mm for both layouts), four service endpoints (65 and −54 mm for both layouts), six probe positions and four key positions. Tool heights are 78 mm for selectors and returns, 79.5 mm for pins and 91.5 mm for keys. This checks endpoint reach only.

| Measure | Observation |
|---|---|
| Unloaded operator | All 30 targets within 0.001 mm. Minimum computed joint margin 0.893 rad. |
| Closed contact surfaces | Combined footprint 16.40 × 22.00 mm. The sensing tip projects 8 mm below the contact plane. There is no loaded grip or lift test. |
| [Seed 0 reference trace](results/traces/win-0-0.jsonl) | Lid open at 2.98 s, 8 registered returns, clearance at 109.87 s. |
| Recovery in that trace | B first touched the lamp ball at 50.55 s. Its plate registered at 50.73 s. The radio registered a ball strike at 53.82 s. |
| Peak absolute hinge rates in `win-0.npz` | A, B and C respectively recorded 2.022, 2.548, 1.153 rad/s at 20 Hz. These are sampled maxima. |
| [Seed 0 delayed service](results/traces/lose-0-0.jsonl) | The handle reached its trip point at 27.01 s, 24.03 s after opening. |

## Observer view and replay

[Movie playback](movie.py) places a virtual observer at the front right of the workbench, at (0.335, −0.473, 0.460) m in the bench frame. This seat stays fixed. Recorded actions and events guide a smoothed turn and zoom toward the active control, handle or ball. For wrist signs, the main picture switches to B’s joint-dependent relay camera with the same vertical field as the square sensor and a wider horizontal field. The seat view is unmasked and the overlays are for human review only.

The three insets show A’s filtered contours, B’s selected feed and C’s lectern. The C inset can still display the scanner while marked inactive. C receives no page then. [Filament](env/optics.py) renders the simulated scene for both the controllers and the film. Labels, timing, gesture trails and the report are viewer overlays. The film resamples saved states. Use the actual exposure records to inspect an individual policy observation.

Load [recordings](https://github.com/2019wakeup/Game2Sim/releases/tag/field-relay-04-evidence-v2) with `numpy.load(path, allow_pickle=False)`. Use `t` and `qpos` for 20 Hz states, `capture_t` and `capture_qpos` for sensor exposures, and `motor_commands`, `encoder_before` and `tactile` for the 100 Hz control sequence. The full `ctrl` array contains privileged case channels. The event stream captures transitions that may fall between movie frames. The `metadata` field lists joint addresses, tactile field names, actuator names and camera names. Free-joint quaternion sizes differ from velocity sizes.

## Faults and open checks

| Observation | Response |
|---|---|
| A’s hand can block the lamp. | Withdraw before reading. Ambiguous RGB samples trigger a retry. |
| A moving selector can briefly lose contact. | Remember which robot made contact for up to 85 ms and require physical release to rearm. |
| A helper could hold the rising tab down. | Check both orderings of the contact pair and end play on unauthorized contact. |
| The earlier solid deck obstructed two direction keys. | Separate the key and pin recesses and check the full stroke under load. |
| An isolated peak can resemble a stroke. | The detector rejects brief flashes and diagonal motion and checks for a neutral return. |
| A late ball strike can follow self-recovery. | Keep physical hits and actual restorations distinct in the trace. |

A fixed handout can be memorized. The benchmark offers calibrated geometry, timing, sensor decoders and reusable motions. A successful run cannot establish independent end-to-end perception or operation on physical hardware. No manufacturer firmware, real force calibration or hardware controller is tested. Graphics drivers and local fonts may change pixels. See the [review procedure](../bombanana-04-direction/results/self-check/README.md), [shared findings](../bombanana-04-direction/results/self-check.md) and [original proposal](https://github.com/primorLee/Game2Sim/issues/226) for scope and outstanding review.
