# DREDGE — Pack the 6x2 Trawler Cargo Hold (Google Robot)

Google Robot (wheeled 7-DoF arm + 2-finger gripper) opens a real-gravity hinged cargo hatch, loads six oddly shaped catch items into a moored trawler's `6x2` cargo hold so every piece lies flat inside a single layer, closes the hatch, and presses the brass hatch latch. This sibling folder of PR `#186` uses the exact same harbor scene, rules, seeds (`start` hash `99a04d9f05`), and scoring as [dredge-cargo-hold](../dredge-cargo-hold/README.md).

## Task

- Task ID: `dredge-cargo-hold-google-robot`
- Proposal: #186 (sibling robot folder in PR `#186`)
- Authors: `hlguo1` (task design, rules, simulation verification, and review)
- Others who helped: none
- Ability: Thinking ahead
- Decision being tested: packing order in a tight grid (`pack_large_first` tiles all 12 cells flat; `pack_small_first` places the three `1x1` items first so the `2x2` `crab_pot` physically stacks above the rim)
- Sub-goals and action kinds: 8 scored sub-goals per trial (`hatch_opened`, 6x `item_packed`, `hatch_latched`) and 4 non-grasp/place action kinds (`drive`, `open_hatch`, `close_hatch`, `press_latch`)
- Changes to the rules of the game: identical to `../dredge-cargo-hold` except `time_limit = 170.0 s` calibrated on Google Robot dev seeds `16-23`; see [RULES.md](RULES.md)

## Environment

- Simulator and version: MuJoCo 4.2.0 (CPU, `timestep=0.002`), Python 3.12, `numpy==2.6.0` (see [env/requirements.txt](env/requirements.txt)). Runs on CPU without a GPU; headless video rendering uses OSMesa and `ffmpeg`.
- Robot: 1 **Google Robot** (`google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, fetched by [env/get_robot.py](env/get_robot.py)). Wheeled base uses planar `(base_x, base_y, base_yaw)` actuators; arm preserves Menagerie native `gravcomp="1"`; real contact grasping with 2-finger gripper (`friction="1.4"`, zero welds).
- What the policy sees: `Session` in [env/trial.py](env/trial.py) returns `overview_rgb`, `head_rgb` (`head_camera`), `wrist_rgb` (`wrist_camera`), joint states (`base`, `arm`, `hatch_hinge`, `latch_slide`), and `hud` (clock, `hatch_opened`, `hatch_deg`, `packed_items`, `stacked_items`, `hatch_latched`, scores, outcome).
- What the policy controls: `drive_to(x, y, yaw)`, `open_hatch()`, `close_hatch()`, `pick(name, side)`, `place_in_hold(name, tx, ty, side)`, `press_latch()`, and `wait(seconds)` at 100 Hz via DLS-IK with slewed velocity limits (`1.15/1.05 m/s` base, `2.6/1.2 rad/s` yaw, `2.6/2.2 rad/s` arm).
- Start and seeds: identical to `../dredge-cargo-hold` (start-state hash `99a04d9f05` on seed `0`). Seeds `0-15` reported, `16-23` calibrated `time_limit`, `100-115` held-out test seeds.
- What is simplified: planar base joints prevent tipping/skidding; Menagerie arm preserves `gravcomp="1"`; rigid boxes plus top handle cleats simplify maritime props.

## Run it

From the repository root:

```bash
python -m pip install -r tasks/dredge-cargo-hold-google-robot/env/requirements.txt
python tasks/dredge-cargo-hold-google-robot/env/get_robot.py
python skills/game2sim/scripts/run_trials.py tasks/dredge-cargo-hold-google-robot --replay --endings --only win --seeds 0
python skills/game2sim/scripts/run_trials.py tasks/dredge-cargo-hold-google-robot --replay --endings
python skills/game2sim/scripts/check_task.py tasks/dredge-cargo-hold-google-robot --strict
```

Without MuJoCo installed:

```bash
cd tasks/dredge-cargo-hold-google-robot
python3 -S -m unittest discover -s tests -t .
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `pack_large_first` | 16/16 | 0 | 103.83 | 8 | 100 |
| Losing plan | `pack_small_first` | 0/16 | 0 | 107.65 | 7 | 87.5 |
| Losing plan, tested rule off | `pack_small_first` | 16/16 | 0 | 107.65 | 8 | 100 |
| Shortcut | `latch_empty_hold` | 0/16 | 0 | 2.61 | 0 | 0 |
| Winning plan, new seeds | `pack_large_first` | 16/16 | 0 | 101.06 | 8 | 100 |
<!-- /results -->

- Videos: [pack_large_first win (seed 0)](results/media/win.mp4)
- Previews: [1_whole_scene](results/media/preview/1_whole_scene.png) · [2_handled_items](results/media/preview/2_handled_items.png) · [3_robot_at_work](results/media/preview/3_robot_at_work.png) · [4_robot_camera](results/media/preview/4_robot_camera.png) · [5_wrist_camera](results/media/preview/5_wrist_camera.png)
- Recordings: [20 Hz jsonl.gz files](results/games) cover winning seeds `0-15`, plus `lose-0`, `shortcut-0`, and `shortcut-off-0` (`all_catch_required` disabled).
- Checks that do not pass or do not apply: none.

## Work record

- Human hours: task selection, review, and sign-off by `hlguo1`.
- What an AI assistant did, and who verified it: adapted Google Robot rig, east-aisle routing, unwrapped yaw tracking, close-hatch pre-approach, vertical descent waypoints, verification runs, and docs; `hlguo1` requested the build and reviews outputs before publishing.
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why).
- Help from the core team: none.
- Known limits: scripted plans use reset geometry; Menagerie arm preserves `gravcomp="1"`; no live game comparison or real-robot test was run.
