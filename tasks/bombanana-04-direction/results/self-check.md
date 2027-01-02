# Draft self-check · Field Relay 04

Shared evidence for all four task folders. The simulator and controllers are unchanged since `746e300`. The review follows the [seven items](../../../skills/game2sim/references/self-check.md) from upstream `85b98c5`. Preliminary checks and reviewer notes are distinguished from completed tests. The final ordered review is still open.

[Measurements and reproducible scripts](self-check/README.md) · [Public dataset](https://github.com/2019wakeup/Game2Sim/releases/tag/field-relay-04-evidence-v1) · [Images in the proposal](https://github.com/primorLee/Game2Sim/issues/226#issuecomment-8309814737)

## 1. Everything is there

I checked the four `tasks/bombanana-04-direction*` folders at `746e300` against `CONTRIBUTING.md` at `85b98c5`. Paths refer to task files or local evidence. The final form and its links need a separate check.

- **Level.** Panda seed 0 starts with a closed case and 180 s. It clears both modules at 110.45 s. The game outcome is binary. Benchmark progress is 12.5% per advance (`env/rules.py` lines 97–105 and 213–245). I counted 11 kept, 8 changed and 1 omitted row in `RULES.md`. Item 6 tests these judgments.
- **Length.** Each of 96 winning traces showed three action kinds without grasping or placing. In Panda `results/traces/win-0-0.jsonl`, the lid opens on line 4. Four slider pushes score on lines 19, 36, 50 and 67 and four pad presses on 130, 155, 180 and 204. Eight service returns score zero. See `env/detect.py` lines 75–109.
- **Seeds.** Each `task.json` declares 0–15. Each `results/trials.csv` has 16 rows each for win, loss, loss with drift disabled and shortcut, plus eight wins on 200–207. I matched 72 rows per folder to 72 JSONL traces, 288 in total.
- **Three robots.** The base, `-ur5e` and `-xarm7` folders each run a three-role team using one arm model throughout, respectively Franka Panda, Universal Robots UR5e and UFACTORY xArm7. Each team plays independently with identical rules and plans. Only `-mixed` combines Panda, Hello Robot Stretch 3 and Unitree G1. That makes five distinct models.
- **Robots that exist.** I loaded all four seed 0 scenes with `env.scene.model_for` and counted 21, 18, 21 and 45 robot motor channels respectively, excluding six fixture motors. Each model has `robot.xml`, source notes and licenses under `env/robots/`. Arm grippers stay closed. G1 has rigid hands.
- **Things.** All four scenes have zero MuJoCo flex objects. Window shades and fruit use fixed geometry with contact disabled (`env/interior.py` lines 118–131 and `env/props.py` lines 49–73). They fail the contact and softness requirements.
- **Scene.** I inspected the cabin, controls and Panda at work in `images/whole.png`, `images/close.png` and `images/work.png`. The workbench, windows and shelves are visible. `ASSETS.md` and `env/decor/SOURCE.md` identify the original materials, robot adaptations and CC0 Montorfano exterior.
- **Pictures.** I matched four selected images to their source PNGs. The fourth, `images/stretch-head.png`, matches `demonstration/B/0150.png` at 63.78 s. `env/runtime.py` lines 179–194 and `movie.py` lines 133 and 174 use MuJoCo Filament. Camera names matched the recordings, with 41 scene cameras per fixed team and 40 for mixed. Stretch uses one head camera for both observer views (`env/optics.py` line 92).
- **Videos.** I decoded six English films with `ffprobe -count_frames` and inspected opening and ending frames plus Panda at 69.40 s. Four wins and two losses (Panda and mixed) run 29.95–126.50 s at 1920 × 1080 and 20 fps. The HUD shows time, faults, progress, plan, seed and 1× speed. Three insets accompany a main view that switches between spectator cameras (`movie.py` lines 965–1008). This differs from the requested player view.
- **Recordings.** I opened 288 local trial files with `numpy.load(..., allow_pickle=False)` and verified team, seed, condition, duration, command length and events against the tables and traces. All 64 declared-seed wins had aligned body, joint, camera, contact, control and score samples. Panda `recordings/win-0.npz` contains 2,210 states, 5,006 contact entries, 205 events and 11,045 rows of 21 motor commands at 100 Hz.
- **A way in for a model.** `env/interface.py` lines 16–86 provide role-specific cameras, clock, strikes, progress and tools. `env/control.py` supports joint commands. Independent two-model runs and best-trial evidence are missing from the checked folders.
- **Self-check.** I ran `python -B skills/game2sim/scripts/check_task.py "$T" --strict` per folder. All four exited 0. All three behavioral checks passed, with 34 tests per fixed team and 36 for mixed. The CSV rows say `no-git` and match the code fingerprints. Human viewing remains unverified.
- **More than this.** The mixed team includes a wheeled observer and a standing humanoid. `env/fleet.py` lines 277–375 implement wheel and head control and arm gestures. There is no demonstration of dexterous grasping.

At `746e300`, `git ls-tree -lr 746e300 -- tasks/bombanana-04-direction*` counted 798 files totalling 35,400,022 bytes. The largest was 1,489,232 bytes. Each folder had the four Markdown documents, configuration, environment, policies, tests, trial table and traces. Each had 23 unresolved relative references to supporting material outside the four folders. The first folder lacked `results/self-check.md` at that commit.

The working copy initially contained 92 references that would be unavailable in a four-folder PR. The updated files use the shared review directory, the proposal and versioned public files. The four PNGs were downloaded anonymously and matched their source bytes. All 12 release assets have matching GitHub SHA-256 digests and their first 256 bytes were successfully fetched without credentials. The four archives cover 96 full-state trajectories, including all 64 formal winning seed/robot combinations. The scope of the public evidence is narrower than the internal recording audit.

## 2. The trials repeat

**Yes.** All 288 table rows matched, plus 32 trials from fresh processes for seeds 0 and 9. Each of Panda, UR5e, xArm7 and mixed matched 72 + 4 + 4 trials. The full run covered four conditions on seeds 0–15 and wins on 200–207. All 12 replay calls and four strict checks passed. Wall time was 11 min 24 s.

The 320 recordings matched their start digests, endings, times, game and benchmark scores, prohibited actions and all 48,982 ordered events (`results/trials.csv`, `results/traces/*.jsonl`, `skills/game2sim/scripts/run_trials.py:41–42,115–128`). Totals including repeats were 176 clears, 72 expected drift failures and 72 expected unauthorized inputs. No timeouts, crashes or mismatches occurred.

A fresh local clone at `746e30039ddf1dd058362b414b4fe2d2bcce21a0` ran four team processes in parallel on Apple M4 with offscreen MuJoCo Filament. A new Python 3.12.9 environment used the README requirements via offline pip. The package cache lacked MuJoCo, so the local wheels were rebuilt from installed files verified against their package records. `pip check` passed with MuJoCo 4.0.1, NumPy 2.6.0 and Pillow 11.3.0.

```sh
git clone --no-hardlinks --no-checkout "$SOURCE" clean
cd clean
git checkout --detach 746e30039ddf1dd058362b414b4fe2d2bcce21a0
python3.12 -m venv .venv
. .venv/bin/activate
PIP_NO_INDEX=1 PIP_FIND_LINKS="$WHEELS" python -m pip install -r tasks/bombanana-04-direction/env/requirements.txt
python -m pip check
S=skills/game2sim/scripts
# Set T to each tasks/bombanana-04-direction* folder and OUT to a separate output folder per team.
python -B "$S/check_task.py" "$T" --strict
RECORDINGS="$OUT/all" python -B "$S/run_trials.py" "$T" --replay
RECORDINGS="$OUT/0" python -B "$S/run_trials.py" "$T" --replay --seeds 0
RECORDINGS="$OUT/9" python -B "$S/run_trials.py" "$T" --replay --seeds 9
```

The four teams had the same three measured layouts. Positions are in mm from the first frame of each fresh win recording (`xpos[0]` for `handle` and `slide0`, `metadata.start.fixture` for the mount). Detents are listed by slot, presses in time order. Letters denote up, down, left and right.

| Seed | A mount offset (x, y) | Service x | First selector x | Detents | Presses |
|---|---:|---:|---:|---|---|
| 0 | (+7, +5) | −193 | −126 | UDUD | UDUL |
| 2 | (−9, −4) | +20 | −202 | UDDU | DUUR |
| 9 | (−5, −5) | +20 | −202 | DUUD | LDDR |

From seed 0 to 2 the service handle shifts 213 mm right and all four selectors shift 76 mm left (`env/scene.py:28–29,181–188`). The operator also changes its button sequence. See Panda `results/traces/win-0-0.jsonl:130–204`, `win-2-0.jsonl:131–208` and `win-9-0.jsonl:131–209` for the `pad_press` events.

## 3. No points without the work

**Preliminary evidence only.** The three `check_task.py` checks passed in each of the four folders on seeds 0–15. Each had 16 wins at 100, 16 losses at the slider stop, 16 clears with `slider_drift` disabled for the losing plan and 16 failed shortcuts at 50. See Panda `results/traces/{win,lose,lose_rule_off,shortcut}-0-0.jsonl` at lines 205, 47, 181 and 178 respectively. The losing plan postpones service until after Color, and the shortcut substitutes B for A on the first direction (`policies/plans.py:8–49,78–87`).

The four folders have identical rules, detectors, trial entry points, runtime and plans. These extra MuJoCo 4.0.1 probes used only a disposable Panda copy. They do not complete the ordered review or test every arm, seed or simultaneous contact.

- `env/detect.py:75–109` requires lid contact above 0.012 rad and opening past 1.38 rad. A knob or pad needs contact within 85 ms and travel of at least 26 or 4 mm respectively. Returning below 16 or 1.6 mm rearms the detector.
- `env/rules.py:68–105,194–245` awards 12.5 benchmark points per distinct correct slot and per correct successive direction, four each. A wrong entry clears its unfinished module and costs one strike. Completed modules latch. Only eight advances clear the case and give source score 1.
- `env/rules.py:134–211` and `env/runtime.py:344–376` check the 180 s timeout before input. Three strikes end play. A helper input costs one strike, helper contact with the service tab or drift to 166 mm consumes all remaining strikes. Opening, servicing and repairs earn zero. A repair needs ball and target contact plus over 0.7 mm deflection within 50 ms (`env/detect.py:40–74`).

All ten probes below had source score 0. Seed 0 unless shown. The runner waits after a plan returns (`env/trial.py:37–53`). Measurements come from `events`, `qpos`, `t` and `contacts` in the scratch recordings.

| Plan | Benchmark | End (s) | Observation |
|---|---:|---|---|
| `nothing` | 0 | timeout 180.00 | No advances |
| `lid_wait` | 0 | drift 27.07 | Opened at 3.04 |
| `near_miss` | 0 | drift 27.07 | Swept above knob and beside pad. All eight recorded strokes stayed at zero |
| `repeat_slot` | 12.5 | drift 27.07 | Slot 0 crossed 26 mm at samples 4.65 and 7.85 s, returned within 0.42 mm of neutral between them and counted once |
| `hold_key` | 12.5 | drift 27.07 | Up held over 6 mm from 6 s onward, one press |
| `repeat_key` | 12.5 | drift 27.07 | Three separate Up strokes gave direction progress 1, 0, 1 |
| `blind_sweep` | 0 | wrong direction 11.16 | Four Up slides gave 1, 0, 1, 0. Left triggered strike three |
| `helper_key` | 0 | unlicensed 13.08 | Three B presses, three strikes |
| `helper_tab` (seed 2) | 0 | unlicensed 6.73 | B touched the service tab once |
| `repair_only` | 0 | drift 68.05 | Three returns and two ball repairs, with 5.000 and 4.745 mm deflections |

The positive control `shortcut --off operator_only` accepted B's Up at 70.43 s and cleared at 113.04 s (source 1, benchmark 100). No probe earned credit without a physical puzzle input. A correct guess can earn credit. The score does not establish that the team consulted the manual.

Run from the repository root in the task environment with a fresh temporary directory.

```sh
scripts=skills/game2sim/scripts
for task in tasks/bombanana-04-direction*; do
    python -B "$scripts/check_task.py" "$task"
done
base=tasks/bombanana-04-direction
copy=$(mktemp -d)/bombanana-04-direction
cp -R "$base" "$copy"
cat "$base/results/self-check/score_plans.py" >> "$copy/policies/plans.py"
export RECORDINGS="$copy/recordings"
for plan in nothing lid_wait near_miss repeat_slot hold_key repeat_key blind_sweep helper_key repair_only; do
    python -B "$scripts/run_trials.py" "$copy" --try "$plan"
done
python -B "$scripts/run_trials.py" "$copy" --try helper_tab --seeds 2
python -B "$scripts/run_trials.py" "$copy" --try shortcut --off operator_only --seeds 0
```

## 4. The things are real

**No.** The controls and two free balls have working contacts. Four curtains, three bananas and three wire loops are rigid and lack collision shapes. Most van fittings also lack contacts. Under a 5 N load the case obstructs two keys before their nominal 9 mm stop. No physics was changed for this draft.

### Measurements

The [inventory script](self-check/objects/objects.py) loads each task's full seed-0 model. [Geometry table](self-check/objects/geoms.csv) rows combine identical entries across teams, indexed by model and geometry ID. Blank names mean unnamed geometry. Units are SI. Visibility uses alpha and default groups, before occlusion or role masks. Contact means compatible bit masks with the probe, before body exclusions. A separate hidden collider can cover a visible part. [Run log](self-check/objects/check.log) lists measured contacts, travel and free-ball positions.

| Team | Geoms | Visible with contact | Visible only | Hidden with contact | Hidden, no contact | Win states | Deepest sampled contact |
|---|---:|---:|---:|---:|---:|---:|---|
| Panda | 905 | 34 | 825 | 46 | 0 | 2,210 | Tab and finger, 3.53 mm at 16.57 s |
| Mixed | 935 | 36 | 832 | 66 | 1 | 2,474 | Lamp ball and bench, 4.17 mm at 53.55 s |
| UR5e | 854 | 34 | 753 | 67 | 0 | 2,199 | Tab and finger, 4.00 mm at 28.98 s |
| xArm7 | 749 | 73 | 657 | 19 | 0 | 2,202 | Lamp ball and bench, 2.99 mm at 50.82 s |

I replayed the 45,395 robot motor commands at 100 Hz using the four seed-0 wins. All four cleared. Joint positions matched exactly at all 9,085 saved states. Panda contacts included the lift, all selectors, the tab, pins 0/1/3/4, up/down/left keys and both ball targets. The mixed team's radio ball stayed on its ledge. The lamp ball settled with its center 31.85 mm above the surface for a 32 mm radius. The log shows transient overlaps. I inspected Panda whole, close, probe and ball stills, the mixed whole still and 24 frames spanning the Panda win. Visual review of every film frame remains open. The background receiver also appears unsupported from below in the ball view. Its bottom is 29.5 mm above the shelf (`interior.py:239–249`).

The separate load test used copies of the initial state for 0.5 s with no score logic. At 5 N per key, up/down/left/right reached 9.14/7.46/8.81/9.19 mm. Down and left contacted the case. Both can pass the 4 mm event threshold (`detect.py:107–109`). At ±1.1 N all selectors reached ±36.12 mm. The drift slide reached 170.19 mm at 1.6 N and each target reached 18.04 mm at 1.4 N. All pins reached the 6.8 mm motor command. These are axial tests. Slight overshoot reflects compliant limits.

With the four extracted recording folders under their respective tasks, run from repository root. Omit `--wins tasks` to run just the inventory and load tests.

```sh
T=tasks/bombanana-04-direction
python -B "$T/results/self-check/objects/objects.py" "$T"* --wins tasks > geoms.csv 2> check.log
rg -n 'qpos|qvel|mocap|eq_active|xfrc|gravcomp|qfrc|\.ctrl|mj_step|mj_setState|weld' "$T"*/env "$T"*/policies -g '*.py' -g '*.xml'
```

### Objects and controls

The 34 rows cover the visible objects and the hidden shapes. Code references are under `env/` in the corresponding task. **a** asks about touch, **b** shape agreement, **c** realistic mass, **d** deformation, **e** force-driven motion, **f** travel. Y means yes, N means no or incomplete, ? means unverified, and – means inapplicable. Fixed scenery has no mass requirement. A mass in kg is a compiled value. Real counterparts were unavailable to check the factor-of-three tolerance. Rigid parts in the table are treated as hard unless identified as compressible.

| Kind and count | Model | a | b | c | d | e | f | Code |
|---|---|---|---|---|---|---|---|---|
| Van floor, roof, four walls, beams | Fixed panels | N | N | – | Y | – | – | interior.py:64–68,82–105,153–159 |
| Two window frames, sills, rails and seals | Openings, rigid seals | N | N | – | N | – | ? | interior.py:106–125,133–154 |
| Four cloth curtains | Fixed meshes | N | N | – | N | – | N | interior.py:126–132, drapes.py:9–57 |
| Bench top, felt, two rulers | Hidden box flush with top, rigid felt | Y | Y | – | N | – | – | scene.py:94–99, interior.py:161–183 |
| Bench trim, four legs | Fixed, no collision | N | N | – | Y | – | – | interior.py:171–180 |
| Three drawers and pulls | Fixed fronts | N | N | – | Y | – | N | interior.py:184–190 |
| Five cabinets, rear counter and three small drawers | Fixed doors, handles, vents | N | N | – | Y | – | N | interior.py:191–207 |
| Three cans and retaining rail | Fixed cylinders and box | N | N | – | Y | – | – | interior.py:208–215 |
| Pegboard, five tools, pegs | Fixed tools | N | N | – | Y | – | – | interior.py:216–229 |
| Red tool case | Fixed padded case | N | N | – | N | – | N | interior.py:230–236 |
| Four shelves and service sign | Fixed boards | N | N | – | Y | – | – | interior.py:238–241,259–260 |
| Four binders | Solid blocks, flat labels | N | N | – | ? | – | N | interior.py:242–248 |
| Shelf receiver | Fixed, knobs immobile | N | N | – | Y | – | N | interior.py:249–258 |
| Two lighting fixtures | Fixed housings | N | N | – | Y | – | – | interior.py:262–276 |
| Lunch tray | Fixed base and rim | N | N | – | Y | – | – | props.py:71–82 |
| Three bananas | Massless rigid meshes | N | N | N | N | – | N | props.py:42–69 |
| Console base, handle, latches and trim | One box, handle missing from contact | N | N | – | N | – | N | scene.py:100–114, fixtures.py:155–169 |
| Lid, lift, display and hinge | 0.538 kg, plate and lift collide, hinge trim absent | N | N | ? | Y | Y | Y | scene.py:115–180 |
| Three wire loops | Rigid capsules on lid | N | N | – | N | Y | N | fixtures.py:172–196 |
| Four selectors | 0.064 kg each, caps extend ≤2 mm | Y | Y | ? | Y | Y | Y | scene.py:181–201 |
| Service tab | 0.075 kg, grip ribs extend 0.6 mm | Y | Y | ? | Y | Y | Y | scene.py:202–225 |
| Four arrow keys | 0.062 kg each, 0.5 mm markings | Y | Y | ? | Y | Y | N | scene.py:226–248 |
| Six raised dots and sockets | 0.006 kg each, heads collide, shafts and rims lack contact | N | N | ? | Y | Y | ? | fixture.py:62–80 |
| Lectern, printed chart and role card | Fixed backing, flat prints, legs lack contact | N | N | – | ? | – | – | scene.py:254–266 |
| Two ball ledges and guide rails | Solid ledges, rails and lip, ≤2 mm trim | Y | Y | – | Y | – | – | fixtures.py:19–30 |
| Two rigid practice balls | Free spheres, 0.072 kg each, stripes extend <0.4 mm | Y | Y | ? | Y | Y | – | fixtures.py:31–44 |
| Two spring targets | 0.031 kg each, LED face extends 5.4 mm | Y | Y | ? | Y | Y | Y | fixtures.py:45–59 |
| Two spring sleeves | Static cylinders | N | N | – | Y | – | N | fixtures.py:60–75 |
| Bench radio | Box only, no antenna or knob contacts | N | N | – | Y | – | N | fixtures.py:76–127 |
| Work lamp | Base only, no stem or globe contact | N | N | – | Y | – | – | fixtures.py:128–149 |
| One probe and ferrule | Integrated capsule, visual collar | N | ? | – | Y | Y | – | fixture.py:83–126 |
| Reader beacon, badges and mixed headset | Fixed visual attachments | N | N | – | ? | Y | – | scene.py:339–365,385–394, fleet.py:63–113,132–151,217–260 |
| Three robot bodies per team | Arm proxies, locked grippers, rigid pads. Stretch lift lacks contact | N | ? | ? | N | Y | N | arms.py:24–60, fleet.py:114–129,155–182, robots/stretch3/robot.xml:242–331 |
| Mixed treadway and riser | Two contact boxes | Y | Y | – | Y | – | – | fleet.py:269–273 |

### Motion and rendering

- Reset writes joint state only before play (`scene.py:400–407`, `runtime.py:43–62`, `arms.py:143–146`, `fleet.py:299–303,361–363`). The signer's solver updates separate scratch data (`fleet.py:399–405`). Recalibration adjusts the controller estimate (`runtime.py:123–127`). Other joint accesses read state, score or log samples.
- During play, the controllers set motor references (`arms.py:148–149`, `fleet.py:305–313,371–372`, `runtime.py:540–560`, `control.py:97–104`). The pin circuit drives six ±4 N servos (`fixture.py:77–79,136–138`). Applied forces implement the over-center hinge and the rule-dependent drift (`runtime.py:333–344`). Gravity compensation covers the lid, keys, pins and selected robot links, including Stretch's lift. Neither ball nor mobile root has it. No flex, mocap body, equality attachment or in-play pose override was found. The hidden, noncontact mixed shape is a gripper slider mass (`robots/stretch3/robot.xml:309–311`).
- Policy and film use MuJoCo Filament (`optics.py:20–60,84–106`, `movie.py:133–174`). Lighting, clock and LEDs track state (`scene.py:432–467`). The film restores recorded state for rendering only. Overlays and flat labels are excluded as separate physical objects. The manual is painted on a rigid board, with no loose paper simulation. No liquids, clothing or indoor plants were identified. The exterior is a skybox. No soft-body solver or deformable joint chain models the cloth, fruit or cables.

## 5. A model can play it

**Not checked.** The shared controller is a scripted policy. Its 96 wins, the visual diagnostics and the two-agent memorization test are not runs by independent language or vision models. No qualifying model results, videos or winning scripts are claimed.

The model interface is [ports](../env/interface.py) for timed tool calls, or [JointSession](../env/control.py) for 100 Hz joint references. The READMEs describe registration with the upstream `--try` runner. For the next test, give each player a separate clean directory with the rules, role observations and action definitions only. Withhold policies, tests, traces, evaluator state and any discussion of how to win. Run both models with all four robot configurations and keep sub-goal scores, player scripts and a full recording and film of each model's best trial. At least one model must clear the level on one robot to pass item 5.

## 6. It is like the game

Comparison unit: one original campaign level, from the closed case to a round report. [Rules, reference timestamps and inventory](../RULES.md). A separate picture-only review of the four public stills recognized a cooperative timed puzzle, the three sensory restrictions and the colored sliders. It could not independently identify both the game and the level. It flagged the gripper blocking the timer, mesh seams and jagged edges in the smaller camera image.

I counted 11 retained elements, 8 adaptations and 1 omission in the 20-line inventory. The weighted total is 15/20 or 75%. This is distinct from the ten questions. In particular, the near-field dot cue became physical pins, the chart is original, and speech became short delayed packets. The original letter-grade thresholds, exact reset semantics and cost of reaching the top stop remain unverified.

| Question | Answer | Evidence |
|---|---|---|
| 1. Recognizable without the title | No | The independent recognition result above. A printed 04 is insufficient. |
| 2. Complete | Yes | Whole Level 4, both modules played from the closed lid to clearance. Mixed seed 0 clears at 123.61 s. |
| 3. All essential elements present | Yes | Both modules, timer, strikes and mechanical stop. The loss film shows the stop at 27.07 s. The idle control times out at 180 s. |
| 4. Robots perform the work | Yes | Mixed seed 0. The ball hits the lamp plate at 53.63 s. The first direction registers at 73.20 s. See [the trace](../../bombanana-04-direction-mixed/results/traces/win-0-0.jsonl). |
| 5. Original scoring verified | No | The binary outcome and the diagnostic percentage are separate. The source shows a grade that is unverified here. |
| 6. Materials | Yes | Worktop texture, seams, rubber, painted case, labels, window trim and colored selectors in the public stills. |
| 7. Lighting | Yes | Window and work light. The outage changes the view at 45 s. |
| 8. Shapes | Yes | Jointed robots, handle, recessed controls and visible probe. Some gripper faceting remains. Collision fidelity is evaluated separately in item 4. |
| 9. Place | Yes | Cabin furniture, lamps, window dressing and exterior view. |
| 10. Same renderer | Yes | The head-camera image at 63.78 s and role views use the same MuJoCo Filament backend as the films. |

Level 3/5, pictures 5/5. These are self-assessments. Question 2 is a yes. The missing two points, the different main camera framing and the contact limitations are disclosed for human review.

## 7. A person has looked at it

**Not checked.** No human statement has been supplied for all six films and four pictures of this version. The author's review, comments, resulting repairs and any repeat viewing are pending. No assistant attestation substitutes for that feedback. The public review files are in the [versioned dataset](https://github.com/2019wakeup/Game2Sim/releases/tag/field-relay-04-evidence-v1) and the [four stills](https://github.com/2019wakeup/Game2Sim/tree/2e780927016a37a02062c90761540735066e5641/images).
