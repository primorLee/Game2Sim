# Two receipts at one checkout

One robot scans and packs six cartons for two card customers in Supermarket Simulator. It must settle each sale by pressing the amount in cents on a physical terminal. Entering cumulative turnover works for the first customer. The terminal rejects the second charge because it includes the first sale again.

## Task

- [Proposal #36](https://github.com/primorLee/Game2Sim/issues/36) · `supermarket-simulator-card-checkout` · contact @Eurekaleo.
- **Understanding mechanisms.** The open receipt resets at a sale. The till's cumulative revenue does not. The catalog's broader time pressure setting is outside this slice.
- **Eight scored milestones.** Six first scans and two sales. Three distinct actions are required in every win. Grasping includes the lift, placing requires stable release, and pressing requires actual key travel. The [rules and sources](RULES.md) separate Store Points from the additional progress score.
- **Intervention.** Only the basis for the second entry changes. A rejected entry can be corrected, but both scripts make one attempt per customer. The shortcut knows the correct price and passes over the reader's sensing volume.

## Environment

MuJoCo 3.3.7, NumPy 2.2.6, Python 3.12. Physics runs on CPU. One fixed XYZ stage with a coupled parallel gripper serves a single lane. [Measurements and limits](NOTES.md) explain the substitution for a mobile base. Six free rigid cartons can slip or tip. Keys move against springs. Reader detection uses a volume and two pad contacts. The printed marks are decorative, with no optical decoder. Customers, cards and payment processing are abstract. No simulator manipulation of carton poses occurs after reset.

Layout v1 varies pickup positions and prices. Seeds 0–15 are declared, 100–110 are for development, 200–359 for geometry scans and 400–407 for additional wins. There was no training. Each reset takes one seed. The teal group goes first, then orange. Transfer each carton to its matching row on the right.

**Add a policy.** Define `def my_plan(robot):` in [plans.py](policies/plans.py). Call these tools and return when finished. Use `--try my_plan` to leave the reported table alone.

- `robot.picture("cashier")`, `robot.picture("wrist")` and `robot.picture("station")` give 640 × 360 RGB images with OpenGL. [Full station view](media/station.png). `robot.screen()` gives the open receipt, booked sales in cents, digits, last terminal message, points, paid count and end flag. `robot.joints()` returns x, y, z and both jaw positions in metres.
- `robot.move(x, y, z, gap)` targets the pad reference and full jaw opening in metres. X and Y range from −0.2 to 0.2, Z from 0.017 to 0.167, opening from 0.0002 to 0.050. Positive y points away. A blocking call interpolates setpoints at 500 Hz. `robot.wait(seconds)` advances physics for up to 120 s. Thinking time is paused. No action returns a hidden success flag.
- The scripted references have privileged reset coordinates. Only the bypass also reads the hidden item prices. Other plans, including `nothing`, receive the public controls. Policies run in the same Python process. This observation contract assumes cooperative code and provides no sandbox. No learned model was evaluated.

## Run it

Use a clean Python 3.12 environment at the repository root. The [assets](ASSETS.md) are included. The first command after installation resets the scene and lets the clock expire.

```sh
python -m pip install -r tasks/supermarket-simulator-card-checkout/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/supermarket-simulator-card-checkout --try nothing
python skills/game2sim/scripts/run_trials.py tasks/supermarket-simulator-card-checkout --replay --only win --seeds 0
python skills/game2sim/scripts/run_trials.py tasks/supermarket-simulator-card-checkout --try shortcut --off scan_each --seeds 102
python skills/game2sim/scripts/run_trials.py tasks/supermarket-simulator-card-checkout --replay
python tasks/supermarket-simulator-card-checkout/audit.py --all
python skills/game2sim/scripts/check_task.py tasks/supermarket-simulator-card-checkout --strict
```

For CPU differences, `--replay --endings` reports numerical changes while checking outcomes. The optional `audit.py --all` requires exact event and time agreement, even if endings match. Report any differences and run `audit.py` without arguments to check the archived runs independently. The [layout scan](results/layouts.csv) is reproducible with `python skills/game2sim/scripts/scan_layouts.py tasks/supermarket-simulator-card-checkout --seeds 200-359`.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 44.34 | 10 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 45.12 | 5 | 87.5 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 44.32 | 10 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 20.7 | 0 | 0 |
| Winning plan, new seeds | `win` | 8/8 | 0 | 44.33 | 10 | 100 |
<!-- /results -->

- Videos: [Correct receipt](media/win-0.mp4) and [carried balance](media/lose-0.mp4). Both show seed 0 at real speed with a cashier view, wrist camera, full moving station and Store Points.
- [One full winning recording per declared seed](media/runs/) · [trial table](results/trials.csv) · [event traces](results/traces/). Run `python tasks/supermarket-simulator-card-checkout/audit.py` to compare the included dataset without installing the simulator.
- These are local simulation results. No original-game runs, physical hardware tests or independent reviews have been completed. The original game's behavior is based on published sources. Side racks, floor, rear display and trim are just scenery. Pricing, stocking and queue management are outside the task.

## Work record

@Eurekaleo is the proposed human contact. Human verification, individual contributions and hours remain to be confirmed before submission. Codex researched the rules, built the scene, wrote the controller and tests, ran local trials and generated these documents and videos. See [development notes](NOTES.md) for failures and checks. No direct assistance from maintainers was used.
