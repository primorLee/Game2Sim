# Phasmophobia: Two-room evidence audit

Move a thermometer between two rooms, choose which to instrument, carry and place three real investigation devices, retreat to the hall, identify a ghost by the acquired journal readings, and physically press the corresponding journal selection button. The candidate ghost and active room vary by seed. Playing the wrong room using the same control skills produces no complete evidence.

## Task

- Task ID: `phasmophobia-two-room-evidence-audit`
- Proposal: [finished brief](PROPOSAL.md).
- Ability: awareness of others, including placement and non-presence for the observed fictional evidence event.
- Decision: select measured colder vs warmer room. Winning trials include eight separate scored progress events: two survey readings, three supported placements, three acquired evidence readings. Three distinct non-grasp/place actions are driving, probing/scanning the rooms with the native held thermometer, and physically pressing a spring-loaded journal selector. Grasp and placement do not count toward the three-kind requirement.
- See [RULES.md](RULES.md), [ASSETS.md](ASSETS.md), and [TOOLS.md](TOOLS.md).

## Environment

MuJoCo 3.3.7 CPU, **Stanford TidyBot with its native Kinova Gen3 seven-joint arm and Robotiq 2F-85 gripper**, MIT model from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/stanford_tidybot). The actual articulated dynamics, native mesh collisions and inertia, native gripper coupling and cameras are loaded. No decorative robot or custom gantry is active. The source model uses a planar omni-base abstraction; force caps are 700 N per translation axis and 170 N·m yaw, with target slew limits of 0.64 m/s per axis and 1.70 rad/s yaw. The native arm actuators are bounded to 39 N·m for joints 1–4 and 9 N·m for joints 5–7, following the manufacturer’s [official ROS Gen3 7-DoF Vision V12 URDF commanded joint-effort limits](https://github.com/Kinovarobotics/ros_kortex/blob/noetic-devel/kortex_description/arms/gen3/7dof/urdf/GEN3-7DOF-VISION_ARM_URDF_V12.urdf). The actual native actuator force magnitude is checked on every integration step, including reset settling, against this envelope; The manufacturer’s [motor capability specifications](https://www.kinovarobotics.com/uploads/User-Guide-Gen3-R07.pdf#page=26) and [measured-torque fault thresholds](https://www.kinovarobotics.com/uploads/User-Guide-Gen3-R07.pdf#page=129) are distinct; 105/52 N·m fault thresholds are not used as current command capability. The current native gripper tendon effort cap is retained; it is not directly comparable with fingertip contact force. Arm target joint slew ≤1.2 rad/s; numerical site IK computes joint position targets, never object poses. The base does not model wheel traction or tilting. A raised narrow instrument holder on each actual collision table allows the native horizontal gripper to grasp and release without striking the tabletop. Furniture, bounded doorway trims and instruments are simplified. Tables, supports, outer walls and grounded floor lamps have collision geometry; auxiliary trims, rugs, windows, sofa and details are visual scenery. The native robot geometry, joints and physical controller remain intact; the OEM arm effort envelope is enforced at native actuator level. The three physical tools use simplified rigid protective casing geometry, including a printed journal-face representation. No object attachment/welding during gameplay.

Public model surface returns actual original TidyBot base or wrist camera RGB images, proprioception, public kit list and journal of acquired evidence; no true room/type, exact object positions or solver output. The deterministic reference uses nominal locations, physical horizontal approach/withdrawal and the measured journal (not ghost ground truth). Physics runs require no renderer. This first embodiment uses the shared physical scene, rules, scoring, and materials of the other independently operated named robots. Its journal has three spring-loaded selectors. To register a choice, an actual hand collision must move the selected slider by at least 7 mm for consecutive detector samples. Activation by only a command or a submitted answer is rejected. The scene can render on CPU using Mesa software EGL. Model-facing camera output requires EGL. Seeds 0–15 form the reported test set; the earlier baseline used a separate seed 9001 development pilot. The hidden room/type and physical arrangement are randomized. The game rule adaptation intentionally narrows the candidate set; no trained or frontier-model scores.

## Run it

From repository root, use the first robot independently:

    T=tasks/phasmophobia-two-room-evidence-audit
    S=skills/game2sim/scripts
    python -m pip install -r "$T/env/requirements.txt"
    python -m zipfile -e "$T/tidybot-assets.zip" "$T/downloads/tidybot"
    python "$T/env/fetch_robot.py"
    python "$S/run_trials.py" "$T" --replay --seeds 0
    python "$S/run_trials.py" "$T" --replay --endings
    python "$S/check_task.py" "$T" --strict

The new videos are rendered from the newly recorded states using the memory-bounded streaming tools/render_first_visual_timeline.py. Its large player-context/external review view is rendered in the same actual MuJoCo camera and scene pipeline as the native API images, with smaller clearly labeled native model and native wrist 4:3 feeds. All embodiments use the same compositor and camera placement, with labels outside the image feeds. Material-event windows use the actual clock at 1×, while quiet intervals have documented acceleration. The 48 ms state recording captures actual physical poses, velocities, actions, contacts, evidence, and score, without rendering or resampling the original game.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `colder_room` | 16/16 | 0 | 102.83 | 100 |  |
| Losing plan | `warmer_room` | 0/16 | 0 | 103.46 | 0 |  |
| Losing plan, tested rule off | `warmer_room` | 16/16 | 0 | 102.68 | 100 |  |
| Shortcut | `guess` | 0/16 | 0 | 0 | 0 |  |
<!-- /results -->

Current official evidence is regenerated on the unchanged shared physical journal scene and corrected manufacturer arm-actuator envelope. The earlier robot/media revisions remain historical and are not counted as current results.

Official current first-robot matrix: all 64 trials across 16 seeds, runtime content hash `e359b4543b`. The 17 full native captures contain 36,476 actual states. Across the 64 exact trials the actual actuator audit covers 1,243,895 native solver ticks with zero limit exceedances; maxima in joint order are 4.410/26.353/3.801/20.626/1.503/5.337/0.489 N·m. Across all observed 8 ms press detector samples in all 64 trials, maximum journal travel was 10.097 mm, maximum actual hand normal force 0.882 N, and maximum other journal contact force 0.000 N. In the 17 recorded trajectories, every selected journal button has independently corroborating native pad contact and at least 7 mm travel in raw states. The final two native review clips preserve every recorded material event at 1×, with exact decoded timestamps and total durations of 40.100 and 37.068 s. Independent H.264 HUD decoding checked 13+13 actual frames, with maximum RGB MAE 1.821. Independent [per-winning-seed Review B evidence](results/first-review-b-progress.json) verifies at least 8 unique scored subgoals and 3 non-grasp action kinds in every winning seed, with actual native base movement, held-sensor contacts, physical button contacts, and raw/trace SHA references.

Current-source evidence (immutable release tag, links open after exact archive publication):
- [Winning clip, 1280×720 with native cameras](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/first-win.mp4), [losing clip](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/first-loss.mp4).
- [17 full physical state trajectories with video timing manifests](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/first-recordings.tar.gz), [SHA-256 checksums](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/first-SHA256SUMS.txt), [compact current native proof](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/first-compact-evidence.tar.gz).
- [Exact current native camera samples and checksums](media/first-oem-staged-stills.json), [entry overview](media/first-entry-review-overview.png), [native wrist contact](media/first-contact-wrist.png), [native survey](media/first-survey-base.png), [physical journal press](media/first-journal-press-base.png), [new exact recording audit](results/first-recording-audit.json), [sampled native speed and dynamics audit](results/first-native-specs-audit.json), [actual all-tick OEM actuator effort audit](results/first-oem-all-tick-receipt.json), [official strict check](results/first-strict.log), [win video timing check](results/first-win-timing-audit.json), [loss video timing check](results/first-loss-timing-audit.json), [win decoded HUD audit](results/first-win-hud-audit.json), [loss decoded HUD audit](results/first-loss-hud-audit.json).


## Work record

Xiao Cui (@2018cx): scoped scene, physical rules, native robot/controller integration, reproducible physical validation and media, with AI-assisted implementation. Historical assets and results are described in [HISTORICAL-EVIDENCE.md](HISTORICAL-EVIDENCE.md). The four newly released Gen3 preview images named in the current OEM still manifest above are the exact current-source illustrations; other historical preview files retain their prior provenance.
