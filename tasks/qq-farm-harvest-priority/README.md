# QQ Farm · Which two plots first?

A mobile Panda harvests five ripe plots along a greenhouse aisle. A friend can take one unit from every exposed plot on a single visit. The robot must deliver all five crops and retain at least 32 of 35 value units.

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

## Work record

Human time was not separately logged. Codex assisted with research, implementation, testing, analysis and writing. Automated evidence is identified separately from human review. No direct implementation assistance from the core team. See [NOTES.md](NOTES.md) for scope, development tests and limitations.
