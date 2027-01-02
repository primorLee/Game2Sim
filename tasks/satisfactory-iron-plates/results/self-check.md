# Checks for the three iron plate tasks

## 1. Contents

The folders are `satisfactory-iron-plates` (Panda), `satisfactory-iron-plates-ur5e` and `satisfactory-iron-plates-ur10e`. Each run contains one arm. Paths below are relative to the relevant task. All releases refer to the [fixed evidence archive](https://github.com/Gonglitian/Game2Sim/releases/tag/iron-plates-75-v2).

| Requirement | Evidence |
|---|---|
| Level | A single production order, evaluated in section 6. |
| Length | Each winning event log has one feed pull, one power push, six accepted deliveries with distinct IDs, two button presses, six ingots and two batches of plates. The presses count as one action kind. |
| Seeds | Each task card lists 16 seeds, numbered 0 to 15. |
| Three robots | Three separate model names in `task.json`. Each `results/trials.csv` has 64 rows over seeds 0–15 and four conditions. |
| Robots that exist | The asset manifests identify the Panda, UR5e and UR10e. The UR arms have a fixed Franka Hand adapter. |
| Things | See section 4 for missing collision surfaces and rigid approximations. |
| Scene | The five views in `preview/` include the station, detail, grasp, fixed camera and hand camera. |
| Pictures | `env/capture.py` uses the same RTX path tracer and scene as `env/camera.py`. The whole, work and both camera images use seed 0 frame 336 at 16.85 s. The close-up is at 0.40 s. |
| Videos | Four standard seed 0 replays. The score, four-plate goal, supply, action or outcome, simulation clock, plan, seed and playback factor appear below the scene. Only the optional timed orders have a delivery deadline. |
| Recordings | Download both archives per arm as in `ASSETS.md`. Each pair holds 64 standard recordings, 48 timed orders, one standstill and one release control. |
| A way in for a model | `env/player.py:4–37` and section 5. |
| Self-check | This file gives evidence for all three models. |

From the repository root use `python skills/game2sim/scripts/check_task.py tasks/<folder> --strict`. In each folder use `python -m tests.check_evidence`. The second command compares recorded physical contacts, joint travel, accepted items and events against the table. It passed on all 192 standard runs. The 144 additional timed orders reproduced the three published `dispatch.csv` files from the downloaded states. The six controls are separate.

## 2. Repetition

The replay used a fresh clone of `def1084` on the original RTX 4060 with the existing Isaac Sim installation and cached NVIDIA files verified by `python -m env.assets`. This tests the committed controller and its dependencies on that setup. It does not test a clean driver install or a second GPU. The later changes are documentation, checks and evidence. The task code is unchanged.

From the root, for each folder, run `python skills/game2sim/scripts/run_trials.py tasks/<folder> --replay --seeds 0,15`, then repeat with `--seeds 1-14`. Each arm reproduced all 64 rows, including the event logs. We also repeated seeds 0 and 15 separately in independent invocations on each arm. All 24 of those trials matched. No endings-only comparison was used.

The first piece's measured center in the first saved frame was (329.32, −219.96), (299.49, −218.35) and (334.39, −233.39) mm on seeds 0, 1 and 15 respectively. These are coordinates in the table plane relative to the base. The largest shift of the same piece across 16 starts was 43.01 mm, slightly more than its 42 mm grasp width. The transfer skill uses the measured center. The three arms had the same initial coordinates to the precision shown.

## 3. No points without the work

The scoring and detection modules are identical across all three robots. The runner passes new plans the public Player interface (`env/trial.py:31–34`). The following checks refer to each task folder.

- **Interlocks and buttons.** The detector reads PhysX finger contacts, slider positions and button heights at 240 Hz (`env/robot.py:120–160`). Each 40 mm stroke requires at least 30 mm of contact travel plus contact at activation, with two fingers on feed or at least one on power. A button needs finger contact and a height of 38 mm or less. Disconnected or repeated presses cannot start a cycle (`env/gates.py:7–18`, `env/detection.py:16–31`, `env/rules.py:92–109,133–144`).
- **Input.** One released ore center must enter the open intake within a radius of 44 mm and a depth of less than 95 mm. Pinched pieces and nearby narrow grips fail the normal release test. Each identity counts once. A real drop into the hopper is valid regardless of transport method (`env/detection.py:32–50`, `env/rules.py:111–131`).
- **Score and endings.** Each two-second smelt consumes one ore. Each six-second construction cycle consumes three ingots and adds two plates. Four plates complete the order. Excess demand trips the circuit. Dispatch can expire after the final due cycle is resolved. No event deducts plates (`env/rules.py:6–20,67–84,146–196`). Returning from a plan or reaching 180 seconds stops an unfinished run with its existing count (`env/robot.py:49–51`, `env/trial.py:46–68`).
- **Controls.** All three standard contrasts pass on every arm. Each seed 0 standstill reached the watchdog at zero. Six held crossings scored zero on each arm. Disabling only the release check with the same plan gave four plates per arm (`standard-nothing-normal-0`, `standard-shortcut-normal-0`, `standard-shortcut-release_required-0` in the recordings).

For additional tests, append [five temporary plans](self-check/probes.py) to `policies/plans.py` in a disposable copy. Run `python skills/game2sim/scripts/run_trials.py tasks/<folder> --try <plan> --seeds 0` for each name below and for `nothing`. Restore the original file before replaying the standard trials. The [inspection script](self-check/read_probes.py) takes one or more recording directories from [these 15 trials](https://github.com/Gonglitian/Game2Sim/releases/download/iron-plates-75-v2/probes.zip). Each row summarizes one run on each of the three arms.

| Plan | Physical test | Accepted pieces on each arm | Plates on each arm |
|---|---|---:|---:|
| air_strokes | Move over both sliders without contact and press the unpowered buttons | 0 | 0 |
| empty_start | Open both controls, enter with empty fingers and press the switches repeatedly | 0 | 0 |
| closed_hopper | Drop ore into a closed intake | 0 | 0 |
| misdirect | Drop beside the hole, push a second piece along the table | 0 | 0 |
| repeat_batch | Deliver three, pick again at the now empty position, press before power and repeat presses after power | 3 | 2 |

Only real deliveries earned credit. No extra batch appeared when the empty pick or button press was repeated. The six held crossings, repeated empty actions and idle controls test specific failure modes. They cannot rule out every possible shortcut.

## 4. Physical objects

**No.** [Shape inventory, six questions per object group and motion writes](self-check/objects.md). The three loaded scenes contain 36 collision shapes each. The 5,340 sampled frames from the seed 0 wins show two-finger contact during elevated transport away from the hopper. The workshop surfaces, equipment shells and leads lack contact geometry. The leads do not flex. The enclosed machines use inventory displays and instant transfer. These approximations let the task measure operation of a prebuilt line, but they prevent testing contact with the rest of the installation. Adding collision surfaces and flexible bodies changes the simulation and would require a new set of trials. The result applies only to the current workcell.

## 5. Independent model trials

The two players saw only [the brief](models/brief.txt) and [the starting view](models/station.png), including the wrist inset. Each received an independent session with no reference plans, expected scores or tests. The view is from the Panda. We reused their scripts unchanged on each arm. These are open-loop decisions with a measured-position transfer skill. The player scripts do not estimate poses from the image or write anything into the simulator.

- [Codex](models/try_alpha.py) ran in a separate context. It loaded the six pieces, enabled smelting and waited 14 s before moving to the second button.
- [Qwen3-VL-4B-Instruct](models/try_beta.py) ran locally with [Q4_K_M weights and the Q8_0 vision projector](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF/tree/1cd86afb9a95c410a6038ab3b40d8b578c892266) and llama.cpp b8500. Its first generation stopped in a comment at the token limit. We asked for code without comments in a new session. The executable response starts the smelter before loading. It includes redundant waits, retained as generated. The simulator stops at completion or the watchdog.

In a disposable copy, append one player file to `policies/plans.py` and use `python skills/game2sim/scripts/run_trials.py tasks/<folder> --try try_alpha --seeds 0` or substitute `try_beta`. Restore the file afterwards. The evaluator supplies the four methods in `Station`, including the built-in `Skills.transfer` which reads the current piece pose and executes joint and finger commands. The other three call the standard player methods. No script gets the winning plan. Each table row is one attempt, with one point per accepted piece in the delivery column. Only finished plates count toward the game score.

| Player | Arm | Accepted IDs | Deliveries | Plates | End at simulated seconds |
|---|---|---|---:|---:|---|
| Codex | Panda | 0–5 | 6/6 | 4 | Completed at 90.979 |
| Codex | UR5e | 0–5 | 6/6 | 4 | Completed at 90.958 |
| Codex | UR10e | 0–5 | 6/6 | 4 | Completed at 90.963 |
| Qwen | Panda | 0–5 | 6/6 | 4 | Completed at 122.650 |
| Qwen | UR5e | 1–5 | 5/6 | 2 | Watchdog at 180 |
| Qwen | UR10e | 1–5 | 5/6 | 2 | Watchdog at 180 |

In both UR failures the first piece remained on the table. At 21.65 s the program reported a carry command for item 0 but both grippers were empty. A button press ends with the fingers close together. The transfer assumes they start open (`env/skills.py:38–49,59–69`). This is a limitation of sequencing these skills. The three arms do not always complete the same command successfully.

[All six recordings](https://github.com/Gonglitian/Game2Sim/releases/download/iron-plates-75-v2/players.zip) are organized by arm. To reproduce a video, run `python results/models/render_player.py recordings/standard-try_alpha-normal-0.json.gz` from the Panda folder, replacing `try_alpha` with `try_beta` for the other player. These two supplements sample once per simulated second plus contacts, grip changes and events. The four standard videos use three samples per second plus the same event rules. All use the same path tracer and 128-sample setting.

## 6. Comparison with the game

The comparison unit is one order on a prebuilt iron production line. The level is complete from an empty line to four plates or a breaker trip. The quantity and stop conditions are benchmark choices. The [15-line comparison](../RULES.md#kept-changed-left-out) gives 8 kept, 4 changed and 3 missing, or (8 + 4 × 0.5) / 15 = 66.7%. This is an estimate from the linked recipe and production tutorial, without a retail gameplay recording. It measures the two production stages and does not cover a whole factory build.

| Question | Answer | Evidence |
|---|---|---|
| 1. Recognizable | No | A separate viewer saw the whole scene and a pilot from this workcell without the title. It inferred a four-plate order but could not choose between Satisfactory and Factorio. |
| 2. Complete | Yes for one prebuilt line order | Panda win at 0 and 47.04 s. Both start switches, six inputs, two batches and completion are in the recording. The loss ends at the first trip as agreed in proposal 75. |
| 3. Essential rules | Yes within this scope | The two recipes and power demand are in `env/rules.py:67–84,146–196`. The comparison counts the absent construction and fuse reset. |
| 4. Player's work | No for factory building | At 6–30 s in the win the arm loads stock manually. A player building a line would lay belts, place machines and connect power. |
| 5. Counting | Yes for production | The Panda win shows two plates at 43.92 s and four at 47.04 s. The loss shows zero at 32.04 s. The trip stops production without deducting items. |
| 6. Materials | Yes | The detail view shows six different mineral surfaces, brushed steel and painted controls. |
| 7. Light | Yes | The whole view shows soft shadows under the arm and local reflections from the smelter and windows. |
| 8. Shapes | Yes for the workcell | The work view shows faceted ore between the pads, fasteners, recessed slots and the raised intake rim. |
| 9. Surroundings | No | The station has walls, pipes and a floor. There is no modeled exterior behind the bright panes in the whole view. |
| 10. Camera | Yes | The fixed and wrist images at 16.85 s show the same held specimen. `env/camera.py` calls the capture process on a live snapshot. |

This gives 3 of 5 for the level and 4 of 5 for the pictures. The complete original tutorial, including mining and construction, is beyond the order.

## 7. Human review

Not checked. The contributor has been asked to watch the replays and inspect the pictures. No human sign-off is claimed.
