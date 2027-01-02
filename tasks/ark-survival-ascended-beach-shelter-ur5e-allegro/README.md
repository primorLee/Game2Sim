# ARK: Survival Ascended: Gather Timber, Light a Campfire & Build a Beach Shelter While a Dinosaur Roams (UR5e + Allegro 16-DOF)

A wheeled **Universal Robots UR5e** 6-DOF arm equipped with a **Wonik Allegro 16-DOF 4-Finger Dexterous Right Hand** must gather **four driftwood timber/thatch wall beams (`+100 XP` each)** and **one woven thatch door panel (`+150 XP`)** from the North coastal rack, seat each component cleanly upright into its matching recessed South beach-camp foundation slot, physically push the sliding flint-striker carriage along the **Beach Campfire** hearth rail (`>= 0.20 m`, non-prehensile closed-fist push, `+100 XP`) to ignite the campfire, and swing the hinged wooden doorway security bar latch past `45 deg` (`+150 XP` camp-secured bonus, `800 XP` total) before the island dusk clock reaches nightfall (`Day 1 21:00`, `210.0 s`). A roaming **Territorial Raptor** patrols the shortest central sandy beach corridor, aggroing and physically attacking any survivor spotted unobstructed in its hunting lane. This folder shares the **exact same beach clearing, campfire hearth, rules, scoring, seeds, and strategic Awareness-of-Others decision** as the Franka Panda and Stanford TidyBot variants, swapping only the robot body, 6-DOF IK, and 4-finger dexterous thumb-opposition contact grasp (`thumb_con >= 1` and `finger_con >= 1`, zero welds).

![Tropical beach clearing overview from main_cam (UR5e + Allegro)](results/preview.png)

![UR5e + Allegro wrist camera approaching the woven thatch door panel](results/wrist.png)

## Task

- Task ID: `ark-survival-ascended-beach-shelter-ur5e-allegro`
- Proposal: [#154](https://github.com/primorLee/Game2Sim/issues/154)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 tropical beach-shelter & campfire scene, UR5e + Allegro 16-DOF dexterous contact controller, procedural layout generator & invariant scanner, plans, unit tests, trial verification, and live EGL video rendering
- Others who helped: None
- Ability: Awareness of others
- Decision being tested: Respecting the roaming Territorial Raptor by routing behind the solid Volcanic Basalt Rock Ridge along the Coastal Boulder Ridge Bypass Trail and observing patrol clearance windows (`win`) instead of cutting greedily across the shorter direct central sandy beach corridor (`lose`).
- Scored sub-goals and kinds of action (without grasping and placing): **7 scored sub-goals** (`4` driftwood wall beams × `+100 XP`, `1` woven thatch door panel `+150 XP`, `1` Beach Campfire ignition `+100 XP`, `1` doorway security bar latch `+150 XP` = `800 XP`) driven by **3 distinct non-grasp/place action kinds** required for completion:
  1. **Driving** (`drive_to`): holonomic mobile navigation around the Volcanic Basalt Rock Ridge along the Coastal Boulder Ridge Bypass Trail while tracking the Territorial Raptor's patrol corridor.
  2. **Pushing / sliding** (`ignite_campfire`): non-prehensile lateral pushing of a `1.15 kg` flint-striker carriage (`campfire_striker_slide`, prismatic `slide` joint, `0.00 -> 0.26 m`, `frictionloss=1.2`, `damping=4.5`) `>= 0.20 m` along twin hearth rails using the closed Allegro hand (zero grasping) to strike sparks and ignite the Beach Campfire.
  3. **Swinging / latching a hinged bar** (`throw_shelter_latch`): circular-arc actuation of the hinged wooden doorway security bar (`shelter_latch_hinge`, revolute `hinge` joint) past `45 deg` to secure the framed shelter doorway.
- Changes to the rules of the game: Identical to [`ark-survival-ascended-beach-shelter`](../ark-survival-ascended-beach-shelter/RULES.md) — keeps the early-game *ARK: Survival Ascended* beach shelter and campfire survival loop (`800 XP`), patrolling coastal Raptor aggro/attack threat, and `210.0 s` dusk clock ($\lambda = 1.00$); replaces instant button presses with continuous MuJoCo contact manipulation across 3 distinct robot models. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~6.9 s` wall time per `win` trial, `~0.5 s` per `lose` trial, `~5.6 s` per `lose_rule_off` trial on 1 CPU core); EGL GPU rendering used only for offline preview stills and videos.
- Robot: wheeled base, dexterous hand, 1 in total. Real **Universal Robots UR5e** 6-DOF industrial arm (`google-deepmind/mujoco_menagerie`, BSD-3-Clause) fitted with a real **Wonik Robotics Allegro Right Hand** (16-DOF 4-finger anthropomorphic dexterous hand, `google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, BSD-3-Clause) mounted on a `0.50 m × 0.50 m` holonomic wheeled beach rover base. Uses a `dexterous` hand (whereas `catalog.csv` specifies `gripper` as minimum) to test cross-embodiment transfer from 2-jaw parallel grippers to 16-DOF multi-fingered thumb-opposition power wraps on the exact same physical beach shelter and campfire scene.
- The other robots that play this level:
  - **Wheeled Franka Emika Panda (7-DOF + Parallel-Jaw Gripper)** (`wheeled`, `gripper`, `1`): [`tasks/ark-survival-ascended-beach-shelter/`](../ark-survival-ascended-beach-shelter/)
  - **Stanford TidyBot (Holonomic Base + Kinova Gen3 7-DOF + Robotiq 2F-85)** (`wheeled`, `gripper`, `1`): [`tasks/ark-survival-ascended-beach-shelter-tidybot/`](../ark-survival-ascended-beach-shelter-tidybot/)
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, island dusk clock, remaining time, current building XP out of `800.0`, panels seated out of `5`, visible Beach Campfire ignition state, visible doorway latch state, visible Raptor aggro warning, and robot base/6-DOF-arm/Allegro proprioception — zero hidden ground-truth poses, zero seed, zero dinosaur patrol timetable).
  - **Reference plans** (`policies/plans.py`): may read `env.layout` waypoints to demonstrate that every layout is solvable with identical shared skills, not that poses are inferred from pixels.
- Renderer: Single live **MuJoCo 4.2.0 EGL renderer** (`mujoco.Renderer`, `MUJOCO_GL=egl`) renders both the policy's live cameras (`main_cam`, `wrist_cam`) and every preview still and MP4 video (no Blender or secondary offline renderer).
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s` (capped at `2.45 m/s` free, `1.98 m/s` carrying), 6 UR5e arm joint position targets (`rad`), and 16 Allegro finger joint targets (`rad`, driven via synchronized thumb-opposition power-wrap / open / fist synergy in `step_control`, or independently at the MuJoCo actuator level).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `BeachShelterAgentInterface`): `observe`, `drive_to`, `grasp_material`, `seat_panel`, `ignite_campfire`, `throw_shelter_latch`, `wait_seconds`.
- Start and seeds: Identical deterministic seed generator to `ark-survival-ascended-beach-shelter` across development (`0..7`), training (`20..99`), declared evaluation (`100..115`, `64` trials across 4 conditions), and held-out unseen evaluation (`200..215`, `16` `win` trials).
- Your own policy: Add a function `def my_policy(env): ...` in `policies/plans.py` calling only player-visible observations (`env.render_camera("main_cam" | "wrist_cam")` and `env.game` HUD fields) plus the shared skill methods or `step_control()`, then test via:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/ark-survival-ascended-beach-shelter-ur5e-allegro --try my_policy --seeds 100
  ```
  For external LLM/VLM tool-calling agents, import `BeachShelterAgentInterface` / `TOOL_SCHEMAS` from `env/agent.py` or run `python -m env.agent --seed 100 --port 8765`.
- What is simplified:
  - The planar expedition rover base uses damped slide/hinge joints rather than rolling wheels in loose sand, and cannot tip over.
  - Driftwood wall beams, woven thatch door panel, campfire logs, and shelter posts are rigid bodies rather than splintering/deformable materials.
  - One deterministic roaming Territorial Raptor guards the central beach corridor (no packs, combat weapons, or taming).
  - Decorative ocean surf, sea stacks, coconut palms, shelter roof pergola, floor markings, signal lantern, flame tongues, and Raptor aggro ring are visual-only (`contype="0" conaffinity="0"`).
  - All manipulation (4-finger thumb-opposition bilateral wrap grasping of beams and the door panel, carrying upright, seating into recessed slots, non-prehensile closed-fist pushing of the `1.15 kg` sliding campfire flint-striker, and swinging the hinged wooden doorway latch) is 100% pure MuJoCo contact and friction — zero weld constraints, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/ark-survival-ascended-beach-shelter-ur5e-allegro/env/requirements.txt
python -S -m unittest discover -s tasks/ark-survival-ascended-beach-shelter-ur5e-allegro/tests -t tasks/ark-survival-ascended-beach-shelter-ur5e-allegro
python skills/game2sim/scripts/scan_layouts.py tasks/ark-survival-ascended-beach-shelter-ur5e-allegro --seeds 0-159
python skills/game2sim/scripts/run_trials.py tasks/ark-survival-ascended-beach-shelter-ur5e-allegro --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/ark-survival-ascended-beach-shelter-ur5e-allegro --try shortcut --off shelter_latch_enforcement --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/ark-survival-ascended-beach-shelter-ur5e-allegro --replay --only win --seeds 100
python skills/game2sim/scripts/check_task.py tasks/ark-survival-ascended-beach-shelter-ur5e-allegro --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 176.69 | 800 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 12.23 | 0 | 0 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 143.4 | 800 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 210 | 650 | 81.25 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 176.42 | 800 | 100 |
<!-- /results -->

- Videos: [Winning trial — UR5e + Allegro 16-DOF, seed 100 (720p, HUD + wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-ark-survival-ascended-beach-shelter/win_ur5e_allegro.mp4) · [Winning trial — Panda, seed 100](https://github.com/yisuanwang/Game2Sim/releases/download/v2-ark-survival-ascended-beach-shelter/win_panda.mp4) · [Losing trial — Panda, seed 100](https://github.com/yisuanwang/Game2Sim/releases/download/v2-ark-survival-ascended-beach-shelter/lose_panda.mp4) · [Winning trial — Stanford TidyBot, seed 100](https://github.com/yisuanwang/Game2Sim/releases/download/v2-ark-survival-ascended-beach-shelter/win_tidybot.mp4) · [20 Hz state recordings — UR5e + Allegro, seeds 100–115 + lose 100](https://github.com/yisuanwang/Game2Sim/releases/download/v2-ark-survival-ascended-beach-shelter/recordings_ur5e_allegro.zip)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay (`8/8` identical on seeds `100..101`), shortcut rule-off ablation (`shelter_latch_enforcement`), 160-seed layout invariant scan (`0` problems), 40/40 MuJoCo & `-S` stdlib unit tests, and 60 s idle stability test.
  - Not tested: playing the winning/losing plans inside the commercial *ARK: Survival Ascended* client, training or evaluating a learned/VLM policy, or deploying onto a physical UR5e + Allegro rover.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.5 h specification, review feedback alignment, visual QA review, and verification oversight
- AI assistant and model, what it did, and who verified it: Antigravity agent (Gemini 3.1 Pro) integrated the UR5e + Allegro 16-DOF hand into the shared beach-shelter & campfire environment, wrote the 6-DOF IK + 4-finger thumb-opposition wrap grasp + closed-fist campfire push controller, unit tests, docs, and live EGL renders; Junhao Chen verified all outputs programmatically (`check_task.py --strict`, 40/40 unit tests, deterministic replays) and visually across every rendered still and video frame.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for all measured UR5e + Allegro engineering issues and fixes (Allegro fingertip release hook clearance, `wrist_cam` downward pitch alignment, closed-fist non-prehensile campfire push pose, and dusk window calibration).
- Help from the core team: Review feedback from `@primorLee` on PR #155 requesting 3 distinct robot models, a 3rd genuine non-grasp/place action kind, a complete won-level HUD video at the top of the PR, and the latest PR form.
- Known limits: Reference plans read layout coordinates to verify physical solvability (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *ARK: Survival Ascended* client; real-world robot dynamics (sand wheel slip, deformable timber/thatch) are simplified.
