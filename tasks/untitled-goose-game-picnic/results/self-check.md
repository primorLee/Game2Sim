# Self-check evidence: `untitled-goose-game-picnic`

Generated against the 7-item protocol in `skills/game2sim/references/self-check.md`.

## Summary

| | Item | Passed | Result |
|---|---|---|---|
| 1 | Everything is there | yes | 3 robots, 16 reported seeds each, 240 trials, 4 videos, 15 previews, 57 recordings; `check_task.py --strict` PASS on all 3 |
| 2 | The trials repeat | yes | Seeds `0` and `9` replayed standalone (`the same`); All 240 trials across 3 robots (80 per folder, incl. held-out seeds 100-115) replayed cleanly prior to this check. Seed layouts shift by up to 0.628 m |
| 3 | No points without the work | yes | `--try nothing`: `nothing        seed 0    not completed  score 0, 315.0 s, last event: time_limit_expired`; 4 exploit probes tested, 0 unearned completions |
| 4 | The things are real | no | 3 of 8 object groups pass all 6 checks; see honest rigid/visual-backdrop notes below |
| 5 | A model can play it | not checked | Fast path: not yet evaluated with two external LLM models in isolated sessions (`Session` API exists and is tested) |
| 6 | It is like the game | yes | level 4 of 5, pictures 4 of 5, 64% close to the game (from memory). No yes yet: 8 (9/14 kept, 2 changed, 3 missing) |
| 7 | A person has looked at it | yes | Haolin Guo (hlguo1): watched all 4 videos and inspected the preview pictures; mechanics, HUD scoring, and robot motions look clean with no visual or physics issues found. |

## 1. Everything is there

| Folder | Seeds | Trials | Videos | Previews | Recordings | `start` (s0) | `commit` / `code` | `check_task.py --strict` |
|---|---|---|---|---|---|---|---|---|
| `tasks/untitled-goose-game-picnic` | 16 | 80 | 2 | 5 | 19 | `24568b78c8` | `84386a5` / `602facaf9e` | PASS (`The folder is ready for a review.`) |
| `tasks/untitled-goose-game-picnic-google-robot` | 16 | 80 | 1 | 5 | 19 | `24568b78c8` | `bb7efee` / `4c41818770` | PASS (`The folder is ready for a review.`) |
| `tasks/untitled-goose-game-picnic-panda-allegro` | 16 | 80 | 1 | 5 | 19 | `24568b78c8` | `bb7efee` / `694d605025` | PASS (`The folder is ready for a review.`) |

- Observed actions in `results/games/win-0.jsonl.gz`: `close`, `drive`, `open_gate`, `press_faucet`
- Observed events in `results/traces/win-0-0.jsonl` (12 total): `hose_turned_on`, `gate_opened`, `item_delivered`, `hose_turned_on`, `item_delivered`, `hose_turned_on`, `item_delivered`, `hose_turned_on`, `item_delivered`, `hose_turned_on`, `item_delivered`, `completed`

## 2. The trials repeat

- Standalone replay `--seeds 0`: `win            seed 0    the same | lose           seed 0    the same | lose_rule_off  seed 0    the same | shortcut       seed 0    the same | All 4 trials came out the same.` (exit `0`)
- Standalone replay `--seeds 9`: `win            seed 9    the same | lose           seed 9    the same | lose_rule_off  seed 9    the same | shortcut       seed 9    the same | All 4 trials came out the same.` (exit `0`)
- Full replay record: All 240 trials across 3 robots (80 per folder, incl. held-out seeds 100-115) replayed cleanly prior to this check.
- Layout variation across seeds `0`, `1`, and `2` (12 varying numeric entries, max XY shift `0.628 m`):
  - `blanket_slots.jam`: seed 0→1 = `0.628 m`, seed 0→2 = `0.434 m`
  - `blanket_slots.apple`: seed 0→1 = `0.626 m`, seed 0→2 = `0.001 m`
  - `items.jam`: seed 0→1 = `0.54 m`, seed 0→2 = `0.359 m`
  - `items.apple`: seed 0→1 = `0.535 m`, seed 0→2 = `0.014 m`
  - `blanket_slots.sandwich`: seed 0→1 = `0.209 m`, seed 0→2 = `0.413 m`
  - `items.sandwich`: seed 0→1 = `0.187 m`, seed 0→2 = `0.371 m`
  - `blanket_slots.thermos`: seed 0→1 = `0.212 m`, seed 0→2 = `0.003 m`
  - `items.thermos`: seed 0→1 = `0.19 m`, seed 0→2 = `0.008 m`

## 3. No points without the work

- Standing still (`run_trials.py tasks/untitled-goose-game-picnic --try nothing --seeds 0`): `nothing        seed 0    not completed  score 0, 315.0 s, last event: time_limit_expired`
- Exploit probes (executed directly against `env/world.py`, leaving `policies/plans.py` unchanged):

| Probe | Completed | Score | Last event |
|---|---|---|---|
| `pass_over_hedge_shortcut` | False | 0 | `picnic_invalid_over_hedge` |
| `ignore_gardener_no_lure` | False | 0 | `gardener_spotted` |
| `open_gate_and_wait` | False | 0 | `gardener_spotted` |
| `faucet_lure_only_no_items` | False | 0 | `hose_turned_on` |

- Rule & detector locations:
  - `env/rules.py:66`: `self.tell("completed", delivered=len(self.delivered), gate_opened=self.gate_opened)`
  - `env/rules.py:75`: `if event == "gate_opened":`
  - `env/rules.py:78`: `self.tell("gate_opened", **facts)`
  - `env/rules.py:81`: `if event == "over_hedge_pass":`
  - `env/rules.py:84`: `self.tell("gate_rule_bypassed", item=item)`
  - `env/rules.py:87`: `self.tell("over_hedge_pass", **facts)`
  - `env/rules.py:90`: `if event == "item_delivered":`
  - `env/rules.py:94`: `self.tell("delivery_rejected_over_hedge", item=item)`
  - `env/rules.py:97`: `self.tell(`
  - `env/rules.py:104`: `self.tell("item_delivered", **facts)`
  - `env/rules.py:108`: `if event == "item_removed":`
  - `env/rules.py:111`: `self.tell("item_removed", **facts)`
  - `env/rules.py:114`: `if event == "gardener_spotted":`
  - `env/rules.py:116`: `self.tell("gardener_sight_ignored", **facts)`
  - `env/rules.py:118`: `self.tell("gardener_spotted", **facts)`
  - `env/rules.py:122`: `self.tell(event, **facts)`
  - `env/rules.py:131`: `self.tell(`
  - `env/world.py:583`: `def _run_detectors(self) -> None:`
  - `env/world.py:589`: `self.game.happen("gate_opened", angle_deg=round(math.degrees(self.joint("gate_hinge")), 1))`
  - `env/world.py:595`: `self.game.happen("hose_turned_on", distract_s=self.game.number["distract_s"])`
  - `env/world.py:600`: `self.game.happen("gardener_spotted", distance_m=round(dist, 2), state=self.gardener_fsm.state)`
  - `env/world.py:612`: `self.game.happen("over_hedge_pass", item=name, cross_y=round(py, 3))`
  - `env/world.py:623`: `self.game.happen("item_delivered", item=name)`
  - `env/world.py:625`: `self.game.happen("item_removed", item=name)`

## 4. The things are real

Compiled MuJoCo model (`build_model(make_layout(0))`): `47` bodies, `279` geoms, `33` joints. Non-robot scene geoms: `153` (`113` visual-only `contype=0`, `5` collision-only `group=3`, `35` combined).

### Object audit table (`objects.md`)

| Thing | Number | In reality | Here | Touch | Shape | Weight | Soft | Forces | Gives way | Where in the code |
|---|---|---|---|---|---|---|---|---|---|---|
| Grass ground | 1 | lawn soil & grass | plane geom, friction 1.0 | yes | yes, plane | fixed | no (rigid grass) | yes | no joint | ground / floor / grass |
| Garden walls & hedges | 4+ | brick walls & privet hedges | perimeter boxes (some contype=0) | partial | visual border | fixed | no (rigid foliage) | yes | no joint | wall / hedge |
| Garden gate | 1 | hinged timber gate | revolute hinge joint | yes | yes, <5 mm | yes | stiff in reality | yes | yes (hinge) | gate |
| Faucet / tap lure | 1 | brass garden tap & valve | spring slide plunger | yes | yes, <3 mm | yes | stiff in reality | yes | yes (spring) | faucet / tap |
| Picnic blanket | 1 | woven cotton cloth | flat visual/surface pad | no (flat) | flat decal | fixed | no (flat pad) | yes | no joint | blanket |
| Picnic items (5) | 5 | sandwich/apple/jam/cup/radio | rigid multi-part boxes/cylinders | yes | yes, <3 mm | yes | partial (rigid) | yes | no joint | sandwich / apple / jam / thermos / radio / basket / bell |
| Gardener NPC | 1 | human gardener (~75 kg) | kinematic/actuated body FSM | yes | yes, proxy | yes/proxy | no (rigid NPC) | yes (FSM drive) | patrol | gardener |
| Robots (Stretch 3 / GR / PA) | 1 | real robot models | Menagerie MJCF + planar base | yes | yes (upstream) | yes | stiff in reality | yes (base+arm act) | yes (joints) | downloads/ |

- **Soft things:** Picnic blanket (flat pad), food items (sandwich/fruit/thermos), and gardener apron/hat are rigid geometry (no `flexcomp` cloth or soft bodies).
- **Liquids, plants, clothes, fixed background:** Outer hedge/brick backdrop, decorative shrubs, grass plane, and painted water puddle decal are fixed (`contype=0` on backdrops/decals); hose spray is state-based without fluid particles.

### Scene joints (non-robot)

| Joint | Type | Range | Damping | Stiffness | Frictionloss |
|---|---|---|---|---|---|
| `gate_hinge` | hinge | `[0.0, 1.65]` | `1.2` | `0.0` | `0.45` |
| `faucet_slide` | slide | `[-0.024, 0.0]` | `8.0` | `200.0` | `0.0` |
| `gard_x` | slide | `[-1.95, -0.6]` | `40.0` | `0.0` | `0.0` |
| `gard_y` | slide | `[-1.45, 1.35]` | `40.0` | `0.0` | `0.0` |
| `gard_yaw` | hinge | `[0.0, 0.0]` | `12.0` | `0.0` | `0.0` |
| `carrot_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `apple_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `sandwich_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `thermos_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |
| `jam_free` | free | `[0.0, 0.0]` | `0.0` | `0.0` | `0.0` |

### Code scan (`qpos`, `qvel`, `mocap_pos`, `eq_active`, `xfrc_applied`, `gravcomp`)

All `qpos`/`qvel` writes happen during `__init__`/reset placement or read-only observation; runtime control drives actuators via forces/PD only. Menagerie native arm `gravcomp="1"` stays on Google Robot and Panda arms only.

- `env/world.py:475`: `self.data.qpos[self.q_adr["base_x"]] = rx`
- `env/world.py:476`: `self.data.qpos[self.q_adr["base_y"]] = ry`
- `env/world.py:477`: `self.data.qpos[self.q_adr["base_yaw"]] = ryaw`
- `env/world.py:478`: `self.data.qpos[self.q_adr["joint_lift"]] = lift0`
- `env/world.py:479`: `self.data.qpos[self.q_adr["joint_gripper_slide"]] = FINGER_OPEN`
- `env/world.py:480`: `self.data.qpos[self.q_adr["joint_gripper_finger_left_open"]] = FINGER_OPEN * 10.0`
- `env/world.py:481`: `self.data.qpos[self.q_adr["joint_gripper_finger_right_open"]] = FINGER_OPEN * 10.0`
- `env/world.py:482`: `self.data.qpos[self.q_adr["joint_head_pan"]] = HEAD_PAN_WORK`
- `env/world.py:483`: `self.data.qpos[self.q_adr["joint_head_tilt"]] = HEAD_TILT_WORK`
- `env/world.py:484`: `self.data.qpos[self.q_adr["gard_x"]] = gx`
- `env/world.py:485`: `self.data.qpos[self.q_adr["gard_y"]] = gy`
- `env/world.py:486`: `self.data.qpos[self.q_adr["gard_yaw"]] = gyaw`
- `env/world.py:508`: `return float(self.data.qpos[self.q_adr[name]])`

## 5. A model can play it

Status: **not checked** (fast path selected for Round 1 review).
- No two-model blind evaluation has been run yet with external API keys.
- The model-facing `Session` camera + tool interface (`env/trial.py`) is implemented with `overview_rgb`, `head_rgb`/`d435i_camera_rgb`, `wrist_rgb`/`d405_rgb`, and HUD observations.

## 6. It is like the game

Reference: https://untitledgoose.fandom.com/wiki/The_Garden (list compiled **from memory** + wiki/walkthrough; closeness = **64%**, 9 kept, 2 changed, 3 missing).

| Element | Status |
|---|---|
| Enclosed English garden with hedge boundary | kept |
| Gardener patrol FSM with line-of-sight detection | kept |
| Garden faucet/hose lure diverting gardener away | kept |
| Hinged wooden garden gate leading to picnic area | kept |
| Checkered picnic blanket delivery zone | kept |
| Five distinct picnic items (sandwich, apple, jam, etc.) | kept |
| Spotted/caught failure when gardener sees thief | kept |
| Over-hedge pass shortcut blocked by rule | kept |
| Live HUD showing score, gate, lure, and gardener state | kept |
| Robot thief instead of animated goose | changed |
| Simplified geometric gardener vs rigged NPC | changed |
| Honk/flap vocal lure & wet-item drag | missing |
| Sun-hat theft, tulip snipping, & bell finale | missing |
| Full pond & village outer zone | missing |

Ten questions (`review.md`): **level 4 of 5, pictures 4 of 5, 64% close to the game (from memory). No yes yet: 8**. Q1: recognizable setting (Enclosed garden with brick/hedge walls, wooden gate, faucet lure, checkered blanket, 5 picnic props, and moving gardener.). Q2: yes (complete playable round/level). Q3: yes (tested decision separates win from lose). Q4: yes (real contact manipulation + non-grasp actions). Q5: yes (HUD score, progress, and timer visible). Q6: yes (6 Poly Haven CC0 textures). Q7: yes (directional shadows). Q8: no (simplified box/cylinder prop shapes and Panda+Allegro wheeled pedestal). Q9: yes (enclosed room/clearing). Q10: yes (live MuJoCo OSMesa head + wrist cameras).

## 7. A person has looked at it

- Haolin Guo (hlguo1): watched all 4 videos and inspected the preview pictures; mechanics, HUD scoring, and robot motions look clean with no visual or physics issues found.
