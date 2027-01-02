# Self-check · Workshop wrench relay

This check covers all three robot folders. Reproduction refers to the formal trials. Player attempts below are a separate experiment on seed 0. The public evidence and the source comparison have different limits.

## 1. Everything is there

Merged upstream main `85b98c5558986e1bb577890aec12ec49c1d33b2d` before the check. This is the checklist from [What a task needs](https://github.com/primorLee/Game2Sim/blob/85b98c5558986e1bb577890aec12ec49c1d33b2d/CONTRIBUTING.md#what-a-task-needs). Run commands from the repository root with the chosen folder in `$TASK`.

| Requirement | Evidence |
|---|---|
| Level | [Source comparison](../RULES.md#kept-changed-left-out). Shacknews and Prima describe the workshop, barred checkpoint, search and cell transfer. The inspections here are two hand presentations. See item 6 for omissions. |
| Length | [Panda seed 0](traces/win-0-0.jsonl) reaches 12 raw marks. The non-placement actions are to push the bin, slide the grille, drive between bays and transfer the wrench under a shared grip. Checked the event types and final marks on all 48 wins. |
| Seeds | Each task card and trial table has seeds 0–15, with four conditions each and no duplicate keys. |
| Three robots | [panda](../../a-way-out-wrench-relay/task.json), [iiwa14](../../a-way-out-wrench-relay-iiwa14/task.json), [gen3](../../a-way-out-wrench-relay-gen3/task.json). Three sets of 64 rows give 192 trials. |
| Real models | Panda, KUKA LBR iiwa 14 and Kinova Gen3. See the robot descriptions in the three READMEs and [asset sources](../ASSETS.md). |
| Things | Item 4 records where collisions, mass or deformation are incomplete. |
| Scene | [Full view](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/panda/scene.jpg) and [detail](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/panda/parts.jpg). |
| Pictures | MuJoCo via [camera.py](../env/camera.py) draws observations and the replay views. [render.py](../render.py) adds the dashboard. [Model view](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/panda/robot.jpg). The form shows 10 unique stills and 6 GIF copies of task films. |
| Videos | 6 task films and two player attempts. [Full win](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/panda/win.mp4), [loss](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/panda/lose.mp4), [iiwa](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/iiwa14/win.mp4), [Gen3](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/gen3/win.mp4). |
| Recordings | [Manifest](https://github.com/KeyuZHU19/Game2Sim/blob/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/SHA256SUMS) covers 53 standard and control files. Opened all 48 wins, checked time, qpos, score, contact data and exact events against the traces. [Sample NPZ](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/panda/records/win-0.npz). |
| Model access | [Observations and controls](../env/interface.py) expose camera images and display values. Item 5 uses a scripted movement API. |
| Self-check | Items 1–7 below include failures. The author completed the viewing in item 7. |
| Optional bonus | All three arms have parallel grippers. No cross-type bonus claimed. |

`python skills/game2sim/scripts/check_task.py "$TASK" --strict` passed on each folder. Seed 0 event order with finger changes omitted follows.

`reset → bin_clear → grille_open → lookout_diverted → sender_lift → entered → presented → shared_grip → receiver_carry → first_clear → entered → bars_grip → return_carry → inspection_started → second_clear → entered → cell_grip → cell_carry → delivered → success`

## 2. The trials repeat

In new local clones with fresh Python 3.13 environments, installed the pinned requirements from cached wheels. The clone contained the committed trial files, with no original recordings copied in. Used MuJoCo 3.3.7 on CPU. The simulation commit is `60c094c216858e8615b43ac3d6836c0b953fbebd`. A later commit contains the results. The three table fingerprints in Panda, iiwa, Gen3 order are `25eee4af4e`, `b35f222d22`, `d4aa5bbf52`.

```sh
python -m pip install -r "$TASK/env/requirements.txt"
for seeds in 0-3 4-7 8-11 12-15 1 9
do
    python skills/game2sim/scripts/run_trials.py "$TASK" --replay --seeds "$seeds"
done
python skills/game2sim/scripts/run_trials.py "$TASK" --try nothing --seeds 0
```

192/192 formal and 24/24 repeat trials matched without the relaxed endings flag. The runner compared terminal outcome, score and event traces. All 48 matched losses and 48 shortcuts failed. All 48 wins and 48 rule-off trials completed. All three idle trials failed with zero. The vent and clear cell signs on seeds 0, 1 and 2 are (-1, -1), (+1, -1) and (-1, +1). Each opening changes side by 324 mm. Pickup y is 39.2, 39.2 and -16.7 mm. Check with `env.layout.describe(seed)` in the task directory.

## 3. No points without the work

**Yes for the cases tested.** All three robot folders passed the three `check_task.py` comparisons. Each had 16/16 wins, 0/16 scanner-route completions, 16/16 with `scanner` disabled and 0/16 sequential handoff completions. The scanner route ended at the alarm. The shortcut attempted extraction after resting the tool on the sill and won for 91.67 with `--off handoff` on Panda seed 0.

I appended `results/self-check/C.py` to `policies/plans.py` in a disposable Panda copy, then ran `python skills/game2sim/scripts/run_trials.py COPY --try NAME --seeds 0` for each of the 22 normal-rule plans below. None completed. The results below count unique marks out of 12. Failure preserves marks and only delivery earns the source point (`env/rules.py:28–40,56–62`, `env/trial.py:67–88`).

| Measurement and source | Observed result |
|---|---|
| Bin travel over 190 mm earns one mark. The grille requires over 235 mm and two fingers for three samples. The sender's two-finger lift over 65 mm on its side needs eight samples while the other hand has been empty at the lookout for 250 ms. See `env/detect.py:89–110,133–135` and `env/rules.py:92–105`. | `repeat_bin`, `empty_passes` and `receiver_only` got just the bin mark. `sender_only` and `no_diversion` triggered the lookout with 0 and 1. `open_jaws` failed to open the grille. `obstructed` and `short_push` earned no presentation. The latter moved the bin past threshold during the attempted crossing. |
| Presentation requires the lifted wrench in a clear opening at the correct station. Crossing outside a port, using the scanner first, entering an obstructed vent or crossing at the wrong station fails. See `env/detect.py:68–78` and `env/rules.py:106–126`. | `over_wall` and `lose` stopped with 2. `squeeze` entered a blocked vent with 1. `wrong_bay` stopped with 9. |
| Each of the three grips requires both finger pairs for 120 ms in the opening, over 76 mm high without sill contact. Each extraction needs the receiving pair alone for 80 ms beyond 155 mm at over 66 mm high. Unattended sill contact for 100 ms invalidates direct transfer. See `env/detect.py:130–152` and `env/rules.py:121–161`. | `shortcut` rested on the sill and failed with 3. `miss_bars` and `miss_cell` left the receiving jaws open and stopped with 6 and 9. Neither received the missing grip or carry. |
| Each inspection requires 250 ms with the correct hand empty at its marker, the other holding the wrench clear and both rails docked. Premature re-entry or the occupied cell fails (`env/detect.py:93–129`, `env/rules.py:138–161`). | `unchecked` failed with 5, `skip_second` with 8 and `occupied_cell` with 9. |
| Delivery needs stage three, release on the tray, alignment, five blocked sightlines and 200 ms of valid support. A drop below −50 mm, early return or 120 s timeout fails (`env/detect.py:30–49,79–88,149–154`, `env/rules.py:85–91,162–167`). | `hold_at_tray` and `off_center` stopped at 11. `drop_tool` failed with 2 at 23.58 s. `nothing` timed out at 120 s for 0. |

The model receives the stage, inspection and route indicators (`env/rules.py:42–54`, `env/interface.py:27–36`). The visibility check samples one viewpoint.

## 4. The things are real

**No.** A vertical ray through the wrench ring missed all visible wrench parts and struck its solid collision cylinder after 87 mm. Sixteen lower bars in the two later bays are invisible. Their horizontal center rays hit collision geometry after 46 mm, with the nearest visible world geometry 1.226–1.660 m away. All eight equivalent workshop rays hit both at 46 mm.

I inspected all 18 Panda stills, including `scene.jpg`, `parts.jpg`, `handoff.jpg`, `bars.jpg`, `route.jpg`, `cell.jpg` and `cache.jpg`, then compared the scene against both compiled seed-0 models. I reviewed all 276 frames of `win.gif` as a chronological contact sheet and instrumented a fresh winning run at every 2 ms step. The image review can miss small interpenetrations.

Run from the Panda task folder with its declared dependencies.

```sh
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python results/self-check/inventory.py
rg -n 'qpos|qvel|mocap|eq_active|xfrc_applied|qfrc_applied|gravcomp|body_pos|geom_pos|ctrl\[|\.pos\[|cam_pos|mj_reset|mj_setState|mj_applyFT' env policies
```

The script prints every geom with its body, name or index, type, drawing eligibility, contact masks, mass, local dimensions and joint data. The dynamics model has 102 geoms. All have contact masks 1/1, compatible with the fingers. The camera model has 1,443 geoms, 1,346 eligible to draw at reset, 102 collidable and 5 both. Drawing eligibility checks alpha and group before occlusion. Collider names, bodies, types, local poses, sizes and masks agree across builds. Many hidden colliders have separate visible copies. I checked for these before marking a gap. Neither model has flexes, mocap bodies or gravity compensation.

The win lasted 75.05 s (37,525 steps). The largest wrench translation per step was 1.129 mm. The deepest reported contact was 0.607 mm between the receiver's left finger and east grip at 67.464 s. In 27,434 free-body samples with origin above 60 mm, every sample had at least one finger contact. This test does not require two jaws at every instant. In a separate 20 mm drop test, the wrench settled 20.12 mm below the raised start after 0.35 s. The joint probes below applied constant generalized forces for 1.8 s on separate resets. Slight overshoot reflects compliant limits.

The pose writes in `env/arm.py:68–80` initialize the two robots. Lines 82–91 use separate inverse-kinematics data. Lines 118–127 and 144–160 drive arms, fingers and rails through actuator targets. `env/physics.py:35–42,43–77` copies finger couplings and adds force-limited rail actuators. `env/trial.py:38–46` reads the wrench to correct the hand target. `env/camera.py:21–33` copies poses and follows the measured rail positions in the renderer. `env/appearance.py:531–575` recolors lamps and markings. Other matches in detection, observations, recording and trial setup read state. No wrench pose override, hand weld or external pull was found.

The previous submission form describes MuJoCo observations and recorded-state rendering with a Pillow dashboard and FFmpeg encoding. This agrees with `env/camera.py:11–33` and `render.py:70–74,269,298–299`. The form identifies physical bars and a simplified wrench. It omits the invisible lower bars, the visual-only upper bars and the filled ring. Handled objects are rigid. Bedding and coils have no soft model. No liquid is scored. The guard is represented by indicators and sightline tests, with no visible character body.

### Object inventory

Each of the 36 rows answers questions a–f. Source numbers refer to `env/appearance.py` (A), `env/physics.py` (P), `env/controls.py` (C), `env/arm.py` (R) and `env/panda/panda.xml` (X). Visual additions default to zero mass and 0/0 masks in `env/art.py:79`. “Art” means a fixed visual with no matching collider. “Fixed” needs no mass or force test. “Rigid” is appropriate for a hard part. A question mark after a compiled mass means no independently weighed counterpart was available to establish the factor-of-three test. The reported grip gaps are the maximum absolute differences in first hits along finger contact normals at 20 Hz, starting 10 mm outside each contact on the finger side. Rays test the object’s primitives, excluding arm meshes.

| Object and count | Touch | Shape | Weight | Softness | Forces | Gives way | Source |
|---|---|---|---|---|---|---|---|
| Pandas and hands ×2 | Yes | Separate meshes and fingertip boxes, link errors unmeasured | 17.452 kg per arm ? | Rigid | Servos | 7 axes and jaws per arm moved | X15–35,119–231, P12–42 |
| Powered carriages ×2 | Yes | Same boxes plus bolt relief | 28 kg each ? | Rigid | 2,200 N limit | 3.0001 m travel each | P43–76, A250–262 |
| Rail beds ×2, rods ×4, supports ×6 | No | Art, motion constrained by slide joints | Fixed | Rigid | Fixed | Fixed | A250–271, P47–57 |
| Worktops ×3 | Yes | Slab faces within 0.2 mm on top | Fixed | Rigid | Fixed | Fixed | P84–91, A105–107,281–288 |
| Table legs ×12 and frames | No | Art around slabs | Fixed | Rigid | Fixed | Fixed | A108–115,289–295 |
| Coils ×2 | No | Art | No bodies | No flex | No | Immobile | A116–118 |
| Wrench shaft and grips ×1 tool | Yes | 1 mm max over 30,689 rays | 42 g total ? | Rigid, no rubber compliance | Yes | Free | P144–153, A222–240 |
| Ring end ×1 | Yes | No, hole filled | Included in tool | Rigid | Yes | Part of tool | P154–163, A228–230 |
| Open fork ×1 | Yes | Two prongs, open gap preserved | Included in tool | Rigid | Yes | Part of tool | P164–171, A241–244 |
| Sliding bin ×1 | Yes | Outer box within 3 mm, 6 mm clearance underneath | 360 g ? | Rigid | Yes | 231.63 mm in win, 255.18 at 1.5 N | P132–143, A188–209 |
| Grille ×1, handle and bracket | Yes | 0 mm on grip, solid plate behind louver gaps | 65 g ? | Rigid | Yes | 254.91 mm in win, 260.39 at 0.7 N | P172–202, A121–142 |
| Grille guides ×2 | No | Art | Fixed | Rigid | Fixed | Fixed | A127 |
| Sills ×3, lintels ×3, divider posts ×9 | Yes on cores | Later posts extend 16 mm beyond cores | Fixed | Rigid | Fixed | Fixed | P102–131, A143–159,326–335 |
| Lower bars in workshop ×8 | Yes | Matching capsules, 2 mm trim | Fixed | Rigid | Fixed | Fixed | P106–118, A447–452 |
| Lower bars in checkpoint and cell ×16 | Yes | No, invisible capsules | Fixed | Rigid | Fixed | Fixed | P119–131, A326–354,447–452 |
| Upper bars ×26, rails ×4 | No | Art above physical lintels | Fixed | Rigid | Fixed | Fixed | A336–339 |
| Gate trims and lamps on six ports | Partial | Art over lintels and around openings | Fixed | Rigid | Fixed | Fixed | A160–187,340–354,453–463 |
| Inspection and cell beacons ×4 and posts | Partial | No collider at light height | Fixed | Rigid | Fixed | Fixed | A296–325, P102–131 |
| Call target ×1 and hand markings ×2 | Table only | Paint and raised details up to 6.8 mm | Fixed | Rigid | Fixed | Hover zones, no buttons | A366–370,426–446, env/detect.py:93–129 |
| Receiving tray ×1 | Yes | Matching slab, trim within 0.3 mm | Fixed | Rigid | Fixed | Fixed | P101, A210–219 |
| Cistern ×1 | Yes | Core matches, cap and trim up to 7 mm | Fixed | Rigid | Fixed | Fixed | P94–100, A355–365 |
| Bowl and flush button ×1 each | No distinct contact | Art overlaps table and tank | Fixed | Rigid | Fixed | No flush joint | A358–361 |
| Floors ×2 and enclosing walls | No | Art | Fixed | Rigid | Fixed | Fixed | A21–28,44–46,273–279,398 |
| Barred windows ×3 | No | Art | Fixed | Rigid | Fixed | Fixed | A47–53 |
| Pipe runs ×7 | No | Art | Fixed | Rigid | Fixed | Fixed | A54–59 |
| Lockers ×5 | No | Art | Fixed | Rigid | Fixed | No hinges | A60–73 |
| Rear workbench and pegboard ×1 set | No | Art, no modeled legs | Fixed | Rigid | Fixed | Fixed | A74–76 |
| Pegboard tools ×11 | No | Art | No bodies | Rigid | No | Immobile | A77–89 |
| Rear drawers ×3, side drawers ×10 | No | Art | Fixed cabinets | Rigid | Fixed | No slides | A90–92,98–102 |
| Workshop cans ×2 | No | Art | No bodies | Rigid | No | Immobile | A93–96 |
| Side and end security bars ×54 | No | Art | Fixed | Rigid | Fixed | Fixed | A272–278,398–401 |
| Checkpoint cabinets and lights ×2 sets | No | Art | Fixed | Rigid | Fixed | Fixed | A371–390 |
| Checkpoint tins ×10 | No | Art | No bodies | Rigid | No | Immobile | A391–397 |
| Bunk frames ×4 | No | Art, no supporting posts modeled | Fixed | Rigid | Fixed | Fixed | A402–406 |
| Mattresses, blankets and pillows ×4 each | No | Art | No bodies | No flex | No | Immobile | A407–413 |
| Rear gate and beacon ×1 | No | Art | Fixed | Rigid | Fixed | No gate joint | A464–474 |

## 5. A model can play it

Two independent sessions, one with GPT-6.3 Astra and one with GPT-6.2 Sol, used separate player folders with starting views, controls, locations and game rules. Neither saw the winning plan. The scripts were read before execution in disposable copies with `--try` on seed 0. The official policy files were untouched. There were 21 attempts across the three robots. Panda, iiwa 14, Gen3 in order. Best per arm for model 1 was 12/12, 12/12, 12/12 and for model 2 was 5/12, 2/12, 5/12.

[Plans, feedback and a mark-by-mark table for each attempt](models/README.md). Best trials are selected by points, with a complete trial preferred. [Model 1 video](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/wrench-relay/players/model-1-panda-r3.mp4) · [NPZ](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/wrench-relay/players/model-1-panda-r3.npz) · [Model 2 video](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/wrench-relay/players/model-2-gen3-r3.mp4) · [NPZ](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/wrench-relay/players/model-2-gen3-r3.npz)

## 6. It is like the game

An independent viewer saw only anonymous image panels. Recognized a wrench moving between two arms across bars, without naming the game or chapter. The comparison is **from memory and the written sources in [RULES.md](../RULES.md)**. No original-game video or personal playthrough was used to measure the percentage. Shacknews and Prima describe the workshop, barred checkpoint, search and cell transfer. The inspections here are two hand presentations.

| In Wrench Relay | In the three stations | Result |
|---|---|---|
| Divert attention from the pickup | B holds the diversion position while A lifts | Changed |
| Find the wrench in the workshop | Pick up the free tool on A’s bench | Kept |
| One partner exits empty-handed through the detector | B starts beyond the detector | Left out |
| Reach the supply room | The supply side starts across the workshop wall | Changed |
| Move the bin blocking the vent | B pushes the bin along its guide | Kept |
| Kick the vent open | A slides the metal cover by its handle | Changed |
| Keep metal out of the detector | Entering the detector with the wrench ends the run | Kept |
| Pass the wrench through the vent | A and B support opposite grips of one tool | Kept |
| Carry it away on the far side | B extracts it alone and carries it to the next station | Kept |
| Keep the tool with the partner waiting at the bars | B holds it while A is checked | Kept |
| Pass the pat-down empty-handed | A presents an unladen gripper over a marked region | Changed |
| Give the tool back through the bars | B offers and A takes the wrench | Kept |
| The other partner can now pass inspection | B presents an empty gripper while A holds the tool | Changed |
| Distract the guards by talking | No dialogue or characters | Left out |
| Find a cell without guards during the search | Choose the free side after the checkpoint | Kept |
| Pass to the partner in that cell | A and B exchange the wrench for a third time | Kept |
| Hide it behind the toilet | B hides it on a support behind a solid cistern, out of view of the aisle probe | Changed |

9 kept, 6 changed, 2 left out. Counting each change at half weight gives 71% rounded. Level 2 of 5, pictures 3 of 5, 71% close from memory and written sources. Questions 1, 2, 5, 7 and 8 remain negative.

| Question | Finding |
|---|---|
| 1. Recognition | No. Recognized a wrench moving between two arms across bars, without naming the game or chapter. |
| 2. Completeness | One workshop-to-cell relay. No. The receiving arm starts beyond the detector. Its initial empty-handed passage and one guard interaction are abstracted. |
| 3. Critical rules | Yes. The scanner ends lose-0-0.jsonl. The final tray needs concealment. |
| 4. Work | Yes. The winning trace and the robot view show the arm movements to push the bin, slide the grille, drive between bays and transfer the wrench under a shared grip. |
| 5. Scoring | No. The 12 marks and progress scale are task-specific. See the final tray view. |
| 6. Materials | Yes. The floor and work surfaces in scene.jpg have distinct textures. |
| 7. Lighting | No. The hard shadow edges are visible in scene.jpg. |
| 8. Shapes | No. The tool has large grasping blocks in handoff.jpg. |
| 9. Surroundings | Yes. The wide view includes the workshop, station barriers and cells. |
| 10. Model view | Yes. robot.jpg and the wrist view use the same [MuJoCo camera](../env/camera.py) as the replay, with the target visible. |

## 7. A person has looked at it

**Yes.** On 2 January 2027, Keyu Zhu (@KeyuZHU19) confirmed watching all 8 videos and reviewing all 10 distinct stills for this task, including the two independent player attempts. The author reported that everything looked good and raised no additional visual or gameplay issues. No further changes were requested. The limitations recorded in items 4 and 6 still apply.
