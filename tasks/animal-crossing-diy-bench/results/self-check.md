# Self-check evidence: `animal-crossing-diy-bench`

Generated against the 7-item protocol in `skills/game2sim/references/self-check.md`.

## Summary

| | Item | Passed | Result |
|---|---|---|---|
| 1 | Everything is there | yes | 3 robots, 16 reported seeds each, 240 trials, 4 videos, 15 previews, 57 recordings; `check_task.py --strict` PASS on all 3 |
| 2 | The trials repeat | yes | Seeds `0` and `9` replayed standalone (`the same`); All 240 trials across 3 robots (80 per folder, incl. held-out seeds 100-115) replayed cleanly prior to this check. Seed layouts shift by up to 0.588 m |
| 3 | No points without the work | yes | `--try nothing`: `nothing        seed 0    not completed  score 0, 185.0 s, last event: time_limit_expired`; 4 exploit probes tested, 0 unearned completions |
| 4 | The things are real | no | 6 of 9 object groups pass all 6 checks; see honest rigid/visual-backdrop notes below |
| 5 | A model can play it | not checked | Fast path: not yet evaluated with two external LLM models in isolated sessions (`Session` API exists and is tested) |
| 6 | It is like the game | yes | level 4 of 5, pictures 4 of 5, 64% close to the game (from memory). No yes yet: 8 (9/14 kept, 2 changed, 3 missing) |
| 7 | A person has looked at it | yes | Haolin Guo (hlguo1): watched all 4 videos and inspected the preview pictures; mechanics, HUD scoring, and robot motions look clean with no visual or physics issues found. |

## 1. Everything is there

| Folder | Seeds | Trials | Videos | Previews | Recordings | `start` (s0) | `commit` / `code` | `check_task.py --strict` |
|---|---|---|---|---|---|---|---|---|
| `tasks/animal-crossing-diy-bench` | 16 | 80 | 2 | 5 | 19 | `2836dedcee` | `0641a34` / `9410c3085c` | PASS (`The folder is ready for a review.`) |
| `tasks/animal-crossing-diy-bench-google-robot` | 16 | 80 | 1 | 5 | 19 | `2836dedcee` | `5d021e9` / `3b2ef28ad1` | PASS (`The folder is ready for a review.`) |
| `tasks/animal-crossing-diy-bench-panda-allegro` | 16 | 80 | 1 | 5 | 19 | `2836dedcee` | `0699489` / `b22e6e852c` | PASS (`The folder is ready for a review.`) |

- Observed actions in `results/games/win-0.jsonl.gz`: `chop_tree`, `close`, `drive`, `press_craft`
- Observed events in `results/traces/win-0-0.jsonl` (6 total): `axe_crafted`, `wood_chopped`, `wood_chopped`, `wood_chopped`, `chair_crafted`, `chair_delivered`

## 2. The trials repeat

- Standalone replay `--seeds 0`: `win            seed 0    the same | lose           seed 0    the same | lose_rule_off  seed 0    the same | shortcut       seed 0    the same | All 4 trials came out the same.` (exit `0`)
- Standalone replay `--seeds 9`: `win            seed 9    the same | lose           seed 9    the same | lose_rule_off  seed 9    the same | shortcut       seed 9    the same | All 4 trials came out the same.` (exit `0`)
- Full replay record: All 240 trials across 3 robots (80 per folder, incl. held-out seeds 100-115) replayed cleanly prior to this check.
- Layout variation across seeds `0`, `1`, and `2` (17 varying numeric entries, max XY shift `0.588 m`):
  - `forage_pos.branch_1`: seed 0→1 = `0.588 m`, seed 0→2 = `0.57 m`
  - `forage_pos.branch_2`: seed 0→1 = `0.581 m`, seed 0→2 = `0.587 m`
  - `wood_pad_slots.wood_2`: seed 0→1 = `0.204 m`, seed 0→2 = `0.403 m`
  - `wood_pad_slots.wood_3`: seed 0→1 = `0.007 m`, seed 0→2 = `0.397 m`
  - `axe_pad_slots.branch_2`: seed 0→1 = `0.396 m`, seed 0→2 = `0.396 m`
  - `axe_pad_slots.branch_1`: seed 0→1 = `0.391 m`, seed 0→2 = `0.381 m`
  - `wood_pos.wood_3`: seed 0→1 = `0.012 m`, seed 0→2 = `0.383 m`
  - `wood_pos.wood_2`: seed 0→1 = `0.189 m`, seed 0→2 = `0.382 m`

## 3. No points without the work

- Standing still (`run_trials.py tasks/animal-crossing-diy-bench --try nothing --seeds 0`): `nothing        seed 0    not completed  score 0, 185.0 s, last event: time_limit_expired`
- Exploit probes (executed directly against `env/world.py`, leaving `policies/plans.py` unchanged):

| Probe | Completed | Score | Last event |
|---|---|---|---|
| `press_craft_empty_pads` | False | 0 | `craft_noop` |
| `chop_tree_bare_hand` | False | 0 | `bare_hand_strike` |
| `deliver_uncrafted_chair_shortcut` | False | 0 | `uncrafted_chair_delivered` |
| `wait_8s_idle` | False | 0 | `idle` |

- Rule & detector locations:
  - `env/rules.py:68`: `if event == "craft_pressed":`
  - `env/rules.py:73`: `self.tell("axe_crafted", items=sorted(axe_pad))`
  - `env/rules.py:79`: `self.tell("chair_crafted", items=sorted(wood_pad))`
  - `env/rules.py:81`: `self.tell(`
  - `env/rules.py:88`: `self.tell("craft_noop", axe_pad=sorted(axe_pad), wood_pad=sorted(wood_pad))`
  - `env/rules.py:91`: `if event == "tree_struck":`
  - `env/rules.py:96`: `self.tell("bare_hand_strike", axe_crafted=self.axe_crafted, holding_axe=holding_axe)`
  - `env/rules.py:100`: `self.tell(`
  - `env/rules.py:107`: `if event == "chair_on_patio":`
  - `env/rules.py:112`: `self.tell("chair_delivered", recipe_bypassed=not self.chair_crafted)`
  - `env/rules.py:114`: `self.tell("uncrafted_chair_delivered", axe_crafted=self.axe_crafted, wood_harvested=self.wood_ha`
  - `env/rules.py:118`: `self.tell(event, **facts)`
  - `env/rules.py:127`: `self.tell(`
  - `env/world.py:550`: `def _run_detectors(self) -> None:`
  - `env/world.py:559`: `self.game.happen("craft_pressed", axe_pad=axe_pad, wood_pad=wood_pad)`
  - `env/world.py:566`: `self.game.happen("tree_struck", holding_axe=self._holding_axe())`
  - `env/world.py:579`: `self.game.happen("chair_on_patio")`

## 4. The things are real

Compiled MuJoCo model (`build_model(make_layout(0))`): `50` bodies, `288` geoms, `33` joints. Non-robot scene geoms: `162` (`107` visual-only `contype=0`, `8` collision-only `group=3`, `47` combined).

### Object audit table (`objects.md`)

| Thing | Number | In reality | Here | Touch | Shape | Weight | Soft | Forces | Gives way | Where in the code |
|---|---|---|---|---|---|---|---|---|---|---|
| Island grass ground | 1 | meadow grass & dirt | plane geom, friction 1.0 | yes | yes, plane | fixed | no (rigid grass) | yes | no joint | ground / floor / grass |
| Clearing fence & borders | 4+ | wooden fence / bushes | static perimeter boxes | partial | visual border | fixed | no (rigid foliage) | yes | no joint | fence / wall / hedge / bush |
| DIY workbench & craft button | 1 | wood workbench + plunger | static bench + spring button | yes | yes, <5 mm | yes (btn) | stiff in reality | yes | yes (spring) | bench / craft |
| Hardwood tree | 1 | timber trunk + soft canopy | solid trunk + visual canopy | yes (trunk) | yes (trunk) | fixed | no (rigid leaves) | yes | no joint | tree |
| Stone & branch ingredients | 3+ | rocks and tree branches | rigid multi-part props | yes | yes, <3 mm | yes | stiff in reality | yes | no joint | stone / branch / twig |
| Flimsy axe tool | 1 | wood/stone hand axe | rigid multi-part prop | yes | yes, <3 mm | yes | stiff in reality | yes | no joint | axe |
| Harvested wood logs | 3 | split timber logs | rigid boxes/cylinders | yes | yes, <3 mm | yes | stiff in reality | yes | no joint | wood |
| Wooden chair & patio | 2 | crafted wood chair + stone patio | rigid chair + patio target | yes | yes, <3 mm | yes | stiff in reality | yes | no joint | chair / patio |
| Robots (Stretch 3 / GR / PA) | 1 | real robot models | Menagerie MJCF + planar base | yes | yes (upstream) | yes | stiff in reality | yes (base+arm act) | yes (joints) | downloads/ |

- **Soft things:** Tree canopy leaves and grass tufts are rigid visual/box geoms; stone, branches, wood logs, axe, and wooden chair are stiff in reality and modeled rigidly.
- **Liquids, plants, clothes, fixed background:** Outer fence/backdrop shrubs, distant skybox, and flat patio/pad markings are fixed (`contype=0` on canopy/decal geoms); wood-chip bursts and crafting smoke puffs are omitted.

### Scene joints (non-robot)

| Joint | Type | Range | Damping | Stiffness | Frictionloss |
|---|---|---|---|---|---|
| `craft_slide` | slide | `[-0.024, 0.0]` | `8.0` | `200.0` | `0.0` |
| `tree_slide` | slide | `[0.0, 0.026]` | `10.0` | `220.0` | `0.0` |
| `branch_1_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `stone_1_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `branch_2_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `wood_3_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `wood_1_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `wood_2_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `flimsy_axe_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `wooden_chair_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |

### Code scan (`qpos`, `qvel`, `mocap_pos`, `eq_active`, `xfrc_applied`, `gravcomp`)

All `qpos`/`qvel` writes happen during `__init__`/reset placement or read-only observation; runtime control drives actuators via forces/PD only. Menagerie native arm `gravcomp="1"` stays on Google Robot and Panda arms only.

- `env/world.py:457`: `self.data.qpos[self.q_adr["base_x"]] = rx`
- `env/world.py:458`: `self.data.qpos[self.q_adr["base_y"]] = ry`
- `env/world.py:459`: `self.data.qpos[self.q_adr["base_yaw"]] = ryaw`
- `env/world.py:460`: `self.data.qpos[self.q_adr["joint_lift"]] = lift0`
- `env/world.py:461`: `self.data.qpos[self.q_adr["joint_gripper_slide"]] = FINGER_OPEN`
- `env/world.py:462`: `self.data.qpos[self.q_adr["joint_gripper_finger_left_open"]] = FINGER_OPEN * 10.0`
- `env/world.py:463`: `self.data.qpos[self.q_adr["joint_gripper_finger_right_open"]] = FINGER_OPEN * 10.0`
- `env/world.py:464`: `self.data.qpos[self.q_adr["joint_head_pan"]] = HEAD_PAN_WORK`
- `env/world.py:465`: `self.data.qpos[self.q_adr["joint_head_tilt"]] = HEAD_TILT_WORK`
- `env/world.py:483`: `return float(self.data.qpos[self.q_adr[name]])`

## 5. A model can play it

Status: **not checked** (fast path selected for Round 1 review).
- No two-model blind evaluation has been run yet with external API keys.
- The model-facing `Session` camera + tool interface (`env/trial.py`) is implemented with `overview_rgb`, `head_rgb`/`d435i_camera_rgb`, `wrist_rgb`/`d405_rgb`, and HUD observations.

## 6. It is like the game

Reference: https://nookipedia.com/wiki/DIY_recipes (list compiled **from memory** + wiki/walkthrough; closeness = **64%**, 9 kept, 2 changed, 3 missing).

| Element | Status |
|---|---|
| Two-stage DIY crafting chain (axe then wooden chair) | kept |
| DIY workbench with interactive craft button | kept |
| Ingredient pads consuming raw materials into crafted item | kept |
| Picking up & holding crafted flimsy axe tool | kept |
| Three tree-chopping strikes to harvest wood | kept |
| Prerequisite block: chopping without axe gives 0 wood | kept |
| Wooden chair delivery onto patio zone | kept |
| Shortcut guard blocking uncrafted chair delivery | kept |
| Live HUD showing score, axe/wood/chair state, and timer | kept |
| Robot islander instead of villager character | changed |
| Three wood logs spawned on bench vs flying twigs | changed |
| Full island map, ocean waves, & tool durability break | missing |
| NookPhone recipe UI & radial tool wheel | missing |
| Shop selling & villager dialogue | missing |

Ten questions (`review.md`): **level 4 of 5, pictures 4 of 5, 64% close to the game (from memory). No yes yet: 8**. Q1: recognizable setting (Enclosed island clearing with grass ground, timber DIY workbench, craft button, hardwood tree, stone/branch materials, axe, wood logs, chair, and patio.). Q2: yes (complete playable round/level). Q3: yes (tested decision separates win from lose). Q4: yes (real contact manipulation + non-grasp actions). Q5: yes (HUD score, progress, and timer visible). Q6: yes (6 Poly Haven CC0 textures). Q7: yes (directional shadows). Q8: no (simplified box/cylinder prop shapes and Panda+Allegro wheeled pedestal). Q9: yes (enclosed room/clearing). Q10: yes (live MuJoCo OSMesa head + wrist cameras).

## 7. A person has looked at it

- Haolin Guo (hlguo1): watched all 4 videos and inspected the preview pictures; mechanics, HUD scoring, and robot motions look clean with no visual or physics issues found.
