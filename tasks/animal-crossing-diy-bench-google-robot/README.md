# Animal Crossing: New Horizons — DIY Bench (Google Robot)

Google Robot (Menagerie wheeled 7-DoF arm + 2-finger gripper) sibling of [`animal-crossing-diy-bench`](../animal-crossing-diy-bench) (Stretch 3) and [`animal-crossing-diy-bench-panda-allegro`](../animal-crossing-diy-bench-panda-allegro) (Franka Panda + Allegro Hand). Exact same island clearing, rules, scoring, and seeds (`start` hash `2836dedcee`).

## Task

- Task ID: `animal-crossing-diy-bench-google-robot` (sibling robots: `animal-crossing-diy-bench`, `animal-crossing-diy-bench-panda-allegro`)
- Proposal: https://github.com/primorLee/Game2Sim/issues/52
- Authors: `hlguo1` (task design, rules, simulation verification, and review)
- Others who helped: none
- Ability: Long-horizon planning
- Decision being tested: building the prerequisite tool before harvesting wood (`craft_axe_then_chair` crafts and grips the flimsy axe before striking the tree; `chop_without_axe` skips crafting the axe and strikes bare-handed)
- Sub-goals and action kinds: 6 scored sub-goals per trial (`axe_crafted`, 3x `wood_chopped`, `chair_crafted`, `chair_delivered`) and 5 action kinds total — 3 without grasping and placing (`drive`, `press`, `chop`) plus `grasp` and `place`
- Changes to the rules of the game: identical to `animal-crossing-diy-bench` except `time_limit = 195.0 s`, measured from dev seeds `16-23`; see [RULES.md](RULES.md)

## Environment

- Simulator and version: MuJoCo 4.2.0 (CPU, `timestep=0.002`, `integrator=implicitfast`, `cone=elliptic`, `impratio=10`), Python 3.12, `numpy==2.6.0` (see [env/requirements.txt](env/requirements.txt)).
- Robot: 1 Google Robot (`google_robot`, wheeled base, 7-DoF arm with Menagerie native `gravcomp="1"`, 2-finger gripper, zero `<equality>` constraints), pinned from `google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a` (Apache-2.0), downloaded and SHA-256 verified by `env/get_robot.py`.
- Contact detection: `_holding_axe`, `_pad_items`, and patio delivery all inspect `data.contact` via `rig.is_gripper_geom` (zero joint-value shortcuts).
- What the policy sees: `Session` in [env/trial.py](env/trial.py) returns `overview_rgb`, `head_rgb` (`head_camera`), `wrist_rgb` (`wrist_camera`), joints, and `hud`.
- What the policy controls: `drive_to(x, y, yaw)`, `pick(name, side)`, `place_on_bench(name, x, y)`, `place_on_patio(name)`, `press_craft_button()`, `chop_tree(strikes=3)`, and `wait(seconds)` at 100 Hz.
- What is simplified: planar `base_x`/`base_y`/`base_yaw` actuators (`kp=3600/kv=550/±900`, `act_yaw kp=900/kv=140/±200`) replace wheel-drive dynamics; `base_link pos="0 0 0.0655"` clears wheel radius above `z=0`; native `gravcomp="1"` stays on the arm only.

## Run it

```bash
python -m pip install -r tasks/animal-crossing-diy-bench-google-robot/env/requirements.txt
python tasks/animal-crossing-diy-bench-google-robot/env/get_robot.py
python skills/game2sim/scripts/run_trials.py tasks/animal-crossing-diy-bench-google-robot --try nothing
python skills/game2sim/scripts/run_trials.py tasks/animal-crossing-diy-bench-google-robot --replay --endings --only win --seeds 0
python skills/game2sim/scripts/run_trials.py tasks/animal-crossing-diy-bench-google-robot --replay --endings
python skills/game2sim/scripts/check_task.py tasks/animal-crossing-diy-bench-google-robot --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `craft_axe_then_chair` | 16/16 | 0 | 126.51 | 6 | 100 |
| Losing plan | `chop_without_axe` | 0/16 | 0 | 53.84 | 0 | 0 |
| Losing plan, tested rule off | `chop_without_axe` | 16/16 | 0 | 67.92 | 5 | 83.33 |
| Shortcut | `deliver_uncrafted_chair` | 0/16 | 0 | 10.82 | 0 | 0 |
| Winning plan, new seeds | `craft_axe_then_chair` | 16/16 | 0 | 126.4 | 6 | 100 |
<!-- /results -->

- Preview images: [whole scene](results/media/preview/1_whole_scene.png) · [handled items](results/media/preview/2_handled_items.png) · [robot at work](results/media/preview/3_robot_at_work.png) · [head camera](results/media/preview/4_robot_camera.png) · [wrist camera](results/media/preview/5_wrist_camera.png)
- Video: [craft_axe_then_chair win (seed 0)](results/media/win.mp4)
- Recordings: [19 × 20 Hz jsonl.gz files](results/games) (`win-0..15`, `lose-0`, `shortcut-0`, `shortcut-off-0`).
- Shortcut check: `deliver_uncrafted_chair` places the chair prop directly on the patio (`uncrafted_chair_delivered`, score `0`); with `chair_recipe_required` off it completes `8/8` on dev seeds `16-23` in `10.74-10.95 s` (`score=1/6`).
- Checks that do not pass or do not apply: none.

## Work record

- Human hours: task selection, review, and sign-off by `hlguo1`.
- What an AI assistant did, and who verified it: implemented the Google Robot sibling, physical contact detectors, strike tuning, verification runs, docs, and video capture; `hlguo1` reviews outputs before publishing.
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why).
- Help from the core team: none.
- Known limits: scripted plans read reset geometry; simulation-only without live game or real-robot comparison.
