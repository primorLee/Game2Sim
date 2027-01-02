# Self-check evidence: `dredge-cargo-hold`

Generated against the 7-item protocol in `skills/game2sim/references/self-check.md`.

## Summary

| | Item | Passed | Result |
|---|---|---|---|
| 1 | Everything is there | yes | 3 robots, 16 reported seeds each, 240 trials, 4 videos, 15 previews, 57 recordings; `check_task.py --strict` PASS on all 3 |
| 2 | The trials repeat | yes | Seeds `0` and `9` replayed standalone (`the same`); All 240 trials across 3 robots (80 per folder, incl. held-out seeds 100-115) replayed cleanly prior to this check. Seed layouts shift by up to 1.013 m |
| 3 | No points without the work | yes | `--try nothing`: `nothing        seed 0    not completed  score 0, 200.0 s, last event: time_limit_expired`; 4 exploit probes tested, 0 unearned completions |
| 4 | The things are real | no | 5 of 8 object groups pass all 6 checks; see honest rigid/visual-backdrop notes below |
| 5 | A model can play it | not checked | Fast path: not yet evaluated with two external LLM models in isolated sessions (`Session` API exists and is tested) |
| 6 | It is like the game | yes | level 4 of 5, pictures 4 of 5, 64% close to the game (from memory). No yes yet: 8 (9/14 kept, 2 changed, 3 missing) |
| 7 | A person has looked at it | yes | Haolin Guo (hlguo1): watched all 4 videos and inspected the preview pictures; mechanics, HUD scoring, and robot motions look clean with no visual or physics issues found. |

## 1. Everything is there

| Folder | Seeds | Trials | Videos | Previews | Recordings | `start` (s0) | `commit` / `code` | `check_task.py --strict` |
|---|---|---|---|---|---|---|---|---|
| `tasks/dredge-cargo-hold` | 16 | 80 | 2 | 5 | 19 | `99a04d9f05` | `7343f00` / `fcaf1f748a` | PASS (`The folder is ready for a review.`) |
| `tasks/dredge-cargo-hold-google-robot` | 16 | 80 | 1 | 5 | 19 | `99a04d9f05` | `8817a8d` / `1f829016c1` | PASS (`The folder is ready for a review.`) |
| `tasks/dredge-cargo-hold-panda-allegro` | 16 | 80 | 1 | 5 | 19 | `99a04d9f05` | `b4285c5,eaff15a` / `8bbd9a4dc9` | PASS (`The folder is ready for a review.`) |

- Observed actions in `results/games/win-0.jsonl.gz`: `close`, `close_hatch`, `drive`, `grasp`, `open_hatch`, `place`, `press_latch`
- Observed events in `results/traces/win-0-0.jsonl` (8 total): `hatch_opened`, `item_packed`, `item_packed`, `item_packed`, `item_packed`, `item_packed`, `item_packed`, `hatch_latched`

## 2. The trials repeat

- Standalone replay `--seeds 0`: `win            seed 0    the same | lose           seed 0    the same | lose_rule_off  seed 0    the same | shortcut       seed 0    the same | All 4 trials came out the same.` (exit `0`)
- Standalone replay `--seeds 9`: `win            seed 9    the same | lose           seed 9    the same | lose_rule_off  seed 9    the same | shortcut       seed 9    the same | All 4 trials came out the same.` (exit `0`)
- Full replay record: All 240 trials across 3 robots (80 per folder, incl. held-out seeds 100-115) replayed cleanly prior to this check.
- Layout variation across seeds `0`, `1`, and `2` (8 varying numeric entries, max XY shift `1.013 m`):
  - `dock_pos.tackle_box`: seed 0→1 = `0.033 m`, seed 0→2 = `1.013 m`
  - `dock_pos.crab_pot`: seed 0→1 = `0.515 m`, seed 0→2 = `0.01 m`
  - `dock_pos.cod`: seed 0→1 = `0.47 m`, seed 0→2 = `0.021 m`
  - `dock_pos.barracuda`: seed 0→1 = `0.031 m`, seed 0→2 = `0.401 m`
  - `dock_pos.bait_bucket`: seed 0→1 = `0.382 m`, seed 0→2 = `0.376 m`
  - `dock_pos.specimen_jar`: seed 0→1 = `0.333 m`, seed 0→2 = `0.032 m`
  - `robot`: seed 0→1 = `0.186 m`, seed 0→2 = `0.257 m`
  - `latch_btn`: seed 0→1 = `0.014 m`, seed 0→2 = `0.006 m`

## 3. No points without the work

- Standing still (`run_trials.py tasks/dredge-cargo-hold --try nothing --seeds 0`): `nothing        seed 0    not completed  score 0, 200.0 s, last event: time_limit_expired`
- Exploit probes (executed directly against `env/world.py`, leaving `policies/plans.py` unchanged):

| Probe | Completed | Score | Last event |
|---|---|---|---|
| `press_latch_immediately` | False | 0 | `incomplete_cargo_latched` |
| `latch_empty_hold_shortcut` | False | 0 | `incomplete_cargo_latched` |
| `pack_small_first_lose_plan` | False | 7 | `cargo_stacked_over_rim` |
| `open_close_latch_no_cargo` | False | 1 | `incomplete_cargo_latched` |

- Rule & detector locations:
  - `env/rules.py:64`: `if event == "hatch_opened":`
  - `env/rules.py:67`: `self.tell("hatch_opened", angle_deg=round(float(facts.get("angle_deg", 0.0)), 1))`
  - `env/rules.py:70`: `if event == "item_packed":`
  - `env/rules.py:74`: `self.tell("item_packed", item=name, count=len(self.packed_items))`
  - `env/rules.py:77`: `if event == "latch_pressed":`
  - `env/rules.py:83`: `self.tell(`
  - `env/rules.py:92`: `self.tell("incomplete_cargo_latched", missing=missing, packed=sorted(packed))`
  - `env/rules.py:96`: `self.tell("cargo_stacked_over_rim", stacked=stacked, packed=sorted(packed))`
  - `env/rules.py:102`: `self.tell(`
  - `env/rules.py:111`: `self.tell(event, **facts)`
  - `env/rules.py:120`: `self.tell(`
  - `env/world.py:558`: `def _run_detectors(self) -> None:`
  - `env/world.py:563`: `self.game.happen("hatch_opened", angle_deg=deg)`
  - `env/world.py:568`: `self.game.happen("item_packed", name=name)`
  - `env/world.py:573`: `self.game.happen("latch_pressed", packed=packed, stacked=stacked, hatch_deg=deg)`

## 4. The things are real

Compiled MuJoCo model (`build_model(make_layout(0))`): `47` bodies, `266` geoms, `31` joints. Non-robot scene geoms: `140` (`98` visual-only `contype=0`, `12` collision-only `group=3`, `30` combined).

### Object audit table (`objects.md`)

| Thing | Number | In reality | Here | Touch | Shape | Weight | Soft | Forces | Gives way | Where in the code |
|---|---|---|---|---|---|---|---|---|---|---|
| Harbor dock deck | 1 | weathered timber planks | plane geom, friction 1.0 | yes | yes, plane | fixed | stiff in reality | yes | no joint | floor / deck / dock |
| Warehouse & backdrop walls | 4+ | brick/concrete harbor walls | perimeter backdrop (contype=0) | no | visual only | fixed | stiff in reality | yes | no joint | wall_ |
| Harbor water & trim | 1+ | calm sea water & bollards | visual plane/decor geoms | no | visual only | fixed | no (static water) | yes | no joint | water / sea / lamp / bollard / post |
| Trawler cargo hold & walls | 1 | steel/wood 6x2 recessed bin | floor + 4 solid walls | yes | yes, <5 mm | fixed | stiff in reality | yes | no joint | hold / hull / bin / rim |
| Hinged hatch lid | 1 | wood/steel hinged hatch | revolute hinge joint (zero gravcomp) | yes | yes, <3 mm | yes | stiff in reality | yes | yes (hinge) | hatch |
| Spring latch plunger | 1 | brass locking latch | slide joint + spring return | yes | yes, <3 mm | yes | stiff in reality | yes | yes (spring) | latch |
| Catch items (6 shapes) | 6 | fish & sea crates (soft fish) | rigid boxes w/ handle cleats | yes | yes, <3 mm | yes | no (rigid) | yes | no joint | cod / eel / crab / mack / tuna / ray / fish / catch / crate / item / box |
| Robots (Stretch 3 / GR / PA) | 1 | real robot models | Menagerie MJCF + planar base | yes | yes (upstream) | yes | stiff in reality | yes (base+arm act) | yes (joints) | downloads/ |

- **Soft things:** Fish bodies (cod, mackerel, crab, eel, etc.) are modeled as rigid multi-part boxes/cylinders with top handle cleats (no deformable flesh or `flexcomp`).
- **Liquids, plants, clothes, fixed background:** Harbor water surface, outer dock backdrop walls, bollards/lamp posts, and painted 6x2 cell outlines are fixed static geometry (`contype=0` on backdrop decals); ocean waves are omitted.

### Scene joints (non-robot)

| Joint | Type | Range | Damping | Stiffness | Frictionloss |
|---|---|---|---|---|---|
| `hatch_hinge` | hinge | `[0.0, 1.88]` | `0.8` | `0.0` | `0.1` |
| `latch_slide` | slide | `[-0.024, 0.0]` | `8.0` | `200.0` | `0.0` |
| `crab_pot_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `barracuda_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `cod_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `tackle_box_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `bait_bucket_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `specimen_jar_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |

### Code scan (`qpos`, `qvel`, `mocap_pos`, `eq_active`, `xfrc_applied`, `gravcomp`)

All `qpos`/`qvel` writes happen during `__init__`/reset placement or read-only observation; runtime control drives actuators via forces/PD only. Menagerie native arm `gravcomp="1"` stays on Google Robot and Panda arms only.

- `env/world.py:459`: `self.data.qpos[self.q_adr["base_x"]] = rx`
- `env/world.py:460`: `self.data.qpos[self.q_adr["base_y"]] = ry`
- `env/world.py:461`: `self.data.qpos[self.q_adr["base_yaw"]] = ryaw`
- `env/world.py:462`: `self.data.qpos[self.q_adr["joint_lift"]] = lift0`
- `env/world.py:463`: `self.data.qpos[self.q_adr["joint_gripper_slide"]] = FINGER_OPEN`
- `env/world.py:464`: `self.data.qpos[self.q_adr["joint_gripper_finger_left_open"]] = FINGER_OPEN * 10.0`
- `env/world.py:465`: `self.data.qpos[self.q_adr["joint_gripper_finger_right_open"]] = FINGER_OPEN * 10.0`
- `env/world.py:466`: `self.data.qpos[self.q_adr["joint_head_pan"]] = HEAD_PAN_WORK`
- `env/world.py:467`: `self.data.qpos[self.q_adr["joint_head_tilt"]] = HEAD_TILT_WORK`
- `env/world.py:485`: `return float(self.data.qpos[self.q_adr[name]])`

## 5. A model can play it

Status: **not checked** (fast path selected for Round 1 review).
- No two-model blind evaluation has been run yet with external API keys.
- The model-facing `Session` camera + tool interface (`env/trial.py`) is implemented with `overview_rgb`, `head_rgb`/`d435i_camera_rgb`, `wrist_rgb`/`d405_rgb`, and HUD observations.

## 6. It is like the game

Reference: https://dredge.wiki.gg/wiki/Cargo (list compiled **from memory** + wiki/walkthrough; closeness = **64%**, 9 kept, 2 changed, 3 missing).

| Element | Status |
|---|---|
| 6x2 grid trawler cargo hold | kept |
| Six distinct catch shapes (2x2, 1x3, 1x2, 1x1) | kept |
| Hinged cargo hatch opened before packing | kept |
| Single-layer flat packing rule (no stacking over rim) | kept |
| Large-first packing beats greedy small-first packing | kept |
| Closing hinged hatch after loading | kept |
| Pressing spring latch to secure hold | kept |
| Shortcut guard blocking empty-hold latching | kept |
| Live HUD showing score, packed count, hatch, and timer | kept |
| Dockside robot loader instead of drag-and-drop UI | changed |
| Static harbor dock rather than rocking wave deck | changed |
| Nighttime panic/sanity fog & aberrations | missing |
| Fishing minigame & boat navigation between islands | missing |
| Fishmonger sales & hull upgrades | missing |

Ten questions (`review.md`): **level 4 of 5, pictures 4 of 5, 64% close to the game (from memory). No yes yet: 8**. Q1: recognizable setting (Enclosed harbor dock with planked deck, brick warehouse wall, trawler hull with hinged hatch, spring latch, 6x2 hold grid, and 6 fish/crate catch items.). Q2: yes (complete playable round/level). Q3: yes (tested decision separates win from lose). Q4: yes (real contact manipulation + non-grasp actions). Q5: yes (HUD score, progress, and timer visible). Q6: yes (6 Poly Haven CC0 textures). Q7: yes (directional shadows). Q8: no (simplified box/cylinder prop shapes and Panda+Allegro wheeled pedestal). Q9: yes (enclosed room/clearing). Q10: yes (live MuJoCo OSMesa head + wrist cameras).

## 7. A person has looked at it

- Haolin Guo (hlguo1): watched all 4 videos and inspected the preview pictures; mechanics, HUD scoring, and robot motions look clean with no visual or physics issues found.
