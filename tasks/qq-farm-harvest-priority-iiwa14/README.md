# QQ Farm · Which two plots first?

[Seven-item self-check](../qq-farm-harvest-priority/results/self-check.md) covers all four configurations. Item 4 remains open. Seed 6 finger contacts sometimes lie more than 3 mm from the visible fruit, and leaf blades move with the shoot without bending individually. Two independent players completed all five deliveries using public price readings on seed 6.

> **Scene review pending.** The [greenhouse](SCENE.md) now uses suspended fruit. The films and the state archives below come from the same recorded runs. These are local tests on Windows. Independent maintainer verification remains open.

A mobile KUKA LBR iiwa 14 harvests five ripe plots along a greenhouse aisle. A friend can take one unit from every exposed plot on a single visit. The robot must deliver all five crops and retain at least 32 of 35 value units.

![Greenhouse overview](media/preview/greenhouse.jpg)

## Three arm models

[Franka Emika Panda](../qq-farm-harvest-priority/README.md) · [Panda with Allegro V3](../qq-farm-harvest-priority-allegro/README.md) · [KUKA LBR iiwa 14](media/win.mp4) · [Franka Research 3 (FR3)](../qq-farm-harvest-priority-fr3/README.md)

This folder runs the KUKA LBR iiwa 14 with a parallel gripper. The two Panda hands count as one arm model. Each configuration plays alone with identical seeds, scoring and decisions. See the [self-review](SELF_REVIEW.md).

The iiwa servo uses position gains of 4500, 4500, 3500, 3500, 2000, 2000 and 2000 N m/rad. Torque caps are 176, 176, 110, 110, 100, 40 and 40 N m. Damping and armature are simulation parameters. The parallel gripper comes from the Panda model. A fixed flange mount approximates the interface. Hardware integration has not been tested.

The optional Panda configuration replaces the stock parallel jaws with the 16-joint right Wonik Allegro Hand V3. The [Panda and Allegro combination](https://tml.stanford.edu/safe-pbds/) has been used on hardware. This simulation uses the Menagerie link geometry and joint limits. The 60 g adapter, position gains (14 N m/rad, 0.10 N m s/rad), 0.42 N m actuator bound, joint armature and pad friction are simulation choices. No hardware match is claimed. Independent joint targets bring the thumb against the index and middle fingers. Credit requires opposed contacts, and any digit or the palm touching prevents release. All configurations use the same rule code, seeds, object poses and reference decisions. Each runs alone.

## Reading a plot

Each numbered bed starts with five amber lights. A harvest turns the remaining lights blue. They turn green when the fruit reaches storage. A red light marks a unit the visitor took, even after the other four go into storage. At 14.10 s the film also marks each affected bed with `-1` and each protected bed with `SAFE`. Compare the color of the two harvested beds before the second delivery.

The five fruit meshes vary in profile, lobes and surface markings. The lamp colors come from simulated events. They appear in the robot camera without the film annotations. [Older farm views](https://t.cj.sina.com.cn/articles/view/5970362599/163dc80e701900yyr0) and [a later harvest view](https://www.gamersky.com/handbook/202511/2046774.shtml) informed the plot boundaries and harvest markers. Run `python plot_labels.py` to redraw the original signs.

## Task

- Task ID: `qq-farm-harvest-priority-iiwa14`. [Proposal #60](https://github.com/primorLee/Game2Sim/issues/60).
- Lead and contact: [@ymping666](https://github.com/ymping666), task selection and scope. See the work record for AI assistance.
- Ability: time pressure. Compare protecting expensive produce first with a near-to-far sweep. Both orders use the same motion routines. Neither the number of pickups nor the length of the route determines success by itself.
- Each win needs five separately credited deliveries. The three actions are pushing a protective slide open, pressing the dispatch key and driving along the rail. [Rules and adaptations](RULES.md) include the timing, value scale and the extra storage check.

## Environment

At the first dock the hand pushes a passive guard along its guides, travels back to the exposed key and presses it. The 155 g cover must travel at least 112 mm and the 60 g spring key more than 6 mm. The 1.76 s sequence includes retraction and counts against the visit clock. A stem can break during closure when upward load exceeds 1 N. Detachment and lifting are both part of picking and earn no extra action type.

MuJoCo 3.13.0, NumPy 2.5.3, Python 3.12. CPU trials on Windows with an Intel i7-13700H. Rendering additionally requires a working OpenGL context. [Model provenance](ASSETS.md).

One KUKA LBR iiwa 14 and parallel gripper ride a wheeled trolley. A bounded slide represents travel along a single guide. Each 86 g tomato hangs from a breakable point constraint. Four spring-loaded side pieces compress under the fingers. The skin mesh follows the centre. Shoots and fruit-bearing stems bend on passive hinges. The model omits steering, tyre dynamics, individual leaflet flexion and tissue tearing. The friend is a single inventory event.

Seeds 0–15 change premium locations, bed spacing and small lateral crop offsets. Seeds 100–108 and aligned seed 9000 were used during development of the original scene. The new scene uses the same evaluation layouts for comparison. No policy training. The controller uses known indexed docking stations, public price markers and fixed IK poses, with no privileged crop pose feedback. Model inference pauses simulation time.

To add a policy, define a function of one argument in [policies/plans.py](policies/plans.py). Use `robot.observe()` for a 640×360 RGB image, elapsed seconds, per-plot prices and units, and stored value. Use `robot.dock(i)` to travel to station 0–4, `robot.pick()` to reach, close and lift, `robot.deposit()` to transfer and open, or `robot.wait(seconds)`. Each tool blocks as simulated time advances. Reference scripts read just the price tuple. Physics steps at 500 Hz, reference commands and detector samples at 100 Hz. The policy returns when it gives up. Run with `--try <function>`.

### Can a robot tell which plots to protect from the image?

![Reset image from the robot on seed 6](media/preview/robot.png)

The optional `camera` policy chooses the order from one RGB frame at reset. It examines five small image patches along the diagonal from the nearest fruit to the upper left. On seed 6 the two red crops are third and fourth from the near end. An ambiguous crop or an unexpected red count makes the policy stop. It uses the same indexed docking and arm routines as the other plans. The calibration assumes fixed optics, lighting and geometry.

## Run it

From the root in a Python 3.12 environment with Git installed, run:

```bash
python -m pip install -r tasks/qq-farm-harvest-priority-iiwa14/env/requirements.txt
python tasks/qq-farm-harvest-priority-iiwa14/fetch_panda.py
python skills/game2sim/scripts/run_trials.py tasks/qq-farm-harvest-priority-iiwa14 --try nothing
python skills/game2sim/scripts/run_trials.py tasks/qq-farm-harvest-priority-iiwa14 --replay --only win --seeds 0
python skills/game2sim/scripts/run_trials.py tasks/qq-farm-harvest-priority-iiwa14 --replay --endings
python skills/game2sim/scripts/run_trials.py tasks/qq-farm-harvest-priority-iiwa14 --try shortcut --off release --seeds 100
python skills/game2sim/scripts/check_task.py tasks/qq-farm-harvest-priority-iiwa14 --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 39.82 | 22 | 32 |
| Losing plan | `lose` | 0/16 | 0 | 37.69 | 22 | 30.75 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 37.69 | 25 | 35 |
| Shortcut | `shortcut` | 0/16 | 0 | 39.16 | 18 | 28 |
<!-- /results -->

The reported score is normalized value. See `source_score` in [trials.csv](results/trials.csv) for the item count. The matched plans can deliver the same number of units and still differ in value. No original-game outcome has been verified.

- Videos: [premium first](media/win.mp4) and [Panda row order](../qq-farm-harvest-priority/media/lose.mp4), full seed 6 at 1×, 1280×720. The final frame is held for 1.5 s. The bottom strip follows the camera from plot 5 to 1. Each entry shows remaining units times unit value. Plot ids on screen start at 1 and trace ids at 0.
- At the visit (14.10 s), the winning run has harvested plots 3 and 4 but stored only plot 3. The second fruit is safe in the fingers. The two runs finish with values 32 and 30 respectively.
- [Robot view at the first lift](media/robot.png) · [16 winning recordings and one loss](dataset/) · [release-only diagnostic](results/release-off.csv). The held-fruit plan wins 16/16 only with the release check removed. This is a diagnostic, outside the 64 local trials.
- No layout errors in the [160-seed scan](results/layouts.csv). The full audit checks all row-order recordings against the same seeds with removal disabled. Their stored positions, velocities, controls, action labels and contact pairs are identical.

### How much does layout selection matter?

The 16 matched layouts test disagreement between the two orders. A separate [balanced comparison](results/balanced.csv) covers all ten ways to place two premium crops, once each, including the case where the first two are premium. Each strategy delivered all five crops on every layout.

| Premium crops in first two beds | Layouts | Camera wins | Row order wins | Value per run, camera / row |
|---|---:|---:|---:|---:|
| 2 | 1 | 1 | 1 | 32 / 32 |
| 1 | 6 | 6 | 0 | 32 / 31 |
| 0 | 3 | 3 | 0 | 32 / 30 |

From this directory, run `python balanced.py` with OpenGL for the 20 additional simulations on seeds 9001 and 360–368. The CSV records actual harvest order. This checks coverage of the ten pairs under one camera setup. It does not estimate performance on unfamiliar scenes. For a single camera run from the repository root, use `python skills/game2sim/scripts/run_trials.py tasks/qq-farm-harvest-priority-iiwa14 --try camera --seeds 6`.

### Inspect or regenerate the evidence

From this task directory run `python audit.py` to check the archive and all trial traces. Each NPZ contains 20 Hz samples plus the last state. Divide `tick` by 100 for seconds. Use double-precision `qpos` with the headless model to reconstruct poses. The arrays `joint_names` and `qpos_addresses` identify the start of each joint in the state vector. Locate a free fruit joint through its crop body in the compiled model. Run `python verify_contacts.py` for the packaged poses, or add `--full` after replay to verify all four conditions. The files also include controls, velocities, actions, score, units, bilateral finger contact, camera transforms and JSON events. Slice `contact_pairs` between successive `contact_offsets` and look up the corresponding `geom_names`.

The audit reconstructs yield and value from each lift and delivery. It also prints the [timing sensitivity](NOTES.md#visit-timing). For the full local audit, replay all four conditions first, then run `python probe_release.py` in this directory and run `python audit.py --full` here.

To render the films, install `pillow==13.0.0 imageio-ffmpeg==0.8.2` and run `python film.py win` and `python film.py lose`. A five-second check is available with `--preview`. The renderer prefers the packaged archives, falling back to local replays. Other seeds write to `recordings/`. Rendering uses a separate model with the same joints and additional visual geometry. Labels and picture-in-picture are composited after rendering.

## Work record

Human time was not separately logged. Codex assisted with research, implementation, testing, analysis and writing. Automated evidence is identified separately from human review. No direct implementation assistance from the core team. See [NOTES.md](NOTES.md) for scope, development tests and limitations.
