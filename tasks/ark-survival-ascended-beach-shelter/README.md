# ARK: Survival Ascended: Gather Timber & Build a Beach Shelter While a Dinosaur Roams

A mobile Franka Emika Panda manipulator must gather **four driftwood timber/thatch wall beams (`+100 XP` each)** and **one woven thatch door panel (`+150 XP`)** from the North coastal rack, seat each component cleanly upright into its matching recessed South beach-camp foundation slot, and physically swing the hinged wooden doorway security bar latch past `45 deg` (`+250 XP` completion bonus, `800 XP` total) before the island dusk clock reaches nightfall (`Day 1 21:00`). A roaming **Territorial Raptor** patrols the shortest central sandy beach corridor, aggroing and physically attacking any survivor spotted unobstructed in its hunting lane. The task tests **Awareness of others** under pure contact physics: routing behind the volcanic **Coastal Basalt Rock Ridge** along the screened **Coastal Boulder Ridge Bypass Trail** (`win`) frames and latches the entire shelter safely (`800/800 XP`), whereas cutting greedily across the central beach corridor (`lose`) triggers an immediate predator attack (`dinosaur_attack`).

![Tropical beach clearing overview from main_cam](results/preview.png)

![Panda wrist camera approaching a driftwood timber wall beam](results/wrist.png)

## Task

- Task ID: `ark-survival-ascended-beach-shelter`
- Proposal: [#154](https://github.com/primorLee/Game2Sim/issues/154)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 tropical beach-shelter scene & pure-physics robot controller, procedural layout generator & invariant scanner, plans, unit tests, trial verification, and video rendering
- Others who helped: None
- Ability: Awareness of others
- Decision being tested: Respecting the roaming Territorial Raptor by routing behind the solid Volcanic Basalt Rock Ridge along the Coastal Boulder Ridge Bypass Trail and observing patrol clearance windows (`win`) instead of cutting greedily across the shorter direct central sandy beach corridor (`lose`).
- Changes to the rules of the game: Keeps the early-game *ARK: Survival Ascended* beach shelter build loop (4 wall beams + 1 woven thatch door + barred doorway latch = `800 XP`), patrolling coastal Raptor aggro/attack threat, and 3-hour evening dusk timer (`18:00` to `21:00` at 1× ARK day-cycle pace = `180.0 s`, $\lambda = 1.00$); replaces button presses with continuous MuJoCo contact manipulation (`grasp_material`, `seat_panel`, `throw_shelter_latch`, `drive_to`); leaves out resource harvesting, inventory/engram menus, hunger/thirst meters, dinosaur taming, and weapon combat. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~4.8 s` wall time per `win` trial, `~0.4 s` per `lose` trial, `~3.8 s` per `lose_rule_off` trial on 1 core); EGL GPU rendering used only for offline preview stills and videos.
- Robot: wheeled base, gripper, 1 in total. Real Franka Emika Panda 7-DOF arm and parallel-jaw hand (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, `±87/±12 Nm` joint torques, `±100 N` gripper tendon, `r_max = 0.792 m`, `grip_gap = 0..0.080 m`) mounted on a `0.50 m × 0.50 m` expedition wheeled beach rover base (matches `catalog.csv` for `ark-survival-ascended`: `wheeled`, `gripper`, `1`).
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, island dusk clock, remaining time, current building XP out of `800.0`, panels seated out of `5`, visible doorway latch state, visible Raptor aggro warning, and robot base/arm/gripper proprioception — zero hidden ground-truth poses, zero seed, zero dinosaur patrol timetable).
  - **Reference plans** (`policies/plans.py`): may read `env.layout` waypoints to demonstrate that every layout is solvable with identical shared skills, not that poses are inferred from pixels.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s`, 7 Panda arm joint position targets (`rad`), and gripper finger opening (`0.00..0.04 m`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `BeachShelterAgentInterface`): `observe`, `drive_to`, `grasp_material`, `seat_panel`, `throw_shelter_latch`, `wait_seconds`.
- Start and seeds: Every seed deterministically varies the bypass side (`East` or `West`), Volcanic Basalt Rock Ridge position and length, South beach-camp shelter foundation X offset, North driftwood rack X offset, slot permutation of the 4 timber wall beams and woven thatch door panel, Territorial Raptor patrol centerline/amplitude/speed/phase/direction, decorative coastal boulders, robot start pose, and tropical sun azimuth/tint.
  - Development & timer calibration: seeds `0..7` (excluded from `task.json`).
  - Training / tuning pool: seeds `20..99`.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json` so `check_task.py` reports them on their own line).
- Your own policy: Add a function `def my_policy(env): ...` in `policies/plans.py` calling only player-visible observations (`env.render_camera("main_cam" | "wrist_cam")` and `env.game` HUD fields) plus the shared skill methods (`env.drive_to`, `env.grasp_material`, `env.seat_panel`, `env.throw_shelter_latch`, `env.wait_seconds`) or `step_control()`, then test it without modifying `results/trials.csv` via:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/ark-survival-ascended-beach-shelter --try my_policy --seeds 100
  ```
  For external LLM/VLM tool-calling agents, import `BeachShelterAgentInterface` / `TOOL_SCHEMAS` from `env/agent.py` or run the built-in stdlib JSON HTTP server (`python -m env.agent --seed 100 --port 8765`).
- What is simplified:
  - The planar expedition rover base uses damped slide/hinge joints and cannot sink into sand or tip over.
  - Driftwood wall beams, woven thatch door panel, and shelter posts are rigid bodies rather than splintering/deformable timber.
  - One deterministic roaming Territorial Raptor guards the central beach corridor (no packs, combat weapons, or taming).
  - Decorative ocean surf, sea stacks, coconut palms, shelter roof pergola, floor corridor stripes, camp signal lantern, and Raptor aggro ring are visual-only (`contype="0" conaffinity="0"`).
  - All manipulation (grasping wall beams and the thatch door panel by parallel-jaw friction, carrying upright, seating into recessed foundation slots, and swinging the hinged wooden doorway security bar latch) is 100% pure MuJoCo contact and friction — zero weld constraints, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/ark-survival-ascended-beach-shelter/env/requirements.txt
python -S -m unittest discover -s tasks/ark-survival-ascended-beach-shelter/tests -t tasks/ark-survival-ascended-beach-shelter
python skills/game2sim/scripts/scan_layouts.py tasks/ark-survival-ascended-beach-shelter --seeds 0-159
python skills/game2sim/scripts/run_trials.py tasks/ark-survival-ascended-beach-shelter --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/ark-survival-ascended-beach-shelter --try shortcut --off shelter_latch_enforcement --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/ark-survival-ascended-beach-shelter --replay --endings --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/ark-survival-ascended-beach-shelter --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 164.88 | 800 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 12.87 | 0 | 0 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 133 | 800 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 180 | 550 | 68.75 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 164.52 | 800 | 100 |
<!-- /results -->

- Videos: [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/ark-survival-ascended-beach-shelter-v1/win.mp4) · [Losing trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/ark-survival-ascended-beach-shelter-v1/lose.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/ark-survival-ascended-beach-shelter-v1/recordings.zip)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay, shortcut rule-off ablation (`shelter_latch_enforcement`), 160-seed layout invariant scan, and 60 s idle physical stability test.
  - Not tested: playing the winning/losing plans inside the commercial *ARK: Survival Ascended* client, training or evaluating a learned/VLM policy, or deploying onto a physical Franka Panda rover.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.0 h specification, visual QA review, and verification oversight
- What an AI assistant did, and who verified it: Implemented rules, physical detectors, procedural tropical beach-shelter layout generator, MuJoCo 4.2.0 scene & pure-physics controller, plans, unit tests, visual polish, and media scripts; every rule, asset license/checksum, preview render, unit test, layout scan, and trial check was verified programmatically and visually by Junhao Chen's automated pipeline.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for all 4 measured issues and fixes (shelter AABB stand-pose clearance in the 160-seed scan, rover cruise speed calibration for comfortable dusk headroom, public-agent instruction substring test refinement, and visual polish of coastal dunes, coconut palm fronds, and doorway latch visibility).
- Help from the core team: None
- Known limits: Reference plans read layout coordinates to verify physical solvability (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *ARK: Survival Ascended* client; real-world robot dynamics (sand wheel slip, deformable timber/thatch) are simplified.
