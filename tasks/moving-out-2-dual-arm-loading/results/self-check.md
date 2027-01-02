# Timed loading · evidence from 2 January 2027

The three directories have the same relative paths. In commands below, use the repository root with `S=skills/game2sim/scripts` and set `T` to each of the three task paths in turn. The directory without a suffix is Panda, the others end in `-iiwa14` and `-gen3`. Use `P=tasks/moving-out-2-dual-arm-loading` for the primary task. No original game files are used.

## 1. Coverage

The January rules are incorporated by merge `7248863` from upstream `85b98c5`. Trial code is `dbd2042`. Check the [public archive](https://github.com/ZZongzheng0918/Game2Sim/releases/tag/moving-out-2-loading-v3), [submission](https://github.com/primorLee/Game2Sim/pull/18) and the [source comparison](../RULES.md#kept-changed-left-out).

| Requirement | Evidence |
|---|---|
| Complete level | [Rules](../RULES.md) follow a timed house-to-truck move, from a fresh room to a pass star or timeout. See the qualifications in item 6. |
| Length | [Win 6101](traces/win-6101-0.jsonl) has five distinct credits. Joint lift and travel give 4,420 dual-support samples during transport. The separate supported slide advances the released case 238 mm. Three actions excluding pick and place. |
| Seeds | In each [task card](../task.json), 6101–6116. [Table](trials.csv) has four conditions per seed plus wins on 6201–6208. 72 rows per model, 216 overall. |
| Three models | Panda, KUKA LBR iiwa 14 R820, Kinova Gen3 7-DoF. Same model on both sides of each trial, with a parallel Panda Hand. |
| Existing arms | [Adapter](../env/arm.py#L22), [licenses and pinned downloads](../ASSETS.md). Generic planar base described in [NOTES](../NOTES.md#plant-and-measurements). |
| Things | [Compiled inventory](self-check/inventory.py), free bodies, contact masks and concessions below. |
| Scene | [Preview accepted](https://github.com/primorLee/Game2Sim/pull/18#issuecomment-8281050525) for the dock. The room, larger start variation and contact checks are subsequent changes. |
| Pictures | [Whole](../media/scene.jpg), [close](../media/close.jpg), [carry](../media/carry.jpg), [onboard](../media/onboard.jpg), [push](../media/push.jpg), [finish](../media/finish.jpg). Six per pair, 18 total. Native MuJoCo in every view. |
| Videos | Three 61.40 s full wins and one 86.95 s timeout with a separate collision excerpt. H.264 at 1280 × 864 and 20 fps. HUD shows the clock, five credits, pass star, score, model, seed, plan, speed and onboard image. Two model videos below. |
| Recordings | ZIPs with 28, 27 and 27 state tapes include all 72 seed wins, three companion conditions per pair at 6101 and one Panda collision probe. Twelve additional bilateral no-push tapes. [Schema](../RECORDINGS.md). |
| Model access | [Four RGB feeds](../env/tools.py#L28) or [script queues](../env/motion.py#L238) with [player materials](models/PLAYER.md). |
| Self-check | This report and [ten questions](../SELF_REVIEW.md). The author supplies item 7. |

Used `BAY_CAMERA_TEST=1 MUJOCO_GL=osmesa python "$S/check_task.py" "$T" --write --strict`. All three folders passed with 26 tests each. Checked the archives with ZIP CRC and SHA-256, opened the NPZ with pickle disabled and compared [events and samples](../audit.py) against the trials. Each folder had 24 distinct starts, 72 matching traces and 145,924 state samples. Across the 216 trials the largest penetration was 0.691 mm. No trial in the table activated the protective stop. All 216 NPZ files matched their checksums before the stop was introduced. Development collisions changed and were recorded again.

## 2. Independent reproduction

Cloned the committed result tree from the test branch into an empty directory with `git clone --no-local --depth 3`. Followed [setup](../README.md#run-it) in a new Python 3.12.14 virtual environment. Used a local mirror of the pinned wheels (MuJoCo 3.4.0 and NumPy 2.5.3) and seeded the downloads cache. `python fetch_models.py` verified the digests of 69 Panda files plus 15 iiwa and 10 Gen3 files where applicable. A publication-only history cleanup removed an internal merge path. The two simulator trees are identical. Running the official trial generator again at `dbd2042` reproduced all 216 NPZ checksums and all event files. All table fields except the commit label matched. This tests a clean checkout and packages with cached assets. It does not measure an uncached network download.

```sh
python "$S/scan_layouts.py" "$T" --seeds 5600-5799
python "$S/run_trials.py" "$T" --replay
python "$S/run_trials.py" "$T" --replay --seeds 6101
python "$S/run_trials.py" "$T" --replay --seeds 6208
python "$T/audit.py" --tapes "$T/recordings"
```

The full replay was partitioned using `--part j/24` for j from 1 to 24. The 72 shards all matched exactly, 216/216, including event streams. In separate calls 6101 repeated all four conditions and 6208 repeated the extra win for every pair, another 15/15 matches. All 216 full state files also matched the clean-clone copies by SHA-256. No relaxed comparison flags. An additional timed Panda `--replay --only win --seeds 6101` took 36.856 wall seconds on a shared AMD EPYC 7742 CPU. Camera-enabled tests passed 26/26 per pair. With `python -S -m unittest discover -s tests -t .`, 12 ran and 14 simulation tests skipped.

| Seed | Cabinet and initial rover Y (m) | L1 pickup Y (m) |
|---|---|---|
| 6105 | −3.01867 | −3.42560 |
| 6104 | −2.65259 | −3.02099 |
| 6116 | −2.37729 | −2.82425 |

[Layout generation](../env/layout.py#L27) changes individual pickup positions, the whole row and delivery targets. Initial travel to the lip changes by 641 mm across these examples. The [200-layout scan](layouts.csv) gives 25.779–29.054 m of summed direct cargo displacement, 0.613 m maximum nominal grasp reach, 0.042 m minimum approach clearance and no flagged layouts per pair. This is a geometric screen.

## 3. Work, points and exploits

[Rules 10–70](../env/rules.py#L10) and [detection 31–91](../env/detect.py#L31) run at 500 Hz. The choice of plan is absent from the detector.

| Event | Measurement | Test |
|---|---|---|
| Entry | The projected rigid envelope fits completely inside a receiving rectangle. Entry alone is unscored. | `lip_only`, `no_push`, `fling`, held carton |
| Delivery | A positive force above 10 µN from that stand, no robot contact, translational speed under 0.01 m/s and angular speed under 0.1 rad/s. Require 125 uninterrupted intervals. | `drop`, `empty_both`, `beside`, `remote`, `shortcut`, single arms and open hands |
| Score and loss | A set keyed by cargo ID gives 20 points per item. Any failed condition clears the dwell and revokes credit. No separate reward for driving, lifting or pushing. | `duplicate`, `simultaneous`, [revocation and re-entry](../tests/test_rules.py) |
| Completion and timeout | Five simultaneous credits give the pass star. The last tick at 105 s is eligible. Otherwise time runs out, or the administrative 175 s cap applies with the clock off. | `nothing`, `wait_then_move`, `blind_start`, serial and clock-off serial |
| Prohibited award | Only the deliberately relaxed delivery control latches raw entry. Invalid credits are logged explicitly. | `--try shortcut --off delivery` |
| Actuator stop | An opposing robot-body contact with solved force opens the jaws and brakes the drives. It neither scores nor ends the level. | [Before and after](self-check/incident.csv), `simultaneous` |

All three official comparisons pass on all pairs. On each pair the staggered policy finished 16/16, serial 0/16, serial with only the deadline off 16/16 and the held-item shortcut 0/16 at 80 points. Eight further wins per pair use new seeds. The separate [58 controls per pair](controls.csv) include a 1.6 s gap that worked 4/4, zero departure gap that failed 4/4 after a collision and [bilateral push omission](no_push.csv) at 80 points 4/4. A direct placement or a legal push that physically delivers an item is allowed. The schedule has no score of its own.

In a disposable checkout we appended [these probes](self-check/probes.py) to `policies/plans.py` and ran a new process per row with `python "$S/run_trials.py" "$T" --try NAME --seeds 6101`. The perturbations change only the motion references, including requesting seed 6102's path on 6101. We compared all 57 tapes with the event streams and final credits. [Per-item results](self-check/challenges.csv), where a 1 means 20 points.

- All three pairs scored zero for no action, waiting, offset grasps, empty jaws, early release in transit, attempted throw near the truck, rest on the unscored lip, applying a different start's path, or acting from the parked base.
- Repeating L1 scored only for the three distinct loads actually delivered. Each solo or single-open-hand attempt earned 40, simultaneous motion 20 and omitted push or final held carton 80. No ordinary trial credited a currently touched object in the recorded samples. Under relaxed entry alone each robot scored 100 with five invalid credits. The 54 ordinary probes all timed out with zero invalid credits.
- Maximum penetration in these deliberate challenges was 13.58 mm on a failed open-hand test. Contacts at impacts are approximate. Neither failure statistics nor the controls enter the paired timing estimate.

## 4. Compiled bodies and contact checks

We examined the six types of views in each task, the full event traces, and the films at every grasp and at intervals no longer than nine seconds. Replay and measurement use the same contacts. The spectator camera and onboard frames are rendered with MuJoCo. Only labels, timing, HUD and inset composition are added.

```sh
python "$P/results/self-check/inventory.py" "$T"
python "$P/results/self-check/drop.py" "$T"
```

The first command loads both compiled models. It verifies equality of masses, collision masks and dimensions, and matches the centres and extents of 1,293 explicit visible/solid pairs per model, including textured boxes. The CSV records actual contact bits, not just a visual group. A visible mesh with zero contact bits can have a separate collision geom. The pair field gives its ID for generated hulls. Menagerie parts and applied layers use the owner's solids. Unnamed geoms get their compiled number.

| Compiled inventory | All | Visible | Contact | Explicit pairs |
|---|---:|---:|---:|---:|
| [Panda](self-check/panda-shapes.csv) | 2941 | 1583 | 1358 | 1293 |
| [iiwa 14](self-check/iiwa14-shapes.csv) | 2945 | 1515 | 1430 | 1293 |
| [Gen3](self-check/gen3-shapes.csv) | 2855 | 1501 | 1354 | 1293 |

The inventory below groups related solids by what is visible, including supports hidden behind the surface. Columns follow questions a–f of the [object check](../../../skills/game2sim/references/objects.md). Fixed means anchored to the building or stopped trailer. Jointed rigid assemblies count their mass once. Where a model uses a proxy the reason is given. No item has cloth, liquid, a soft filling, a working drawer or an unlocked hinge.

| Kind and source | a Touch | b Shape | c Weight | d Compliance | e Motion | f Travel |
|---|---|---|---|---|---|---|
| Room walls and exit, room.py 17–27 | yes | matching boxes | fixed | rigid | anchored | fixed |
| Floor and inlays, room.py 5–16, scene.py 225 | yes | slab plus sub-mm finish | fixed | rigid | anchored | fixed |
| Built-in shelves, room.py 33–44 | yes | open gaps between boards | fixed | rigid | anchored | fixed |
| Framed wall panels, room.py 45–73 | yes | box and disk relief | fixed | rigid | anchored | fixed |
| Window seats, room.py 74 onward | yes | open cubbies | fixed | rigid wood | anchored | fixed |
| Dock walls, overhead lamps and window, dock_set.py 157–262 | yes | posts, lenses and brackets | fixed | rigid, opaque glazing | anchored | fixed |
| Bollards, guards and threshold, dock_set.py 157–245 | yes | individual solids, flush marks | fixed | solid guards | anchored | fixed |
| Pallets and background cartons, dock_set.py 262 onward | yes | slats, blocks and boxes | fixed | sealed, rigid | secured freight | fixed to bound play area |
| Parked truck, trailer.py 8 onward | yes | bed, wall and jamb solids | fixed | rigid | docked | opening stays clear |
| Work stands, scene.py 221–226 and dock_set.py 90–156 | yes | deck, braces, legs and feet | fixed | rigid | anchored | clear below top |
| Case, scene.py 167–195, dock_set.py 19–37 | yes | 772 × 282 × 180 mm, flush trim | 2.45 kg | rigid thin timber case | free, gravity | six DoF, locked contents |
| Four cartons, scene.py 209–222 | yes | 216 × 162 × 162 mm | 0.48 kg each | stiff closed boxes | free, gravity | six DoF |
| Lifting cleats, scene.py 193–222 | yes | 70 × 42 × 50 mm solids | in cargo | rigid | bolted to load | fixed |
| Base and wheel assemblies, chassis.py 20–196 | yes | boxes and cylinders | 112 kg per equipped base | hard tread | bounded motors | planar slides and yaw |
| Pedestal and mast, chassis.py 197 onward, dock_set.py 39–79 | yes | separate post and crossbar | in base | rigid | base forces | bolted |
| Arms, arm.py 22 onward | yes | supplied collision proxies | published link inertias | rigid links | torque-limited servos | seven joints per arm |
| Hands, scene.py 104–119, arm.py 22 onward | yes | finger mesh and five pad boxes per finger | published hand | hard pads, compliant contacts | capped tendon force | two coupled 40 mm slides |
| Mast and wrist cameras, scene.py 194–210, dock_set.py 39–82 | yes | sensor, bracket and lens | in mounts | rigid | carrier motion | fixed to their mount |

The free items are modelled as light packed goods. The case has an assumed density averaged over its bounding volume of about 63 kg/m³ and each carton about 85 kg/m³. These are design masses for hollow goods, without a measured retail counterpart. The joint ranges and friction values are in the inventories. Arm proxies are retained from the published robots, without a metrology claim for every contour. The planar drive substitutes the accepted translation/yaw constraint for wheel rolling. Collision masks in [geometry.py 211–226](../env/geometry.py#L211) exclude wheel/road response on that constrained plane while retaining chassis-to-chassis, hand and obstruction contacts. Applied paint and labels use their supporting surfaces.

**Pose-write audit.** Searched `env/*.py` and `policies/*.py` for position, velocity, actuator, time, equality, mocap and force writes. [control.py 13–20](../env/control.py#L13) initializes the plant once. [trial.py 55–60](../env/trial.py#L55) resets the initial clock after settling. [scene.py 232 onward](../env/scene.py#L232) writes scratch IK configurations. [tools.py 39](../env/tools.py#L39) copies the read-only observation into a separate renderer. [control.py 23–53](../env/control.py#L23) writes actuator commands including arm gravity compensation. The protective stop in [trial.py 145–158](../env/trial.py#L145) changes only the next command. MuJoCo integrates the live plant. No welded cargo, applied object forces, runtime pose writes or state changes in policies.

**Step and fall checks.** All five bodies dropped from 50 mm at reset first contacted the source after 102 ms for each pair. After one second, the largest residual height error was 0.0246 mm. For seed 6101 we checked all 1,552 saved samples per pair and the every-step force and penetration summaries. Maximum adjacent displacement was 38.12 mm or less, minimum item centre height over 615.9 mm. Both hands supported the case on all 4,420 drive ticks. It advanced by 238 mm in the Panda push. All loads were released at the finish. For the 24 successful layouts per model, both hands supported all 104,410 transport ticks. Across the 174 development controls, the worst depth was 12.943 mm. The [superseded Gen3 jam](self-check/incident.csv) is excluded from the current measurements and retained for comparison.

## 5. Two independent players

[Player packet, scripts, commands and films](models/README.md) · [round-by-round points](models/scores.csv). Separate GPT-6.3 Astra and GPT-6.2 Sol sessions received only the player instructions and three four-view camera grids as test material. Each chose one queue pair for all robots. We inspected both programs, ran six `--try` attempts in an isolated checkout, returned the outcomes and removed the functions from the trial driver. No failed attempts or later rounds were omitted. Each robot scored 20 for the cabinet, L1, R1, L2 and R2, 100 total, in both tests. None triggered a protective stop or incidental contact. The best tapes are the iiwa 14 tie-breaks at 78.614 s and 76.334 s. One seed only. These are model-written tool scripts with coordinates and initial RGB, without a blind-policy claim for the supplied baselines.

## 6. Reference and pictures

A new viewer received only the final six-view sheet. The viewer correctly described a pair of movers carrying a case into a truck, then stowing cartons. It guessed the Moving Out series, could not identify the exact title or level and found the identical black/yellow grip blocks the least realistic detail. The large dock number was insufficient to identify a game. No recognition point was awarded.

[Sixteen elements](../RULES.md#kept-changed-left-out), counted against the main timed move of Billie's Bungalor using a playthrough description and public guides. 8 kept, 4 changed, 4 missing give 62.5%. [Ten questions](../SELF_REVIEW.md) give 4/5 for the level and 4/5 for pictures. Q1 and Q7 are no. Q2 is a contributor assessment of the complete mandatory move in a compact layout. The full home topology is not reproduced. A reviewer may disagree with counting a smaller room and manifest as a complete adaptation.

## 7. Personal review

On 2 January 2027 the task author @ZZongzheng0918 reported 「没有发现问题」 (I found no problems) in response to the request to review the current six videos, 18 task stills and three reset camera grids. The author confirmed the submission checks and licensing. No additional change was requested. The independent observations about hard shadows, lifting tabs and level recognition above still stand.
