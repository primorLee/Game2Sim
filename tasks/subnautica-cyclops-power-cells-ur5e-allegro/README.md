# Subnautica: Cyclops Engine Room Power Cells, Hull Breach Patch, and Main Propulsion Breaker (UR5e + Wonik Allegro 16-DOF Hand)

A wheeled Alterra **Universal Robots UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand** maintenance rover executes the exact same emergency repair inside a flooding **Subnautica Cyclops** submarine engine room as Robot 1 ([`tasks/subnautica-cyclops-power-cells`](../subnautica-cyclops-power-cells/), wheeled Franka Emika Panda parallel-jaw gripper) before reserve power expires (`200.0 s`) — and before an active bulkhead hull breach floods the compartment to `100%` (`80.0 s`): physically pick up and seat the riveted titanium **Hull Breach Patch Plate** over the leaking bulkhead breach frame (`+1 pt`), pull **2 glowing red-orange Depleted Power Cells** straight up out of the 2 initially blocked North Engine Power-Cell Bays into the **North Hazmat Discharge Bin** (`+1 pt` each = `2 pts`), haul **4 glowing cyan-emerald Charged Power Cells** from the opposite South Supply Rack through the **Turbine-Shielded Coolant Bypass Corridor** (avoiding the sweeping **High-Voltage Electrical Arc Emitter** patrolling the central catwalk) and seat all 4 upright into the 4 cleared North Engine Bays (`+1 pt` each = `4 pts`), and physically pull the **hinged Main Propulsion Breaker Lever** past `50 deg` (`+1 pt`, **`8 pts` target**). Every grasp requires real bilateral 4-finger contact (`thumb_con >= 1` and `finger_con >= 1`, zero welds, zero gluing, zero teleportation). Sealing the leaking hull breach **first** (`win`) halts flooding at `~21%` and restores propulsion cleanly (`8/8 pts`), whereas deferring the hull patch until after swapping all 4 power cells (`lose`) reaches `100%` critical flooding at `80.0 s` (`hull_flood_critical`, `0%` completion).

![Cyclops engine room overview from main_cam (UR5e + Wonik Allegro)](results/preview.png)

![UR5e + Wonik Allegro wrist camera approaching Charged Power Cell carry bail on South Supply Rack](results/wrist.png)

## Task

- Task ID: `subnautica-cyclops-power-cells-ur5e-allegro` (Robot 2 dexterous-hand variant of [`subnautica-cyclops-power-cells`](../subnautica-cyclops-power-cells/); see also Robot 3 Stanford TidyBot variant [`tasks/subnautica-cyclops-power-cells-tidybot`](../subnautica-cyclops-power-cells-tidybot/))
- Proposal: [#170](https://github.com/primorLee/Game2Sim/issues/170)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 Cyclops engine-room scene, UR5e + Wonik Allegro 16-DOF bilateral-contact controller, procedural layout generator & invariant scanner, plans, unit tests, trial verification, and live MuJoCo media rendering
- Others who helped: None
- Ability: Time pressure
- Decision being tested: Triaging the active leaking bulkhead hull breach **first** (`win`, freezing engine-room flooding at `~21%` in `~18 s`) before executing the multi-stage depleted-cell extraction, 4-bay charged-cell swap, and hinged propulsion breaker restoration — instead of deferring the hull patch until after swapping power cells (`lose`, flooding to `100%` at `80.0 s`).
- Kinds of action (excluding grasping and placing): wheeled obstacle-avoidance driving along the turbine-shielded bypass corridor (`drive_to`), hull-breach sealing against active seawater flooding (`seat_hull_patch`), vertical socket extraction from walled engine bays (`depleted_bay_cleared`), upright socket insertion (`seat_charged_cell`), and hinged breaker-lever pulling against mechanical interlock trip-back (`flip_propulsion_breaker`).
- Changes to the rules of the game: Identical to [`tasks/subnautica-cyclops-power-cells/RULES.md`](../subnautica-cyclops-power-cells/RULES.md). Keeps *Subnautica*'s Cyclops hull-breach flooding triage, blocked-socket depleted Power Cell removal, bilateral port/starboard charged Power Cell installation, interior electrical hazard avoidance, and Main Propulsion power restoration (scaling a `~16.7`-minute emergency reserve window by $\lambda = 0.20$ to `200.0 s`); replaces Repair Tool beams and inventory clicks with continuous pure-contact manipulation actions; leaves out exterior ocean diving, Leviathan combat, fire extinguisher spray, survival stat bars, and helm piloting. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~8–12 s` wall time per `win` trial, `~4 s` per `lose` or `shortcut` trial on 1 core); live MuJoCo EGL rendering (`MUJOCO_GL=egl`) is used for both model camera observations and offline preview stills/videos (never Blender).
- Robot: wheeled base, dexterous hand, 1 in total (`{"base": "wheeled", "hand": "dexterous", "robots": 1}`). Real **Universal Robots UR5e** 6-DOF arm (`±150/±28 Nm` joint torques, `r_max = 0.811 m`) + **Wonik Allegro Right** 16-DOF 4-finger dexterous hand (`±0.70 Nm` per finger joint, `203.1 mm` open thumb-to-middle aperture, `google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, `BSD-3-Clause`) mounted on the same `0.50 m × 0.50 m` Alterra submarine maintenance wheeled rover base as Robot 1.
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, emergency reserve clock, flood percentage, hull integrity, score out of `8.0`, breach patch state, depleted cells discharged, charged bays powered, visible breaker angle/fault count, arc alert status, and robot base, 6-DOF UR5e arm, 16-DOF Allegro `hand_q`, and thumb-to-middle `finger_gap_m` proprioception — zero hidden ground-truth coordinates, zero seed, zero patrol timetable).
  - **Reference plans** (`policies/plans.py`): identical to Robot 1; may read `env.layout` waypoints to demonstrate that every layout is solvable with identical shared skills, not that poses are inferred from pixels.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s`, 6 UR5e arm joint position targets (`rad`), and 16 Wonik Allegro finger joint position targets (`rad`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `CyclopsAgentInterface`): `observe`, `drive_to`, `grasp_item`, `seat_hull_patch`, `deposit_depleted_cell`, `seat_charged_cell`, `flip_propulsion_breaker`, `wait_seconds`.
- Start and seeds: Identical procedural seed generator and evaluation split to Robot 1 (`tasks/subnautica-cyclops-power-cells`):
  - Development & calibration: seeds `0..7` (excluded from `task.json`).
  - Training / tuning pool: seeds `20..99`.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json` so `check_task.py` reports them on their own line).
- Your own policy: Add a function `def my_policy(env): ...` in `policies/plans.py` calling only player-visible observations (`env.render_camera("main_cam" | "wrist_cam")` and `env.game` HUD fields) plus the six shared skill methods or `step_control()`, then test it without modifying `results/trials.csv` via:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/subnautica-cyclops-power-cells-ur5e-allegro --try my_policy --seeds 100
  ```
  For external LLM/VLM tool-calling agents, import `CyclopsAgentInterface` / `TOOL_SCHEMAS` from `env/agent.py` or start the built-in stdlib JSON HTTP server (`python -m env.agent --seed 100 --port 8765`).
- What is simplified:
  - The planar wheeled submarine rover uses damped slide/hinge joints and cannot tip over or hydroplane in rising deck water.
  - Power cells, hull patch plate, engine bays, and breaker lever are rigid bodies rather than deformable metal or fluid-simulated seawater.
  - One deterministic Sweeping Electrical Arc Emitter patrols the central catwalk (no dynamic fire propagation or exterior ocean creature attacks).
  - Pressure-hull ribs, deep-ocean viewports, floor zone borders, seawater spray plumes, status LEDs, and the arc plasma aura ring are visual-only (`contype="0" conaffinity="0"`).
  - All physical manipulation is 100% pure MuJoCo contact and friction (`thumb_con >= 1` and `finger_con >= 1`) — zero weld constraints, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/subnautica-cyclops-power-cells-ur5e-allegro/env/requirements.txt
python -S -m unittest discover -s tasks/subnautica-cyclops-power-cells-ur5e-allegro/tests -t tasks/subnautica-cyclops-power-cells-ur5e-allegro
python skills/game2sim/scripts/scan_layouts.py tasks/subnautica-cyclops-power-cells-ur5e-allegro --seeds 0-215
python skills/game2sim/scripts/run_trials.py tasks/subnautica-cyclops-power-cells-ur5e-allegro --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/subnautica-cyclops-power-cells-ur5e-allegro --try arc_reckless --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/subnautica-cyclops-power-cells-ur5e-allegro --try shortcut --off breaker_interlock_enforcement --seeds 100-103
python skills/game2sim/scripts/run_trials.py tasks/subnautica-cyclops-power-cells-ur5e-allegro --replay --endings --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/subnautica-cyclops-power-cells-ur5e-allegro --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 171.4 | 8 | 100 |
| Losing plan | `lose` | 0/16 | 16 | 80 | 3 | 37.5 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 169.18 | 8 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 80 | 1 | 12.5 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 170.74 | 8 | 100 |
<!-- /results -->

- Videos & recordings:
  - Robot 2 (UR5e + Wonik Allegro): [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-subnautica-cyclops-power-cells/win_ur5e_allegro.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v2-subnautica-cyclops-power-cells/recordings_ur5e_allegro.zip)
  - Robot 1 (Franka Emika Panda): [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-subnautica-cyclops-power-cells/win.mp4) · [Losing trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-subnautica-cyclops-power-cells/lose.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v2-subnautica-cyclops-power-cells/recordings.zip)
  - Robot 3 (Stanford TidyBot — Kinova Gen3 7-DOF + Robotiq 2F-85, [`tasks/subnautica-cyclops-power-cells-tidybot`](../subnautica-cyclops-power-cells-tidybot/)): [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v3-subnautica-cyclops-power-cells/win_tidybot.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v3-subnautica-cyclops-power-cells/recordings_tidybot.zip)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay, shortcut rule-off ablation (`breaker_interlock_enforcement`), electrical arc hazard baseline (`arc_reckless`), 216-seed layout invariant scan, and 60 s idle physical stability test.
  - Not tested: playing the winning/losing plans inside the commercial *Subnautica* client, training or evaluating a learned/VLM policy, or deploying onto a physical UR5e + Allegro rover.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.5 h specification, visual QA review, self-audit review, and verification oversight
- What an AI assistant did, and who verified it: Adapted `env/scene.py`, `env/sim.py`, `env/agent.py`, docs, and media renderers from Robot 1 to the Universal Robots UR5e + Wonik Allegro 16-DOF hand while keeping scene layout, rules, plans, and seeds identical; every asset license/checksum, preview render, unit test, layout scan, self-audit, and trial check was verified programmatically and visually under Junhao Chen's pipeline.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for all 5 measured UR5e + Allegro issues and fixes (tucked `Q_CARRY` back-wall clearance, proper `SO(3)` grasp frame, `63°` wrist-up reach, asymmetric right-hand lateral calibration + two-segment vertical descent + `Q_AL_RELEASE`, and `wrist_cam` re-aiming) plus the full 10-question self-audit.
- Help from the core team: None
- Known limits: Reference plans read layout coordinates to verify physical solvability (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *Subnautica* client; real-world robot dynamics (wheel slip in standing water, fluid simulation) are simplified.
