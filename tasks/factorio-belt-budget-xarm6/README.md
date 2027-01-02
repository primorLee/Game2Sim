# Factorio: Reserve the iron that the belt line still needs (native UFACTORY xArm6)

## Task

- **Task ID:** `factorio-belt-budget-xarm6`; catalog part: from ore to plates, gears and the first belt.
- **Ability:** long-horizon planning with a finite irreversible resource allocation. Choose a gear budget of four plates, preserving two direct iron plates for two belt batches, versus consuming all six in gears. Fuel, ore, products and four shipments use physical parts.
- **Scope:** an originally authored compact production workcell. Not a replica of the commercial game's map or artwork. See [Rules](RULES.md) and [source/provenance](ASSETS.md).
- **Contribution:** Xiao Cui (@2018cx); AI-assisted implementation and measured native simulation. Neither physical-hardware testing nor original-game performance equivalence is claimed.

## Environment

Pinned PyBullet 3.2.7 CPU DIRECT, Python 3.11. Actual UFACTORY xArm6, six native revolute arm joints and two prismatic Franka Hand slides. The hand is mounted using a real 30 mm thick, 56 mm diameter, 90 g mechanical adapter; the simulation uses the original dependency arm and hand meshes, not a renamed Panda arm. Deterministic inertia projection corrects two invalid source inertia tensors without changing geometry, mass or center of mass. The source joint torque caps are 50, 50, 32, 32, 32, 20 Nm and each native arm velocity ceiling is 2.4 rad/s. The 16 N finger motors use a 0.044 m/s commanded jaw speed; actual settle control limits native rate to 0.046 before a low-clearance fixture contact is released, below the 0.05 m/s hand limit. Its physical low-clearance guard uses actual pose, closest points and measured hand speed, retaining up to 60 native ticks of the slow phase. Joint progress is synchronized through contact, and the real 0.975s jaw dwell allows the slides to settle. This does not modify the game state or score. The model's nonadjacent collision is enabled; fixed/parent shells are documented. No grasp weld, teleported part, or physical state reset during normal actions. Actual bilateral friction holds parts.

Across seeds 41–56 the same shared workcell layout varies rack/fixture positions while preserving the decision and terminal conditions. Three causal non-grasp/place action kinds are actual opening of a guided furnace hatch, pulling of a guided output drawer and pressing a spring selector. Their contacts and displacements, not skill labels, unlock required recipe/material access. Four final belt shipments score actual settled physical deliveries. Six plate conversions, two gear conversions, two belt batches and four delivery events are fourteen scored production/delivery milestones, in addition to the three required physical interface milestones.

The public process API exposes native overview/wrist RGB cameras, TCP pose, eight native joint/slide positions and production panel; reference code also reads true fixture and part location for feasibility testing. `observe` reads the state, `move` commands Cartesian target coordinates within workspace, `grasp`/`release` command native jaws, `wait` advances bounded time and `quit` ends the session. No action sets a game mechanism or score directly.

## Run it

From repository root, using Python 3.11:

```bash
pip install -r tasks/factorio-belt-budget-xarm6/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/factorio-belt-budget-xarm6 --again
python skills/game2sim/scripts/run_trials.py tasks/factorio-belt-budget-xarm6 --replay --seeds 41
python skills/game2sim/scripts/check_task.py tasks/factorio-belt-budget-xarm6 --strict
cd tasks/factorio-belt-budget-xarm6
python -m unittest discover -s tests -v
python -m env.trial --serve --seed 41
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `reserve_plates` | 16/16 | 0 | 195.65 | 4 | 100 |
| Losing plan | `all_gears` | 0/16 | 0 | 175.43 | 0 | 0 |
| Losing plan, tested rule off | `all_gears` | 16/16 | 0 | 194.54 | 4 | 100 |
| Shortcut | `raw_delivery` | 0/16 | 0 | 32.81 | 0 | 0 |
<!-- /results -->

The original published physical runs and native full recordings were generated on runtime `c6602d7598` and exact matrix source commit `b2bacc215261e475d363655e44e0631eeca00a4f`. The official matrix tests wins, the genuinely losing all-gears decision, the one tested direct-plate rule switched off, and the unprocessed-material shortcut. All initial seeds and scoring gates are shared across the three independent real arm models.

- [Exact official matrix and event traces](results/trials.csv).
- [All sixteen native winning full-state recordings plus motor receipts](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/second-recordings.tar.gz).
- [Actual native per-winning action and every-solver-tick manufacturer-rate / configured effort audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/second-motor-review-b.json).
- [Current native win 720p, seed 41](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/second-win-41.mp4), [native camera/state sidecar](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/second-win-41.camera.jsonl), [camera/media manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/second-win-native-media-manifest.json).
- [Whole native workcell](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/second-native-start.png), [actual held part](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/second-native-held.png), [native drawer opening](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/second-native-drawer.png), [native wrist camera](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/second-native-wrist.png).
- [Plate](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/second-product-plate.png), [gear](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/second-product-gear.png), [belt](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/second-product-belt.png).
- [Strict checker receipt](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/second-strict.log) · [aggregate checksums](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/second-aggregate-SHA256SUMS.txt) · [media checksums](https://github.com/2018cx/Game2Sim/releases/download/game2sim-factorio-three-robot-oem-hand-20270102/second-win-SHA256SUMS.txt).

Earlier public media were made with other revisions and are not evidence of this runtime. The retained original native footage is direct Bullet replay of actual measured raw state, with time-preserving event sampling, not recreated game artwork.

## Work record

Xiao Cui (@2018cx), task and evaluation direction; GPT-6.2 Sol-assisted task engineering, physical test generation, QA and documentation. Reproduction/validation on cloud native CPU runners is machine-verified. No formal human review or acceptance is asserted.

## Official replay compatibility (console output only)

Current runtime digest `fced35adc9`; native evidence media were produced on the previous digest `c6602d7598` and remain untouched. The compatibility change adds an output line boundary after `sim.close()` because Bullet leaves a warning mid-line; it also makes physical unit test discovery conditional on installed native dependencies. There is no simulator, robot, policy, scene, scoring, or rule change. [Independent validation run](https://github.com/2018cx/Game2Sim/actions/runs/53271634029) regenerated all 64 official rows, verified *every* non-source-metadata field and every event trace byte against the preceding run, independently replayed all 64 again through the upstream runner, and measured 2,300,259 real solver ticks with zero rate or effort overruns. All 16 genuine winning raw recordings were regenerated and their entire decompressed bytes are SHA-256 identical to the prior immutable recordings. Consequently the original direct footage remains native source-state evidence for the physically identical current runtime; its original recording SHA and source digest are explicitly retained. [Complete current compatibility audit](results/native-stdout-compatibility-audit.json).
