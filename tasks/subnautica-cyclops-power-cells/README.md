# Subnautica: Cyclops Engine Room Power Cells, Hull Breach Patch, and Main Propulsion Breaker

A wheeled Alterra Franka Emika Panda maintenance rover must execute an emergency repair inside a flooding **Subnautica Cyclops** submarine engine room before reserve power expires (`200.0 s`) — and before an active bulkhead hull breach floods the compartment to `100%` (`80.0 s`): physically pick up and seat the riveted titanium **Hull Breach Patch Plate** over the leaking bulkhead breach frame (`+1 pt`), pull **2 glowing red-orange Depleted Power Cells** straight up out of the 2 initially blocked North Engine Power-Cell Bays into the **North Hazmat Discharge Bin** (`+1 pt` each = `2 pts`), haul **4 glowing cyan-emerald Charged Power Cells** from the opposite South Supply Rack through the **Turbine-Shielded Coolant Bypass Corridor** (avoiding the sweeping **High-Voltage Electrical Arc Emitter** patrolling the central catwalk) and seat all 4 upright into the 4 cleared North Engine Bays (`+1 pt` each = `4 pts`), and physically pull the **hinged Main Propulsion Breaker Lever** past `50 deg` (`+1 pt`, **`8 pts` target**). The task tests **Time pressure** and multi-stage physical dependencies under pure MuJoCo 4.2.0 contact physics: sealing the leaking hull breach **first** (`win`) halts flooding at `~19%` and restores propulsion cleanly (`8/8 pts`), whereas deferring the hull patch until after swapping all 4 power cells (`lose`) reaches `100%` critical flooding at `80.0 s` (`hull_flood_critical`, `0%` completion).

![Cyclops engine room overview from main_cam](results/preview.png)

![Panda wrist camera approaching Charged Power Cell carry bail on South Supply Rack](results/wrist.png)

## Task

- Task ID: `subnautica-cyclops-power-cells` (Robot 1 parallel-gripper variant; see Robot 2 dexterous-hand variant [`tasks/subnautica-cyclops-power-cells-ur5e-allegro`](../subnautica-cyclops-power-cells-ur5e-allegro/) and Robot 3 Stanford TidyBot variant [`tasks/subnautica-cyclops-power-cells-tidybot`](../subnautica-cyclops-power-cells-tidybot/))
- Proposal: [#170](https://github.com/primorLee/Game2Sim/issues/170)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 Cyclops engine-room scene & pure-physics robot controller, procedural layout generator & invariant scanner, plans, unit tests, trial verification, and video rendering
- Others who helped: None
- Ability: Time pressure
- Decision being tested: Triaging the active leaking bulkhead hull breach **first** (`win`, freezing engine-room flooding at `~19%` in `~15 s`) before executing the multi-stage depleted-cell extraction, 4-bay charged-cell swap, and hinged propulsion breaker restoration — instead of deferring the hull patch until after swapping power cells (`lose`, flooding to `100%` at `80.0 s`).
- Kinds of action (excluding grasping and placing): wheeled obstacle-avoidance driving along the turbine-shielded bypass corridor (`drive_to`), hull-breach sealing against active seawater flooding (`seat_hull_patch`), vertical socket extraction from walled engine bays (`depleted_bay_cleared`), upright socket insertion (`seat_charged_cell`), and hinged breaker-lever pulling against mechanical interlock trip-back (`flip_propulsion_breaker`).
- Changes to the rules of the game: Keeps *Subnautica*'s Cyclops hull-breach flooding triage, blocked-socket depleted Power Cell removal, bilateral port/starboard charged Power Cell installation, interior electrical hazard avoidance, and Main Propulsion power restoration (scaling a `~16.7`-minute emergency reserve window by $\lambda = 0.20$ to `200.0 s`); replaces Repair Tool beams and inventory clicks with six continuous pure-contact manipulation actions (`drive_to`, `grasp_item`, `seat_hull_patch`, `deposit_depleted_cell`, `seat_charged_cell`, `flip_propulsion_breaker`); leaves out exterior ocean diving, Leviathan combat, fire extinguisher spray, survival stat bars, and helm piloting. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~5.5 s` wall time per `win` trial, `~2.8 s` per `lose` trial, `~5.4 s` per `lose_rule_off` trial, `~2.2 s` per `shortcut` trial on 1 core); EGL GPU rendering used only for offline preview stills and videos.
- Robot: wheeled base, gripper, 1 in total. Real Franka Emika Panda 7-DOF arm and parallel-jaw hand (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, `±87/±12 Nm` joint torques, `±100 N` gripper tendon, `r_max = 0.792 m`, `grip_gap = 0..0.080 m`) mounted on a `0.50 m × 0.50 m` Alterra submarine maintenance wheeled rover base.
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, emergency reserve clock, flood percentage, hull integrity, score out of `8.0`, breach patch state, depleted cells discharged, charged bays powered, visible breaker angle/fault count, arc alert status, and robot base/arm/gripper proprioception — zero hidden ground-truth coordinates, zero seed, zero patrol timetable).
  - **Reference plans** (`policies/plans.py`): may read `env.layout` waypoints to demonstrate that every layout is solvable with identical shared skills, not that poses are inferred from pixels.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s`, 7 Panda arm joint position targets (`rad`), and gripper finger opening (`0.00..0.04 m`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `CyclopsAgentInterface`): `observe`, `drive_to`, `grasp_item`, `seat_hull_patch`, `deposit_depleted_cell`, `seat_charged_cell`, `flip_propulsion_breaker`, `wait_seconds`.
- Start and seeds: Every seed deterministically varies the turbine-shielded bypass corridor side (`Starboard` or `Port`), Armored Engine Turbine Baffle position and length, which 1 Port bay and 1 Starboard bay start blocked by Depleted Power Cells, North engine-bank and Discharge Bin X offsets, South Supply Rack slot permutation, Breaker Console, Repair Rack, and Hull Breach positions, Sweeping Electrical Arc Emitter patrol amplitude/speed/phase/direction, corner coolant tanks, robot start pose, and deep-ocean ambient lighting tint.
  - Development & timer calibration: seeds `0..7` (excluded from `task.json`).
  - Training / tuning pool: seeds `20..99`.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json` so `check_task.py` reports them on their own line).
- Your own policy: Add a function `def my_policy(env): ...` in `policies/plans.py` calling only player-visible observations (`env.render_camera("main_cam" | "wrist_cam")` and `env.game` HUD fields) plus the six shared skill methods (`env.drive_to`, `env.grasp_item`, `env.seat_hull_patch`, `env.deposit_depleted_cell`, `env.seat_charged_cell`, `env.flip_propulsion_breaker`, `env.wait_seconds`) or `step_control()`, then test it without modifying `results/trials.csv` via:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/subnautica-cyclops-power-cells --try my_policy --seeds 100
  ```
  For external LLM/VLM tool-calling agents, import `CyclopsAgentInterface` / `TOOL_SCHEMAS` from `env/agent.py` or start the built-in stdlib JSON HTTP server (`python -m env.agent --seed 100 --port 8765`).
- What is simplified:
  - The planar wheeled submarine rover uses damped slide/hinge joints and cannot tip over or hydroplane in rising deck water.
  - Power cells, hull patch plate, engine bays, and breaker lever are rigid bodies rather than deformable metal or fluid-simulated seawater.
  - One deterministic Sweeping Electrical Arc Emitter patrols the central catwalk (no dynamic fire propagation or exterior ocean creature attacks).
  - Pressure-hull ribs, deep-ocean viewports, floor zone borders, seawater spray plumes, status LEDs, and the arc plasma aura ring are visual-only (`contype="0" conaffinity="0"`).
  - All physical manipulation (pinching 34 mm bails on the titanium hull patch plate, extracting 2 depleted power cells vertically out of walled pockets, carrying upright, seating all 4 charged power cells into cleared bays, pulling the hinged Main Propulsion Breaker lever past `50 deg` against mechanical interlock trip-back) is 100% pure MuJoCo contact and friction — zero weld constraints, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/subnautica-cyclops-power-cells/env/requirements.txt
python -S -m unittest discover -s tasks/subnautica-cyclops-power-cells/tests -t tasks/subnautica-cyclops-power-cells
python skills/game2sim/scripts/scan_layouts.py tasks/subnautica-cyclops-power-cells --seeds 0-215
python skills/game2sim/scripts/run_trials.py tasks/subnautica-cyclops-power-cells --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/subnautica-cyclops-power-cells --try arc_reckless --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/subnautica-cyclops-power-cells --try shortcut --off breaker_interlock_enforcement --seeds 100-103
python skills/game2sim/scripts/run_trials.py tasks/subnautica-cyclops-power-cells --replay --endings --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/subnautica-cyclops-power-cells --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 158.77 | 8 | 100 |
| Losing plan | `lose` | 0/16 | 16 | 80 | 4 | 50 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 156.55 | 8 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 80 | 1 | 12.5 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 158.1 | 8 | 100 |
<!-- /results -->

- Videos & recordings:
  - Robot 1 (Franka Emika Panda): [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-subnautica-cyclops-power-cells/win.mp4) · [Losing trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-subnautica-cyclops-power-cells/lose.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v2-subnautica-cyclops-power-cells/recordings.zip)
  - Robot 2 (UR5e + Wonik Allegro 16-DOF Hand, [`tasks/subnautica-cyclops-power-cells-ur5e-allegro`](../subnautica-cyclops-power-cells-ur5e-allegro/)): [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-subnautica-cyclops-power-cells/win_ur5e_allegro.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v2-subnautica-cyclops-power-cells/recordings_ur5e_allegro.zip)
  - Robot 3 (Stanford TidyBot — Kinova Gen3 7-DOF + Robotiq 2F-85, [`tasks/subnautica-cyclops-power-cells-tidybot`](../subnautica-cyclops-power-cells-tidybot/)): [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v3-subnautica-cyclops-power-cells/win_tidybot.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v3-subnautica-cyclops-power-cells/recordings_tidybot.zip)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay, shortcut rule-off ablation (`breaker_interlock_enforcement`), electrical arc hazard baseline (`arc_reckless`), 216-seed layout invariant scan, and 60 s idle physical stability test.
  - Not tested: playing the winning/losing plans inside the commercial *Subnautica* client, training or evaluating a learned/VLM policy, or deploying onto a physical Franka Panda rover.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.0 h specification, visual QA review, and verification oversight
- What an AI assistant did, and who verified it: Implemented rules, physical detectors, procedural Cyclops engine-room layout generator, MuJoCo 4.2.0 scene & pure-physics controller, plans, unit tests, visual polish, and media scripts; every rule, asset license/checksum, preview render, unit test, layout scan, and trial check was verified programmatically and visually by Junhao Chen's automated pipeline.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for all 4 measured issues and fixes (constant `blocked_bays` summary column, sweeping arc ray grazing baffle corners, `BreakerPullMonitor` fast re-arm reset, and point-light attenuation / visual polish of bulkheads, power cells, and arc coil).
- Help from the core team: None
- Known limits: Reference plans read layout coordinates to verify physical solvability (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *Subnautica* client; real-world robot dynamics (wheel slip in standing water, fluid simulation) are simplified.
