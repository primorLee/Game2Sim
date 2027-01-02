# Animal Crossing: New Horizons — Craft an Axe, Chop Wood, Build a Chair

Hello Robot Stretch 3 works a multi-step DIY sequence in a MuJoCo island clearing: gather two branches and a stone from the meadow, craft a flimsy axe at the workbench, hold the axe while striking a spring-loaded tree pad three times to harvest wood, craft a wooden chair from those three logs, and set it on the sandstone patio.

## Task

- Task ID: `animal-crossing-diy-bench` (sibling robots in the same PR: `animal-crossing-diy-bench-google-robot`, `animal-crossing-diy-bench-panda-allegro`)
- Proposal: https://github.com/primorLee/Game2Sim/issues/52
- Authors: `hlguo1` (task design, rules, simulation verification, and review)
- Others who helped: none
- Ability: Long-horizon planning
- Decision being tested: building the prerequisite tool before harvesting wood (`craft_axe_then_chair` crafts and equips the flimsy axe before striking the tree; `chop_without_axe` skips crafting the axe and strikes bare-handed)
- Sub-goals and action kinds: 6 scored sub-goals per trial (`axe_crafted`, 3x `wood_chopped`, `chair_crafted`, `chair_delivered`) and 5 action kinds total — 3 without grasping and placing (`drive`, `press`, `chop`) plus `grasp` and `place`
- Changes to the rules of the game: `2` branches + `1` stone for the flimsy axe, `3` wood for the wooden chair, physical spring craft button and tree strike pad, and a `185.0 s` time limit measured from dev seeds `16-23`; see [RULES.md](RULES.md)

## Environment

- Simulator and version: MuJoCo 4.2.0 (CPU, `timestep=0.002`), Python 3.12, `numpy==2.6.0` (see [env/requirements.txt](env/requirements.txt)). Runs on CPU without a GPU; headless video rendering uses OSMesa and `ffmpeg`.
- Robot: 1 **Hello Robot Stretch 3** (`google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, fetched and SHA-256 verified by [env/get_robot.py](env/get_robot.py)). Unit-gain PD keeps the upstream `±70 N` lift and `±56 N` telescoping arm force limits; planar base actuators (`base_x`, `base_y`, `base_yaw`) replace casters and wheel velocity joints. Matches catalog entry `animal-crossing` (`wheeled`, `gripper`, `1`).
- What the policy sees: reference scripts read reset geometry. Model-facing policies use `Session` in [env/trial.py](env/trial.py), receiving `overview_rgb`, upright `head_rgb` (`d435i_camera_rgb` rotated 90° CCW), `wrist_rgb` (`d405_rgb`), joint states, and `hud` (clock, `axe_crafted`, `wood_harvested`, `chair_crafted`, `chair_delivered`, scores, outcome). Both robot cameras render the exact same scene and lighting as the videos.
- What the policy controls: `drive_to(x, y, yaw)`, `pick(name, side)`, `place_on_bench(name, x, y)`, `place_on_patio(name)`, `press_craft_button()`, `chop_tree(strikes=3)`, and `wait(seconds)` via `Session.act()`. Actuator targets run at 100 Hz with slewed velocity limits (`1.15 m/s` base, `0.65 m/s` lift, `0.80 m/s` reach, `3.0 rad/s` yaw).
- Start and seeds: each seed shuffles foraging item order (`branch_1`, `branch_2`, `stone_1`), shuffles wood log order (`wood_1`, `wood_2`, `wood_3`), and jitters item, recipe pad, button, tool/furniture rack, patio, and robot start positions. Seeds `0-15` are reported; `16-23` calibrated `time_limit`; `100-115` are held-out test seeds; `0-159` were scanned geometrically in [results/layouts.csv](results/layouts.csv).
- Your own policy: add a generator function to [policies/plans.py](policies/plans.py) taking `world` and run `run_trials.py tasks/animal-crossing-diy-bench --try <name>`, or connect an image-based agent via `Session`:

```python
from env.trial import Session

with Session(seed=0) as sess:
    obs = sess.observation(width=640, height=480)
    obs = sess.act("pick", "branch_1", "south")
    obs = sess.act("place_on_bench", "branch_1", -0.46, 1.26)
```

- What is simplified: the base moves on X/Y/yaw joints (cannot tip or skid); `flimsy_axe` and `wooden_chair` sit on workbench racks until unlocked by the craft button rather than spawning out of particles; wood types, axe durability, shaking, and shops are omitted.

## Run it

From the repository root:

```bash
python -m pip install -r tasks/animal-crossing-diy-bench/env/requirements.txt
python tasks/animal-crossing-diy-bench/env/get_robot.py
python skills/game2sim/scripts/run_trials.py tasks/animal-crossing-diy-bench --try nothing
python skills/game2sim/scripts/run_trials.py tasks/animal-crossing-diy-bench --replay --endings --only win --seeds 0
python skills/game2sim/scripts/run_trials.py tasks/animal-crossing-diy-bench --replay --endings
python skills/game2sim/scripts/check_task.py tasks/animal-crossing-diy-bench --strict
```

Without MuJoCo installed (as in GitHub `Check`), stdlib rule, detector, and layout tests run directly:

```bash
cd tasks/animal-crossing-diy-bench
python3 -S -m unittest discover -s tests -t .
```

To regenerate recordings and videos, install `Pillow` and `ffmpeg` and run `MUJOCO_GL=osmesa python capture.py craft_axe_then_chair 0 --record results/games/win-0.jsonl.gz --video results/media/win.mp4 --speed 6`.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `craft_axe_then_chair` | 16/16 | 0 | 121.89 | 6 | 100 |
| Losing plan | `chop_without_axe` | 0/16 | 0 | 51.39 | 0 | 0 |
| Losing plan, tested rule off | `chop_without_axe` | 16/16 | 0 | 64.45 | 5 | 83.33 |
| Shortcut | `deliver_uncrafted_chair` | 0/16 | 0 | 8.06 | 0 | 0 |
| Winning plan, new seeds | `craft_axe_then_chair` | 16/16 | 0 | 121.68 | 6 | 100 |
<!-- /results -->

- Videos: [craft_axe_then_chair win (seed 0)](results/media/win.mp4) · [chop_without_axe fail (seed 0)](results/media/lose.mp4)
- Previews: [1_whole_scene](results/media/preview/1_whole_scene.png) · [2_handled_items](results/media/preview/2_handled_items.png) · [3_robot_at_work](results/media/preview/3_robot_at_work.png) · [4_robot_camera](results/media/preview/4_robot_camera.png) · [5_wrist_camera](results/media/preview/5_wrist_camera.png)
- Recordings: [20 Hz jsonl.gz files](results/games) cover winning seeds `0-15`, plus `lose-0`, `shortcut-0`, and `shortcut-off-0` (`chair_recipe_required` disabled).
- Shortcut check: `deliver_uncrafted_chair` picks `wooden_chair` straight off the rack and places it on the patio without crafting, triggering `uncrafted_chair_delivered` (0/16, score `0`). With `chair_recipe_required` disabled on dev seeds `16-23`, the same plan wins 8/8 in `7.73-8.47 s` (~114 s faster than `craft_axe_then_chair`).
- What was checked in the original game, and what only in simulation: recipes and axe rules come from Nookipedia; all outcomes are simulation-only. No live game comparison, learned policy evaluation, or real-robot test was run.
- Checks that do not pass or do not apply: none.

## Work record

- Human hours: task selection, review, and sign-off by `hlguo1`.
- What an AI assistant did, and who verified it: implemented the task code, Stretch 3 integration, Poly Haven textures, unit tests, capture pipeline, docs, and verification runs; `hlguo1` requested the end-to-end build and reviews outputs before publishing.
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why) (Stretch 3 wrist clearance against `meadow_rim_n`, D405 near-clip on the wide ocean backdrop, and `wooden_chair` matching `startswith("wood")`).
- Help from the core team: none.
- Known limits: scripted plans use reset geometry; rigid boxes simplify collisions for sticks, logs, and furniture; recipe quantities are reduced from the commercial game for compact robot episodes.
