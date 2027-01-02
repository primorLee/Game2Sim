# Self-check evidence: `papas-burgeria-grill-tickets`

Generated against the 7-item protocol in `skills/game2sim/references/self-check.md`.

## Summary

| | Item | Passed | Result |
|---|---|---|---|
| 1 | Everything is there | yes | 3 robots, 16 reported seeds each, 240 trials, 4 videos, 15 previews, 57 recordings; `check_task.py --strict` PASS on all 3 |
| 2 | The trials repeat | yes | Seeds `0` and `9` replayed standalone (`the same`); All 288 trials across 3 robots (96 per folder, incl. held-out seeds 100-115) replayed cleanly prior to this check. Seed layouts shift by up to 0.349 m |
| 3 | No points without the work | yes | `--try nothing`: `nothing        seed 0    not completed  score 0, 224.0 s, last event: order_deadline_expired`; 4 exploit probes tested, 0 unearned completions |
| 4 | The things are real | no | 5 of 8 object groups pass all 6 checks; see honest rigid/visual-backdrop notes below |
| 5 | A model can play it | not checked | Fast path: not yet evaluated with two external LLM models in isolated sessions (`Session` API exists and is tested) |
| 6 | It is like the game | yes | level 4 of 5, pictures 4 of 5, 64% close to the game (from memory). No yes yet: 8 (9/14 kept, 2 changed, 3 missing) |
| 7 | A person has looked at it | yes | Haolin Guo (hlguo1): watched all 4 videos and inspected the preview pictures; mechanics, HUD scoring, and robot motions look clean with no visual or physics issues found. |

## 1. Everything is there

| Folder | Seeds | Trials | Videos | Previews | Recordings | `start` (s0) | `commit` / `code` | `check_task.py --strict` |
|---|---|---|---|---|---|---|---|---|
| `tasks/papas-burgeria-grill-tickets` | 16 | 80 | 2 | 5 | 19 | `93c61b71d9` | `6a4dc0a` / `09cccff5b9` | PASS (`The folder is ready for a review.`) |
| `tasks/papas-burgeria-grill-tickets-google-robot` | 16 | 80 | 1 | 5 | 19 | `93c61b71d9` | `0b21a79` / `3331bc09cb` | PASS (`The folder is ready for a review.`) |
| `tasks/papas-burgeria-grill-tickets-panda-allegro` | 16 | 80 | 1 | 5 | 19 | `93c61b71d9` | `7e58190` / `9e3c3324c7` | PASS (`The folder is ready for a review.`) |

- Observed actions in `results/games/win-0.jsonl.gz`: `close`, `drive`, `press_bell`
- Observed events in `results/traces/win-0-0.jsonl` (10 total): `patty_cooked`, `patty_cooked`, `patty_cooked`, `bell_pressed`, `ticket_served`, `bell_pressed`, `ticket_served`, `bell_pressed`, `ticket_served`, `completed`

## 2. The trials repeat

- Standalone replay `--seeds 0`: `win            seed 0    the same | lose           seed 0    the same | lose_rule_off  seed 0    the same | shortcut       seed 0    the same | All 4 trials came out the same.` (exit `0`)
- Standalone replay `--seeds 9`: `win            seed 9    the same | lose           seed 9    the same | lose_rule_off  seed 9    the same | shortcut       seed 9    the same | All 4 trials came out the same.` (exit `0`)
- Full replay record: All 288 trials across 3 robots (96 per folder, incl. held-out seeds 100-115) replayed cleanly prior to this check.
- Layout variation across seeds `0`, `1`, and `2` (20 varying numeric entries, max XY shift `0.349 m`):
  - `items.cheese`: seed 0→1 = `0.004 m`, seed 0→2 = `0.349 m`
  - `items.bbun_1`: seed 0→1 = `0.348 m`, seed 0→2 = `0.348 m`
  - `items.lettuce`: seed 0→1 = `0.163 m`, seed 0→2 = `0.342 m`
  - `items.bbun_2`: seed 0→1 = `0.341 m`, seed 0→2 = `0.331 m`
  - `robot`: seed 0→1 = `0.243 m`, seed 0→2 = `0.095 m`
  - `items.patty_1`: seed 0→1 = `0.177 m`, seed 0→2 = `0.017 m`
  - `items.patty_2`: seed 0→1 = `0.177 m`, seed 0→2 = `0.013 m`
  - `items.tbun_1`: seed 0→1 = `0.006 m`, seed 0→2 = `0.17 m`

## 3. No points without the work

- Standing still (`run_trials.py tasks/papas-burgeria-grill-tickets --try nothing --seeds 0`): `nothing        seed 0    not completed  score 0, 224.0 s, last event: order_deadline_expired`
- Exploit probes (executed directly against `env/world.py`, leaving `policies/plans.py` unchanged):

| Probe | Completed | Score | Last event |
|---|---|---|---|
| `press_bell_immediately` | False | 0 | `wrong_stack_order` |
| `wait_10s_idle` | False | 0 | `idle` |
| `serve_raw_patty_shortcut` | False | 0 | `shift_failed_bad_orders` |
| `drive_then_bell_no_cooking` | False | 0 | `wrong_stack_order` |

- Rule & detector locations:
  - `env/rules.py:73`: `self.tell("completed", served=len(self.served_tickets), cooked=len(self.cooked_patties))`
  - `env/rules.py:76`: `self.tell(`
  - `env/rules.py:87`: `if event == "patty_cooked":`
  - `env/rules.py:91`: `self.tell(event, **facts)`
  - `env/rules.py:94`: `if event == "patty_burned":`
  - `env/rules.py:98`: `self.tell(event, **facts)`
  - `env/rules.py:101`: `if event == "bell_pressed":`
  - `env/rules.py:102`: `self.tell(event, **facts)`
  - `env/rules.py:115`: `self.tell(`
  - `env/rules.py:128`: `self.tell("cook_check_bypassed", ticket=ticket, patty=patty, reason="burned")`
  - `env/rules.py:129`: `self.tell("ticket_served", ticket=ticket, patty=patty, topping=actual_top)`
  - `env/rules.py:132`: `self.tell(`
  - `env/rules.py:144`: `self.tell("cook_check_bypassed", ticket=ticket, patty=patty, reason="undercooked")`
  - `env/rules.py:145`: `self.tell("ticket_served", ticket=ticket, patty=patty, topping=actual_top)`
  - `env/rules.py:148`: `self.tell(`
  - `env/rules.py:160`: `self.tell("ticket_served", ticket=ticket, patty=patty, topping=actual_top)`
  - `env/rules.py:168`: `self.tell(event, **facts)`
  - `env/rules.py:172`: `self.tell(event, **facts)`
  - `env/rules.py:181`: `self.tell(`
  - `env/world.py:529`: `def _run_detectors(self) -> None:`
  - `env/world.py:537`: `self.game.happen(ev, patty=name, **tracker.snapshot())`
  - `env/world.py:550`: `self.game.happen(`

## 4. The things are real

Compiled MuJoCo model (`build_model(make_layout(0))`): `52` bodies, `368` geoms, `36` joints. Non-robot scene geoms: `242` (`213` visual-only `contype=0`, `12` collision-only `group=3`, `17` combined).

### Object audit table (`objects.md`)

| Thing | Number | In reality | Here | Touch | Shape | Weight | Soft | Forces | Gives way | Where in the code |
|---|---|---|---|---|---|---|---|---|---|---|
| Floor | 1 | tiled diner floor | plane geom, friction 1.0 | yes | yes, plane | fixed | stiff in reality | yes | no joint | floor_main |
| Kitchen walls & trim | 4+ | painted/tiled diner walls | visual backdrop boxes (contype=0) | no | visual only | fixed | stiff in reality | yes | no joint | wall_ |
| Grill station & prep counters | 2+ | stainless grill & prep counter | static box geoms with friction | yes | yes, <5 mm | fixed | stiff in reality | yes | no joint | grill / counter |
| Beef patties | 3 | soft ground beef (~0.12 kg) | rigid cylinder/box with handle | yes | yes, <3 mm | yes | no (rigid) | yes | no joint | patty_ |
| Burger buns & toppings | 6+ | soft bread/lettuce/tomato/cheese | rigid boxes/cylinders | yes | yes, <3 mm | yes | no (rigid) | yes | no joint | bun / top_ / lettuce / tomato / cheese |
| Plates / trays | 3 | stoneware/plastic plates | box pads / static target zones | yes | yes, <5 mm | fixed/rigid | stiff in reality | yes | no joint | plate / tray / zone |
| Service bell | 1 | spring plunger bell (~0.15 kg) | slide joint + spring return | yes | yes, <3 mm | yes | stiff in reality | yes | yes (spring) | bell |
| Robots (Stretch 3 / GR / PA) | 1 | real robot models | Menagerie MJCF + planar base | yes | yes (upstream) | yes | stiff in reality | yes (base+arm act) | yes (joints) | downloads/ |

- **Soft things:** Beef patties, burger buns, and lettuce/tomato/cheese slices are rigid multi-part boxes/cylinders (`contype=1`, no `flexcomp` or soft-body solver).
- **Liquids, plants, clothes, fixed background:** Outer room walls, ceiling lights, ticket cards, and decorative trim are fixed static geometry (`contype=0` on perimeter backdrops and decals); grease/condiment puddles and sauce streams are omitted.

### Scene joints (non-robot)

| Joint | Type | Range | Damping | Stiffness | Frictionloss |
|---|---|---|---|---|---|
| `bell_slide` | slide | `[-0.024, 0.0]` | `8.0` | `200.0` | `0.0` |
| `bbun_1_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `bbun_3_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `bbun_2_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `patty_3_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `patty_2_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `patty_1_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `cheese_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `tomato_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `lettuce_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `tbun_1_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `tbun_3_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `tbun_2_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |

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

Reference: https://fliplinestudios.fandom.com/wiki/Papa%27s_Burgeria (list compiled **from memory** + wiki/walkthrough; closeness = **64%**, 9 kept, 2 changed, 3 missing).

| Element | Status |
|---|---|
| Order rail with 3 customer tickets and deadlines | kept |
| Flat-top grill with sizzling cook zones | kept |
| Double-sided patty cooking (both sides required) | kept |
| Spatula flipping action between cook sides | kept |
| Overcooking/burning penalty for late removal | kept |
| Ticket-matched condiment/topping stack order | kept |
| Service bell to submit finished ticket | kept |
| Live HUD showing score, cook timers, and deadlines | kept |
| Interleaving advantage over serial cooking | kept |
| Robot embodiment (Stretch 3 / GR / PA vs human cook) | changed |
| Visual grilling surface vs per-pixel browning shader | changed |
| Customer lobby queue & tip percent minigame | missing |
| Sauce squirt bottles & grill station transitions | missing |
| Day-end shift summary & shop upgrades | missing |

Ten questions (`review.md`): **level 4 of 5, pictures 4 of 5, 64% close to the game (from memory). No yes yet: 8**. Q1: recognizable setting (Enclosed diner kitchen with tiled wall, steel grill hood, prep counter, ticket rail, 3 burger stacks, and bell.). Q2: yes (complete playable round/level). Q3: yes (tested decision separates win from lose). Q4: yes (real contact manipulation + non-grasp actions). Q5: yes (HUD score, progress, and timer visible). Q6: yes (6 Poly Haven CC0 textures). Q7: yes (directional shadows). Q8: no (simplified box/cylinder prop shapes and Panda+Allegro wheeled pedestal). Q9: yes (enclosed room/clearing). Q10: yes (live MuJoCo OSMesa head + wrist cameras).

## 7. A person has looked at it

- Haolin Guo (hlguo1): watched all 4 videos and inspected the preview pictures; mechanics, HUD scoring, and robot motions look clean with no visual or physics issues found.
