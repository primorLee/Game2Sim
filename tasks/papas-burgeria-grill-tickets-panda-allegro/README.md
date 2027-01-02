# Papa's Burgeria: Grill Three Tickets Before the Deadline (Franka Panda + Allegro Hand)

**Franka Emika Panda** (mounted on a simple wheeled pedestal) + **Wonik Allegro Hand** (16-DoF dexterous hand) plays the same three-ticket Papa's Burgeria diner shift as [papas-burgeria-grill-tickets](../papas-burgeria-grill-tickets/README.md) (Hello Robot Stretch 3) and [papas-burgeria-grill-tickets-google-robot](../papas-burgeria-grill-tickets-google-robot/README.md) (Google Robot): same kitchen, physics, scoring, cook times (`k=1.0`), and seeds.

## Task

- Task ID: `papas-burgeria-grill-tickets-panda-allegro`
- Proposal: https://github.com/primorLee/Game2Sim/issues/47
- Authors: `hlguo1` (task design, rules, simulation verification, and review)
- Others who helped: none
- Ability: Time pressure
- Decision being tested: scheduling grill time across tickets (`interleaved_grill` vs `serial_tickets`)
- Sub-goals and action kinds: 6 scored sub-goals per trial (3 cooked patties + 3 validly served tickets) and 3 action kinds without grasping and placing (`drive`, `flip`, `press`)
- Changes to the rules of the game: same cook/burn/stack/bell rules as Stretch 3 (`k=1.0`); `order_deadline` calibrated to `243.0 s` on Panda+Allegro dev seeds `16-23`; see [RULES.md](RULES.md)

## Environment

- Simulator and version: MuJoCo 4.2.0 (CPU, `timestep=0.002`, `integrator=implicitfast`, `cone=elliptic`, `impratio=10`), Python 3.12, `numpy==2.6.0` (see [env/requirements.txt](env/requirements.txt)). Headless rendering uses OSMesa and `ffmpeg`.
- Robot: 1 **Franka Emika Panda** (`franka_emika_panda/panda_nohand.xml`, Apache-2.0) on a plain wheeled cylindrical pedestal + **Wonik Allegro Hand** (`wonik_allegro/right_hand.xml`, 16-DoF dexterous right hand, BSD-3-Clause), both from `google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a` (fetched via `python env/get_robot.py`). Native `gravcomp="1"` preserved; `head_camera` and `wrist_camera` added.
- What the policy sees: reference scripts read reset poses and grill timers. Model-facing policies use `Session` in [env/trial.py](env/trial.py), receiving `overview_rgb`, `head_rgb` (`head_camera`), `wrist_rgb` (`wrist_camera`), `joints` (`base` and 7-DoF `arm`), and `hud` (clock, deadline, ticket toppings, served/cooked/burned lists, scores, outcome).
- What the policy controls: `drive_to(x, y, yaw)`, `pick(name, side)`, `place(x, y, z, side)`, `flip(name)`, `press_bell()`, and `wait(seconds)` via `Session.act()`. Low-level position targets run at 100 Hz with slewed velocity limits (`0.62 m/s` base, `1.3 rad/s` yaw, `1.6 rad/s` arm default / `1.0 rad/s` loaded placement / `2.4 rad/s` cap).
- Start and seeds: identical seeded layout generator to Stretch 3 (`0-15` reported, `16-23` dev calibration, `100-115` held-out new seeds, `0-159` scanned in [results/layouts.csv](results/layouts.csv)).
- What is simplified: plain wheeled pedestal with bounded planar X/Y/yaw base joints instead of wheel-drive dynamics; native Menagerie `gravcomp="1"` arm links while all food props and the bell experience full gravity; rigid box collision food props; `order_deadline` calibrated for Panda+Allegro's cycle time (`243.0 s`).

## Run it

From the repository root:

```bash
python -m pip install -r tasks/papas-burgeria-grill-tickets-panda-allegro/env/requirements.txt
(cd tasks/papas-burgeria-grill-tickets-panda-allegro && python env/get_robot.py)
python skills/game2sim/scripts/run_trials.py tasks/papas-burgeria-grill-tickets-panda-allegro --try nothing
python skills/game2sim/scripts/run_trials.py tasks/papas-burgeria-grill-tickets-panda-allegro --replay --endings --only win --seeds 0
python skills/game2sim/scripts/run_trials.py tasks/papas-burgeria-grill-tickets-panda-allegro --replay --endings
python skills/game2sim/scripts/check_task.py tasks/papas-burgeria-grill-tickets-panda-allegro --strict
```

Pure stdlib tests without MuJoCo:

```bash
cd tasks/papas-burgeria-grill-tickets-panda-allegro
python3 -S -m unittest discover -s tests -t .
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `interleaved_grill` | 16/16 | 0 | 202.83 | 3 | 100 |
| Losing plan | `serial_tickets` | 0/16 | 16 | 243 | 2 | 83.33 |
| Losing plan, tested rule off | `serial_tickets` | 16/16 | 0 | 282.51 | 3 | 100 |
| Shortcut | `serve_raw_patty` | 0/16 | 0 | 147.94 | 0 | 0 |
| Winning plan, new seeds | `interleaved_grill` | 16/16 | 0 | 202.91 | 3 | 100 |
<!-- /results -->

- Preview images: [whole scene](results/media/preview/1_whole_scene.png) · [handled items](results/media/preview/2_handled_items.png) · [robot at work](results/media/preview/3_robot_at_work.png) · [head camera (`head_camera`)](results/media/preview/4_robot_camera.png) · [wrist camera (`wrist_camera`)](results/media/preview/5_wrist_camera.png)
- Videos: [interleaved_grill win (seed 0)](results/media/win.mp4)
- Recordings: [20 Hz jsonl.gz files](results/games) cover winning seeds `0-15`, plus `lose-0`, `shortcut-0`, and `shortcut-off-0` (`cook_check` disabled).
- Shortcut check: `serve_raw_patty` skips the grill and triggers `undercooked_patty_served` on all 3 tickets (score `0`, `shift_failed_bad_orders`). With `cook_check` disabled on dev seeds `16-23`, it wins `8/8` in `147.33-148.42 s` (~55 s faster than `interleaved_grill`).
- What was checked in the original game, and what only in simulation: simulation only; no live game comparison, learned policy evaluation, or real-robot test was run.
- Checks that do not pass or do not apply: none.

## Work record

- Human hours: task selection, review, and sign-off by `hlguo1`.
- What an AI assistant did, and who verified it: built the Panda+Allegro Menagerie rig on a wheeled pedestal, DLS-IK controller, yaw-aligned `-110°` flip skill with open-loop finishing sweep, tests, captures, docs, and verification runs; `hlguo1` requested the end-to-end build and reviews outputs before publishing.
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why).
- Help from the core team: none.
- Known limits: scripted plans use reset geometry; rigid box food simplifies deformable patties and buns; plain wheeled pedestal simplifies base locomotion; `order_deadline` (`243.0 s`) is calibrated on dev seeds `16-23`.
