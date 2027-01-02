# Self-check · Soupception

This check covers all three robot folders. Reproduction refers to the formal trials. Player attempts below are a separate experiment on seed 0. The public evidence and the source comparison have different limits.

## 1. Everything is there

Merged upstream main `85b98c5558986e1bb577890aec12ec49c1d33b2d` before the check. This is the checklist from [What a task needs](https://github.com/primorLee/Game2Sim/blob/85b98c5558986e1bb577890aec12ec49c1d33b2d/CONTRIBUTING.md#what-a-task-needs). Run commands from the repository root with the chosen folder in `$TASK`.

| Requirement | Evidence |
|---|---|
| Level | [Source comparison](../RULES.md#kept-changed-left-out). The Steam achievement and the player walkthrough support reusing a soup can. One dose, dwell time and staging credit are benchmark rules. See item 6 for omissions. |
| Length | [Panda seed 0](traces/win-0-0.jsonl) reaches 10 raw marks. The non-placement actions are to slide the selector, rotate the burner, press the tap and tip the pitcher. Checked the event types and final marks on all 48 wins. |
| Seeds | Each task card and trial table has seeds 0–15, with four conditions each and no duplicate keys. |
| Three robots | [panda](../../job-simulator-soupception/task.json), [iiwa14](../../job-simulator-soupception-iiwa14/task.json), [gen3](../../job-simulator-soupception-gen3/task.json). Three sets of 64 rows give 192 trials. |
| Real models | Panda, KUKA LBR iiwa 14 and Kinova Gen3. See the robot descriptions in the three READMEs and [asset sources](../ASSETS.md). |
| Things | Item 4 records where collisions, mass or deformation are incomplete. |
| Scene | [Full view](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/panda/scene.jpg) and [detail](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/panda/parts.jpg). |
| Pictures | MuJoCo via [camera.py](../env/camera.py) draws observations and the replay views. [render.py](../render.py) adds the dashboard. [Model view](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/panda/robot.jpg). The form shows 8 unique stills and 5 GIF copies of task films. |
| Videos | 5 task films and two player attempts. [Full win](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/panda/win.mp4), [loss](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/panda/lose.mp4), [iiwa](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/iiwa14/win.mp4), [Gen3](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/gen3/win.mp4). |
| Recordings | [Manifest](https://github.com/KeyuZHU19/Game2Sim/blob/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/SHA256SUMS) covers 53 standard and control files. Opened all 48 wins, checked time, qpos, score, contact data and exact events against the traces. [Sample NPZ](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/panda/records/win-0.npz). |
| Model access | [Observations and controls](../env/interface.py) expose camera images and display values. Item 5 uses a scripted movement API. |
| Self-check | Items 1–7 below include failures. The author completed the viewing in item 7. |
| Optional bonus | All three arms have parallel grippers. No cross-type bonus claimed. |

`python skills/game2sim/scripts/check_task.py "$TASK" --strict` passed on each folder. Seed 0 event order with finger changes omitted follows.

`reset → pot_selected → heat_on → pitcher_filled → dispense → initial_fill → pot_tomato → pot_mushroom → heating → soup_made → can_removed → can_staged → pitcher_filled → dispense → refill → pot_corn → pot_soup → heating → nested_soup_made → success`

## 2. The trials repeat

In new local clones with fresh Python 3.13 environments, installed the pinned requirements from cached wheels. The clone contained the committed trial files, with no original recordings copied in. Used MuJoCo 3.3.7 on CPU. The simulation commit is `9199ad09a5ebadba1c85ee3efc0c2954d0d07b00`. A later commit contains the results. The three table fingerprints in Panda, iiwa, Gen3 order are `c7a7e8ef32`, `9657bcbc54`, `e1a9d9b4d5`.

```sh
python -m pip install -r "$TASK/env/requirements.txt"
for seeds in 0-3 4-7 8-11 12-15 1 9
do
    python skills/game2sim/scripts/run_trials.py "$TASK" --replay --seeds "$seeds"
done
python skills/game2sim/scripts/run_trials.py "$TASK" --try nothing --seeds 0
```

192/192 formal and 24/24 repeat trials matched without the relaxed endings flag. The runner compared terminal outcome, score and event traces. All 48 matched losses and 48 shortcuts failed. All 48 wins and 48 rule-off trials completed. All three idle trials failed with zero. Tomato XY on seeds 0, 1 and 2 is (0.2562, -0.2941), (0.2987, 0.1913), (0.2571, -0.3074) m. The move between the first two is 487 mm. The pickup order must track the permutation. Check with `env.layout.describe(seed)` in the task directory.

## 3. No points without the work

**Passed after a repair.** On the old simulation, a 10 ms touch in `edge88` at 47.74 s earned the plate mark even though the can centre was 92.59 mm from a plate of radius 77 mm. On the new simulation it ended 113.48 mm away on its side with no staging sample. This changes 60 points to 50. The valid win still earns its mark at 48.25 s.

I appended `results/self-check/B.py` to `policies/plans.py` in a disposable Panda copy. I ran `python skills/game2sim/scripts/run_trials.py COPY --try NAME --seeds 0` for each of 25 normal-rule plans below. From the copy, `python -c 'from policies.plans import trace_plate; trace_plate()'` logged the unchanged 100 Hz detector results for the two throws. Recordings alone sample at 20 Hz.

All three robot folders passed all three `check_task.py` comparisons. Each had 16/16 wins, 0/16 completions with both doses early, 16/16 with `consume_water` disabled and 0/16 hovering shortcuts. The early plan still returned the can. The shortcut won with `--off containment` on seed 0.

| Measurement and source | Observed result |
|---|---|
| Selector and burner need sustained contact. A stroke at home fills the pitcher. At the end of the guide, seven lip samples are propagated under gravity with the measured linear and angular speeds. At least six must enter the measured inner rim. No double dose is stored. See `env/detect.py:8–31,103–139` and `env/rules.py:107–120`. | `no_mode`, `tap_only`, `empty_pour` and `short_pour` scored 0. `double_fill` scored 10. [Delivery tests](../tests/test_delivery.py) also shift the target and change the launch speed. Both misses catch zero of seven. |
| Released floor support earns ingredient credit after 15 samples. Cooking takes 1.2 s. The first can must leave the pot for recovery. Its full footprint must rest upright and released on the plate for 15 samples. See `env/detect.py:77–103` and `env/rules.py:121–161`. | `cold` scored 30, `repeated_food` 10, `unmoved_can` 50. All nine of `glance_plate`, `edge60`, `edge70`, `edge76`, `edge80`, `edge84`, `edge88`, `edge92` and `edge96` finished with 50 and no staging credit. |
| The second cook consumes a dose and requires the recovered can. Only this cook awards the final mark and source point. An ordinary second recipe would fail, but at most one unused food remains after the first cook. Dry or incomplete handoff fails. See `env/rules.py:129–164` and `env/trial.py:70–94`. | `no_can`, `lose` and `shortcut` each failed with 80. The last logged `hover_only`. `can_only` legitimately completed with 90 because corn is optional. |
| Falling below −50 mm, a blocked release or 180 s timeout also fails (`env/trial.py:39–44`, `env/arm.py:149–152`, `env/rules.py:103–106`). | `fall` triggered loss at 5.49 s. `lose_food` landed on the counter. Both scored 0. `blocked_food` kept the first 10. `nothing` timed out at 180 s with 0. |

## 4. The things are real

**No.** The new release test accounts for the dose reaching the pot. A ray through the empty pitcher still hits a solid collision proxy 65 mm before the visible bottom. Three food grips exceed the 3 mm tolerance.

The scene was checked against the 13 Panda images and a chronological contact sheet of the earlier win. The physics and visual geometry are unchanged. The revised run was instrumented again at every 2 ms step. The updated media uses the new delivery and support times.

Run from the Panda task folder with its declared dependencies.

```sh
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python results/self-check/inventory.py
rg -n 'qpos|qvel|mocap|eq_active|xfrc_applied|qfrc_applied|gravcomp|body_pos|geom_pos|ctrl\[|\.pos\[|cam_pos|mj_reset|mj_setState|mj_applyFT' env policies
```

The script prints every geom with its body, name or index, type, drawing eligibility, contact masks, mass, local dimensions and joint data. The dynamics model has 77 geoms. All have contact masks 1/1, compatible with the fingers. The camera model has 1,749 geoms, 1,642 eligible to draw at reset, 77 collidable and 10 both. Drawing eligibility checks alpha and group before occlusion. Collider names, bodies, types, local poses, sizes and masks agree across builds. Many hidden colliders have separate visible copies. I checked for these before marking a gap. Neither model has flexes, mocap bodies or gravity compensation.

The win lasted 80.92 s (40,460 steps). The only steps over 10 mm were the six rule-authorized body swaps at 40.21 and 80.92 s (0.991–1.054 m each). The largest other translation was 0.948 mm. The deepest reported contact was 0.987 mm at the knob and left finger at 7.904 s. In 5,988 free-body samples with origin above 60 mm, every sample had at least one finger contact. This test does not require two jaws at every instant. In a separate 20 mm drop test, all five free bodies settled 20.12 mm below the raised start after 0.35 s. The joint probes below applied constant generalized forces for 1.8 s on separate resets. Slight overshoot reflects compliant limits.

The live pose writes in `env/arm.py:75–81` initialize the robot. Lines 85–92 use separate inverse-kinematics data, and 127–132 send actuator targets. `env/panda/panda.xml:251–253` couples the jaws. `env/physics.py:84–91` couples pitcher rotation and carriage travel. At completed recipes only, `env/rules.py:146–164`, `env/trial.py:53–63` and `env/physics.py:157–165` park consumed objects, place the output at the pot center and clear their velocities. These are explicit exceptions to force-only motion. There is no grasp weld. `env/camera.py:20–26` copies poses into a separate renderer. `env/appearance.py:465–500` changes liquid and mist positions, alpha, lights and bubbles in that model. Other matches in detectors, control checks, trial bookkeeping, observation and recording read state.

The graded dose uses ballistic samples rather than a fluid solver. `env/detect.py:8–31,108–139` measures travel, velocity, angle, bilateral contact and crossings of the rim. `env/rules.py:107–120` discards a spill and stores at most one dose. `env/appearance.py:465–491` draws a schematic stream and level. These are not a particle-by-particle visualization.

### Object inventory

Each of the 37 rows answers questions a–f. Source numbers refer to `env/appearance.py` (A), `env/physics.py` (P), `env/controls.py` (C), `env/arm.py` (R) and `env/panda/panda.xml` (X). Visual additions default to zero mass and 0/0 masks in `env/art.py:79`. “Art” means a fixed visual with no matching collider. “Fixed” needs no mass or force test. “Rigid” is appropriate for a hard part. A question mark after a compiled mass means no independently weighed counterpart was available to establish the factor-of-three test. The reported grip gaps are the maximum absolute differences in first hits along finger contact normals at 20 Hz, starting 10 mm outside each contact on the finger side. Rays test the object’s primitives, excluding arm meshes.

| Object and count | Touch | Shape | Weight | Softness | Forces | Gives way | Source |
|---|---|---|---|---|---|---|---|
| Panda and hand ×1 | Yes | Separate meshes and fingertip boxes, link errors unmeasured | 17.452 kg ? | Rigid | Servos | 7 axes and jaws moved | X15–35,119–231 |
| Countertop ×1 | Yes | Matching box | Fixed | Rigid | Fixed | Fixed | P98, A210–213 |
| Island base ×1 | No | Art, bottom 26 mm above floor slab | Fixed | Rigid | Fixed | Fixed | A209,214–216 |
| Robot footplate ×1 and bolts ×4 | Counter only | Up to 5 mm relief | Fixed | Rigid | Fixed | Fixed | P98, A217–220 |
| Hidden storage shelf ×1 | Yes | Invisible collider at −600 mm | Fixed | Rigid | Fixed | Fixed | P99–102, A207 |
| Tomato ×1 | Yes | No, 505/1,889 rays ≥3 mm, max 7.308 mm | 60 g ? | No, rigid toy | Yes until swap | Free | P101–106, A18–38 |
| Mushroom ×1 | Yes | No, 1,079/1,810 rays ≥3 mm, max 4.989 mm | 60 g ? | No, rigid toy | Yes until swap | Free | P101–106, A39–50 |
| Corn ×1 | Yes | No, 33/1,678 rays ≥3 mm, max 4.437 mm | 60 g ? | Rigid toy, no kernel compliance | Yes until swap | Free | P101–106, A51–62 |
| Red and teal cans ×2 | Yes | 2.60 mm sampled max on red, identical boxes for teal | 60 g each ? | Rigid | Recipe swaps only, then forces | Free | P101–106,157–165, A63–78 |
| Staging plate ×1 | Yes | Matching disk with 2.7 mm trim | Fixed | Rigid | Fixed | Fixed to counter | P122–130, A87–89 |
| Burner ×1 | Partial | Base extends past pot, no square corner contacts | Fixed | Rigid | Fixed | Fixed | P107–121, A90–96 |
| Pot ×1 | Yes on vessel | Open floor and 24 walls, 40 visible segments | Fixed | Rigid | Fixed | Fixed | P107–121, A97–108 |
| Pot handles ×2 | No | Art, no loop colliders | Fixed | Rigid | Fixed | Fixed | A109–125 |
| Faucet ×1 | Yes on pipe | 4 matching capsules, base and tip trim | Fixed | Rigid | Fixed | Fixed | P11–16,131–141, A147–152 |
| Tap cap ×1 | Yes | 1 mm sampled, square proxy for round cap | 20 g ? | Rigid | Spring | 8.35 mm in win, 10.24 at 3.2 N | R57–69, A137–146 |
| Tap housing ×1 | Counter only | Art under button | Fixed | Rigid | Fixed | Fixed | A137–139 |
| Pour guide ×1 | Counter only | Art, 15 mm rails | Fixed | Rigid | Fixed | Fixed | A155–163 |
| Carriage, yoke, grip and axle ×1 set | Yes | 0 mm on sampled grip, axle partly visual | 84 g ? | Rigid | Yes | 134.82 mm in win, 136.26 at 1 N | P19–64, A186–188 |
| Pitcher ×1 | Exterior only | No, solid cylinder fills cup | 72 g ? | Rigid | Rack coupling | 1.564 rad in win, 1.581 under probe | P65–91, A164–185 |
| Water, dose and jets ×1 system | No | Seven ballistic samples | No fluid mass | Gravity, no slosh | Metered dose | No fluid feedback | A126–134,153–154,185,465–500 |
| Steam and bubbles ×36 | Visual effects | No collider required | Effects | Effects | Animated | Effects | A127–134,189–199,465–500 |
| Selector and dial bases ×1 each | Yes | Matching primitives with thin trim | Fixed | Rigid | Fixed | Fixed | C15–17,31–40,90–115 |
| Selector slider ×1 | Yes | 0 mm sampled | 60 g ? | Rigid | Yes | 63.70 mm in win, 64.52 at 1 N | C18–30 |
| Heat dial ×1 | Yes | 0 mm on knob | 50 g ? | Rigid | Yes | 1.233 rad in win, 1.246 at 0.025 Nm | C41–70,105–118 |
| Mode indicators ×2 and heat lamp ×1 | Counter only | Art | Fixed | Rigid | Fixed | Fixed | A408–434 |
| Order card ×1 | No | Art, upright sign | No body | Enamel, rigid | No | Immobile | A435–461 |
| Tiled floor and four room walls | No | Art | Fixed | Rigid | Fixed | Fixed | A208–209,221–225,270–283,293–299 |
| Rear counter and 11 doors with handles | No | Art | Fixed | Rigid | Fixed | No door joints | A226–235 |
| Shelves ×2 | No | Art | Fixed | Rigid | Fixed | Fixed | A236–238 |
| Shelf tins ×18 | No | Art | No bodies | Rigid | No | Immobile | A239–247 |
| Spare plates ×13 in three stacks | No | Art | No bodies | Rigid | No | Immobile | A248–253,301–303 |
| Utensil rail and hanging tools ×10 | No | Art | No tool bodies | Rigid | Fixed | No swing | A254–269 |
| Booths ×2 | No | Art | Fixed | No cushion flex | Fixed | Fixed | A284–292 |
| Folded towel ×1 | No | Art | No body | No cloth flex | No | Immobile | A304–311 |
| Condiment bottles ×4 | No | Art | No bodies | No squeeze response | No | Immobile | A312–319 |
| Herb pots ×2 with 30 leaves | No | Art | No bodies | No leaf flex | No | Immobile | A320–335 |
| Knife holders and knives ×3 | No | Art | No bodies | Rigid | No | Immobile | A336–345 |

## 5. A model can play it

Two independent sessions, one with GPT-6.3 Astra and one with GPT-6.2 Sol, used separate player folders with starting views, controls, locations and game rules. Neither saw the winning plan. The scripts were read before execution in disposable copies with `--try` on seed 0. The official policy files were untouched. There were 9 attempts across the three robots. Panda, iiwa 14, Gen3 in order. Best per arm for model 1 was 10/10, 10/10, 10/10 and for model 2 was 6/10, 10/10, 6/10.

[Plans, feedback and a mark-by-mark table for each attempt](models/README.md). Best trials are selected by points, with a complete trial preferred. [Model 1 video](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/players/model-1-panda-r1.mp4) · [NPZ](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/players/model-1-panda-r1.npz) · [Model 2 video](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/players/model-2-iiwa14-r2.mp4) · [NPZ](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/players/model-2-iiwa14-r2.npz)

## 6. It is like the game

An independent viewer saw only anonymous image panels. Recognized pouring, a red pot, corn and a soup can. Guessed Overcooked with low confidence. The comparison is **from memory and the written sources in [RULES.md](../RULES.md)**. No original-game video or personal playthrough was used to measure the percentage. The Steam achievement and the player walkthrough support reusing a soup can. One dose, dwell time and staging credit are benchmark rules.

| In the Gourmet Chef achievement | In this kitchen | Result |
|---|---|---|
| Select the pot on the stove | Slide the selector into pot mode on a fixed appliance | Changed |
| Draw water at the sink | Press the spring tap above the pitcher | Changed |
| Carry the water in a vessel and pour | Carry and tip the pitcher along a constrained path | Changed |
| Turn up the burner | Rotate the burner crank to enable heat | Kept |
| Add ingredients | Release two supported food pieces inside the pot | Kept |
| Heat ingredients in water | Dwell for 1.2 seconds with heat and water | Kept |
| Receive soup in a can | The first recipe yields a red can | Kept |
| Take the soup out of the pot | The arm removes and temporarily stages the can | Kept |
| Fill again before making more soup | A one-dose reservoir must be replenished | Kept |
| Choose from the kitchen inventory | Three rigid toy foods replace the full selection | Changed |
| Reuse the first soup as an ingredient | Return that particular free body | Kept |
| Optionally add another ingredient | Add corn or cook with the recovered can alone | Kept |
| Unlock Soupception | A second can containing the first completes the trial | Kept |

9 kept, 4 changed, 0 left out. Counting each change at half weight gives 85% rounded. Level 4 of 5, pictures 4 of 5, 85% close from memory and written sources. Questions 1 and 7 remain negative.

| Question | Finding |
|---|---|
| 1. Recognition | No. Recognized pouring, a red pot, corn and a soup can. Guessed Overcooked with low confidence. |
| 2. Completeness | One full free-play achievement. Yes. The full achievement is present, from a dry workspace to the second can. |
| 3. Critical rules | Yes. The dry second batch fails in lose-0-0.jsonl. |
| 4. Work | Yes. The winning trace and the robot view show the arm movements to slide the selector, rotate the burner, press the tap and tip the pitcher. |
| 5. Scoring | Yes for the binary achievement. The last event of win-0 is nested soup and the early refill loss has no achievement. The displayed 100-point progress scale is additional. |
| 6. Materials | Yes. The floor and work surfaces in scene.jpg have distinct textures. |
| 7. Lighting | No. The hard shadow edges are visible in scene.jpg. |
| 8. Shapes | Yes for distinct shapes in parts.jpg. The food is stylized. Contact fidelity is assessed separately in item 4. |
| 9. Surroundings | Yes. The wide view includes the kitchen fittings and crockery. |
| 10. Model view | Yes. robot.jpg and the wrist view use the same [MuJoCo camera](../env/camera.py) as the replay, with the target visible. |

## 7. A person has looked at it

**Yes.** On 2 January 2027, Keyu Zhu (@KeyuZHU19) confirmed watching all 7 videos and reviewing all 8 distinct stills for this task, including the two independent player attempts. The author reported that everything looked good and raised no additional visual or gameplay issues. No further changes were requested. The limitations recorded in items 4 and 6 still apply.
