# Untitled Goose Game: Lure the Gardener and Pack Five Picnic Items

One Hello Robot Stretch 3 steals five picnic items (`sandwich`, `apple`, `carrot`, `jam`, `thermos`) from a garden potting bench and places them on a red-and-cream gingham blanket on a raised deck outside the fence in MuJoCo. A gardener patrols the yard facing the bench and gate, so the robot has to press the spring-loaded hose faucet outside the south hedge to lure him to the southwest sprinkler, swing the hinged gate open, and carry every item through the doorway without being spotted.

## Task

- Task ID: `untitled-goose-game-picnic` (sibling robots in the same PR: `untitled-goose-game-picnic-google-robot`, `untitled-goose-game-picnic-panda-allegro`)
- Proposal: https://github.com/primorLee/Game2Sim/issues/48
- Authors: `hlguo1` (task design, rules, simulation verification, and review)
- Others who helped: none
- Ability: Awareness of others
- Decision being tested: luring the gardener away before entering the yard (`lure_and_steal` presses the hose faucet and re-lures before his timer expires; `ignore_gardener` skips the lure and pushes straight through the gate)
- Sub-goals and action kinds: 6 scored sub-goals per trial (1 opened gate + 5 validly delivered picnic items) and 5 action kinds total — 3 without grasping and placing (`drive`, `press_faucet`, `open_gate`) plus `grasp` and `place`
- Changes to the rules of the game: 5 bench items instead of 8, single-strike catch on `gardener_spotted`, `gate_only_delivery` blocking over-hedge passes, raised potting bench (`0.56 m`) and deck (`0.16 m`) for Stretch 3 reach, and a 315.0 s time limit measured from dev seeds `16-23`; see [RULES.md](RULES.md)

## Environment

- Simulator and version: MuJoCo 4.2.0 (CPU, `timestep=0.002`, `cone=elliptic`, `impratio=10`), Python 3.12, `numpy==2.6.0` (see [env/requirements.txt](env/requirements.txt)). Runs on CPU without a GPU; headless video rendering uses OSMesa and `ffmpeg`.
- Robot: 1 Hello Robot Stretch 3 (wheeled base, vertical lift, telescoping arm, compliant parallel-jaw gripper), pinned from `google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a` (Apache-2.0) and downloaded/SHA-256 verified by `env/get_robot.py`. Matches catalog entry `untitled-goose-game` (`wheeled`, `gripper`, `1`).
- Scene: sunlit English garden with Poly Haven CC0 scanned textures (`lawn_grass`, `hedge_leaf`, `timber_wood`, `stone_wall`, `soil_bed`, `cobble`, `gingham`), gabled shed, raised timber beds with solid cabbages and tulips, brick east wall with coping, hinged wooden gate, standpipe faucet with hose to sprinkler, multi-part patrolling gardener (~1.48 m tall), and five multi-part picnic items. See [ASSETS.md](ASSETS.md) for author credits.
- What the policy sees: reference scripts read reset geometry and the gardener timer. Model-facing policies use `Session` in [env/trial.py](env/trial.py), receiving `overview_rgb`, upright head camera `head_rgb` (`d435i_camera_rgb`, rotated 90 deg CCW from portrait mount), wrist camera `wrist_rgb` (`d405_rgb`), robot/gate joint states, and `hud` (clock, gate state, delivered items, gardener state/remaining lure time, scores, outcome). Both robot cameras render the exact same textured scene and lighting as the videos.
- What the policy controls: `drive_to(x, y, yaw)`, `open_gate()`, `press_faucet()`, `pick(name, from_side)`, `place_on_blanket(name)`, and `wait(seconds)` via `Session.act()`. Actuator targets run at 100 Hz with slewed velocity limits (`1.15 m/s` base, `0.65 m/s` lift, `0.80 m/s` reach, `3.0 rad/s` yaw).
- Start and seeds: each seed shuffles item order along the bench and single-column blanket slots, and jitters item, blanket, faucet, robot, and gardener start positions. Seeds `0-15` are reported; `16-23` calibrated `time_limit`; `100-115` are held-out test seeds; `0-159` were scanned geometrically in [results/layouts.csv](results/layouts.csv).
- Your own policy: add a generator function to [policies/plans.py](policies/plans.py) taking `world` and run `run_trials.py tasks/untitled-goose-game-picnic --try <name>`, or connect an image-based agent via `Session`:

```python
from env.trial import Session

with Session(seed=0) as sess:
    obs = sess.observation(width=640, height=480)
    obs = sess.act("press_faucet")
    obs = sess.act("open_gate")
```

- What is simplified: the Stretch 3 `<freejoint/>` is replaced by planar `base_x`, `base_y`, `base_yaw` position-actuated joints (no tip/skid), lift/telescope defaults use unit-gain PD keeping published `±70 N` / `±56 N` force limits, and the gardener follows a deterministic patrol/sprinkler FSM with `mj_ray` sight-cone checks. Radio, honking, crouching, and other Garden to-do tasks are omitted.

## Run it

From the repository root:

```bash
python -m pip install -r tasks/untitled-goose-game-picnic/env/requirements.txt
python tasks/untitled-goose-game-picnic/env/get_robot.py
python skills/game2sim/scripts/run_trials.py tasks/untitled-goose-game-picnic --try nothing
python skills/game2sim/scripts/run_trials.py tasks/untitled-goose-game-picnic --replay --endings --only win --seeds 0
python skills/game2sim/scripts/run_trials.py tasks/untitled-goose-game-picnic --replay --endings
python skills/game2sim/scripts/check_task.py tasks/untitled-goose-game-picnic --strict
```

Without MuJoCo installed (as in GitHub `Check`), stdlib rule, detector, and layout tests run directly:

```bash
cd tasks/untitled-goose-game-picnic
python3 -S -m unittest discover -s tests -t .
```

To regenerate recordings and videos, install `Pillow` and `ffmpeg` and run `MUJOCO_GL=osmesa python capture.py lure_and_steal 0 --record results/games/win-0.jsonl.gz --video results/media/win.mp4`.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `lure_and_steal` | 16/16 | 0 | 207.08 | 5 | 100 |
| Losing plan | `ignore_gardener` | 0/16 | 0 | 4.25 | 0 | 16.67 |
| Losing plan, tested rule off | `ignore_gardener` | 16/16 | 0 | 91.31 | 5 | 100 |
| Shortcut | `pass_over_hedge` | 0/16 | 0 | 50.73 | 0 | 0 |
| Winning plan, new seeds | `lure_and_steal` | 16/16 | 0 | 207.11 | 5 | 100 |
<!-- /results -->

- Preview images: [whole scene](results/media/preview/1_whole_scene.png) · [handled items](results/media/preview/2_handled_items.png) · [robot at work](results/media/preview/3_robot_at_work.png) · [head camera (`d435i_camera_rgb`)](results/media/preview/4_robot_camera.png) · [wrist camera (`d405_rgb`)](results/media/preview/5_wrist_camera.png)
- Videos: [lure_and_steal win (seed 0)](results/media/win.mp4) · [ignore_gardener spotted (seed 0)](results/media/lose.mp4)
- Recordings: [20 Hz jsonl.gz files](results/games) cover winning seeds `0-15`, plus `lose-0`, `shortcut-0`, and `shortcut-off-0` (`gate_only_delivery` disabled).
- Shortcut check: `pass_over_hedge` grabs all 5 items from the east lawn over the `0.36 m` low hedge without opening the gate, triggering `over_hedge_pass` x5 and ending `picnic_invalid_over_hedge` (score `0`). With `gate_only_delivery` disabled on dev seeds `16-23`, the same plan wins 8/8 in `50.68-50.80 s` (~156 s faster than `lure_and_steal`).
- What was checked in the original game, and what only in simulation: rules come from published wiki docs; all outcomes are simulation-only. No live game comparison, learned policy evaluation, or real-robot test was run.
- Checks that do not pass or do not apply: none.

## Work record

- Human hours: task selection, review, and sign-off by `hlguo1`.
- What an AI assistant did, and who verified it: implemented the task code, Stretch 3 integration, Poly Haven texture pipeline, unit tests, capture pipeline, docs, and verification runs; `hlguo1` requested the end-to-end build and reviews outputs before publishing.
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why) (gate hinge corner pinch at 66 deg, east-aisle arm hitting gate_post_n, blanket bottom-out stall, carrot slip on high-speed turn, texuniform stretching on brick/hedge walls, closeup_cam orientation, plus earlier custom-robot fixes).
- Help from the core team: none.
- Known limits: scripted plans use reset geometry and the gardener's remaining lure timer; `gardener_sight_m`, `distract_s`, and single-strike catch are simulation choices rather than measurements from the commercial game.
