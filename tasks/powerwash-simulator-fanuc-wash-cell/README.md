# PowerWash Simulator: occlusion-aware FANUC wash cell

A robot grasps a freestanding nozzle and cleans six contaminated regions on a stainless-steel fixture. A baffle blocks the water jet when the robot attempts to clean the far side from its first approach. Repositioning changes the outcome without changing the grasp, motion controller, or spray rule.

## Task

- ID: powerwash-simulator-fanuc-wash-cell
- Proposal: [issue #7](https://github.com/primorLee/Game2Sim/issues/7); this fixed-base real-model adaptation is prepared for review, not yet maintainer-approved.
- Contributor: Anas Bedraoui (task choice and submission; AI-assisted implementation and tests).
- Ability: Understanding mechanisms; use of physical line of sight and tool relocation.
- Six scored regions, 54 sampled dirt cells; three physical action types (grasping, repositioning, and spraying).
- [Rules and limitations](RULES.md). Original industrial workcell, rather than a copied level.

## Environment

- MuJoCo 4.2.0; Python 3.12; CPU physics, optional EGL/OSMesa rendering. Published [FANUC CRX-5iA](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/fanuc_crx5ia) articulated arm with [Robotiq 2F-85](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/robotiq_2f85). Native joint ranges and actuator force ranges are retained.
- The nozzle is a free rigid body, picked from a tray by bilateral fingertip contacts. No welding, attaching, teleporting or direct object state writes during a trial.
- The baseline controller uses privileged seeded layout geometry for reference tests, not as the agent observation. The agent interface exposes only robot and wrist RGB cameras, joint positions/velocities, gripper command, cleaned-cell count and time. The model can choose joint targets (radians), gripper command (0–255) and a spray boolean, advancing 0.28 simulated seconds per action with bounded target changes.
- Connect your own agent via `env.agent_interface.WashCell(seed)`, `observe()`, `action(joints_rad, gripper_0_255, spray_on)`, and `close()`. For a scripted reference plan use `--try PLAN`, a generator in `policies/plans.py` consuming a layout and yielding (action, target, rotation, seconds).
- Seeds 0–15 vary actual nozzle start, dirt positions and baffle location. No trained policy; seeds 16–159 are geometry scan only unless explicitly replayed.
- Fixed base, rigid tool, geometric cone/dwell instead of fluid mechanics; no hoses, pressure/wear, exact original-game thresholds, real-machine validation or AI policy evaluation.

## Run it

From the repository root:

```bash
TASK=tasks/powerwash-simulator-fanuc-wash-cell
python -m pip install -r "$TASK/env/requirements.txt"
bash "$TASK/env/setup_models.sh"
python skills/game2sim/scripts/run_trials.py "$TASK" --try nothing
python skills/game2sim/scripts/scan_layouts.py "$TASK" --seeds 0-159
python skills/game2sim/scripts/run_trials.py "$TASK" --replay --seeds 0-2
python skills/game2sim/scripts/check_task.py "$TASK" --strict
```

To regenerate every trial, delete only the local generated results table and use the runner without --replay. Full 20 Hz recording files are written to ignored `recordings/` during every trial; event logs are included under results/traces. The complete 64-recording [versioned public archive](https://github.com/AnasBedr/Game2Sim/tree/281613dc5e30a441b4449e6ae356c62a704ad256) ([download ZIP](https://github.com/AnasBedr/Game2Sim/archive/281613dc5e30a441b4449e6ae356c62a704ad256.zip)) is pinned at commit `281613dc5e30a441b4449e6ae356c62a704ad256`, with SHA-256 hashes of compressed and decoded records. No account is required. The two short representative videos below are rendered from real simulator recordings, not animation mockups.
The public recordings are losslessly XZ-compressed; decode the selected file with `xz -dc recording.json.xz | gzip -n > recordings/00-win-1.json.gz` (replace the filename for other trials). To render a recorded trial, from this task folder run `MUJOCO_GL=egl python -m media.render_replay recordings/00-win-1.json.gz win.mp4` (ffmpeg required).

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 34.53 | 100 | 54 |
| Losing plan | `lose` | 0/16 | 0 | 28.83 | 50 | 27 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 28.83 | 100 | 54 |
| Shortcut | `shortcut` | 0/16 | 0 | 1.28 | 0 | 0 |
<!-- /results -->

- Videos: [winning preview](media/FANUC_win_preview.mp4), [losing preview](media/FANUC_lose_preview.mp4); [robot-camera corner](media/robot_corner.png), [physical pickup](media/lift.png), [wrist camera](media/win_right.png). Replays are 720p, silent, 2x, with score, seed and wrist inset.
- Original game behavior was researched from publisher materials; not directly played or measured for equivalence. All performance claims describe the simulator only.
- The occlusion ablation is explicitly counterfactual; it is not an authorized action in a normal scored trial.

## Work record

- Human contribution time has not been independently tracked; contributor to confirm before PR. No estimate invented.
- AI assistance: OpenAI assistant implemented the scene, controllers, scoring gates, tests and documentation; executed and examined simulator evidence. Human review of the work and final report is still required.
- Failed trials during development: direct cross-baffle movement led to a dropped nozzle. Retracting the arm before crossing physically solved the failure; a single-side controller was retained for the deliberate losing control. Camera placement initially occluded the work; a wrist-view offset and a fixed camera were added.
- Core team: issue #7 feedback guides scope, physical nozzle pickup, real robot and corner requirements.
- Limits: the model is a computational research task, not a procedure for operating a real power washer or industrial machine. No actual robotic hardware used. First-corner approval is not claimed.
