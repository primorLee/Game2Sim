# QQ Farm · Which two plots first?

A mobile Panda harvests five ripe plots along a greenhouse aisle. A friend can take one unit from every exposed plot on a single visit. The robot must deliver all five crops and retain at least 32 of 35 value units.

![Greenhouse overview](media/greenhouse.jpg)

## Task

- Task ID: `qq-farm-harvest-priority`. [Proposal #60](https://github.com/primorLee/Game2Sim/issues/60).
- Lead and contact: [@ymping666](https://github.com/ymping666), task selection and scope. See the work record for AI assistance.
- Ability: time pressure. Compare protecting expensive produce first with a near-to-far sweep. Both orders use the same motion routines. Neither the number of pickups nor the length of the route determines success by itself.
- Each win needs five separately credited deliveries. The three physical actions are driving, grasping and placing. [Rules and adaptations](RULES.md) include the timing, value scale and the extra storage check.

## Environment

MuJoCo 3.13.0, NumPy 2.5.3, Python 3.12. CPU trials on Windows with an Intel i7-13700H. Rendering additionally requires a working OpenGL context. [Model provenance](ASSETS.md).

One Franka Emika Panda and parallel gripper ride a wheeled trolley. A bounded slide represents travel along a single guide. No lateral steering, tyre dynamics, plant deformation or stem tearing. An 86 g rigid fruit on a bed stands for one plot. The friend is a single inventory event.

Seeds 0–15 change premium locations, bed spacing and small lateral crop offsets. Seeds 100–108 were used for development, 9000 for the aligned control. No policy training. The controller uses known indexed docking stations, public price markers and fixed IK poses, with no privileged crop pose feedback. Model inference pauses simulation time.

To add a policy, define a function of one argument in [policies/plans.py](policies/plans.py). Use `robot.observe()` for a 640×360 RGB image, elapsed seconds, per-plot prices and units, and stored value. Use `robot.dock(i)` to travel to station 0–4, `robot.pick()` to reach, close and lift, `robot.deposit()` to transfer and open, or `robot.wait(seconds)`. Each tool blocks as simulated time advances. Reference scripts read just the price tuple. Physics steps at 500 Hz, reference commands and detector samples at 100 Hz. The policy returns when it gives up. Run with `--try <function>`.

## Run it

From the root in a Python 3.12 environment with Git installed, run:

```bash
python -m pip install -r tasks/qq-farm-harvest-priority/env/requirements.txt
python tasks/qq-farm-harvest-priority/fetch_panda.py
python skills/game2sim/scripts/run_trials.py tasks/qq-farm-harvest-priority --try nothing
python skills/game2sim/scripts/run_trials.py tasks/qq-farm-harvest-priority --replay --only win --seeds 0
python skills/game2sim/scripts/run_trials.py tasks/qq-farm-harvest-priority --replay --endings
python skills/game2sim/scripts/run_trials.py tasks/qq-farm-harvest-priority --try shortcut --off release --seeds 100
python skills/game2sim/scripts/check_task.py tasks/qq-farm-harvest-priority --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 40.16 | 22 | 32 |
| Losing plan | `lose` | 0/16 | 0 | 38.02 | 22 | 30.75 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 38.02 | 25 | 35 |
| Shortcut | `shortcut` | 0/16 | 0 | 39.85 | 18 | 28 |
<!-- /results -->

The reported score is normalized value. See `source_score` in [trials.csv](results/trials.csv) for the item count. The matched plans can deliver the same number of units and still differ in value. No original-game outcome has been verified.

- Videos: [premium first](media/win.mp4) and [row order](media/lose.mp4), full seed 6 at 1×, 1280×720. The final frame is held for 1.5 s. The bottom strip follows the camera from plot 5 to 1. Each entry shows remaining units times unit value. Plot ids on screen start at 1 and trace ids at 0.
- At the visit (14.10 s), the winning run has harvested plots 3 and 4 but stored only plot 3. The second fruit is safe in the fingers. The two runs finish with values 32 and 30 respectively.
- [Robot view](media/robot.png) · [16 winning recordings and one loss](dataset/) · [release-only diagnostic](results/release-off.csv). The held-fruit plan wins 16/16 only with the release check removed. This is a diagnostic, outside the 64 official trials.
- No layout errors in the [160-seed scan](results/layouts.csv). The full audit checks all row-order recordings against the same seeds with removal disabled. Their stored positions, velocities, controls, action labels and contact pairs are identical.

### Inspect or regenerate the evidence

From this task directory run `python audit.py` to check the archive and all trial traces. Each NPZ contains 20 Hz samples plus the last state. Divide `tick` by 100 for seconds. Use `qpos` with the headless model to reconstruct poses. The files also include controls, velocities, actions, score, units, bilateral finger contact, camera transforms and JSON events. Slice `contact_pairs` between successive `contact_offsets` and look up the corresponding `geom_names`.

For the full local audit, replay all four conditions first, then run the repository runner with `--try shortcut --off release --seeds 0-15` and run `python audit.py --full` here. To render the films after replay, install `pillow==13.0.0 imageio-ffmpeg==0.8.2` and run `python film.py win` and `python film.py lose`. A five-second check is available with `--preview`. Rendering uses a separate model with the same joints and additional visual geometry. Labels and picture-in-picture are composited after rendering.

## Work record

Human time was not separately logged. Codex assisted with research, implementation, testing, analysis and writing. Automated evidence is identified separately from human review. No direct implementation assistance from the core team. See [NOTES.md](NOTES.md) for scope, development tests and limitations.
