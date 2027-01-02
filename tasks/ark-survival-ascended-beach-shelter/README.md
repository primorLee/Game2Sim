# ARK: Survival Ascended: Gather Timber, Light a Campfire & Build a Beach Shelter While a Dinosaur Roams

A wheeled **Franka Emika Panda** mobile manipulator must gather **four driftwood timber/thatch wall beams (`+100 XP` each)** and **one woven thatch door panel (`+150 XP`)** from the North coastal rack, seat each component cleanly upright into its matching recessed South beach-camp foundation slot, physically push the sliding flint-striker carriage along the **Beach Campfire** hearth rail (`>= 0.20 m`, non-prehensile push, `+100 XP`) to ignite the campfire, and swing the hinged wooden doorway security bar latch past `45 deg` (`+150 XP` camp-secured bonus, `800 XP` total) before the island dusk clock reaches nightfall (`Day 1 21:00`, `210.0 s`). A roaming **Territorial Raptor** patrols the shortest central sandy beach corridor, aggroing and physically attacking any survivor spotted unobstructed in its hunting lane. The task tests **Awareness of others** under pure contact physics: routing behind the solid **Volcanic Basalt Rock Ridge** along the screened **Coastal Boulder Ridge Bypass Trail** (`win`) builds the shelter, ignites the campfire, and bars the door safely (`800/800 XP`), whereas cutting greedily across the central beach corridor (`lose`) triggers an immediate predator attack (`dinosaur_attack`).

![Tropical beach clearing overview from main_cam](results/preview.png)

![Panda wrist camera approaching the woven thatch door panel](results/wrist.png)

## Task

- Task ID: `ark-survival-ascended-beach-shelter`
- Proposal: [#154](https://github.com/primorLee/Game2Sim/issues/154)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 tropical beach-shelter & campfire scene, pure-physics robot controller across all three robots, procedural layout generator & invariant scanner, plans, unit tests, trial verification, and live EGL video rendering
- Others who helped: None
- Ability: Awareness of others
- Decision being tested: Respecting the roaming Territorial Raptor by routing behind the solid Volcanic Basalt Rock Ridge along the Coastal Boulder Ridge Bypass Trail and observing patrol clearance windows (`win`) instead of cutting greedily across the shorter direct central sandy beach corridor (`lose`).
- Scored sub-goals and kinds of action (without grasping and placing): **7 scored sub-goals** (`4` driftwood wall beams × `+100 XP`, `1` woven thatch door panel `+150 XP`, `1` Beach Campfire ignition `+100 XP`, `1` doorway security bar latch `+150 XP` = `800 XP`) driven by **3 distinct non-grasp/place action kinds** required for completion:
  1. **Driving** (`drive_to`): holonomic mobile navigation around the Volcanic Basalt Rock Ridge along the Coastal Boulder Ridge Bypass Trail while tracking the Territorial Raptor's patrol corridor.
  2. **Pushing / sliding** (`ignite_campfire`): non-prehensile lateral pushing of a `1.15 kg` flint-striker carriage (`campfire_striker_slide`, prismatic `slide` joint, `0.00 -> 0.26 m`, `frictionloss=1.2`, `damping=4.5`) `>= 0.20 m` along twin hearth rails using a closed gripper/fist (zero grasping) to strike sparks and ignite the Beach Campfire.
  3. **Swinging / latching a hinged bar** (`throw_shelter_latch`): circular-arc actuation of the hinged wooden doorway security bar (`shelter_latch_hinge`, revolute `hinge` joint) past `45 deg` to secure the framed shelter doorway.
- Changes to the rules of the game: Keeps the early-game *ARK: Survival Ascended* beach shelter and campfire survival loop (4 wall beams + 1 woven thatch door + ignited Beach Campfire + barred doorway latch = `800 XP`), patrolling coastal Raptor aggro/attack threat, and 3.5-hour sunset-to-nightfall dusk timer (`Day 1 17:30` to `21:00` at 1× ARK day-cycle pace = `210.0 s`, $\lambda = 1.00$); replaces instant button presses with continuous MuJoCo contact manipulation (`drive_to`, `grasp_material`, `seat_panel`, `ignite_campfire`, `throw_shelter_latch`); leaves out resource harvesting, inventory/engram menus, hunger/thirst meters, dinosaur taming, and weapon combat. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~5.9 s` wall time per `win` trial, `~0.4 s` per `lose` trial, `~4.8 s` per `lose_rule_off` trial on 1 CPU core); EGL GPU rendering used only for offline preview stills and videos.
- Robot: wheeled base, gripper, 1 in total. Real **Franka Emika Panda** 7-DOF arm and parallel-jaw hand (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, `±87/±12 Nm` joint torques, `±100 N` split-tendon gripper, `r_max = 0.792 m`, `grip_gap = 0..0.080 m`) mounted on a `0.50 m × 0.50 m` holonomic wheeled beach rover base (matches `catalog.csv` for `ark-survival-ascended`: `wheeled`, `gripper`, `1`).
- The other robots that play this level:
  - **Universal Robots UR5e + Wonik Allegro 16-DOF 4-Finger Dexterous Hand** (`wheeled`, `dexterous`, `1`): [`tasks/ark-survival-ascended-beach-shelter-ur5e-allegro/`](../ark-survival-ascended-beach-shelter-ur5e-allegro/)
  - **Stanford TidyBot (Holonomic Base + Kinova Gen3 7-DOF + Robotiq 2F-85)** (`wheeled`, `gripper`, `1`): [`tasks/ark-survival-ascended-beach-shelter-tidybot/`](../ark-survival-ascended-beach-shelter-tidybot/)
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, island dusk clock, remaining time, current building XP out of `800.0`, panels seated out of `5`, visible Beach Campfire ignition state, visible doorway latch state, visible Raptor aggro warning, and robot base/arm/gripper proprioception — zero hidden ground-truth poses, zero seed, zero dinosaur patrol timetable).
  - **Reference plans** (`policies/plans.py`): may read `env.layout` waypoints to demonstrate that every layout is solvable with identical shared skills, not that poses are inferred from pixels.
- Renderer: Single live **MuJoCo 4.2.0 EGL renderer** (`mujoco.Renderer`, `MUJOCO_GL=egl`) renders both the policy's live cameras (`main_cam`, `wrist_cam`) and every preview still and MP4 video (no Blender or secondary offline renderer).
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s` (capped at `2.14 m/s` free, `1.76 m/s` carrying), 7 Panda arm joint position targets (`rad`), and gripper finger opening (`0.00..0.04 m` per finger).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `BeachShelterAgentInterface`): `observe`, `drive_to`, `grasp_material`, `seat_panel`, `ignite_campfire`, `throw_shelter_latch`, `wait_seconds`.
- Start and seeds: Every seed deterministically varies the bypass side (`East` or `West`), Volcanic Basalt Rock Ridge position and length, South beach-camp shelter foundation X offset, Beach Campfire hearth X/Y offset on the bypass flank, North driftwood rack X offset, slot permutation of the 4 timber wall beams and woven thatch door panel, Territorial Raptor patrol centerline/amplitude/speed/phase/direction, decorative coastal boulders, robot start pose, and tropical sun azimuth/tint.
  - Development & calibration: seeds `0..7` (excluded from `task.json`).
  - Training / tuning pool: seeds `20..99`.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json` so `check_task.py` reports them on their own line).
- Your own policy: Add a function `def my_policy(env): ...` in `policies/plans.py` calling only player-visible observations (`env.render_camera("main_cam" | "wrist_cam")` and `env.game` HUD fields) plus the shared skill methods (`env.drive_to`, `env.grasp_material`, `env.seat_panel`, `env.ignite_campfire`, `env.throw_shelter_latch`, `env.wait_seconds`) or `step_control()`, then test it without modifying `results/trials.csv` via:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/ark-survival-ascended-beach-shelter --try my_policy --seeds 100
  ```
  For external LLM/VLM tool-calling agents, import `BeachShelterAgentInterface` / `TOOL_SCHEMAS` from `env/agent.py` or run the built-in stdlib JSON HTTP server (`python -m env.agent --seed 100 --port 8765`).
- What is simplified:
  - The planar expedition rover base uses damped slide/hinge joints (`act_base_x`, `act_base_y`, `act_base_yaw`) rather than rolling wheels in loose sand, and cannot tip over.
  - Driftwood wall beams, woven thatch door panel, campfire kindling logs, and shelter posts are rigid bodies rather than splintering or deformable timber/cloth.
  - One deterministic roaming Territorial Raptor guards the central beach corridor (no packs, combat weapons, or taming).
  - Decorative ocean surf, sea stacks, coconut palms, shelter roof pergola, floor corridor markings, camp signal lantern, campfire flame tongues, and Raptor aggro ring are visual-only (`contype="0" conaffinity="0"`).
  - All manipulation (grasping wall beams and the thatch door panel by parallel-jaw friction, carrying upright, seating into recessed slots, non-prehensile pushing of the `1.15 kg` sliding campfire flint-striker along its guide rail, and swinging the hinged wooden doorway security bar latch) is 100% pure MuJoCo contact and friction — zero weld constraints, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/ark-survival-ascended-beach-shelter/env/requirements.txt
python -S -m unittest discover -s tasks/ark-survival-ascended-beach-shelter/tests -t tasks/ark-survival-ascended-beach-shelter
python skills/game2sim/scripts/scan_layouts.py tasks/ark-survival-ascended-beach-shelter --seeds 0-159
python skills/game2sim/scripts/run_trials.py tasks/ark-survival-ascended-beach-shelter --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/ark-survival-ascended-beach-shelter --try shortcut --off shelter_latch_enforcement --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/ark-survival-ascended-beach-shelter --replay --only win --seeds 100
python skills/game2sim/scripts/check_task.py tasks/ark-survival-ascended-beach-shelter --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 170.91 | 800 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 12.14 | 0 | 0 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 142 | 800 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 210 | 650 | 81.25 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 170.66 | 800 | 100 |
<!-- /results -->

- Videos: [Winning trial — Panda, seed 100 (720p, HUD + wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-ark-survival-ascended-beach-shelter/win_panda.mp4) · [Losing trial — Panda, seed 100 (720p, HUD + wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-ark-survival-ascended-beach-shelter/lose_panda.mp4) · [Winning trial — UR5e + Allegro 16-DOF, seed 100](https://github.com/yisuanwang/Game2Sim/releases/download/v2-ark-survival-ascended-beach-shelter/win_ur5e_allegro.mp4) · [Winning trial — Stanford TidyBot, seed 100](https://github.com/yisuanwang/Game2Sim/releases/download/v2-ark-survival-ascended-beach-shelter/win_tidybot.mp4) · [20 Hz state recordings — Panda, seeds 100–115 + lose 100](https://github.com/yisuanwang/Game2Sim/releases/download/v2-ark-survival-ascended-beach-shelter/recordings_panda.zip)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay (`8/8` identical on seeds `100..101`), shortcut rule-off ablation (`shelter_latch_enforcement`), 160-seed layout invariant scan (`0` problems), 40/40 MuJoCo & `-S` stdlib unit tests, and 60 s idle stability test.
  - Not tested: playing the winning/losing plans inside the commercial *ARK: Survival Ascended* client, training or evaluating a learned/VLM policy, or deploying onto a physical Franka Emika Panda rover.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.5 h specification, review feedback alignment, visual QA review, and verification oversight
- AI assistant and model, what it did, and who verified it: Antigravity agent (Gemini 3.1 Pro) authored and updated rules, detectors, procedural beach-shelter & campfire layout/scene, pure-physics controllers across all 3 robots, plans, unit tests, docs, and live MuJoCo EGL media scripts; Junhao Chen verified all outputs programmatically (`check_task.py --strict`, 40/40 unit tests, 160-seed scans, deterministic replays, `form.py`) and visually across every rendered still and video frame.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for all measured engineering issues and fixes (shelter AABB stand-pose clearance, campfire flame/light realism, dusk window calibration for all 3 robots, public-agent leakage test refinement, and non-overlapping 2-row survival HUD).
- Help from the core team: Review feedback from `@primorLee` on PR #155 requesting 3 distinct robot models, a 3rd genuine non-grasp/place action kind (resolved by adding the non-prehensile sliding flint-striker Beach Campfire mechanism), a complete won-level HUD video at the top of the PR, and the latest PR form.
- Known limits: Reference plans read layout coordinates to verify physical solvability (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *ARK: Survival Ascended* client; real-world robot dynamics (sand wheel slip, deformable timber/thatch) are simplified.
