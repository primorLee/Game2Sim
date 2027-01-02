# Factorio: Reserve the iron that the belt line still needs

A single robot opens the physical furnace hatch, feeds the furnace and turns six ore into four transport belts. It physically pulls the output drawer, selects the belt recipe by depressing a spring-mounted selector, allocates four plates to gears and routes the other two directly to the belt cell: crafting all six into gears irreversibly exhausts a required input in this finite build. Completion requires placing four actual belt tokens into a shipping socket.

## Task

- **Task ID:** `factorio-belt-budget`; source-game catalog ID `factorio`.
- **Ability:** Long-horizon planning under finite, irreversible shared-resource allocation.
- **Decision:** Before moving the plates, select a whole-batch gear budget of four or six.
- **Contribution record:** Xiao Cui (@2018cx), task direction and project contribution; assistant-generated implementation and evaluation disclosed below. Do not treat this candidate as human-approved or maintainer-accepted.
- **Game-rule adaptation:** [Recipes, numbers, departures, and source links](RULES.md); [asset provenance](ASSETS.md).

## Environment

Headless PyBullet 3.2.7 CPU, Python 3.11, Linux x86-64. No GPU, game files, network access or account is required once dependencies are installed. A compact two-row semicircular workcell uses the actual Franka Emika Panda robot in the pinned PyBullet model: seven native revolute arm joints and two native prismatic fingers, with native slide synchronization but no object coupling. The live robot is velocity- and force-limited (87 N·m for proximal joints 1–4 and 12 N·m for distal joints 5–7, and native 16 N finger motors); the actual solver-rate limits are 2.10 rad/s per arm joint and at most 0.05 m/s per individual native finger. Every native solver step, including initial settling, is audited in the current matrix. It uses a separate meshless IK scratch instance solely used to solve target angles, never to reset the live mechanism during actions. The native fingers share a parallel slide synchronization constraint, and the simulator uses no workpiece constraint. Two finger contacts and ordinary Coulomb friction are needed to lift each piece. Round 46 mm workpiece carriers are standardized physical fixtures, with matching visible materials. The arm collision engine enables nonadjacent self-contact, except one proven fixed-shell overlap in the pinned wrist. The actual part release and settled-pad detection remain the only input mechanism. Grip does not attach or snap anything to the gripper. Released bodies can slide, fall or miss. A port requires settled, unheld physical contact before accepting a typed token. A dedicated spring-mounted recipe selector requires >9 mm physical deflection while a jaw contact is sustained for four samples; no action API can set the assembler state directly. Only recipe/input/delivery state transitions create or consume bodies.

Random seeds 41–56 shift all station and rack positions within bounded envelopes, changing each pickup/placement route without changing the recipe budget. The reference scripts may see true body and pad coordinates to test feasibility, not perception. The public policy does not get them.

### Public policy tools

From the task folder, launch `python -m env.trial --serve --seed 41`. It reads one JSON object per line; the initial response and each accepted action return two Base64 JPEGs (`overview` rig camera and `wrist`), TCP XYZ and seven joint-angle plus two finger-position proprioception, visible production counts, delivery gauge, selector lamp state, and simulated clock. Use these tools:

| Tool | Input and behavior |
|---|---|
| `observe` | Read both cameras and production panel without advancing the simulation. |
| `move` | `x_m,y_m,z_m` in workspace meters: ±0.72, ±0.72, and 0.035–0.40 (not every Cartesian point is IK-reachable). Motion is joint-motor limited; carry high at about z=0.235 m. |
| `grasp` | Close both jaws with limited force. Use after aligning the open gripper around a piece. |
| `release` | Open the jaws; gravity, contact and station rules determine the outcome. |
| `wait` | Advance up to 60 simulated seconds. No wall-clock thinking time advances physics. |
| `quit` | End the API session. |

The overview camera is top-down. The wrist camera eye/target is rigidly defined in the Panda TCP frame using forward kinematics; image roll is aligned against world Y. Two arc rows of ports radiate from the base. Inner row, angle increasing from -99° to +99°: coal feed, ore feed, plate output, gear input, gear output, belt plate input, belt gear input, belt output. Outer row: coal stock, six ore carriers, second belt output and four shipping docks. Colored fixture labels identify each function. Material centers are about z=0.061 m; carry above z=0.235 m. Amber spring selector near (0.40, 0.0) turns green upon actual contact/depression. Pad positions vary by ±6 mm per seed; no exact coordinate disclosure. [Nominal layout](env/layout.py). The 4-item, two-batch allocation differs from #44’s one-pair proposal: both distinct belt output docks and four separate shipping placements are required, fuel must be physically supplied, and six ore carriers are individually transported.

## Run it

```bash
python3.11 -m venv .venv
. .venv/bin/activate
pip install -r tasks/factorio-belt-budget/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/factorio-belt-budget --try nothing --seeds 41
python skills/game2sim/scripts/run_trials.py tasks/factorio-belt-budget --replay --seeds 41
python skills/game2sim/scripts/check_task.py tasks/factorio-belt-budget
```

For a new simulated policy add a named callable to `policies/plans.py` and run `run_trials.py … --try NAME --seeds 41`, or use the public process API from another language. The reproducible trial and annotation generator are local; no third-party input files are needed.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `reserve_plates` | 16/16 | 0 | 167.12 | 4 | 100 |
| Losing plan | `all_gears` | 0/16 | 0 | 147.54 | 0 | 0 |
| Losing plan, tested rule off | `all_gears` | 16/16 | 0 | 166.01 | 4 | 100 |
| Shortcut | `raw_delivery` | 0/16 | 0 | 33.5 | 0 | 0 |
<!-- /results -->

- **Sub-goals:** every winning complete run performs six plate conversions, two gear conversions, two belt batches, and four shipments. Three independent non-grasp/place kinds are opening the native furnace hatch, pulling the native output drawer with bilateral finger contact, and sustained physical pressing of the selector. Fourteen actual recipe/delivery landmarks are the conservative lower bound of scored subgoals; grasp/place are not counted.
- **Controls:** comparison changes only one initial batch-budget choice; both plans first engage the same physical selector. Disabling the direct iron-plate ingredient leaves all movement skills, gear costs and score unchanged. In the third control, attempt actual ore deliveries; separately disable the typed delivery guard to show the same shortcut can score if not rejected.
- Previous immutable revision's videos: [win, seed 41](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-win-41.mp4) and [loss, seed 41](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-lose-41.mp4).
- **Earlier public replay data:** [20 Hz state and contact recordings for all 16 seeds](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-recordings.tar.gz); [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-manifest.json); [whole scene](evidence/whole-scene.png), [handled objects](evidence/objects-closeup.png), [robot working](evidence/robot-working.png), and [exact policy-facing wrist](evidence/robot-camera.png).
- **Not verified:** relative win/loss or time equivalence in the original game, performance on trained or API models, or physical hardware. Release contacts and friction are simulated, not measured hardware dynamics. These are numerical simulation feasibility trajectories, not hardware operation or hardware safety certification. Machinery internals are not simulated: settled input contact begins a timed recipe, and its completion adds a new physical part to a free output pad. The industrial scene is original, not the game's artwork.

## Work record

- Contributor: Xiao Cui (@2018cx), task scope selection, project direction and review-driven requirements; AI-assisted implementation and local validation. No personal human replay is claimed.

- GPT-6.2 Sol assisted with the draft rule decomposition, mechanics, physics implementation, tests, and packet preparation. Original scope and benchmark qualification are reviewed separately; no unverified human testing hours or operator study are claimed.
- [Development notes and unresolved limits](NOTES.md).

The previous public evidence's source commit d803d6076e7cdbe5e6849e16f70cb37421b717a3 is included in the [source archive](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-source.tar.gz); [bundle checksum](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-source-SHA256SUMS.txt). Replay code digest c3b2a194b4.


## Historical fixed public archive

[Winning replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-win-41.mp4) · [Losing replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-lose-41.mp4) · [17 complete recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-recordings.tar.gz) · [Runtime source bundle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-source.bundle) · [Evidence manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/factorio-panda-manifest.json) · [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-20270101/game2sim-factorio-panda-20270101-SHA256SUMS.txt) · [Fixed public archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-factorio-panda-20270101). The older public media above are tied to runtime `d803d6076e7cdbe5e6849e16f70cb37421b717a3`. No account is required.


## Visual and camera audit

- [Actual whole scene](evidence/whole-scene.png), [fixture and workshop context](evidence/scene-lighting.png), [working robot](evidence/robot-working.png), [handled object](evidence/objects-closeup.png), [actual model fixed overview](evidence/model-overview.png), [actual model wrist](evidence/robot-camera.png), and native [plate](evidence/product-plate.png), [gear](evidence/product-gear.png), and [belt](evidence/product-belt.png) on the physical output ports.
- The replay panes embed the same 512×320 JPEGs and lighting as the model. Both panes resize uniformly; timing and source hashes are recorded in a JSONL sidecar. A native grasp with ore has exact post/pre-contact parity at consecutive physics ticks (timings in the parity evidence); the audit rejects swapped cameras, preceding frames and nonuniform resizing.
- Across five material variants, 5,000 seeded grasp-band rays match within 3 mm (worst 2.027 mm); 5,000 body-angle rays match within 10 mm (worst 8.367 mm). All 10,000 agree on hits. In the recorded trajectories, a separate reconstruction checks the robot’s collision AABBs and bounded workpieces against the major decorative boxes at sampled poses; it does not certify arbitrarily commanded trajectories or the intervals between samples.

Restore the local evidence independently with `python tools/native_images.py evidence`, `python tools/audit_contact_appearance.py`, and `python tools/audit_camera_parity.py` from this task's directory. To regenerate the complete win clip and time sidecar, use `python tools/replay_media.py --condition win --seed 41 --video candidate-win.mp4 --trajectory candidate-win.jsonl.gz`; for a shorter full-timeline preview add `--mode compact`, which densifies important events but does not skip intervals. Add `--video candidate-win.mp4` to the camera audit to check the encoded clip. Use `--condition lose` for the stopping case. The evidence-folder README distinguishes current native files from the older fixed public media.

[Published visual-v2 predecessor](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-factorio-panda-20270101-realism-v2) used the earlier physical runtime `915fe93` and should not be used as evidence of the hardware-conformance revision.


## Historical fixed robot-revision evidence

[Winning clip](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-win-41.mp4) · [Losing clip](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-lose-41.mp4) · [17 complete recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-recordings.tar.gz) · [Frozen source bundle](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-source.bundle) · [Camera parity audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-camera-parity.json) · [Visual/contact ray audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-contact-appearance.json) · [Sampled swept clearance](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-swept-clearance.json) · [Exact trajectory audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-trajectory-audit.json) · [Every-tick native speed audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-runtime-speed-240hz.json) · [Actual native self-contact](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-self-contact.json) · [Five actual isolated materials](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-empty-cell.json) · [Clean checkout replay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-clean-checkout-replay.log) · [Winning 24-frame audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-win-41-contact-sheet.png) · [Losing 24-frame audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-lose-41-contact-sheet.png) · [Loss camera parity](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/factorio-panda-loss-camera-parity.json) · [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-panda-conformance-v3-20270101/game2sim-factorio-panda-conformance-v3-20270101-SHA256SUMS.txt) · [Fixed public archive](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-factorio-panda-conformance-v3-20270101). All media are tied to the exact evaluated runtime `d01944d799ccd1318cb46ec01b3d591cbce1a75b`. No account is required.

## Current physical interface and OEM hand-rate revision
Real opening/pulling/pressing mechanics. Fourteen source recipe/delivery milestones plus three required interface actions; grasp/place not counted. Prior release imagery and scores are historical, not this source. See MECHANISM-PLAN.md.


### Exact current native validation

The previously recorded physical runtime was `7a58f43c13`; all 64 physical trials across seeds 41–56 independently passed the official condition checks and all 19 native tests. The 16 genuine winning recordings independently establish 14 scored subgoals and three real non-grasp/place mechanisms: opening, pulling and pressing. Every native solver step, including initial settling, was audited: 1,976,743 total ticks, native finger maxima 0.049000/0.049043 m/s, zero arm-effort, arm-rate or finger-rate exceedances.

[Exact motor/physical action audit](results/first-motor-review-b.json) · [official strict receipt](results/first-strict.txt). [Fresh native matrix](https://github.com/2018cx/Game2Sim/actions/runs/53261233139). The earlier releases above are historical, not reused as current evidence.

Native source-state media (physical runtime preceding the console-only compatibility revision): [winning clip](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/first-win-41.mp4) · [causal losing clip](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/first-lose-41.mp4) · [all 16 native win recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/first-recordings.tar.gz) (archive roots under `downloads/recordings/`) · [independent losing raw recording](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/first-rendered-lose-41.jsonl.gz) · [compact qualification](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/first-compact-evidence.tar.gz) · [aggregate manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/first-aggregate-SHA256SUMS.txt) · [win timing/cameras](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/first-win-native-media-manifest.json) · [loss timing/cameras](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/first-lose-native-media-manifest.json). The current four title-free illustrations are the [whole scene](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/first-native-start.png), [actual output belt](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/first-product-belt.png), [native robot at work](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/first-native-held.png) and [native policy wrist reconstruction](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/first-native-wrist.png). Both videos are rendered from actual recorded joint/part/fixture poses and recorded native camera parameters in a separate viewer; physical clock is preserved in material-event windows and acceleration is disclosed for quiet intervals.

## Official replay compatibility (console output only)

Current runtime digest `efe81e7238`; native evidence media were produced on the previous digest `7a58f43c13` and remain untouched. The compatibility change adds an output line boundary after `sim.close()` because Bullet leaves a warning mid-line; it also makes physical unit test discovery conditional on installed native dependencies. There is no simulator, robot, policy, scene, scoring, or rule change. [Independent validation run](https://github.com/2018cx/Game2Sim/actions/runs/53271634029) regenerated all 64 official rows, verified *every* non-source-metadata field and every event trace byte against the preceding run, independently replayed all 64 again through the upstream runner, and measured 1,976,743 real solver ticks with zero rate or effort overruns. All 16 genuine winning raw recordings and the recorded losing trajectory were regenerated and their entire decompressed bytes are SHA-256 identical to the prior immutable recordings. Consequently the original direct footage remains native source-state evidence for the physically identical current runtime; its original recording SHA and source digest are explicitly retained. [Complete current compatibility audit](results/native-stdout-compatibility-audit.json).
