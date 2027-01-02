# Field Relay 04 · Seven-item self-check

The four task directories share this review. [Draft PR #273](https://github.com/primorLee/Game2Sim/pull/273) · [proposal](https://github.com/primorLee/Game2Sim/issues/226) · [full state and film index](self-check/README.md) · [version 2 dataset](https://github.com/2019wakeup/Game2Sim/releases/tag/field-relay-04-evidence-v2).

## 1. Everything is there

Compared with [the upstream requirements at 45a3561](https://github.com/primorLee/Game2Sim/blob/45a3561eea0ccc1c5d753854158dbecb40049670/CONTRIBUTING.md#what-a-task-needs). I checked the PR form, counted the task folders, parsed the tables, inspected the actual recordings, checked asset links and used the unmodified upstream scripts. The following is the inventory for this revision.

| Requirement | What I checked |
|---|---|
| Level | A complete original-campaign Level 4 round in the vehicle. The clock starts at 180 s. Two modules with four inputs each, strikes, slider stop and timeout are implemented in [rules.py](../env/rules.py). The correspondence to player footage and the differences are in [RULES.md](../RULES.md). |
| Length | The Panda reference seed 0 opens the cover, moves distinct color sliders and presses four direction keys. There are 8 scoring advances and at least 3 action kinds beyond grasping or placing. Contact sensing, returning the service handle, wrist signs and launching a ball are additional operations. Only actual selector and key advances receive points. [Panda trace](traces/win-0-0.jsonl). |
| Seeds | Each [task](../task.json) has 16 formal physical seeds. Each [table](trials.csv) contains four conditions on all 16 plus 8 more wins. Across the four folders that is 288 rows and 288 event traces. Each team also has a 160-layout geometry and puzzle scan. |
| Three robot models | [Three Panda](..), [three UR5e](../../bombanana-04-direction-ur5e), and [three xArm7](../../bombanana-04-direction-xarm7) play independently with the same goals and thresholds. A [fourth team](../../bombanana-04-direction-mixed) combines Panda, Stretch 3 and Unitree G1. |
| Robots that exist | The compiled robot control vectors have 21, 18, 21 and 45 channels respectively, excluding the six separate display servos. Imported meshes, inertias, closed hand configuration, contact refinements and licenses are in each [asset manifest](../ASSETS.md). |
| Things | [Item 4](#4-the-things-are-real) covers all 6,150 compiled geoms, support, free bodies, joint travel, deformation, simulated loads and the 10.40 mm follower qualification. |
| Scene | The [cabin](https://raw.githubusercontent.com/2019wakeup/Game2Sim/2a27905543b1c85bce3de9e877c42f9e669aead5/images/whole.png) has window frames, articulated curtains, cabinets, drawers, tools, a treadway and exterior. The [control panel](https://raw.githubusercontent.com/2019wakeup/Game2Sim/2a27905543b1c85bce3de9e877c42f9e669aead5/images/close.png) and [working arm](https://raw.githubusercontent.com/2019wakeup/Game2Sim/2a27905543b1c85bce3de9e877c42f9e669aead5/images/work.png) are in the same model. |
| Pictures | The four PNGs matched the public Git tree, and unauthenticated downloads matched the original PNG files byte for byte. [B's camera](https://raw.githubusercontent.com/2019wakeup/Game2Sim/2a27905543b1c85bce3de9e877c42f9e669aead5/images/stretch-head.png) comes from the actual sensor exposure at 63.78 s after wheel correction. All views come from MuJoCo 4.0.1 Filament. |
| Videos | [Six full scripted runs plus two model demonstrations](self-check/media-checks.json). Player-view camera, three sensor insets, messages, live scoring, time, seed, plan and 1× speed. 1920 × 1080 at 20 fps. The end report holds for 2.2 s. |
| Recordings | [Per-file index](self-check/recordings.csv). Each of the four teams has 24 full-state wins. Two more files cover the selected model runs. The release assets have SHA-256 digests. Full-state data contain camera exposures, body transforms, robot channels, contacts, sensor readings, states and event streams. |
| Model access | [Pad tools](../env/player.py), [joint controls](../env/control.py), [player instructions](models/brief/PLAYER.md), [independent programs and their results](models/README.md). |
| Self-check | Ran `python -B skills/game2sim/scripts/check_task.py "$T" --strict` with the pinned simulator for all four folders. See the separate human gate in item 7. |
| Additional scope | The fourth team uses a wheeled mobile manipulator and a standing humanoid. The actuated lift, pan, tilt and extension, wheel rotations and upper body gestures are physical. There is no walking or dexterous-finger claim. |

The [frame-by-frame check](self-check/objects/verify_player.py) decoded 14,646 frames in the eight published films and the same number in the Chinese counterparts. No timing, plan, lens, HUD or progress mismatch was found in the checked regions. The full-color seat is a human viewpoint. It reveals the scene to the reviewer but is never a policy input. The pin and chart camera masks and the outlined role insets remain separate.

The following items distinguish measured results from what still requires a person. The first task's [previous supplemental splits](self-check/prior/) predate the new physics and are clearly marked historical. They do not count toward any result below.

## 2. The trials repeat

**Yes.** All 288 rows and 32 separate repeats matched in a clean clone, including 49,034 ordered events. Seeds 0 and 2 move the service handle by 213 mm. The [per-call comparison ledger](self-check/comparison.csv) records the team, seed, batch, condition, source fingerprint, time, score, event count, ending and starting-state digest. The 320 trial checks included 176 expected clears, 72 intentional stop failures and 72 unauthorized presses, with no timeout or crash. No policy or simulator file changed after this snapshot. The original comparator checked the tables and traces. An independent read of each replay also checked the start hash, terminal time, both scores, prohibited event and ordered event list against the committed trace.

The clean clone was made from `8e23bbdbc5b421c3172491d22a6b1b7f2c171b6c`. A fresh Python 3.12.9 environment installed only the README dependencies via the local wheel cache. The cache includes wheels reconstructed from installed packages and verified against their package records. `pip check` passed. MuJoCo 4.0.1, Pillow 11.3.0, NumPy 2.6.0, Apple M4, offscreen Filament. This is a repeat on one machine. No independent hardware or driver equivalence is implied.

Commands from the clone, once per task path `T`, with a different recording directory per invocation. The main relaunch was partitioned into independent seed batches. Seeds 0 and 9 were replayed in new calls again.

```sh
S=skills/game2sim/scripts
for batch in 0,2,9 1,3,4 5,6,7 8,10,11 12,13 14,15 0 9; do
  RECORDINGS="$OUT/$batch" python -B "$S/run_trials.py" "$T" --replay --seeds "$batch"
done
RECORDINGS="$OUT/extra" python -B "$S/run_trials.py" "$T" --replay --only win --seeds 200-207
```

| Seed | A mount XY (mm) | Service X (mm) | First slot X (mm) | Slot directions in index order | Accepted buttons |
|---|---|---:|---:|---|---|
| 0 | (+7, +5) | -193 | -126 | UDUD | UDUL |
| 2 | (-9, -4) | 20 | -202 | UDDU | DUUR |
| 9 | (-5, -5) | 20 | -202 | DUUD | LDDR |

The selector bank shifts by 76 mm. The first button and other directions also change. U, D, L and R are directions in the control frame.

## 3. No points without the work

The three formal checks pass on all four configurations. The four strict checks ran 144 tests with the simulator installed. The [per-run counts](self-check/score-events.csv) cover all 96 standard and additional reference wins. Each had 16/16 wins, 0/16 clears when the controller delayed the return, 16/16 clears when only the drift rule was disabled and zero successful shortcuts. The additional eight seeds cleared on each team. See [condition-by-condition counts](self-check/trial-summary.json). Turning off only the operator permission allowed B to make the otherwise disallowed press and yielded 64/64 clears. The full recording audit covers [Panda](self-check/observations/bombanana-04-direction-integrity.json), [UR5e](self-check/observations/bombanana-04-direction-ur5e-integrity.json), [xArm7](self-check/observations/bombanana-04-direction-xarm7-integrity.json) and [mixed](self-check/observations/bombanana-04-direction-mixed-integrity.json), 88 records each. There were 312 complete tactile scans with 784 raised positions in 1,872 median windows across the 64 standard wins. The deliberate loss continues to make progress until the physical limit ends it. No message or servicing motion adds to the score.

**Panda probes at `464d462`.** I checked out the committed task and upstream runner in a clean clone. The test copy matched all 113 files under `env/`, `policies/` and `task.json` except the nine functions appended to `policies/plans.py`. The idle and shortcut controls were already present. I ran `--try` serially with Python 3.12.9, MuJoCo 4.0.1, the default shifted fixture and manual 0. All four variants share `env/rules.py` and `env/detect.py`. These extra physical probes cover Panda only.

- `env/detect.py:75–109` requires lid contact above 0.012 rad and opening past 1.38 rad. A slide needs 26 mm of travel and a key needs 4 mm, each within 85 ms of contact. Returning below 16 mm or 1.6 mm respectively rearms the detector.
- `env/rules.py:68–105,194–245` awards 12.5 benchmark points per distinct correct slot and successive correct direction. A wrong input clears its unfinished module and adds one strike. Completed modules latch. Four slots plus four directions earn source score 1.
- `env/rules.py:134–211` and `env/runtime.py:344–376` check the 180 s timeout before input. Three strikes end play. A helper input costs one strike. Helper contact with the service tab or drift to 166 mm consumes the remaining strikes. Opening, servicing and repairs earn zero. A repair requires the robot to touch the ball, the ball to hit the target and target travel over 0.7 mm within 50 ms of impact (`env/detect.py:40–74`).
- `policies/plans.py:8–49,78–87` postpones service until after Color in `lose` and uses B for the first direction in `shortcut`. The simulator waits after a probe returns (`env/trial.py:37–54`).

The table uses simulation seconds and seed 0 unless marked. Times for strokes, contacts and rearming come from detector ticks at 100 Hz. The recording stores joint positions at 20 Hz.

| Plan | Benchmark | End (s) | Observation |
|---|---:|---|---|
| `nothing` | 0 | timeout 180.00 | No advances in 18,000 ticks |
| `lid_wait` | 0 | drift 27.08 | Opened at 3.05. The slider reached 166.063 mm |
| `near_miss` | 0 | drift 27.08 | Passed above a knob and beside a pad. All eight input strokes stayed at zero |
| `repeat_slot` | 12.5 | drift 27.08 | A pushed slot 0 to 26.013 mm at 4.65. It rearmed at 6.15. Another 26.044 mm stroke at 7.84 earned nothing |
| `hold_key` | 12.5 | drift 27.08 | Up registered once at 4.97. Every recorded sample from 6.00 onward exceeded 6.32 mm |
| `repeat_key` | 12.5 | drift 27.08 | Three Up strokes at 4.96, 6.68 and 8.40 gave direction progress 1, 0, 1 |
| `blind_sweep` | 0 | wrong direction 11.16 | Four upward slides gave Color progress 1, 0, 1, 0. Left caused strike three |
| `helper_key` | 0 | unlicensed 13.08 | B pressed Up at 5.72, 9.40 and 13.08. Three strikes |
| `helper_tab` (seed 2) | 0 | unlicensed 6.73 | B's first contact with the service tab used all three strikes |
| `repair_only` | 0 | drift 67.93 | Three returns. Lamp and radio target contacts at 47.45 and 50.67 coincided with restoration at 5.000 and 4.745 mm |

All ten probes ended at source score 0. Reconstructing progress from the recorded manual, accepted inputs and errors matched all 66 events and 41,430 progress samples. All six increases had matching robot contact and sufficient travel at the exact scoring tick, including the gains later erased by errors. Correct guesses can earn credit. These probes cannot establish whether a team consulted the manual or exclude other strategies and simultaneous contacts.

**Permission control.** Both seed-0 `shortcut` runs had identical starts and identical motor commands for all 7,043 ticks through B's first Up at 70.43 s. With `operator_only` enabled, B's presses at 70.43, 86.67 and 102.91 s caused three strikes. Only A's four color inputs counted (source 0, benchmark 50). Disabling just this rule accepted B's Up at 4.332 mm. A pressed Down at 85.91 s (4.040 mm), Up at 99.51 s (4.031 mm) and Left at 113.04 s (4.060 mm), clearing at source 1 and benchmark 100.

Across all 12 runs, [measurements.json](self-check/measurements.json) covers 449 events and 63,025 ticks. All 18 increases coincided with physical contact by the credited robot. Minimum travel at credit was 26.013 mm for slides and 4.031 mm for keys. Each recording lists 103 collision pieces per Panda from `env/arms.py:62` and `env/link_shells.py`. The detector snapshots are in `tick.jsonl`, one trial per line.

[Adverse plan code](self-check/score_plans.py) · [detector measurements](self-check/tick.jsonl).

**Reproduce.** From the repository root in the task environment with Python 3.12, run the following commands. The observer uses `sys.monitoring` to read each return from `Edges.poll` and records only measurements. The upstream runner still executes each plan.

```sh
base=tasks/bombanana-04-direction
runner=skills/game2sim/scripts/run_trials.py
proof="$base/results/self-check"
scratch=$(mktemp -d)
copy="$scratch/bombanana-04-direction"
mkdir -p "$copy" "$scratch/recordings"
cp -R "$base/env" "$base/policies" "$base/task.json" "$copy/"
cat "$proof/score_plans.py" >> "$copy/policies/plans.py"
export RECORDINGS="$scratch/recordings"
for plan in nothing lid_wait near_miss repeat_slot hold_key repeat_key blind_sweep helper_key helper_tab repair_only shortcut; do
    seed=0
    if [ "$plan" = helper_tab ]; then seed=2; fi
    python -B "$proof/tick_probe.py" "$runner" "$copy" --try "$plan" --seeds "$seed"
done
python -B "$proof/tick_probe.py" "$runner" "$copy" --try shortcut --off operator_only --seeds 0
python -B "$proof/measure.py" "$RECORDINGS"
```

## 4. The things are real

**Yes, with a surface tolerance qualification.** There are 30 object classes in the inventory. The exposed portion of a locked UR5e finger linkage reached 10.40 mm at one recess. I count this under the guide’s approximate 1 cm for non-gripping parts. It exceeds 10.00 mm by 0.40 mm. The working pad on that robot remained within 2.531 mm. The interface is fixed and the linked metal parts retain their individual calibrated contact surfaces. See the [surface analysis](self-check/objects/shape.md) for the outliers and probe tests, including all sampled offsets above 10 mm. This is a local engineering judgment for the reviewer. The [inventory](self-check/objects/geoms.csv) contains every compiled seed-0 geom. Identical rows share team names. Blank geom names use the numeric ID. Visibility uses default MuJoCo groups and alpha before occlusion or camera masks. Contact-enabled means at least one nonzero collision mask. The probe column checks both bit directions against A's probe, before body exclusions. These counts alone cannot establish that a visible surface coincides with a separate collider. See the [measurements](self-check/objects/check.log) for exclusions, point restraints, masses, stroke tests and replay.

With extracted recordings in each task, run these commands at repository root. Omit `--wins tasks` for mechanical tests alone.

```sh
T=tasks/bombanana-04-direction
D="$T/results/self-check/objects"
python -B "$D/objects.py" "$T"* --wins tasks > "$D/geoms.csv" 2> "$D/check.log"
python -B "$D/load_test.py" "$T" > "$D/soft.log"
rg -n 'qpos|qvel|mocap|eq_active|xfrc|gravcomp|qfrc|\.ctrl|mj_step|mj_setState|weld' "$T"*/env "$T"*/policies -g '*.py' -g '*.xml'
```

| Team | Total | Visible with contact enabled | Visible only | Hidden with contact enabled | Neither | Saved states | Deepest sampled pair, mm and time |
|---|---:|---:|---:|---:|---:|---:|---|
| Panda | 1,382 | 758 | 302 | 322 | 0 | 2,210 | `lamp_pellet` / `lamp_ledge`, 3.50 mm at 50.73 s |
| Mixed | 2,133 | 774 | 293 | 1,065 | 1 | 2,474 | `lamp_pellet` / `worktop`, 4.13 mm at 53.82 s |
| UR5e | 1,472 | 770 | 206 | 496 | 0 | 2,199 | `lift` / `A_shape_54`, 2.90 mm at 2.27 s |
| xArm7 | 1,163 | 758 | 173 | 232 | 0 | 2,202 | `lamp_pellet` / `worktop`, 2.99 mm at 50.82 s |

The final compiled models contain 6,150 geoms in total. A visible-only geom can have a separate collidable surface on the same rigid body. This is why the [shape probes](self-check/objects/shape.md) measure the assembled sections instead of using contact flags alone. The single hidden non-contact mixed geom accounts for a gripper slider mass. The [contact mesh recipe](self-check/objects/recipe.md) preserves the published robot visuals and inertias. Only fixed equipment brackets, internal bearings and nested sleeves use the documented attachment assumptions.

**Trajectory check.** I replayed 45,395 commanded control intervals on the four teams, sampling contact pairs at 100 Hz with physics at 400 Hz. All four cleared with no numerical warnings. The maximum recorded solver iteration count was 6/16, with zero joint position or body position discrepancy over 9,085 saved states. No command sets the position of a prop or moves the base directly. Transient negative contact distances are listed above, including the mixed team's lamp ball hitting the worktop at 53.82 s. They are solver compression during collision, with no persistent passage through the support. A separate scan of every 20 Hz stored body pose found a peak inter-frame displacement of 61.91 mm at C's gesturing wrist near 67.1 s. The other three peaks, 55.47–55.63 mm, came from the cables swinging with the opening cover near 3 s.

The full films were decoded frame by frame against their own saved timelines. The [English checks](self-check/media-checks.json) summarize the frames and lens comparisons. On Apple OpenGL, Filament reported a handle-allocation fallback to the system heap in the mixed scene. The clips completed and the numerical MuJoCo warnings remained zero. I also inspected direct simulator frames of the van, button bank, working arm, Stretch exposure, opening, lamp recovery, gesture, press and finish. The marker and status bars are spectator annotations. The seat, restricted insets and all moving objects are produced in the same live graphics path. The final visual verdict by a person remains separate in item 7.

### Bench measurements

[objects.py](self-check/objects/objects.py) uses disposable copies of the full simulation. It measures drift with the lid closed, then tests the operator controls with the lid initially open. In the Panda win, A touched the lift at 2.28 s and the lid reached 1.745 rad against its 1.74 rad limit. All 2,210 saved joint and body positions matched exactly after 11,045 motor commands. No solver warning occurred. Each axial load lasts 1.5 s before reversal or release. The probes tolerate 0.5 mm or 0.03 rad at the compliant stops. They test resistance and clearance. They do not establish reachability of every handle by the installed robots.

At 5 N each, the up, down, left and right keys reached 9.14, 9.11, 9.10 and 9.19 mm and released. At ±1.1 N all four selectors reached ±36.12 mm. The service tab reached 170.18 mm at 1.6 N, the targets reached 18.04 mm at 1.4 N and six servos reached the commanded 6.8 mm within the 7.2 mm guide range. At 6 N the six drawers reached 142.04 or 145.03 mm and five locker doors reached 233.15 mm. At ±0.039 Nm two tuners reached ±2.61 rad. No tested moving control contacted a neighboring part during these sweeps. All five loose objects fell 12.88 mm in 50 ms after a 35 mm lift at reset, then settled on the ledges or tray by 2 s.

The full model receives opposite 0.12 N loads on curtain bands 3 and 5, a 2 N inward load on each fruit half-shell and ±0.35 N on the third link of each wire. After 0.5 s, the central wire joints moved +0.971 or −0.192 mm relative to their unloaded positions in the moving cover frame. The fourth curtain hinges bent −0.074 or +0.050 rad. Loaded fruit compression totaled 2.98–3.03 mm. [load_test.py](self-check/objects/load_test.py) also uses [two force-limited jaws](self-check/objects/soft.log) on isolated specimens. Opposed pushes bent one curtain by +22.85 and −23.62 mm at two heights. The three bananas compressed 3.67, 3.88 and 3.46 mm. After release, residuals at 20 s were at most 0.57 mm for cloth and 0.049 mm per fruit slide. These are articulated approximations. Material constants have no independent calibration.

### Object list

Y denotes support from the listed evidence and – denotes an inapplicable question. Columns a–f cover touch, shape agreement, mass, softness, force-driven motion and travel. Masses in kg are compiled values. [Mass comparisons](self-check/objects/evidence.md) list dimensions, material assumptions and references. All 194 assembly-level comparisons were between 0.637× and 2.236× on the stated assumptions. The mass check uses the moving assembly, including the plunger and stem, not decorative subparts separately. Gripper attachments share the hand inertia. These are estimates for a simulated apparatus, not measurements on the physical robots. The visible-side and contact-side distances are sampled rather than a mathematical upper bound. The table uses `Y*` for a qualified result explained below. Source line references are relative to `env/`.

| Kind and count | Model | a | b | c | d | e | f | Code |
|---|---|---|---|---|---|---|---|---|
| Van floor, roof, four walls, beams | Fixed panels | Y | Y | – | Y | – | – | interior.py:67–188 |
| Two windows with rails | Open frames | Y | Y | – | Y | – | – | interior.py:115–180 |
| Four curtains | Seven hinged cloth bands each, 0.0845 | Y | Y | Y | Y | Y | Y | drapes.py:74–99 |
| Bench, trim, legs and two scales | Hard laminate on worktop box | Y | Y | – | Y | – | – | interior.py:189–229, scene.py:99–105 |
| Three bench drawers | 1.045–1.231 with pulls | Y | Y | Y | Y | Y | Y | interior.py:230–285 |
| Five lockers | Sliding doors, 1.741 | Y | Y | Y | Y | Y | Y | interior.py:287–310 |
| Rear counter and three drawers | 1.583 per drawer | Y | Y | Y | Y | Y | Y | interior.py:311–324 |
| Three filters and retaining rail | Mounted cartridges | Y | Y | – | Y | – | – | interior.py:325–339 |
| Toolboard, five tools, clips and red housing | Secured bits and power unit | Y | Y | – | Y | – | – | interior.py:340–367 |
| Rack, four cartridges and sign | Fixed hard parts | Y | Y | – | Y | – | – | interior.py:368–382,404–409 |
| Shelf receiver | Fixed on feet, two moving dials 0.0481 each | Y | Y | Y | Y | Y | Y | interior.py:383–403 |
| Ceiling lights | Fixed housings | Y | Y | – | Y | – | – | interior.py:410–426 |
| Tray with rim | Fixed metal parts | Y | Y | – | Y | – | – | props.py:107–126 |
| Three bananas | Free, four bending joints and two compressible slides each, 0.146/0.130/0.115 | Y | Y | Y | Y | Y | Y | props.py:46–126 |
| Case, handle and latches | Fixed frame with recessed deck | Y | Y | – | Y | – | – | scene.py:105–125, fixtures.py:203–225 |
| Lid, lift, display, hinges | 0.538 before wires | Y | Y | Y | Y | Y | Y | scene.py:126–198 |
| Three cables | Six hinges and one terminal point restraint each, 0.0075 | Y | Y | Y | Y | Y | Y | fixtures.py:228–288 |
| Four selectors | 0.064 each, cap and ridges extend 2 mm | Y | Y | Y | Y | Y | Y | scene.py:199–219 |
| Service tab | 0.075, grip ridges extend 0.6 mm | Y | Y | Y | Y | Y | Y | scene.py:220–243 |
| Four arrow keys | 0.062 each, 0.5 mm markings | Y | Y | Y | Y | Y | Y | scene.py:244–271 |
| Six pins and sockets | 0.006 each, sliding shafts in guide bores | Y | Y | Y | Y | Y | Y | fixture.py:62–102 |
| Lectern and printed cards | Rigid backing and legs | Y | Y | – | Y | – | – | scene.py:275–287 |
| Two ball ledges and rails | Solid ledges and guide lips | Y | Y | – | Y | – | – | fixtures.py:19–30 |
| Two balls | Free rigid spheres, 0.072 each | Y | Y | Y | Y | Y | – | fixtures.py:31–44 |
| Two targets and guides | Sliding heads, 0.031 each | Y | Y | Y | Y | Y | Y | fixtures.py:45–75 |
| Bench radio and work lamp | Fixed multipart housings with separate spring plates | Y | Y | – | Y | – | – | fixtures.py:76–185 |
| Probe and ferrule | Rigid wrist attachment included in the hand | Y | Y | – | Y | Y | – | fixture.py:104–149 |
| Beacon, badges, headset | Attached rigid fittings | Y | Y | – | Y | Y | – | fleet.py:65–283, robot_contacts.py:45–160 |
| Three robots per team | Decomposed housings, rigid shoes, articulated base and standing G1 | Y | Y* | Y | Y* | Y | Y* | arms.py:27–73, link_shells.py:13–58, fleet.py:52–285, robot_contacts.py:10–160 |
| Mixed treadway and riser | Fixed support | Y | Y | – | Y | – | – | fleet.py:266–283 |

The UR5e follower qualification is stated above. The grippers in this benchmark use rigid closed tool adapters with hard contact shoes. A rigid probe is mounted directly to A's hand. The controller has no grasping or finger-opening action, and no grasp or placement receives credit. The G1 has rigid hands and stands on a contact-supported platform. The wheels rotate against the floor, and each tire is represented by a rigid tread with contact compliance and friction, not a simulated inflatable rubber carcass. These choices preserve the published drive and fingertip interfaces. The panel receiver and lamp are fixed target housings. Only the two physical spring target heads are operated there. The separate shelf receiver has two tested moving dials.

### Motion and rendering

The search above and a manual review of every state-write site found the following. Reset sets joint state before play (arms.py:151–155, fleet.py:305–310,367–370). The signer solves on separate data (fleet.py:408). Recalibration updates an estimate (runtime.py:123–127). Motor targets drive the arms, base, lift and signer (arms.py:156–157, fleet.py:311–319,377–378, runtime.py:532–556). Six servos drive the pins (fixture.py:62–102,153–159). Runtime applies the over-centre hinge and rule-dependent drift forces (runtime.py:335–340). Three permanent point constraints connect wire ends to the lid. No mocap bodies were present. The policy and film share MuJoCo Filament rendering (optics.py:20–60,84–106). Flat print belongs to its backing. The exterior is a skybox. No liquid is simulated.

## 5. A model can play it

**Yes.** GPT-6.3-Astra and GPT-5.6-Luna ran as independent program authors in separate read-only Codex CLI sessions. The sessions had no repository access, shell calls, prior memory, solution trajectory or reference policy. The neutral [card](models/brief/PLAYER.md) gives the rules, display counters, names and durations of physical tools and restrictions on information flow. Camera examples come from a separate commissioning setup. The printed table in the example is different from the test page.

Each source was reviewed before execution. On a disposable copy of the task, the submitted program was appended to `policies/plans.py`. The upstream runner invoked it with `--try play_astra --seeds 0,2` or `--try play_luna --seeds 0,2`. The original policy files remain unchanged. The roles use calibrated camera and tactile tools and timed messages. The code chooses when to look, signal, recover, maintain and act. This tests offline program generation with live closed-loop observations. It does not test a separate model call at every simulation step. The [revision log](models/README.md) records rejected submissions, the first Panda error and unsuccessful policies.

| Model | Panda | UR5e | xArm7 | Mixed | Best trial |
|---|---|---|---|---|---|
| GPT-6.3-Astra | 8/8 twice | 8/8 twice | 8/8 twice | 8/8 twice | [106.26 s film](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v2/astra.mp4) · [state](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v2/astra.npz) |
| GPT-5.6-Luna | 8/8 twice | 8/8 twice | 8/8 twice | 8/8 twice | [94.92 s film](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v2/luna.mp4) · [state](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v2/luna.npz) |

In all 16 final trials the models had zero marks. Each of the 128 advances was checked against the sign B observed, the command B delivered and the direction physically registered for A. The per-action timings are in [outcomes](models/outcomes/), with one column per sub-goal in [trials.csv](models/trials.csv). The revision counts differ, so timings are not a fair comparison of the models' first-attempt ability.

## 6. It is like the game

**Yes under the guide's completeness and coverage criteria.** A fresh picture-only session saw only the four new stills. It recognized a timed three-role cooperative puzzle, the selectors, directional controls and strikes, but could not name the title and level unambiguously. It noted partially obscured controls and small text. The 04 sign was not taken as identification.

The comparison unit is one full level, from the original closed van case to the results screen in Level 4. The [20-line inventory](../RULES.md#kept-changed-left-out) compares the campaign configuration and available playthrough evidence. I counted 11 retained, 8 changed and one omitted item. At half weight for an adaptation, this yields 15/20 or 75%. The abstract fixture, calibration, original printed mapping, touch-based replacement for the close-range cue, constrained radio and physical signs are documented adaptations.

| Question | Answer | Evidence |
|---|---|---|
| 1. Recognizable from pictures alone? | No | The independent assessment above. |
| 2. Complete? | Yes | The Panda win starts with a closed case and clears all eight inputs in 110.45 s. The mixed win clears at 123.61 s. |
| 3. All material elements? | Yes | Both objectives, time, strikes, faults and independent service constraint are present. A loss occurs at 27.08 s in the Panda and mixed films. |
| 4. Do the robots do the work? | Yes | In the mixed film, B contacts a loose ball at 53.07 s. A physically probes six pins and registers the first direction at 73.20 s. |
| 5. Original scoring completely verified? | No | The percentage is a benchmark diagnostic. The letter-grade thresholds, exact original stop cost and reset scope are unresolved. |
| 6. Materials? | Yes | The four stills show wood, laminate, metal and textured cabin details. |
| 7. Lighting and shadows? | Yes | Window fill and work lights are visible, and the functional outage starts at 45 s. |
| 8. Shapes? | Yes | Actual robot, panel, sleeves, fruit and drape geometry. Limits on small text, hard contact shoes and the UR5e linkage are documented. |
| 9. Finished environment? | Yes | Cabinetry, window folds, floor, shelf hardware and an exterior background enclose the task. |
| 10. Same renderer? | Yes | All three physical views and the main B seat share the same scene and [rendering path](../env/optics.py). The relay view switches to the actual wrist or head camera. |

Level 3/5, pictures 5/5. These are self-assessments. The two missing points are disclosed in the form.

## 7. A person has looked at it

**Not checked.** The required review by the contributor is pending for this version's [eight full films](https://github.com/2019wakeup/Game2Sim/releases/tag/field-relay-04-evidence-v2) and [four pictures](https://github.com/2019wakeup/Game2Sim/tree/2a27905543b1c85bce3de9e877c42f9e669aead5/images). The video decoder, robot trajectory audits and other AI reviewers do not fulfill that requirement. No statement has been made on the contributor's behalf.
