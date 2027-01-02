# Self-check evidence (rob-run-street-dropoff)

Run on the branch `rob-run-street-dropoff` at commit f845361 (code version 48b9b89) with the rules of
origin/main 85b98c5. Commands use the Skill scripts in `skills/game2sim/scripts/`.

## 1. Everything is there

- `git merge origin/main` was done; the newest `CONTRIBUTING.md`, template and `check_task.py` are in the branch.
- Counts, measured on the files (not copied from the README):
  - 3 task folders: `rob-run-street-dropoff` (Panda), `rob-run-street-dropoff-ur5e` (UR5e + Robotiq 2F-85), `rob-run-street-dropoff-kinova` (Kinova Gen3 + Robotiq 2F-85); each `task.json` lists 16 seeds (100-115).
  - Trial rows: 64 per folder (16 seeds x 4 conditions) = 192 rows (`python -c "import csv; print(sum(1 for _ in open(...)))"` on each `results/trials.csv`).
  - Scored sub-goals and kinds of action in the winning trace `tasks/rob-run-street-dropoff/results/traces/win-100-0.jsonl`: 5 `delivered` (t=50.38, 130.72, 211.54, 291.38, 371.7), 1 `completed` (371.7), 9 `opened`, 5 `pressed`; kinds of action without grasping and placing: driving, opening (the base pushes the yard gate), pressing (the closed gripper presses the counter bell).
  - 4 videos: `results/videos/win-seed100.mp4` and `lose-seed100.mp4` (Panda), `../rob-run-street-dropoff-ur5e/results/videos/win-seed100.mp4`, `../rob-run-street-dropoff-kinova/results/videos/win-seed100.mp4`.
  - 4 pictures per folder (12 files): `results/screenshots/scene_player_start.png`, `scene_player_crossing.png`, `scene_robot_close.png`, `scene_robot_cam.png`.
  - 48 recordings (16 seeds x 3 robots) on https://huggingface.co/datasets/kfsaghak/rob-run-street-dropoff-recordings (checked by listing the repo: 48 `.jsonl.gz`).
- `python skills/game2sim/scripts/check_task.py tasks/<folder>` on the three folders: "The folder is ready for a review." and 24 tests OK each.

## 2. The trials repeat

- GitHub Actions replayed all 192 trials in a fresh Linux checkout (commit f845361): `play (Panda)` pass 12m29s, `play (UR5e)` pass 17m46s, `play (Kinova Gen3)` pass 19m41s - every trial ended as in the table (win 16/16, lose 0/16, lose with the tested rule off 16/16, shortcut 0/16 for all three).
- Local single replay: `python skills/game2sim/scripts/run_trials.py tasks/rob-run-street-dropoff --replay --only win --seeds 100` -> "All 1 trials came out the same" (29.3 s wall).
- Robustness: with a 1e-6 perturbation of the initial qpos, 96 runs of `lose_rule_off` (16 seeds x 2 x 3 robots) all completed (no failures) after the IK near-solution fix.
- Seed starts differ: seeds 100/101/102 rack slot lists `[2.90,3.02,3.14,3.26,3.38]` / `[2.90,3.02,3.26,3.38,3.50]` / `[2.90,3.02,3.14,3.38,3.50]`; drop slots `[10.35,10.47,10.59,10.83,10.95]` / `[10.35,10.47,10.59,10.71,10.95]` / `[10.35,10.47,10.59,10.71,10.83]`; officer phase 17.20 / 19.46 / 13.65 s (of a 20 s period). Slots move by 0.12-0.60 m, the officer phase by up to 5.8 s.

## 3. No points without the work

- `check_task.py` three checks on each folder: winning plan against the losing one (win 16/16 completed, lose 0/16, all busted), the tested rule `noticed` switched off (lose 16/16 completed), the shortcut (0/16, all 16 `dropped_good` + rejected, safety cap reached).
- Stand-still trial: `python skills/game2sim/scripts/run_trials.py tasks/rob-run-street-dropoff --try nothing` -> "not completed, score 0, 1200.0 s, last event: safety cap reached".
- What gives points and where it is decided (`env/rules.py` `Game.happen`, `env/sim.py` `_detect`): `delivered` (+1, a crate resting in the drop-off bay for 0.5 s AND the bell pressed); `pushed_good` and `dropped_good` spoil a crate (never count); `noticed` (1 s in the sight) busts the attempt (score kept, trial ends); nothing else changes the score.
- Ways tried against the rules: `nothing` (wait), `lose` (cross when the officer watches), `shortcut` (drop from 0.20 m instead of setting down), plus the unit tests in `tests/test_rules.py` and `tests/test_detect.py` for a crate pushed along the ground (`pushed_good`) and a crate let go in the air (`dropped_good`). None of them scores without the carried crate being set down and the bell pressed.

## 4. The things are real

- All shapes were dumped from the loaded model into `results/self-check/objects_panda.csv` (program: the MuJoCo model of `env/scene.xml`; 143 geoms, 26 bodies, 58 geoms with contact/affinity on, 72 meshes, 48 boxes, 13 cylinders, 4 spheres, 5 capsules, 1 plane).
- List of things seen in the pictures (checked against the dump): asphalt road, two sidewalks, shop wall (brick), LUCKY MART sign, awning, shop window, goods table, drop-off table, 5 crates, pallets, yellow bay marks (4), drop sign, van (body, cab window, bumper, 4 wheels), bin, 2 lamp posts, yard gate (leaf, top/bottom frame, 2 posts, hinge spring), counter bell (plate, cap, slide spring), back wall, side walls, officer figure, vision cone, sky.
- The crates are real box bodies with free joints, mass 0.08 kg, friction 2.5 (`env/world.py` `CRATE_HALF`, `env/scene.xml` crate bodies); the gripper holds them by friction (contact detector reads finger-body contacts, `env/sim.py` `_grasped`).
- The yard gate is a hinge with spring 4.0 N.m/rad and damping 1.0; the bell is a slide with spring 60 N/m, range 0-0.012 m (`env/scene.xml` gate/bell bodies). Both go through their whole range when pushed; the winning trace shows 9 `opened` and 5 `pressed`.
- Nothing is moved by code while a trial runs except the robot actuators: `env/sim.py` `_set_officer` sets the officer's mocap pose (scripted patrol), `_reset` sets the initial poses, the robot sets actuator targets; `env/robot.py` uses a private `MjData` (self._ikd) for IK only. No welds or equality constraints carry goods; the robot's start state is set at reset only.
- The officer is a mocap figure with no contact (all officer geoms contype=0, `env/scene.xml` officer body); the vision cone is a visual mesh (contype=0, group 2) that draws the sight test (the test itself is `seen()` + ray casts in `env/sim.py`). Both stay as they are by design: a scripted figure that does not touch the robot and a picture of the rule.
- No soft bodies: there are no deformables or flex in `env/`; everything the robot handles is rigid (crates, tables, gate, bell).
- Remarks: the crates are plain boxes with a printed label; the far side is a flat wall and a sky colour.

## 5. A model can play it

- Not checked: this session has no API key / subscription for two other models, and the task was built with the author's assistant only. No model trial videos or scripts exist yet; item 5 stays open for the author.
- What a player would get is in `README.md` (robot, camera, controls, rules) and `env/robot.py` signatures.

## 6. It is like the game

- Source of the level list: the game sources listed in `RULES.md` (secondary written sources; the game was not played here). Lines of the table "Kept, changed, left out" in `RULES.md`: 10 lines - 3 kept, 5 changed, 2 left out (kept 3 + half of changed 5 = 5.5 of 10 = 55% close to the game).
- Ten questions (answers from the form text): level 4 of 5, pictures 4 of 5, 55% close to the game. No yes yet: 1 (the pictures alone do not name the game; only the HUD does) and 7 (MuJoCo shadow edges are hard). Questions 2-5 pass (complete round, five scored sub-goals, three kinds of action, score wins and losses as in the game). Questions 6, 8, 9, 10 pass.
- Pictures and videos use the same MuJoCo renderer (`mujoco.Renderer`), the model's camera is `robot_cam`; no Blender.
- Remarks: the yard gate and the counter bell are our own counterparts of the game's doors and sell points; the officer is a still mocap figure.

## 7. A person has looked at it

- Wentian Xu watched all four videos and the four pictures of this version on 2 January 2027 and said the win and lose videos and the pictures look fine, and asked whether the officer's sight cone touches the robot when the officer turns around during the pause.
- Checked with a small script (replaying win seed 100 and lose seed 100 and sampling `_officer_sees()` at every 20 ms control step): the cone does sweep over the robot during the turn - win seed 100 has seven sight segments of 0.42-0.44 s each (t=41.12, 61.04, 121.12, 141.04, 201.12, 221.04, 301.04), and the rule needs `noticed_s` = 1.0 s of continuous sight, so none of them busts the attempt; lose seed 100 has one segment of 0.98 s (t=34.18) and then `noticed`/`busted` at t=35.2. The turn is inside the 2.0 s pause (0.8 s turn of a 25 degree half-angle cone, 4.2 m range, blocked by static scene).
- No fault named, so nothing to repair; the videos and pictures stay as they are.

## Commands used

- `python skills/game2sim/scripts/check_task.py tasks/rob-run-street-dropoff` (also -ur5e, -kinova)
- `python skills/game2sim/scripts/run_trials.py tasks/rob-run-street-dropoff --replay --only win --seeds 100`
- `python skills/game2sim/scripts/run_trials.py tasks/rob-run-street-dropoff --try nothing`
- GitHub Actions run 53308319299 (play jobs for the three folders, all pass)
