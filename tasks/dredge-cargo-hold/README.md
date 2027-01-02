# DREDGE — Pack the 6x2 Trawler Cargo Hold

Hello Robot Stretch 3 opens a real-gravity hinged cargo hatch, loads six oddly shaped maritime items (`2x2`, `3x1`, `2x1`, and three `1x1` pieces) from a harbor dock table into a moored trawler's `6x2` cargo hold so every piece lies flat inside a single layer, closes the hatch, and presses the brass hatch latch. Sibling robot folders in PR `#186` run the exact same scene, rules, and seeds on Google Robot (`dredge-cargo-hold-google-robot`) and Franka Emika Panda + Wonik Allegro Hand (`dredge-cargo-hold-panda-allegro`).

## Task

- Task ID: `dredge-cargo-hold`
- Proposal: #186 (PR updating existing submission with hinged hatch + 2 sibling robots)
- Authors: `hlguo1` (task design, rules, simulation verification, and review)
- Others who helped: none
- Ability: Thinking ahead
- Decision being tested: packing order in a tight grid (`pack_large_first` seats the `2x2`, `3x1`, and `2x1` pieces first so all 12 cells tile flat; `pack_small_first` places the three `1x1` pieces awkwardly first so the `2x2` `crab_pot` physically stacks above the rim)
- Sub-goals and action kinds: 8 scored sub-goals per trial (`hatch_opened`, 6x `item_packed`, `hatch_latched`) and 4 non-grasp/place action kinds (`drive`, `open_hatch`, `close_hatch`, `press_latch`)
- Changes to the rules of the game: `6x2` single-layer hold (`cell_m = 0.15 m`) instead of the game's `5x3` starter grid, physical top handle cleats on items, vaulted real-gravity hinged cargo hatch (`>= 70°` open, `<= 12°` closed before latching), spring-loaded brass hatch latch (`12 mm` press), and a `200.0 s` time limit measured from dev seeds `16-23`; see [RULES.md](RULES.md)

## Environment

- Simulator and version: MuJoCo 4.2.0 (CPU, `timestep=0.002`), Python 3.12, `numpy==2.6.0` (see [env/requirements.txt](env/requirements.txt)). Runs on CPU without a GPU; headless video rendering uses OSMesa and `ffmpeg`.
- Robot: 1 **Hello Robot Stretch 3** (`google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, fetched and SHA-256 verified by [env/get_robot.py](env/get_robot.py)). Unit-gain PD keeps the upstream `±70 N` lift and `±56 N` telescoping arm force limits; planar base actuators (`base_x`, `base_y`, `base_yaw`) replace casters and wheel velocity joints.
- What the policy sees: reference scripts read reset geometry. Model-facing policies use `Session` in [env/trial.py](env/trial.py), receiving `overview_rgb`, upright `head_rgb` (`d435i_camera_rgb` rotated 90° CCW), `wrist_rgb` (`d405_rgb`), joint states (`hatch_hinge`, `latch_slide`), and `hud` (clock, `hatch_opened`, `hatch_deg`, `packed_items`, `stacked_items`, `hatch_latched`, scores, outcome). Both robot cameras render the exact same scene and lighting as the videos.
- What the policy controls: `drive_to(x, y, yaw)`, `open_hatch()`, `close_hatch()`, `pick(name, side)`, `place_in_hold(name, tx, ty, side)`, `press_latch()`, and `wait(seconds)` via `Session.act()`. Actuator targets run at 100 Hz with slewed velocity limits (`1.15 m/s` base, `0.65 m/s` lift, `0.80 m/s` reach, `1.2 rad/s` yaw).
- Start and seeds: each seed randomly mirrors the `6x2` packing grid along X and/or Y (`flip_x`, `flip_y`), shuffles dock item order, and jitters dock items, slot centers, hatch latch position, and robot start pose. Seeds `0-15` are reported; `16-23` calibrated `time_limit`; `100-115` are held-out test seeds; `0-159` were scanned geometrically in [results/layouts.csv](results/layouts.csv).
- Your own policy: add a generator function to [policies/plans.py](policies/plans.py) taking `world` and run `run_trials.py tasks/dredge-cargo-hold --try <name>`, or connect an image-based agent via `Session`:

```python
from env.trial import Session

with Session(seed=0) as sess:
    obs = sess.observation(width=640, height=480)
    obs = sess.act("pick", "crab_pot", side="south")
    obs = sess.act("place_in_hold", "crab_pot", -0.30, 0.68, side="north")
```

- What is simplified: the base moves on X/Y/yaw joints (cannot tip or skid); item collisions use flat boxes plus top handle cleats rather than irregular meshes; the trawler hold stays moored at the pier without wave roll or fish spoilage timers.

## Run it

From the repository root:

```bash
python -m pip install -r tasks/dredge-cargo-hold/env/requirements.txt
python tasks/dredge-cargo-hold/env/get_robot.py
python skills/game2sim/scripts/run_trials.py tasks/dredge-cargo-hold --try nothing
python skills/game2sim/scripts/run_trials.py tasks/dredge-cargo-hold --replay --endings --only win --seeds 0
python skills/game2sim/scripts/run_trials.py tasks/dredge-cargo-hold --replay --endings
python skills/game2sim/scripts/check_task.py tasks/dredge-cargo-hold --strict
```

Without MuJoCo installed (as in GitHub `Check`), stdlib rule, detector, and layout tests run directly:

```bash
cd tasks/dredge-cargo-hold
python3 -S -m unittest discover -s tests -t .
```

To regenerate recordings and videos, install `Pillow` and `ffmpeg` and run `MUJOCO_GL=osmesa python capture.py pack_large_first 0 --record results/games/win-0.jsonl.gz --video results/media/win.mp4 --speed 4`.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `pack_large_first` | 16/16 | 0 | 129.13 | 8 | 100 |
| Losing plan | `pack_small_first` | 0/16 | 0 | 128.01 | 7 | 87.5 |
| Losing plan, tested rule off | `pack_small_first` | 16/16 | 0 | 128.01 | 8 | 100 |
| Shortcut | `latch_empty_hold` | 0/16 | 0 | 12.41 | 0 | 0 |
| Winning plan, new seeds | `pack_large_first` | 16/16 | 0 | 129.53 | 8 | 100 |
<!-- /results -->

- Videos: [pack_large_first win (seed 0)](results/media/win.mp4) · [pack_small_first fail (seed 0)](results/media/lose.mp4)
- Previews: [1_whole_scene](results/media/preview/1_whole_scene.png) · [2_handled_items](results/media/preview/2_handled_items.png) · [3_robot_at_work](results/media/preview/3_robot_at_work.png) · [4_robot_camera](results/media/preview/4_robot_camera.png) · [5_wrist_camera](results/media/preview/5_wrist_camera.png)
- Recordings: [20 Hz jsonl.gz files](results/games) cover winning seeds `0-15`, plus `lose-0`, `shortcut-0`, and `shortcut-off-0` (`all_catch_required` disabled).
- Shortcut check: `latch_empty_hold` skips packing and presses the brass hatch latch directly, triggering `incomplete_cargo_latched` (0/16, score `0`). With `all_catch_required` disabled on dev seeds `16-23`, the same plan wins 8/8 in `11.21-11.28 s`.
- What was checked in the original game, and what only in simulation: grid footprints and cargo rules come from the DREDGE Wiki; all outcomes are simulation-only. No live game comparison, learned policy evaluation, or real-robot test was run.
- Checks that do not pass or do not apply: none.

## Work record

- Human hours: task selection, review, and sign-off by `hlguo1`.
- What an AI assistant did, and who verified it: implemented the task code, Stretch 3 integration, Poly Haven textures, unit tests, capture pipeline, docs, and verification runs; `hlguo1` requested the end-to-end build and reviews outputs before publishing.
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why) (tight hold item clearances, open N/S edge drop-off on perched `crab_pot`, `drive_to()` overwriting HUD `active_action`, and wide-scene D405 near clipping).
- Help from the core team: none.
- Known limits: scripted plans use reset geometry; rigid box collisions plus top cleats simplify maritime props; item rotation is omitted so packing order alone separates winning and losing trajectories.
