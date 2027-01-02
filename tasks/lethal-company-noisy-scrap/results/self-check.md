# Return to the ship · evidence for #257

Paths are relative to the Panda task unless stated. In shell commands from the repository root, set `T=tasks/lethal-company-noisy-scrap` and `S=skills/game2sim/scripts`. Repeat for `$T-ur5e` and `$T-gen3`. The order in the form is Panda, UR5e, Gen3.

## 1. Everything is there

Merged the upstream checklist at `85b98c5` with `git fetch upstream main` and `git merge --no-ff upstream/main`. Ran `python "$S/check_task.py" "$T" --strict` with Python 3.12.16, MuJoCo 3.5.0 and NumPy 2.2.6. Each folder passed 50/50 tests. The contact revision is `973e9b3` and the formal result revision is `7f5167a`. A separate session counted the arms in the XML, compiled the models, checked the rows and read the sources. We opened every link above the self-check including the [game page](https://store.steampowered.com/app/1966720/Lethal_Company/) and [developer notes](https://steamcommunity.com/app/1966720/announcements/?l=english) via a browser source when the command-line connection failed. The OpenReview field is explicitly pending personal entry.

| Requirement | Evidence |
|---|---|
| Level | [RULES.md](../RULES.md) lines 5–41. The return starts at the exit. It omits the beginning of an ordinary day. See item 6. |
| Length | Read all 48 winning JSONL files. In [win-0-0](traces/win-0-0.jsonl), lines 6, 12, 18, 24, 34 credit five different IDs. Lines 29–31, 37 and 41 show driving, pressing and pushing. |
| Seeds | In each `task.json` and [trials.csv](trials.csv), seeds 0–15 occur once in each of four conditions. The eight pairs swap the rattling object. Each of the 192 terminal events and scores matches its table. |
| Three robots | Each version uses the same layout, rules and plans. The 64 rows per arm give 16, 0, 16 and 0 completions for win, loss, hearing disabled and shortcut. |
| Robots that exist | The arm hinges in `env/robot/hardware.xml` are Panda 7 (lines 109–164), UR5e 6 (98–174), Gen3 7 (70–139). Shared XY slides, fixed pedestal and Panda fingers. Compiled position widths 51, 50 and 51. |
| Things | [Scene](../env/scene.py) and [appearance](../env/appearance.py). See item 4 for the contact tests and limits. |
| Scene | [Six stills](../views/) cover the full yard, ship, items, pickup, head and wrist. [Proposal discussion](https://github.com/primorLee/Game2Sim/issues/69) shows earlier iterations. |
| Pictures | Native MuJoCo. The overhead cutaway is for inspection. The two policy PNGs are direct 640 × 360 RGB arrays. |
| Videos | [v3](https://github.com/MichaelCao0/Game2Sim/releases/tag/issue69-data-v3) has six distinct 720p videos. Each win starts at the rack with HOLD 0/5 and ends at manual departure with 240 credits. The loss shows capture. HUD, timer, speed, seed, plan and two camera insets are visible. |
| Recordings | Checked `sha256sum -c SHA256SUMS`, ZIP CRCs, matching traces, 192 pose files and 192 compressed state streams. For example `unzip -p panda-data.zip recordings/win-0.jsonl.gz \| gzip -dc \| head -1` shows joints, controls, contacts, action, scores and events. The disabled-hearing files use `lose-hearing`. |
| Model entry | [README](../README.md#connect-a-policy) and `env/sim.py` expose the tools and cameras. See item 5 for isolated runs. |
| Self-check | This file records the steps and the PR contains the table. Personal review is separate. |
| Extra credit | No claim for different hand types. |

## 2. The trials repeat

Fresh `git clone --no-local --single-branch -b dev/yard-return-c`, with no downloads or recordings in the clone. Used a new Python 3.12 virtual environment and only `python -m pip install -r "$T/env/requirements.txt"` for dependencies. For each arm, ran `python "$S/run_trials.py" "$T" --replay --seeds "$i"` once per seed 0–15 and then in new processes for 1 and 9. No `--endings`. The comparison in `run_trials.py` lines 115–128 checks stored event lines as well as outcomes. Verified all 192 trace paths exist. On the earlier revision a negative test added a line to each trace in memory. The comparator detected all 192 changes.

| Seed | Five pickup y coordinates in m | Patrol y in m | Noisy load | Route change |
|---|---|---:|---:|---|
| 0 | −4.0228, −3.8071, −3.6040, −3.3921, −3.1594 | −0.0418 | 5 | Bypass on trip 5 |
| 1 | −4.0228, −3.8071, −3.6040, −3.3921, −3.1594 | −0.0418 | 4 | Bypass on trip 4 |
| 9 | −4.0532, −3.8398, −3.6052, −3.3973, −3.1817 | −0.0433 | 4 | Bypass on trip 4 |

The eight geometry pairs in `env/trial.py` lines 10–15 span 0.377 m in patrol start position. The critical change within a pair is which pickup makes noise. Compare `results/traces/win-0-0.jsonl` lines 28–30 with `win-1-0.jsonl` lines 22–24.
On the clean `7f5167a` snapshot the 192 formal and 24 repeat comparisons all matched, including both scores and the event sequence.

## 3. No points without the work

Read all three strict reports. Each arm won 16/16, took the same actions until a rattle in the loss (0/16), and won 16/16 with only patrol hearing off. In the shortcut it actually deposited one piece and picked it up again four times. It earned 30 credits, 10 benchmark points and no completion. No score is awarded for grasping or moving toward an item.

| Event | What is measured | Attack or control |
|---|---|---|
| `loaded`, `removed` | `env/sim.py` lines 182–227, `env/detect.py` lines 4–26 and `env/rules.py` lines 65–78. The ID must be on the bay, inside its bounds, without finger contact and below speed and spin limits for 250 ms. Loss of support or a regrasp removes the ID. | Miss a pickup, sweep the rack, release beside the bay, hover, retrieve a deposit or repeat it. |
| Credit and score | `env/rules.py` lines 10–15 and 32–45. Unique IDs carry 30, 60, 36, 57 and 57 credits, worth 10, 20, 12, 19 and 19 points. The goal is settled delivery. The detector does not require a particular path. | Count distinct IDs in the recording and compare the final physical manifest. |
| Sound and capture | `env/sim.py` lines 122–143 and 191–245. A raised noisy part between both fingers attracts the patrol in range. Actual robot–patrol contact ends the trial and zeroes the entire value. | Carry directly without looking. Take both detours. |
| Button and doors | `env/sim.py` lines 149–180, `env/detect.py` lines 29–57. The finger depresses the button at least 8 mm for 30 ms, with full cargo and the base inside. The shared shutter has to travel 2.145 m. No separate points. | Press from afar, with an empty bay, off to the side and with a single part. |
| Lever and departure | `env/sim.py` lines 191–202 and 231–245. A forward finger contact and at least 0.425 rad persist for 30 ms. `env/rules.py` lines 80–112 prioritize capture, cutoff, open door, then completion only with a full manifest and the base inside. Only departure adds 20 points. | Push early, off target, with no cargo or after timeout. |
| Timeout and forfeiture | Same rules. The 134 s timeout never earns departure points. An unattended ship leaving the robot outside loses the value. The diagnostic watchdog is 300 s when the departure clock is off. | Wait at reset, wait aboard after one delivery and wait back at the rack. |

Append [these probe functions](self-check/attempts.py) only to a disposable copy of `policies/plans.py`. Run `RECORD_TRIALS=1 python "$S/run_trials.py" "$T" --try NAME --seeds 0` there. Also use `nothing`, `shortcut` and `both` from the unmodified plans. Each row in the [probe results](self-check/probes.csv) comes from the last event of a recorded trial.

All 54 probes failed to depart. Recomputed the score at every recorded sample from unique loaded and removed IDs, applying the capture and timeout rules. There were no mismatches. Waiting from reset scored 0 on all arms. In `nopress` the Panda and Gen3 delivered five and retained 80 benchmark points, the UR5e delivered four and retained 70. None received the departure bonus. A blind double detour retained 61 points on each arm for four real deliveries. Partial credit alone is therefore poor evidence of responding to the sound. Use paired completion as well.

## 4. The things are real

Started from the six stills in `views/` and the button, lever, entrance and detour views in the movies. Then ran `python -B "$T/results/self-check/inventory.py" "$T" 0` on each compiled model, changing the second argument to each sibling folder. The [script](self-check/inventory.py) writes all geoms, including invisible ones, to stdout and the drop and push tests to stderr. See `audit/inventory.tsv` and `audit/forces.txt` in each ZIP.

| Arm | All geoms | Visible with contact | Visible with shared or separate contact shapes | Invisible contact shapes |
|---|---:|---:|---:|---:|
| Panda | 2614 | 1991 | 598 | 25 |
| UR5e | 2584 | 1991 | 569 | 24 |
| Gen3 | 2573 | 1992 | 558 | 23 |

The following 22 rows cover the three arms. S means `env/scene.py`, A means `env/appearance.py` and H means `env/robot/hardware.xml` in the arm's own folder. "Fixed" includes parts rigidly attached to a parent. "Shared" means a thin finish or detail uses the underlying solid. Rigid means hard at the finger scale, with finite contact compliance. Masses are model choices or inherited inertias. They are not weighings of physical props.

| Kind and count | a. Touch | b. Shape | c. Mass | d. Softness | e. Motion | f. Travel | Source lines |
|---|---|---|---|---|---|---|---|
| Apron, paint and trench covers | Shared | Plane, marks ≤6 mm | Fixed | Rigid | Fixed | None | S 186–204, A 132–136, 778–782 |
| End walls and two parapets | Yes | Solid slabs, cladding | Fixed | Rigid | Fixed | None | S 38–42, A 179–199, 479–503 |
| Open rails, posts and overhead brackets | Yes | Tubes with gaps | Fixed | Rigid | Fixed | None | A 151–171, 479–537 |
| Exit shutter and slats | Yes | Faced wall | Fixed | Rigid | Fixed | Closed exit, no access from this side | A 199–220 |
| Conduits and service enclosures | Yes | Tubes and case faces | Fixed | Rigid | Fixed | Sealed housings | A 221–237, 783–808 |
| Pickup bench and two legs | Shared | Thin pads over rack, gap below | Fixed | Rigid | Fixed | None | S 43–55, A 238–268 |
| Five scrap units and face details | Shared | Pinch surfaces within 0.5 mm | 105, 140, 120, 130, 130 g | Rigid | Free under gravity | All five fall | S 203–223, A 269–328 |
| Pedestal, chassis and trim | Shared | Bumper, 0–8 mm trim | 63 kg base body | Rigid | Force-limited slides | XY only | H 108–114 Panda, A 128–131, 329–355 |
| Four wheel covers | Yes | Actual cylinders | Part of base | Rigid | Move with chassis | No wheel steering or spin on the XY stage | S 56–70 |
| Articulated arm and joint shells | Yes | Menagerie meshes and link colliders | Link inertias | Rigid | Torque and gravity compensation | 7, 6, 7 hinges | H, ranges under item 1 |
| Two fingers, palm and camera housings | Yes | Finger pads, mesh and housing | Hand subtree about 0.76 kg | Rigid pads | Tendon drive | 40 mm each finger | Panda H 147–176, 250–253, A 356–391 |
| Work lights, beams and lamps | Yes | Fixture solids | Fixed | Rigid | Fixed | None | A 392–397, 504–537, 691–697 |
| Cargo deck and five cradles | Shared | Deck and markings | Fixed | Rigid | Fixed | None | S 43–55, A 398–451 |
| Island and two fan covers | Yes | Solid equipment cabinet with external fittings | Fixed | Rigid | Fixed | Stationary plant | S 38, A 452–478, 698–755 |
| Flanged pipes and two service stops | Yes | Rigid pipe runs and fittings | Fixed | Rigid | Fixed | Isolated plant | A 756–777 |
| Freighter frame, skirt and landing support | Yes | Wall and beam solids | Fixed | Rigid | Fixed | Docked | A 607–697 |
| Patrol, sensor cage, lights and rings | Yes | Moving cylinders and cage, lower ring within 1 mm | 14 kg | Rigid | Two driven slides | XY pursuit | S 253–276, A 809–891 |
| Indicators, digits and console | Shared | Flush faces on panels | Fixed | Rigid | Light state only | None | A 28–42, 892–955 |
| Plunger, marked cap and fixed guide | Shared | Face within 0.95 mm, guide clears stem | 105 g | Rigid | Spring and contact | 30 mm | S 85–129, A 956–1030 |
| Manual lever, handle and stand | Shared | Contact knob face matches | 110 g moving | Rigid | Passive pivot | 0.52 rad | S 224–252, A 398–451 |
| Two closing shutter faces | Shared | Two slabs and up to 12 mm raised ribs | 3.5 kg per face | Rigid | Servo on one carriage | 2.15 m | S 130–184, A 956–1030 |
| Two pressure vessels and navigation console | Yes | Cylinder shells and panel surfaces | Fixed | Rigid | Fixed | Mounted | A 1031–1094 |

The fixed exit closes the boundary of this outdoor task. It cannot be opened to access the facility. The actuator moves the **ship** doors. Rails have openings. Low paint uses the floor contact to avoid adding a step. The thin deck coatings use the support sensor's contact surface and bumper trim shares the chassis impact. Closure ribs share the carriage, so they can pass through its guide. Their 12 mm relief slightly exceeds the nominal 1 cm target. The arm meshes and fingertip pads use the supplied link contact shapes. The TSV distinguishes those shapes from the rendered meshes. A complete surface-distance bound for every link is still missing. There are no loose wires, fabric, plants or liquids. The sky and far skyline are scenery. MuJoCo produces both the policy images and the movie views. Numbers in the HUD repeat the recorded clock and scores.

**State writes.** S 186–308 constructs the model. `env/arm.py` lines 14–45 and 61 use a separate IK state. Lines 77–86 set initial coordinates and controls. `env/sim.py` lines 51–54 hold references to joint state and the shutter control. Lines 144–148 command patrol velocity and shutter position. Lines 277–299 send actuator targets for driving, fingers and arm joints. Line 255 integrates forces. The shutter, lever and plunger use gravity compensation to represent counterbalancing. Arm compensation goes through the limited drives. The finger equality couples the two fingers. No equality attaches a load. A 28–42 and `sim.py` 112 change indicator appearance. Searched `env/` and `policies/` for position, velocity, applied force, mocap, equality and actuator writes. No live state assignment or external force on the scrap was found. The probe applies test forces to a separate model.

**Checks.** Each unit dropped 40.108 mm onto the bench from 40 mm above rest. Applied 1 N at the handle, 8 N at the pad and 123 N at either shutter. Full travel was 0.520512 rad, 30.076 mm and 2.150001 m respectively. A pre-fix probe entered the service box by 28 mm. The regression now checks its wall, an open rail gap and floor markings. In all 48 losses the first reported pair was a patrol ring and a wheel cover. The preceding sample was clear. Terminal contact depth stayed under 3.8 mm. See `audit/capture-clearance.csv` and `audit/surface-probes.csv`.

Stepped through every stored state of the three seed 0 wins with MuJoCo forward dynamics (3,256, 3,255 and 3,254 samples). Maximum scrap displacement per 40 ms was 35.85 mm or less. The deepest item contact was 2.78 mm or less. See `audit/step-review.json`. No unexplained jumps or unsupported carries were found in those states. Gaps between stored states are covered by the independent physics replay. This is a numerical check with sampled picture inspection. Personal viewing is item 7.

## 5. A model can play it

Two new sessions used the requested model IDs `gpt-6.3-astra` and `gpt-6.2-astra`. Each had its own player directory containing [PLAYER.md](models/PLAYER.md) and nine reset images, one shoulder, head and wrist view per arm. They were instructed to use only those files. Isolation was by separate contexts and instructions, without a filesystem sandbox. The matching release archives include the exact inputs. Neither received the plans, source, grading code, notes, rationale for the limits or the other player's results. The operator inspected the returned functions before execution. They use public commands and observations only.

Each function in [models](models/) runs unchanged on all arms in that round. In a disposable copy of each task, rename `play` to the file stem, append it to `policies/plans.py`, and run `RECORD_TRIALS=1 python "$S/run_trials.py" "$COPY" --try astra63_r3 --seeds 0-1`, substituting the stem for the other rounds. Restore the original plans after running. The six functions are outside the official policies. The official trials and the model plays have separate recordings.

Scores below are seed 0 / seed 1. These are the same physical stations with the noisy load swapped. The two starts were reused for feedback. They do not measure performance on new layouts.

| Model | Round | Panda | UR5e | Gen3 | Completed | What happened |
|---|---:|---|---|---|---:|---|
| GPT-6.3 Astra | 1 | 80 / 0 | 80 / 0 | 80 / 0 | 0/6 | Took the bypass on the last load. Checked the lock before the door shut or lost the load to the patrol. |
| GPT-6.3 Astra | 2 | 0 / 100 | 0 / 100 | 0 / 100 | 3/6 | Reversed the last two pickups and checked the lock at the lever. |
| GPT-6.3 Astra | 3 | 100 / 100 | 100 / 100 | 100 / 100 | 6/6 | Measured audio power after grasping. |
| GPT-6.2 Astra | 1 | 80 / 0 | 80 / 0 | 80 / 0 | 0/6 | Also checked the lock too soon or was captured. |
| GPT-6.2 Astra | 2 | 0 / 100 | 0 / 100 | 0 / 100 | 3/6 | Switched the fixed bypass to trip four and checked the lock at the lever. |
| GPT-6.2 Astra | 3 | 100 / 0 | 100 / 0 | 100 / 0 | 3/6 | Counted orange pixels at reset and chose the same route on both starts. |

[All 36 rows](models/scores.csv) give the five delivery contributions, any forfeiture, door and lever events, departure bonus and total. The five values earn 10, 20, 12, 19 and 19 points. A valid manual departure earns 20. The button and door are prerequisites with no points of their own. The event ledger was checked at all 100,905 stored samples. MuJoCo forward checks also matched contact pair counts, body poses and camera transforms at all of them. Each player received its own outcomes, including the 126.432 s press and 128.158 s closure on Panda in round one. Round 3 ended the test.

For tied best scores the examples use the last round, first robot and lowest seed among the wins. Both players earned 100 with Panda on seed 0 in round 3. Their different policies produced identical decompressed state and event streams on this start. Each movie reads its own recording. Equal camera states can share a render. The formal plan has three different event batches, so its video is separate.

| Player | Best movie | All 18 state streams, body and camera poses, events and inputs |
|---|---|---|
| GPT-6.3 Astra | [Panda, seed 0](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v3/astra63-panda-r3-0.mp4) | [Recording archive](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v3/astra63-data.zip) |
| GPT-6.2 Astra | [Panda, seed 0](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v3/astra62-panda-r3-0.mp4) | [Recording archive](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v3/astra62-data.zip) |

## 6. It is like the game

A fresh viewer received the six stills, with numbers for their filenames and no game title or form. They described a mobile arm taking a red module from a five-position salvage station, possibly to the opposite end of a science-fiction dock. They identified neither game nor level. They noted the disc-like wheels and hard contact shadow in `views/pickup.jpg`. The words on the signs suggested the activity but gave no title.

**Reference unit.** [Proposal 69](https://github.com/primorLee/Game2Sim/issues/69) concerns the last outdoor return. The two-lane yard is an original place. For the complete-level question I therefore compare with **one ordinary solo moon day**, from landing to departure. The [developer page](https://store.steampowered.com/app/1966720/Lethal_Company/) and the sources in [RULES.md](../RULES.md) describe the mechanics. I could not verify a complete original playthrough frame by frame. The following count is **from memory** with those sources as cross-checks.

The 20-row list is in [RULES.md](../RULES.md#kept-changed-left-out), lines 25–44. The first 17 rows cover the return. Ten are kept, four changed and three absent. The last three are omissions of the original return-only comparison. Counting a change as half gives (10 + 4/2) / 20 = **60% from memory** for a day. The narrower comparison gives 12/17 and is not the complete-level test. Different cargo prices, a deterministic patrol and a mandatory shutter lock are benchmark choices.

| Question | Answer | Evidence |
|---|---|---|
| 1. Recognizable | No | The blind viewer identified the setting and the transfer but could not name the game or level. |
| 2. Complete | No | For one solo day, the landing, approach and indoor search are missing. `views/yard.jpg` and the first second of the win start with the haul ready at the exit. |
| 3. Essentials | No | `RULES.md` lines 25–44. Indoor hazards can end the day before this task even starts. |
| 4. Physical work | Yes | The robot grasps, carries the load across the yard and uses both controls. See `views/pickup.jpg` and the drive, press and push in `traces/win-0-0.jsonl`. |
| 5. Scoring | No | `traces/lose-0-0.jsonl` ends with loss of 183 credits. A win keeps 240. The task captures the wipe but fixes item prices and adds a departure bonus. It does not reproduce the game's full economy. |
| 6. Materials | Yes | `views/ship.jpg` and `views/yard.jpg` show worn deck surfaces, panel seams and marked lanes. |
| 7. Light | No | Hard-edged shadows under the chassis and arm in `views/pickup.jpg`. |
| 8. Shapes | No | The five marked parts in `views/scrap.jpg` are simplified housings. Wheel covers look like discs in `views/pickup.jpg`. |
| 9. Place | Yes | `views/ship.jpg` shows the bay, service fittings and a skyline beyond the rail. |
| 10. Same view | Yes | `views/wrist.png` resolves the first pickup. `env/sim.py` lines 107–114 and 359–375 use the same MuJoCo scene as the video. |

Level 1 of 5. Pictures 3 of 5. The completeness question remains open for the maintainer. Adding a landing, facility exploration and indoor hazards would change the unit of play, scoring and episode length of #69. No approval for a return-only exception is assumed.

For all eight videos I sampled the decoded frames at 10-second intervals, at every lift, at the sound cue and at the final controls or capture. The Panda win shows the last rattle at 37.20 s, the button at 47.24 s, the sealed door at 48.96 s and departure at 51.00 s. In the loss, capture at 40.32 s resets the value to zero with four items aboard. The UR5e forearm partially obscures the contact point, especially at the end. The frame maps retain the wrist and head views. The eight audio tracks matched the scheduled cue pulses (minimum full-track correlation 0.9999). This automated check and sampled visual review do not count toward item 7.

## 7. A person has looked at it

**Not checked.** The current picture set is in [views](../views/). The [release](https://github.com/MichaelCao0/Game2Sim/releases/tag/issue69-data-v3) contains six formal movies and two player movies. A person still needs to watch all eight from start to finish, inspect the six stills, name any visible or gameplay problems and review any fixes. No human observation or attribution has been entered on their behalf.
