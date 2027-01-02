# Subnautica: Cyclops Engine Room Power Cells, Hull Breach Patch, and Main Propulsion Breaker (Stanford TidyBot)

A **Stanford TidyBot** (native holonomic wheeled base + **Kinova Gen3 7-DOF arm** + **Robotiq 2F-85** 2-finger parallel gripper) maintenance rover executes the exact same emergency repair inside a flooding **Subnautica Cyclops** submarine engine room as Robot 1 ([`tasks/subnautica-cyclops-power-cells`](../subnautica-cyclops-power-cells/), wheeled Franka Emika Panda) and Robot 2 ([`tasks/subnautica-cyclops-power-cells-ur5e-allegro`](../subnautica-cyclops-power-cells-ur5e-allegro/), wheeled Universal Robots UR5e + Wonik Allegro 16-DOF dexterous hand) before reserve power expires (`200.0 s`) — and before an active bulkhead hull breach floods the compartment to `100%` (`80.0 s`): physically pick up and seat the riveted titanium **Hull Breach Patch Plate** over the leaking bulkhead breach frame (`+1 pt`), pull **2 glowing red-orange Depleted Power Cells** straight up out of the 2 initially blocked North Engine Power-Cell Bays into the **North Hazmat Discharge Bin** (`+1 pt` each = `2 pts`), haul **4 glowing cyan-emerald Charged Power Cells** from the opposite South Supply Rack through the **Turbine-Shielded Coolant Bypass Corridor** (avoiding the sweeping **High-Voltage Electrical Arc Emitter** patrolling the central catwalk) and seat all 4 upright into the 4 cleared North Engine Bays (`+1 pt` each = `4 pts`), and physically pull the **hinged Main Propulsion Breaker Lever** past `50 deg` (`+1 pt`, **`8 pts` target**). Every grasp requires real bilateral Robotiq 2F-85 silicone-pad contact (`left_con >= 1` and `right_con >= 1`, zero welds, zero gluing, zero teleportation). Sealing the leaking hull breach **first** (`win`) halts flooding at `~19%` and restores propulsion cleanly (`8/8 pts`), whereas deferring the hull patch until after swapping all 4 power cells (`lose`) reaches `100%` critical flooding at `80.0 s` (`hull_flood_critical`, `0%` completion).

![Cyclops engine room overview from main_cam (Stanford TidyBot)](results/preview.png)

![Stanford TidyBot wrist camera approaching Charged Power Cell carry bail on South Supply Rack](results/wrist.png)

## Task

- Task ID: `subnautica-cyclops-power-cells-tidybot` (Robot 3 variant alongside Robot 1 [`subnautica-cyclops-power-cells`](../subnautica-cyclops-power-cells/) and Robot 2 [`subnautica-cyclops-power-cells-ur5e-allegro`](../subnautica-cyclops-power-cells-ur5e-allegro/))
- Proposal: [#170](https://github.com/primorLee/Game2Sim/issues/170)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 Cyclops engine-room scene, Stanford TidyBot (Kinova Gen3 7-DOF + Robotiq 2F-85) bilateral-contact controller, procedural layout generator & invariant scanner, plans, unit tests, trial verification, and live MuJoCo media rendering
- Others who helped: None
- Ability: Time pressure
- Decision being tested: Triaging the active leaking bulkhead hull breach **first** (`win`, freezing engine-room flooding at `~19%` in `~16 s`) before executing the multi-stage depleted-cell extraction, 4-bay charged-cell swap, and hinged propulsion breaker restoration — instead of deferring the hull patch until after swapping power cells (`lose`, flooding to `100%` at `80.0 s`).
- Kinds of action (excluding grasping and placing): wheeled obstacle-avoidance driving along the turbine-shielded bypass corridor (`drive_to`), hull-breach sealing against active seawater flooding (`seat_hull_patch`), vertical socket extraction from walled engine bays (`depleted_bay_cleared`), upright socket insertion (`seat_charged_cell`), and hinged breaker-lever pulling against mechanical interlock trip-back (`flip_propulsion_breaker`).
- Changes to the rules of the game: Identical to [`tasks/subnautica-cyclops-power-cells/RULES.md`](../subnautica-cyclops-power-cells/RULES.md). Keeps *Subnautica*'s Cyclops hull-breach flooding triage, blocked-socket depleted Power Cell removal, bilateral port/starboard charged Power Cell installation, interior electrical hazard avoidance, and Main Propulsion power restoration (scaling a `~16.7`-minute emergency reserve window by $\lambda = 0.20$ to `200.0 s`); replaces Repair Tool beams and inventory clicks with continuous pure-contact manipulation actions; leaves out exterior ocean diving, Leviathan combat, fire extinguisher spray, survival stat bars, and helm piloting. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~12–18 s` wall time per `win` trial, `~8 s` per `lose` or `shortcut` trial on 1 core); live MuJoCo EGL rendering (`MUJOCO_GL=egl`) is used for both model camera observations and offline preview stills/videos (never Blender).
- Robot: wheeled base, gripper, 1 in total (`{"base": "wheeled", "hand": "gripper", "robots": 1}`). Real **Stanford TidyBot** (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, MIT License): native `0.568 m × 0.568 m` holonomic wheeled mobile base (`60 kg` chassis) + **Kinova Gen3 7-DOF** arm (`±105/±52 Nm` joint actuators, `r_max = 0.720 m` at `z = 0.30 m`) + **Robotiq 2F-85** 2-finger parallel gripper (`82.4 mm` open inner silicone-pad gap, `~80–110 N` grip force within datasheet `20–235 N`).
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, emergency reserve clock, flood percentage, hull integrity, score out of `8.0`, breach patch state, depleted cells discharged, charged bays powered, visible breaker angle/fault count, arc alert status, and robot base, 7-DOF Kinova Gen3 arm, and Robotiq 2F-85 `finger_gap_m` proprioception — zero hidden ground-truth coordinates, zero seed, zero patrol timetable).
  - **Reference plans** (`policies/plans.py`): identical to Robot 1 and Robot 2; may read `env.layout` waypoints to demonstrate that every layout is solvable with identical shared skills, not that poses are inferred from pixels.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s`, 7 Kinova Gen3 arm joint position targets (`rad`), and Robotiq 2F-85 tendon actuator command (`0.0` open to `255.0` closed).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `CyclopsAgentInterface`): `observe`, `drive_to`, `grasp_item`, `seat_hull_patch`, `deposit_depleted_cell`, `seat_charged_cell`, `flip_propulsion_breaker`, `wait_seconds`.
- Start and seeds: Identical procedural seed generator and evaluation split to Robot 1 (`tasks/subnautica-cyclops-power-cells`) and Robot 2 (`tasks/subnautica-cyclops-power-cells-ur5e-allegro`):
  - Development & calibration: seeds `0..7` (excluded from `task.json`).
  - Training / tuning pool: seeds `20..99`.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json` so `check_task.py` reports them on their own line).
- Your own policy: Add a function `def my_policy(env): ...` in `policies/plans.py` calling only player-visible observations (`env.render_camera("main_cam" | "wrist_cam")` and `env.game` HUD fields) plus the six shared skill methods or `step_control()`, then test it without modifying `results/trials.csv` via:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/subnautica-cyclops-power-cells-tidybot --try my_policy --seeds 100
  ```
  For external LLM/VLM tool-calling agents, import `CyclopsAgentInterface` / `TOOL_SCHEMAS` from `env/agent.py` or start the built-in stdlib JSON HTTP server (`python -m env.agent --seed 100 --port 8765`).
- What is simplified:
  - The planar holonomic mobile base uses damped slide/hinge joints and cannot tip over or hydroplane in rising deck water.
  - Power cells, hull patch plate, engine bays, and breaker lever are rigid bodies rather than deformable metal or fluid-simulated seawater.
  - One deterministic Sweeping Electrical Arc Emitter patrols the central catwalk (no dynamic fire propagation or exterior ocean creature attacks).
  - Pressure-hull ribs, deep-ocean viewports, floor zone borders, seawater spray plumes, status LEDs, and the arc plasma aura ring are visual-only (`contype="0" conaffinity="0"`).
  - All physical manipulation is 100% pure MuJoCo contact and friction (`left_con >= 1` and `right_con >= 1` across `tb_left_pad` and `tb_right_pad`) — zero weld constraints, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/subnautica-cyclops-power-cells-tidybot/env/requirements.txt
python -S -m unittest discover -s tasks/subnautica-cyclops-power-cells-tidybot/tests -t tasks/subnautica-cyclops-power-cells-tidybot
python skills/game2sim/scripts/scan_layouts.py tasks/subnautica-cyclops-power-cells-tidybot --seeds 0-215
python skills/game2sim/scripts/run_trials.py tasks/subnautica-cyclops-power-cells-tidybot --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/subnautica-cyclops-power-cells-tidybot --try arc_reckless --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/subnautica-cyclops-power-cells-tidybot --try shortcut --off breaker_interlock_enforcement --seeds 100-103
python skills/game2sim/scripts/run_trials.py tasks/subnautica-cyclops-power-cells-tidybot --replay --endings --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/subnautica-cyclops-power-cells-tidybot --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 164.85 | 8 | 100 |
| Losing plan | `lose` | 0/16 | 16 | 80 | 4 | 50 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 162.57 | 8 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 80 | 1 | 12.5 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 164.17 | 8 | 100 |
<!-- /results -->

- Videos & recordings:
  - Robot 3 (Stanford TidyBot — Kinova Gen3 + Robotiq 2F-85): [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v3-subnautica-cyclops-power-cells/win_tidybot.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v3-subnautica-cyclops-power-cells/recordings_tidybot.zip)
  - Robot 2 (UR5e + Wonik Allegro 16-DOF Hand, [`tasks/subnautica-cyclops-power-cells-ur5e-allegro`](../subnautica-cyclops-power-cells-ur5e-allegro/)): [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-subnautica-cyclops-power-cells/win_ur5e_allegro.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v2-subnautica-cyclops-power-cells/recordings_ur5e_allegro.zip)
  - Robot 1 (Franka Emika Panda, [`tasks/subnautica-cyclops-power-cells`](../subnautica-cyclops-power-cells/)): [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-subnautica-cyclops-power-cells/win.mp4) · [Losing trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-subnautica-cyclops-power-cells/lose.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v2-subnautica-cyclops-power-cells/recordings.zip)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay, shortcut rule-off ablation (`breaker_interlock_enforcement`), electrical arc hazard baseline (`arc_reckless`), 216-seed layout invariant scan, and 60 s idle physical stability test.
  - Not tested: playing the winning/losing plans inside the commercial *Subnautica* client, training or evaluating a learned/VLM policy, or deploying onto a physical Stanford TidyBot rover.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.0 h specification, visual QA review, self-audit review, and verification oversight
- What an AI assistant did, and who verified it: Adapted `env/scene.py`, `env/sim.py`, `env/agent.py`, docs, and media renderers from Robot 1 to the Stanford TidyBot (native holonomic mobile base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 parallel gripper) while keeping scene layout, rules, plans, and seeds identical; every asset license/checksum, preview render, unit test, layout scan, self-audit, and trial check was verified programmatically and visually under Junhao Chen's pipeline.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for all 4 measured Stanford TidyBot issues and fixes (unlimited continuous Gen3 joint bounds, compact top-down `Q_HOME`/`Q_CARRY`, centering `tgt_grasp` on `tb_pad1`/`tb_pad2` below `tb_follower`, and aligned vertical descent + straight retraction inside the narrow North Discharge Bin) plus the full 10-question self-audit.
- Help from the core team: None
- Known limits: Reference plans read layout coordinates to verify physical solvability (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *Subnautica* client; real-world robot dynamics (wheel slip in standing water, fluid simulation) are simplified.
