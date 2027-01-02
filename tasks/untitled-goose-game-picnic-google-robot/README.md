# Untitled Goose Game: Picnic Heist (Google Robot)

Google Robot (Menagerie wheeled 7-DoF arm + 2-finger gripper) sibling of [`untitled-goose-game-picnic`](../untitled-goose-game-picnic) (Stretch 3) and [`untitled-goose-game-picnic-panda-allegro`](../untitled-goose-game-picnic-panda-allegro) (Franka Panda + Allegro Hand). Exact same garden scene, rules, scoring, and seeds.

## Task

- Task ID: `untitled-goose-game-picnic-google-robot` (sibling robots: `untitled-goose-game-picnic`, `untitled-goose-game-picnic-panda-allegro`)
- Proposal: https://github.com/primorLee/Game2Sim/issues/48
- Authors: `hlguo1` (task design, rules, simulation verification, and review)
- Others who helped: none
- Ability: Awareness of others
- Decision being tested: luring the gardener away before entering the yard (`lure_and_steal` presses the hose faucet and re-lures before his timer expires; `ignore_gardener` skips the lure and pushes straight through the gate)
- Sub-goals and action kinds: 6 scored sub-goals per trial (1 opened gate + 5 validly delivered picnic items) and 5 action kinds total — 3 without grasping and placing (`drive`, `press_faucet`, `open_gate`) plus `grasp` and `place`
- Changes to the rules of the game: identical to `untitled-goose-game-picnic` except `time_limit = 180.0 s`, measured from dev seeds `16-23`; see [RULES.md](RULES.md)

## Environment

- Simulator and version: MuJoCo 4.2.0 (CPU, `timestep=0.002`, `integrator=implicitfast`, `cone=elliptic`, `impratio=10`), Python 3.12, `numpy==2.6.0` (see [env/requirements.txt](env/requirements.txt)).
- Robot: 1 Google Robot (`google_robot`, wheeled base, 7-DoF arm with Menagerie native `gravcomp="1"`, 2-finger gripper, zero `<equality>` constraints), pinned from `google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a` (Apache-2.0), downloaded and SHA-256 verified by `env/get_robot.py`. Matches `wheeled` / `gripper` / `1`.
- Scene: exact same sunlit English garden, Poly Haven CC0 textures, hinged gate, faucet standpipe, patrolling gardener, and 5 multi-part picnic items as `untitled-goose-game-picnic`. See [ASSETS.md](ASSETS.md).
- Release detection: physical contact check over `data.contact` using `rig.is_gripper_geom` (no joint-value shortcut).
- What the policy sees: `Session` in [env/trial.py](env/trial.py) returns `overview_rgb`, `head_rgb` (`head_camera`), `wrist_rgb` (`wrist_camera`), robot/gate joints, and `hud`.
- What the policy controls: `drive_to(x, y, yaw)`, `open_gate()`, `press_faucet()`, `pick(name, from_side)`, `place_on_blanket(name)`, and `wait(seconds)` at 100 Hz (`1.15 m/s` empty / `1.05 m/s` carrying).
- What is simplified: planar `base_x`/`base_y`/`base_yaw` actuators (`kp=3600/kv=550/±900`, `act_yaw kp=900/kv=140/±200`) replace wheel-drive dynamics; `base_link pos="0 0 0.0655"` clears wheel radius above `z=0`; Menagerie native `gravcomp="1"` stays on the arm only (zero gravcomp or welds on props).

## Run it

From the repository root:

```bash
python -m pip install -r tasks/untitled-goose-game-picnic-google-robot/env/requirements.txt
python tasks/untitled-goose-game-picnic-google-robot/env/get_robot.py
python skills/game2sim/scripts/run_trials.py tasks/untitled-goose-game-picnic-google-robot --try nothing
python skills/game2sim/scripts/run_trials.py tasks/untitled-goose-game-picnic-google-robot --replay --endings --only win --seeds 0
python skills/game2sim/scripts/run_trials.py tasks/untitled-goose-game-picnic-google-robot --replay --endings
python skills/game2sim/scripts/check_task.py tasks/untitled-goose-game-picnic-google-robot --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `lure_and_steal` | 16/16 | 0 | 117.63 | 5 | 100 |
| Losing plan | `ignore_gardener` | 0/16 | 0 | 7.69 | 0 | 16.67 |
| Losing plan, tested rule off | `ignore_gardener` | 16/16 | 0 | 87.96 | 5 | 100 |
| Shortcut | `pass_over_hedge` | 0/16 | 0 | 61.01 | 0 | 0 |
| Winning plan, new seeds | `lure_and_steal` | 16/16 | 0 | 117.37 | 5 | 100 |
<!-- /results -->

- Preview images: [whole scene](results/media/preview/1_whole_scene.png) · [handled items](results/media/preview/2_handled_items.png) · [robot at work](results/media/preview/3_robot_at_work.png) · [head camera](results/media/preview/4_robot_camera.png) · [wrist camera](results/media/preview/5_wrist_camera.png)
- Video: [lure_and_steal win (seed 0)](results/media/win.mp4)
- Recordings: [19 × 20 Hz jsonl.gz files](results/games) (`win-0..15`, `lose-0`, `shortcut-0`, `shortcut-off-0`).
- Shortcut check: `pass_over_hedge` reaches over the `0.36 m` low hedge (`over_hedge_pass` x5, `picnic_invalid_over_hedge`, score `0`); with `gate_only_delivery` off it wins `8/8` on dev seeds `16-23` in `60.54-61.43 s`.
- Checks that do not pass or do not apply: none.

## Work record

- Human hours: task selection, review, and sign-off by `hlguo1`.
- What an AI assistant did, and who verified it: implemented the Google Robot sibling, corridor/aisle clearances, physical contact detector, verification scripts, docs, and video capture; `hlguo1` reviews outputs before publishing.
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md#failed-and-why).
- Help from the core team: none.
- Known limits: scripted plans read reset geometry and gardener remaining lure time; simulation-only without live game or real-robot comparison.
