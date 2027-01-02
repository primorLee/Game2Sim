# Car Mechanic Simulator 2021: A complete small Normal Order

Complete a single authored regular engine service order, from the live offer
through physical wrist-camera diagnosis and qualified repair to actual Finish
Order and credit payout. This is a complete small Normal Order instance,
not the first Story Order, a named licensed car, a reproduced source seed,
or a full commercial game/vehicle. The scene is originally authored.

## Task

- Ability: **Understanding mechanisms; long-horizon.** Three independent
  native action kinds excluding grasp/place: opening a hinged bonnet,
  pulling two guided snap-retainers, and pressing spring controls. Actual
  retainers, cover fit, removal, installation and restoration are enforced
  physically. There are thirteen unique scored milestones.
- Models: Franka Emika Panda + native Panda Hand; KUKA LBR iiwa 14 R820 +
  native Franka Hand adapter; UFACTORY xArm6 + the same separately sourced
  native Franka Hand adapter. Each has its own exact source folder.
- All model variants share the identical seeded scene, object mechanics,
  inventory conditions, order rules, scoring, and physical geometry.
- Authors: Xiao Cui (@2018cx); AI-assisted implementation/QA as documented.
  Real robot assets and manufacturer caps are documented per variant.

- This folder uses **Franka Emika Panda + native Franka Hand**, exact runtime `62a50ed2db`.

## Environment

Regular orders vary in repair complexity, expire before acceptance, expose
initially unknown faults, require acceptable durability and reassembly, and
pay credits when finished. This authored small order selects just one air
filter under engine-related repairs; eligible stock is already available.
Physical pressing replaces the phone/Finish Order UI. The authored offer expires at 30s if not accepted; the full round
has an absolute authored 420s simulated deadline from reset. The chosen spare threshold is
80%; actual seeded stock has 92% and 48%, worn element 12%. Finishing once
adds 120 authored credits to 100 initial. No duplicate payout.
See source evidence and structured 17-feature comparison. No exact source
game footage/asset is reproduced.

A front-hinged service fixture is a physically plausible original adaptation
(Source support: official CMS2021 DLC includes BMW 2002 Turbo; manufacturer
history https://www.press.bmwgroup.com/usa/article/attachment/T0102981EN_US/151688#page=9,
marketed specific real car front hinged reference). All native fixed visible
3D props have matching primitive or mesh collision. The filter consists of
a rigid supported cartridge and seven exposed spring-supported compliant
paper faces; its unchanged outer frame supports friction grasp and the
compliant material has real bounded deflection. Mounted tires have individual
native compliant radial sectors. Surface markings are textured flat stencils,
not physical solids. The JOB and PROP 32mm captive cylindrical switches have genuine native URDF travel from −22 to +2 mm, a limited 2.2N return spring, 0.35m/s physical rate cap, and every-solver-tick native travel/effort receipts. The
native hold-open state and latch contacts are actual
constraints, not artificial robot grasp attachment. No state/pose resets
during qualifying actions.

## Public player interface

Use python -m env.trial --serve --seed 81 for two genuine native camera views,
measured TCP and movable-joint positions, current visible part geometry and
bilateral-contact status, measured mechanism travel and handle positions,
current inventory/condition, order state, credit balance and actual outcome.
Inputs are JSONL observe/move/grasp/release/wait/quit. Cartesian targets
bounded in the documented workspace and executed with native IK and
force-limited joint motors. grip() supports actual bounded normal effort in
the native interface; the command-line grasp uses the qualified default.
The optional player-only `tools/public_player.py` adapter exposes the same physical Cartesian target plus a bounded wrist roll offset in [−0.35,+0.35] radians and bounded grip effort; it never sets joint/body poses, score, clock, or scene state. Actual native orientation smoke checks verify these affordances. No reference plan or privileged simulator access is exposed to blind players.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `qualifying_spare` | 16/16 | 0 | 291.7 | 1 | 100 |
| Losing plan | `under_condition_spare` | 0/16 | 0 | 296.68 | 0 | 92.31 |
| Losing plan, tested rule off | `under_condition_spare` | 16/16 | 0 | 290.48 | 1 | 100 |
| Shortcut | `submit_untouched` | 0/16 | 0 | 22.16 | 0 | 7.69 |
<!-- /results -->

## Evidence

64 exact native trials, 16 full 13-goal wins and 3,462,245 genuine solver ticks, all reference/negative-control hardware and native fixture audits passed.
[Current native win video](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-normal-order-three-robots-20270102/normal-v21-panda-win.mp4).
[Current native wrong-condition loss](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-normal-order-three-robots-20270102/normal-v21-panda-lose.mp4).
[All current exact full recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-normal-order-three-robots-20270102/normal-v21-panda-recordings.tar.gz), [native strict, rate and per-trial receipts](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-normal-order-three-robots-20270102/normal-v21-panda-native-receipts.tar.gz), [SHA-256 manifest](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-normal-order-three-robots-20270102/normal-v21-panda-SHA256SUMS).
Four direct native stills:
- [Whole workbay](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-normal-order-three-robots-20270102/normal-v21-panda-shop.jpg)
- [Handled object close-up](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-normal-order-three-robots-20270102/normal-v21-panda-airbox.jpg)
- [Robot at work](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-normal-order-three-robots-20270102/normal-v21-panda-held-lid.jpg)
- [Actual native model wrist view at filter examination](https://github.com/2018cx/Game2Sim/releases/download/game2sim-car-normal-order-three-robots-20270102/normal-v21-panda-native-model-camera-4-wrist.jpg)
See SOURCE-COMPARISON.md and PHYSICAL-INVENTORY.md for source-scope and native physical geometry; see the combined self-check and separate independent player-run evidence for real model outcomes and their safety measurements.

## Run it

Use the current repository official Game2Sim run_trials.py and
check_task.py against the exact named task folder (Python 3.11,
PyBullet 3.2.7 pinned). No GPU or private server is required.

## Work record

AI-assisted authored implementation and actual native validation. Formal review remains independent.
