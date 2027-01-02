# Animal Crossing: New Horizons — DIY bench (Panda + Allegro)

**Game:** Animal Crossing: New Horizons · **Part:** Island DIY workbench (`forage -> flimsy axe -> chop 3 wood -> wooden chair -> patio delivery`) · **Ability:** Long-horizon planning · **Simulator:** MuJoCo 4.2.0 · **Robot:** 1 Franka Emika Panda + Wonik Allegro Hand (16-DoF dexterous hand on wheeled pedestal)

Sibling robot folder for PR `#159` (`animal-crossing-diy-bench`). Shares the exact island clearing layout, rules, scoring, and seeds (`start` hash `2836dedcee`) with [animal-crossing-diy-bench](../animal-crossing-diy-bench/README.md) (Hello Robot Stretch 3) and [animal-crossing-diy-bench-google-robot](../animal-crossing-diy-bench-google-robot/README.md) (Google Robot).

## Task

- **Goal:** pick `branch_1`, `branch_2`, and `stone_1` onto the green axe pad, press the DIY craft button to forge `flimsy_axe`, pick the axe and strike the cedar tree pad `3` times to unlock wood, return the axe to the blue rack, move `wood_1..3` onto the orange wood pad, press the craft button to forge `wooden_chair`, and deliver it onto the patio mat inside `175.0 s`.
- **Five non-grasp/place action kinds:** planar wheeled driving (`drive_to`), spring plunger button pressing (`press_craft_button`), holding a crafted tool (`flimsy_axe`), directional tree striking (`chop_tree`), and idle wait (`wait`).
- **Source rules:** [RULES.md](RULES.md) (`3 kept, 1 changed, 2 left out` — `50%` of the core mechanics kept verbatim).
- **Task folder assets:** [ASSETS.md](ASSETS.md).

## Environment

- Robot: 1 Franka Emika Panda (`panda_nohand.xml`, 7-DoF arm with Menagerie native `gravcomp="1"`, Apache-2.0) + Wonik Allegro Hand (`right_hand.xml`, 16-DoF dexterous hand, BSD-3-Clause), pinned from `google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a`, downloaded and SHA-256 verified by `env/get_robot.py`.
- Contact detection: `_holding_axe`, `_pad_items`, and patio delivery all inspect `data.contact` via `rig.is_gripper_geom` (zero joint-value shortcuts).
- What the policy sees: `Session` in [env/trial.py](env/trial.py) returns `overview_rgb`, `head_rgb` (`head_camera`), `wrist_rgb` (`wrist_camera`), joints, and `hud`.
- What the policy controls: `drive_to(x, y, yaw)`, `pick(name, side)`, `place_on_bench(name, x, y)`, `place_on_patio(name)`, `press_craft_button()`, `chop_tree(strikes=3)`, and `wait(seconds)` at 100 Hz.
- What is simplified: the Panda arm sits on a simple wheeled cylindrical pedestal with bounded planar `(base_x, base_y, base_yaw)` joints (`kp=3200/kv=480/±700` X/Y, `kp=900/kv=140/±200` yaw) replacing wheel-drive dynamics; native `gravcomp="1"` stays on the arm only. Allegro finger actuators use `kp=5.0, kv=0.40, forcerange="-2.5 2.5"` with `condim="4"` contact friction.

## Run it

```bash
python -m pip install -r tasks/animal-crossing-diy-bench-panda-allegro/env/requirements.txt
python tasks/animal-crossing-diy-bench-panda-allegro/env/get_robot.py
python skills/game2sim/scripts/run_trials.py tasks/animal-crossing-diy-bench-panda-allegro --try nothing
python skills/game2sim/scripts/run_trials.py tasks/animal-crossing-diy-bench-panda-allegro --replay --endings --only win --seeds 0
python skills/game2sim/scripts/run_trials.py tasks/animal-crossing-diy-bench-panda-allegro --replay --endings
python skills/game2sim/scripts/check_task.py tasks/animal-crossing-diy-bench-panda-allegro --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `craft_axe_then_chair` | 16/16 | 0 | 113.72 | 6 | 100 |
| Losing plan | `chop_without_axe` | 0/16 | 0 | 45.59 | 0 | 0 |
| Losing plan, tested rule off | `chop_without_axe` | 16/16 | 0 | 59.34 | 5 | 83.33 |
| Shortcut | `deliver_uncrafted_chair` | 0/16 | 0 | 11.88 | 0 | 0 |
| Winning plan, new seeds | `craft_axe_then_chair` | 16/16 | 0 | 113.59 | 6 | 100 |
<!-- /results -->

- Preview images: [whole scene](results/media/preview/1_whole_scene.png) · [handled items](results/media/preview/2_handled_items.png) · [robot at work](results/media/preview/3_robot_at_work.png) · [head camera](results/media/preview/4_robot_camera.png) · [wrist camera](results/media/preview/5_wrist_camera.png)
- Video: [craft_axe_then_chair win (seed 0)](results/media/win.mp4)
- Recordings: [19 × 20 Hz jsonl.gz files](results/games) (`win-0..15`, `lose-0`, `shortcut-0`, `shortcut-off-0`).
- Shortcut check: `deliver_uncrafted_chair` places the chair prop directly on the patio (`uncrafted_chair_delivered`, score `0`); with `chair_recipe_required` off it completes `8/8` on dev seeds `16-23` in `11.73-11.97 s` (`score=1/6`).
- Checks that do not pass or do not apply: none.

## Work record

- Human hours: task selection, review, and sign-off by `hlguo1`.
- What an AI assistant did, and who verified it: implemented the Panda + Allegro sibling, physical contact detectors, grasp/turn/release tuning, verification runs, docs, and video capture; `hlguo1` reviews outputs before publishing.
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why).
- Help from the core team: none.
- Known limits: scripted plans read reset geometry; `tree_slide` peaks past the `26 mm` stop due to finger compliance (see `NOTES.md`); simulation-only without live game or real-robot comparison.
