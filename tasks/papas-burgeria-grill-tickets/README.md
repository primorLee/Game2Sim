# Papa's Burgeria: Grill Three Tickets Before the Deadline

**Hello Robot Stretch 3** works a three-ticket diner shift in MuJoCo: it loads raw patties onto a flat-top griddle, flips each 180 degrees with its wrist roll to cook both faces, stacks bottom bun, patty, ticket topping, and top bun onto three trays, and presses a spring-loaded brass service bell. Every ticket must finish before the 224 s shift deadline without burning or serving raw meat.

## Task

- Task ID: `papas-burgeria-grill-tickets`
- Proposal: https://github.com/primorLee/Game2Sim/issues/47
- Authors: `hlguo1` (task design, rules, simulation verification, and review)
- Others who helped: none
- Ability: Time pressure
- Decision being tested: scheduling grill time across tickets (`interleaved_grill` cooks all three patties in parallel while staging bottom buns; `serial_tickets` finishes one ticket end-to-end before starting the next)
- Sub-goals and action kinds: 6 scored sub-goals per trial (3 cooked patties + 3 validly served tickets) and 3 action kinds without grasping and placing (`drive`, `flip`, `press`)
- Changes to the rules of the game: fixed 3-ticket shift with per-face cook times scaled to the robot cycle, binary cooked/raw/burned acceptance gate, and a 224 s shift deadline calibrated on dev seeds 16-23; see [RULES.md](RULES.md)
- Robot folders in this PR: `papas-burgeria-grill-tickets` (Hello Robot Stretch 3, wheeled + parallel gripper), [papas-burgeria-grill-tickets-google-robot](../papas-burgeria-grill-tickets-google-robot/README.md) (Google Robot, wheeled + 2-finger gripper), and [papas-burgeria-grill-tickets-panda-allegro](../papas-burgeria-grill-tickets-panda-allegro/README.md) (Franka Emika Panda + Wonik Allegro Hand, wheeled pedestal + 16-DoF dexterous hand)

## Environment

- Simulator and version: MuJoCo 4.2.0 (CPU, `timestep=0.002`, `cone=elliptic`, `impratio=10`, `multiccd`), Python 3.12, `numpy==2.6.0` (see [env/requirements.txt](env/requirements.txt)). Runs on CPU without a GPU; headless video rendering uses OSMesa and `ffmpeg`.
- Robot: 1 **Hello Robot Stretch 3** (`google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, fetched via `python env/get_robot.py`). Uses Stretch 3's published telescoping arm, lift (`±70 N`), reach (`±56 N`), wrist yaw/pitch/roll, compliant rubber-tip gripper, and RealSense `d435i_camera_rgb` head camera + `d405_rgb` wrist camera. Matches catalog entry `papas-burgeria` (`wheeled`, `gripper`, `1`).
- What the policy sees: reference scripts read reset poses and grill timers. Model-facing policies use `Session` in [env/trial.py](env/trial.py), receiving `overview_rgb`, `head_rgb` (`d435i_camera_rgb`, rotated 90° CCW upright from portrait mounting), `wrist_rgb` (`d405_rgb`), robot joint states, and `hud` (clock, deadline, ticket toppings, served/cooked/burned lists, scores, outcome).
- What the policy controls: `drive_to(x, y, yaw)`, `pick(name, side)`, `place(x, y, z, side)`, `flip(name)`, `press_bell()`, and `wait(seconds)` via `Session.act()`. Low-level actuator position targets run at 100 Hz with slewed velocity limits (`1.60 m/s` base, `0.65 m/s` lift, `0.80 m/s` reach, `4.2 rad/s` wrist roll).
- Start and seeds: each seed shuffles ingredient slot order inside each group on the West prep counter, jitters burner/tray/bell/robot coordinates, and permutes ticket toppings (`cheese`, `tomato`, `lettuce`). Seeds `0-15` are reported; `16-23` calibrated `order_deadline`; `100-115` are held-out test seeds; `0-159` were scanned geometrically in [results/layouts.csv](results/layouts.csv).
- Your own policy: add a generator function to [policies/plans.py](policies/plans.py) taking `world` and run `run_trials.py tasks/papas-burgeria-grill-tickets --try <name>`, or connect an image-based agent via `Session`:

```python
from env.trial import Session

with Session(seed=0) as sess:
    obs = sess.observation(width=640, height=480)
    obs = sess.act("pick", "patty_1", "west")
    obs = sess.act("place", -0.38, 1.00, 0.601, "north")
```

- What is simplified: the mobile base slides on bounded X/Y/yaw joints instead of differential-drive wheel dynamics (cannot tip or skid; caster sphere removed); published Stretch 3 `gravcomp="1"` lift/arm links are preserved while all food items and the service bell experience full gravity; unit-gain PD tracking replaces mismatched upstream `gainprm`/`biasprm` values while keeping `±70 N`/`±56 N` force limits; sauces, rare/medium/well-done grading, and customer queue arrivals are omitted.

## Run it

From the repository root:

```bash
python -m pip install -r tasks/papas-burgeria-grill-tickets/env/requirements.txt
(cd tasks/papas-burgeria-grill-tickets && python env/get_robot.py)
python skills/game2sim/scripts/run_trials.py tasks/papas-burgeria-grill-tickets --try nothing
python skills/game2sim/scripts/run_trials.py tasks/papas-burgeria-grill-tickets --replay --endings --only win --seeds 0
python skills/game2sim/scripts/run_trials.py tasks/papas-burgeria-grill-tickets --replay --endings
python skills/game2sim/scripts/check_task.py tasks/papas-burgeria-grill-tickets --strict
```

Without MuJoCo installed (as in GitHub `Check`), stdlib rule, detector, and layout tests run directly:

```bash
cd tasks/papas-burgeria-grill-tickets
python3 -S -m unittest discover -s tests -t .
```

To regenerate recordings and videos, install `Pillow` and `ffmpeg` and run `MUJOCO_GL=osmesa python capture.py interleaved_grill 0 --record results/games/win-0.jsonl.gz --video results/media/win.mp4`.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `interleaved_grill` | 16/16 | 0 | 180.07 | 3 | 100 |
| Losing plan | `serial_tickets` | 0/16 | 16 | 224 | 2 | 83.33 |
| Losing plan, tested rule off | `serial_tickets` | 16/16 | 0 | 268.4 | 3 | 100 |
| Shortcut | `serve_raw_patty` | 0/16 | 0 | 145.16 | 0 | 0 |
| Winning plan, new seeds | `interleaved_grill` | 16/16 | 0 | 180.2 | 3 | 100 |
<!-- /results -->

- Preview images: [whole scene](results/media/preview/1_whole_scene.png) · [handled items](results/media/preview/2_handled_items.png) · [robot at work](results/media/preview/3_robot_at_work.png) · [head camera (`d435i_camera_rgb`)](results/media/preview/4_robot_camera.png) · [wrist camera (`d405_rgb`)](results/media/preview/5_wrist_camera.png)
- Videos: [interleaved_grill win (seed 0)](results/media/win.mp4) · [serial_tickets timeout (seed 0)](results/media/lose.mp4)
- Recordings: [20 Hz jsonl.gz files](results/games) cover winning seeds `0-15`, plus `lose-0`, `shortcut-0`, and `shortcut-off-0` (`cook_check` disabled).
- Shortcut check: `serve_raw_patty` skips the grill and triggers `undercooked_patty_served` on all 3 tickets (score `0`, `shift_failed_bad_orders`). With `cook_check` disabled on dev seeds `16-23`, the same plan wins 8/8 in 144.90-145.55 s (~35 s faster than `interleaved_grill`).
- What was checked in the original game, and what only in simulation: rules come from published wiki docs; all outcomes are simulation-only. No live game comparison, learned policy evaluation, or real-robot test was run.
- Checks that do not pass or do not apply: none.

## Work record

- Human hours: task selection, review, and sign-off by `hlguo1`.
- What an AI assistant did, and who verified it: implemented the task code, Stretch 3 integration, Poly Haven texture pipeline, unit tests, capture pipeline, docs, and verification runs; `hlguo1` requested the end-to-end build and reviews outputs before publishing.
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why) (Stretch 3 `lift`/`arm` actuator sag, portrait D435i rotation and `offheight`, fingertip bottom-out and open clearance, wrist/D405 hitting the griddle lip during flips, plus earlier custom-robot fixes).
- Help from the core team: none.
- Known limits: scripted plans use reset geometry; rigid box food simplifies deformable patties and buns; `order_deadline` is tuned on dev seeds `16-23` rather than measured from the commercial game.
