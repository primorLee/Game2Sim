# Pine Homestead self-check · PR 232

Scope: one starter-room construction and inspection, from prepared stock to a housing decision. All paths below are relative to the Panda folder unless stated. The iiwa and Gen3 siblings use the same parts and checks. No baseline policy, task card, rule, asset or dynamics changed in this audit.

## 1. Everything is there — yes

Merged upstream main `85b98c5` using `git pull --no-rebase --no-edit https://github.com/primorLee/Game2Sim.git main`. The clean replay revision was `59723d5`. For every folder ran `python ../../skills/game2sim/scripts/check_task.py . --strict`. All three passed. The clean installation skipped the optional local transport archive test. With the seed-zero recordings present, all 21 tests ran and passed.

| CONTRIBUTING requirement | Direct evidence |
|---|---|
| Level | [Housing query](https://github.com/primorLee/Game2Sim/issues/121), [rule mapping](../RULES.md) and item 6 below |
| Length | [Panda seed 0](traces/win-0-0.jsonl) has 24 distinct final installations, 20 loaded drives, a supported slide at 91.43 s and a switch press at 182.14 s. There were 34 install events and 10 removals. Reinstalls add no extra credit. |
| Seeds | 16 distinct start hashes, seeds 0–15 per card. [Panda](trials.csv), [iiwa](../../terraria-pine-homestead-iiwa/results/trials.csv), [Gen3](../../terraria-pine-homestead-gen3/results/trials.csv) each have 64 rows with 64 distinct condition/seed pairs and 64 trace files. |
| Three robots | [Panda](../task.json), [iiwa 14](../../terraria-pine-homestead-iiwa/task.json), [Gen3](../../terraria-pine-homestead-gen3/task.json) run separately. Code hashes are acb6f56f18, b9fad2b4d3 and 10619d003e respectively. |
| Real models | Robot descriptions and sources in each robot folder and [asset notes](../ASSETS.md). Shared simulated hand and simplified wheeled base. |
| Things | See the physical inventory in item 4. Contact approximations remain. |
| Scene | Depot, bench, lane, stock and outdoor clearing in the [wide view](https://raw.githubusercontent.com/AetherNoah/Game2Sim/13cbb3d5e037282ec75d9ea05dc71090be1ef426/media/terraria-pine-homestead/wide.jpg). |
| Pictures | Four PR views (wide, detail, drive, wrist). The six independent inputs are [here](models/inputs). The simulator reader and film use MuJoCo, see `env/trial.py:49–61` and `film.py:make`. |
| Videos | Decoded four reference movies at 1280 × 720, 20 fps. Panda win 73.20 s, loss 66.85 s, iiwa win 77.75 s and Gen3 win 73.90 s. Each frame count matched its clock file. The HUD reports the time, wood, structure, installations, fire, score, plan, seed and speed. No combat or HP system. |
| Recordings | [Archive](https://github.com/AetherNoah/Game2Sim/tree/93de0da934927a59ea81089874bd1d11c7159395/evidence). Opened all 48 NPZs. Time, qpos, qvel, ctrl, contact lists and progress have matching lengths. Every event sequence matched its win JSONL and ended built with 24 installations. See ASSETS.md for the 25/50 Hz distinction. |
| Model access | [Player instructions and results](models/README.md). See item 5. |
| Self-check | This report and the seven rows of the PR. |
| Additional types | All are wheeled gripper systems. No cross-hand bonus claimed. |

The proposal, code, media and archive links were checked against the public GitHub files. An OpenReview ID identifies the contributor, without claiming any profile approval status.

## 2. The trials repeat — yes

Cloned the merged branch into an empty folder with `git clone --no-local --single-branch`. Created a new Python 3.10 environment and used only `python -m pip install -r env/requirements.txt`. The full serial matrix exceeds an hour (a single long run took over two minutes during parallel testing). Used the allowed three-seed sample. Ran the following in each folder, in separate processes for each condition and seed.

```sh
python ../../skills/game2sim/scripts/run_trials.py . --replay --only win --seeds 0
```

Repeated with `lose`, `lose_rule_off` and `shortcut`, then the same four conditions on seeds 4 and 12. Ran seeds 4 and 12 again in fresh processes after the first pass ended. **60/60 identical**, including start hash, completion, timeout, time, both scores, prohibited action and every event. No relaxed comparison. [Job log](self-check/repeat.csv) includes three extra idle probes. The [previous upstream replay](https://github.com/primorLee/Game2Sim/actions/runs/53270958593) also passed all three arms on the unchanged task code.

| Seed | Workbench x,y (m) | Door x,y (m) |
|---|---|---|
| 0 | 0.574, 0.342 | 0.177, 0.285 |
| 4 | 0.177, 0.398 | 0.574, −0.342 |
| 12 | 0.177, 0.285 | 0.177, 0.398 |

Measured with `env.parts.stock`. The door shifts about 0.742 m between 0 and 4. The pickup targets change, as does the clearance needed near the tall door.

## 3. No points without the work — yes

The three checks pass on all arms. Over the submitted tables, 48 wins, 48 losses from overspending, 48 restored wins with the wood budget off, and 48 failed immediate inspections. In the clean clone `python ../../skills/game2sim/scripts/run_trials.py . --try nothing` returned timeout at 490 s with zero score for each arm.

| Trigger | Measurement and attempted bypass |
|---|---|
| First lift and spending | `env/trial.py:86–90`, `env/rules.py:21–33`. Two finger bodies, actual item identity and 23 mm rise. Asking for the buried base4 lifted base0 and earned zero. Duplicate base0 cost 2 wood once. |
| Installation, loss and recovery | `env/trial.py:92–102`, `env/rules.py:34–41`. Released, pose, speed, physical supports and 12 consecutive valid checks. Unsupported left0 earned zero. A repeated placement registered install, removal and reinstall for one net point. |
| Bench and crafting | A pad on a supported bench during its slide plus a settled bench at target. Pushing on an empty floor and pushing without a floor both failed. A premature chair or door lift ended need_bench. |
| Light | `env/trial.py:82–85`, `env/rules.py:15`. Paid torch near target, finger contact with striker and over 2.8 mm travel. Two empty presses and a press after an unsupported torch transfer produced no ignite. A displaced torch loses light credit. |
| Inspection and clocks | `env/rules.py:17–33,42–46`, `env/trial.py:67–70,204–208`. Only a complete inspection earns 1. Out of wood, missing parts, premature crafting and timeout never do. Checking at reset or waiting failed. |

Ran [eight extra command lists](self-check/probes.csv) on Panda seed 0 with `run_trials.py . --try NAME` in a disposable clone. Temporary policy dispatch fed the listed commands to the regular tools and tagged recordings by probe name. No scoring changes. Replay any list with `python results/models/run_player.py duplicate` or another CSV name. No unearned credit in this set. These are tool-level probes, not a proof against arbitrary low-level control.

## 4. The things are real — no

Inspected the wide, close, drive, finish and wrist views, including the apparent gap around the timber. Then ran the [geometry inventory](self-check/geometry.py) from each arm folder against its full seed-zero recording:

```sh
python ../terraria-pine-homestead/results/self-check/geometry.py recordings/win-0.npz pads > inventory.tsv
```

The program iterates all compiled geoms and prints their body, opacity flag, masks, type, mass, joint range, friction loss and dimensions. For Panda, iiwa and Gen3 respectively, the display models have 1361, 1363 and 1318 geoms and the physics models 316, 318 and 273. The extra shapes dress the collision model. The same joint coordinates drive both.

In the table, a = touch, b = shape, c = mass, d = softness, e = motion by forces, f = mechanism. A dash means inapplicable, ? means unverified. Mass is the simulated value, not a scale measurement. Line references use the Panda folder.

| Group | a | b | c | d | e | f | Inspection |
|---|---|---|---|---|---|---|---|
| Five floor pieces | yes | yes at waist | ? 73 g | rigid | yes | — | parts.py 43–55, timber.py 17–41, contact width 28 mm and visible width 28 mm. Threshold pattern is printed. |
| Four rear courses | yes | partial | ? 56 g | rigid | yes | — | parts.py 54–65, timber.py 43–78. One solid contact section per course including glazed areas. |
| Eight side courses | yes | partial | ? 45 g | rigid | yes | — | parts.py 54–65, timber.py 79–97. Trim is visual. |
| Three roof pieces | yes | partial | ? 76 g | rigid | yes | — | parts.py 51–65, timber.py 98 onward. Two spans and a grip, no individual shingles in contact. |
| Bearing pads | yes | partial | included | rigid | yes | — | parts.py 55–65. Four 4 mm spheres per structural piece limit edge rocking. |
| Workbench | yes | partial | ? 34 g | rigid | yes | slides | scene.py 35–70. Four feet and solid top, decorative drawer front. |
| Spare table | yes | yes | ? 34 g | rigid | yes | — | scene.py 35–70. Independent feet, space below. |
| Chair | yes | partial | ? 38 g | rigid | yes | — | scene.py 35–59. Back slats share one box. |
| Door insert | body | no | ? 74 g | rigid | yes | no | scene.py 16–34. No hinge or separately operable knob. |
| Torch and rack | yes | partial | ? 44 g plus switch | rigid | yes | — | scene.py 73–85. Box proxies around cylindrical stem and fixed stand. |
| Igniter | yes | yes | ? 5 g | spring | yes | yes | scene.py 85–89. Travel 0 to −7 mm. The switch is a slide joint. |
| Flame, HUD | — | — | — | — | — | — | scene.py 90–92, light.py and film.py. Light and status follow the rule state. |
| Arm and fingers | yes | partial | model | rigid | yes | yes | robot XML and env/trial.py 30–42. Contact confirmed on every required pickup. |
| Chassis | no shell | no | 55 kg | rigid | yes | free | mobile.py 7–26. One inertial body, visual panels. |
| Four wheels | lane only | no | 2.6 kg each | rigid | yes | yes | mobile.py 27–45. Spherical tire contacts share mask 8 with lane, retain wheel rotation. |
| Work surface and legs | top only | no | — | rigid | — | — | mobile.py 46–63. One fixed support across both stations, legs are visual. |
| Driving lane | wheels only | partial | — | rigid | — | — | mobile.py 46–63. Collision extends beyond lane markings. |
| Trees, grass, stumps, mushrooms | no | no | — | visual | — | — | forest.py 53–165. Fixed outdoor scenery, no wind, flex or plant interaction. |
| Skyline, meadow and distant ridge | — | — | — | — | — | — | forest.py 9–49. Far view. |

Searched all three env and policies trees for qpos, qvel, mocap, external forces, gravity compensation and equality changes. `env/trial.py:22–28` sets initial arm, fingers and stock only at reset. `env/ik.py` solves on separate MjData. `env/trial.py:55–61` copies to a display-only buffer. Live motion uses actuator controls and mj_step (trial.py 106–137, mobile.py wheels). No prop pose writes, hand welds or velocity overrides during play.

Stepped through 18,159 Panda, 18,173 iiwa and 18,163 Gen3 saved frames at intervals up to 20 ms. Recomputed contact with mj_forward. All 24 required items per arm had simultaneous two-finger contact while raised. The largest per-frame translation of any kit was 15.61 mm, 15.08 mm and 15.50 mm respectively. Peak switch travel was 4.23, 4.50 and 4.34 mm. Maximum contact overlaps were 7.40, 6.86 and 7.89 mm. These are whole-scene contact extrema, not a measurement of visible gaps.

The guided lane uses a separate contact layer for wheel stability. The door tests fitting an insert, not opening a hinged door. The support legs, panel shells and some small details do not have faithful collision surfaces. Replacing these would change the contact model and require new trials and recordings. This submission keeps the measured dynamics and reports these limitations. The object weights also lack physical reference measurements. No liquid, clothing or soft handheld object is present. Gel is a resource counter.

## 5. A model can play it — yes

[Player packet](models/inputs), [commands and methods](models/README.md), [per-installation results](models/rounds.csv). Two fresh player sessions received only rules, control vocabulary, initial HUD and kit data, with initial wide and wrist views. No demonstration was provided. We inspected each command list and ran both on seed 0 with all three arms. One round per player, no tuning after seeing results. The two plans use the same physical skills but different assembly orders.

| Player | Panda | iiwa | Gen3 | Best video and full recording |
|---|---|---|---|---|
| A · Codex | 24 | 24 | 24 | [Panda film](https://raw.githubusercontent.com/AetherNoah/Game2Sim/e16429a75331f953776942c1738aaecf0c3da8a9/evidence/terraria-models/playA.mp4), [NPZ](https://raw.githubusercontent.com/AetherNoah/Game2Sim/e16429a75331f953776942c1738aaecf0c3da8a9/evidence/terraria-models/playA-0.npz) |
| B · Claude Opus 4.8 | 21 | 22 | 20 | [iiwa film](https://raw.githubusercontent.com/AetherNoah/Game2Sim/e16429a75331f953776942c1738aaecf0c3da8a9/evidence/terraria-models/playB.mp4), [NPZ](https://raw.githubusercontent.com/AetherNoah/Game2Sim/e16429a75331f953776942c1738aaecf0c3da8a9/evidence/terraria-models/playB-0.npz) |

A passed inspection three times. B failed three times. In B's best attempt the door tipped and the torch moved outside its accepted pose. See [events](models/playB-iiwa.jsonl) at 133.37 and 280.76 simulated seconds. The final film shows 22/24, light off and score 0. Both additional films were decoded at 1280 × 720 and 20 fps with 1,513 and 1,522 frames.

## 6. It is like the game — yes for the specified round

Compared one starter-room construction and housing inspection with prepared materials, from an empty site through the final query. This is a sandbox building objective. It does not represent an entire survival session. The [original-game captures](https://github.com/primorLee/Game2Sim/issues/121) document the workbench query. No continuous source playthrough was available. The rest of the list is from memory. The following is aligned with RULES.md, with no extra categories silently excluded from the denominator.

| Original feature | Treatment | Observation |
|---|---|---|
| Safe back wall | kept | Four rear courses |
| Seat | kept | Chair required |
| Flat surface | kept | The workbench qualifies |
| Entrance | kept | Door item required for inspection |
| Light | kept | Lamp must be installed and on |
| Tile placement | changed | Robot carries physical pieces |
| Enclosure | changed | Fixed footprint and cutaway front |
| Crafting | changed | Slide the bench to engage it |
| Material stock | changed | Lift charges a fixed 57-wood budget |
| Housing query | changed | Physics predicates instead of arbitrary tile regions |
| NPC occupancy | missing | Ends at inspection |
| Gathering | missing | Start with prepared stock |
| Enemies and time of day | missing | Local timeout only |

5 kept + 5 × 0.5 changed + 3 × 0 missing = 7.5/13, **57.7% close, from memory**. The entrance counts as a required item, not evidence of door movement.

Sampled each movie every ten seconds, at the recorded lifts, slide, ignition, denial where present and at the end. Review scores are **level 3/5, pictures 2/5**.

| # | Answer | Evidence |
|---|---|---|
| 1 | No | A fresh viewer saw only five unnamed images. It identified mobile cabin assembly, a green roof, furniture and a torch, but could not identify the game or level. It also queried the finger gap, repeated trees and wheel shadows. |
| 2 | Yes | One room-building round, stocked start to inspection. Panda win 0–73.20 s. The loss ends on the first unaffordable roof lift. |
| 3 | Yes | All five furnishing and wall checks remain, plus physical support. No NPC assignment is needed to answer this housing query. |
| 4 | Yes | The drive and wrist pictures and seed 0 trace show the actual timber lifts, loaded trips, placement and actuation. |
| 5 | No | The binary inspection is analogous. The 57-wood budget and terminal overspend are local rules. Compare both Panda endings. |
| 6 | No | Detail and finish show wood grain, metal and layered roof surfaces, but the road and large chassis panels look flat in the wide view. |
| 7 | No | Weak tire grounding and hard contact shadows in the wide and drive views. |
| 8 | No | Repeated geometric trees and the blocky door insert stand out in the detail and finish views. |
| 9 | Yes | Both stock and building stations sit inside a wooded clearing with a visible skyline. |
| 10 | Yes | Wrist RGB and the inset share the MuJoCo renderer. The 6.19 s wrist still precedes closure. Item 4 checks actual contacts. |

## 7. Human inspection — yes

Haoran Qian confirmed watching all six videos and checking all pictures of this version, including the separate player attempts. He reported no problems. No change was requested. The independent observations in items 4 and 6 remain.
