# Self-check · Night power at camp

This check covers all three robot folders. Reproduction refers to the formal trials. Player attempts below are a separate experiment on seed 0. The public evidence and the source comparison have different limits.

## 1. Everything is there

Merged upstream main `85b98c5558986e1bb577890aec12ec49c1d33b2d` before the check. This is the checklist from [What a task needs](https://github.com/primorLee/Game2Sim/blob/85b98c5558986e1bb577890aec12ec49c1d33b2d/CONTRIBUTING.md#what-a-task-needs). Run commands from the repository root with the chosen folder in `$TASK`.

| Requirement | Evidence |
|---|---|
| Level | [Source comparison](../RULES.md#kept-changed-left-out). Endnight’s Patch 11 notes cover grid wiring, large batteries at night and overload. The fuse countdown and 30 load-seconds are task parameters. See item 6 for omissions. |
| Length | [Panda seed 0](traces/win-0-0.jsonl) reaches 10 raw marks. The non-placement actions are to pull the lead, press the switch and turn the isolator. Checked the event types and final marks on all 48 wins. |
| Seeds | Each task card and trial table has seeds 0–15, with four conditions each and no duplicate keys. |
| Three robots | [panda](../../sons-of-the-forest-night-power/task.json), [iiwa14](../../sons-of-the-forest-night-power-iiwa14/task.json), [gen3](../../sons-of-the-forest-night-power-gen3/task.json). Three sets of 64 rows give 192 trials. |
| Real models | Panda, KUKA LBR iiwa 14 and Kinova Gen3. See the robot descriptions in the three READMEs and [asset sources](../ASSETS.md). |
| Things | Item 4 records where collisions, mass or deformation are incomplete. |
| Scene | [Full view](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/panda/scene.jpg) and [detail](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/panda/parts.jpg). |
| Pictures | MuJoCo via [camera.py](../env/camera.py) draws observations and the replay views. [render.py](../render.py) adds the dashboard. [Model view](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/panda/robot.jpg). The form shows 9 unique stills and 6 GIF copies of task films. |
| Videos | 6 task films and two player attempts. [Full win](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/panda/win.mp4), [loss](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/panda/lose.mp4), [iiwa](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/iiwa14/win.mp4), [Gen3](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/gen3/win.mp4). |
| Recordings | [Manifest](https://github.com/KeyuZHU19/Game2Sim/blob/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/SHA256SUMS) covers 54 standard and control files. Opened all 48 wins, checked time, qpos, score, contact data and exact events against the traces. [Sample NPZ](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/panda/records/win-0.npz). |
| Model access | [Observations and controls](../env/interface.py) expose camera images and display values. Item 5 uses a scripted movement API. |
| Self-check | Items 1–7 below include failures. The author completed the viewing in item 7. |
| Optional bonus | All three arms have parallel grippers. No cross-type bonus claimed. |

`python skills/game2sim/scripts/check_task.py "$TASK" --strict` passed on each folder. Seed 0 event order with finger changes omitted follows.

`reset → lead_connected → near_without_contact → battery_connection → socket_seated → socket_seated → socket_seated → socket_seated → socket_seated → switch_closed → lights_dimmed → lamp_on → lamp_on → lamp_on → lamp_on → lamp_on → isolator_closed → load_restored → sunset → night_watch → success`

## 2. The trials repeat

In new local clones with fresh Python 3.13 environments, installed the pinned requirements from cached wheels. The clone contained the committed trial files, with no original recordings copied in. Used MuJoCo 3.3.7 on CPU. The simulation commit is `2aae820e50e4ef5fa894af19f6f8ba4a64551d71`. A later commit contains the results. The three table fingerprints in Panda, iiwa, Gen3 order are `1bb89f068c`, `aa50ff1c35`, `5d816acfa1`.

```sh
python -m pip install -r "$TASK/env/requirements.txt"
for seeds in 0-3 4-7 8-11 12-15 1 9
do
    python skills/game2sim/scripts/run_trials.py "$TASK" --replay --seeds "$seeds"
done
python skills/game2sim/scripts/run_trials.py "$TASK" --try nothing --seeds 0
```

192/192 formal and 24/24 repeat trials matched without the relaxed endings flag. The runner compared terminal outcome, score and event traces. All 48 matched losses and 48 shortcuts failed. All 48 wins and 48 rule-off trials completed. All three idle trials failed with zero. Docks are 205 mm apart. The connected index on seeds 0, 1 and 2 is 0, 1 and 0. The first pair uses identical loose poses, so position jitter cannot identify the live branch. Check with `env.layout.describe(seed)` in the task directory.

## 3. No points without the work

**Yes for the cases tested.** All three robot folders passed the three `check_task.py` comparisons. Each had 16/16 wins, 0/16 losses completed, 16/16 completions with `sunset` disabled and 0/16 shortcut completions. The losing plan and shortcut installed all five lamps and operated both switches. With `--off terminals` the shortcut won on Panda seed 0.

For the 16 normal-rule probes below I appended `results/self-check/A.py` to `policies/plans.py` in a disposable Panda copy and ran `python skills/game2sim/scripts/run_trials.py COPY --try NAME --seeds 0` for each name. I checked the event times and scores in the resulting recordings. None completed or earned a mark for omitted work.

| Measurement and source | Observed result |
|---|---|
| Five assigned bulbs and one pack on either dock each earn 10 for 15 consecutive 100 Hz samples of aligned, upright pad contact without fingers. Removing a part removes its mark. See `env/detect.py:41–61` and `env/rules.py:96–129`. | `held_pack` scored 0. `repeat_bulb` went 0 → 10 → 0 → 10 → 0. `wrong_lamps` rotated all five assignments, earned no socket marks and failed on activation. `blocked` seated one bulb for 10 despite a low target. |
| A two-finger pull past 55 mm for three samples with both panel tilts at least 0.48 rad earns 10. Finger pressure beyond 6 mm for three samples starts the test. See `env/controls.py:79–87`, `env/trial.py:53–57` and `env/detect.py:59–61`. | `beside` and `stack_on_switch` never activated the switch. `no_lead` failed immediately. All scored 0. |
| Lighting all five adds 10 and safe load adds 10. The two-finger crank threshold is 1.04 rad. A ten-second overload trips the breaker. Missing lamps, a disconnected lead, blackout and exhaustion zero the live score. A blackout allows 16 seconds for repair. Five uninterrupted safe seconds after dusk earn the last 10 and the only source point. See `env/rules.py:132–207`. | `overload` tripped at 64.28 s. `no_pack`, `lose` and `shortcut` expired at 0 after blackout. `stop_at_dusk` ended 1.45 s into the watch with 90 and no win. `break_watch` broke contact at 68.01 s, restarted at 72.43 s and exhausted the pack at 76.71 s for 0. |
| A part below −50 mm, blocked release, early return or the 180 s watchdog ends the trial. See `env/trial.py:39–44,64–84`, `env/arm.py:149–152` and `env/rules.py:108–111`. | `drop_pack` failed at 4.64 s. `stack_bulbs` displaced the first lamp and blocked release. `nothing` timed out at 180 s. All three scored 0. |

The model receives the lamp, load, reserve and timer values through `env/rules.py:59–87` and `env/interface.py:14–26`.

## 4. The things are real

**No.** The visible globes and square grip colliders differ by up to 4.263 mm. A center ray above the mug hits visible material after 61.3 mm and the bench collider after 150 mm. Wires, canvas and auxiliary lamps have no physical counterparts.

I inspected all 14 Panda stills, including `scene.jpg`, `parts.jpg`, `array.jpg`, `switch.jpg` and `finish.jpg`, then compared the scene against both compiled seed-0 models. I reviewed all 263 frames of `win.gif` as a chronological contact sheet and instrumented a fresh winning run at every 2 ms step. The image review can miss small interpenetrations.

Run from the Panda task folder with its declared dependencies.

```sh
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python results/self-check/inventory.py
rg -n 'qpos|qvel|mocap|eq_active|xfrc_applied|qfrc_applied|gravcomp|body_pos|geom_pos|ctrl\[|\.pos\[|cam_pos|mj_reset|mj_setState|mj_applyFT' env policies
```

The script prints every geom with its body, name or index, type, drawing eligibility, contact masks, mass, local dimensions and joint data. The dynamics model has 80 geoms. All have contact masks 1/1, compatible with the fingers. The camera model has 1,610 geoms, 1,536 eligible to draw at reset, 80 collidable and 6 both. Drawing eligibility checks alpha and group before occlusion. Collider names, bodies, types, local poses, sizes and masks agree across builds. Many hidden colliders have separate visible copies. I checked for these before marking a gap. Neither model has flexes, mocap bodies or gravity compensation.

The win lasted 71.28 s (35,640 steps). No free-body step exceeded 1.275 mm. The deepest reported contact was 0.989 mm between the left finger and knob at 58.468 s. In 6,680 free-body samples with origin above 60 mm, every sample had at least one finger contact. This test does not require two jaws at every instant. In a separate 20 mm drop test, the pack and five bulbs each settled 20.12 mm below the raised start after 0.35 s. The joint probes below applied constant generalized forces for 1.8 s on separate resets. Slight overshoot reflects compliant limits.

The live pose writes in `env/arm.py:75–81` initialize the robot. Lines 85–92 use separate inverse-kinematics data, and 127–132 send actuator targets. `env/camera.py:27–49` copies the pose to a separate renderer and adjusts the sky. `env/appearance.py:502–547` sets materials and lights from task state. `env/physics.py:61–68` couples the two hinges to the slider, and `env/panda/panda.xml:251–253` couples the jaws. No object is attached to the hand. Other matches in detection, control checks, trial bookkeeping, recording, observations and `policies/plans.py:121` read state.

The previous submission form describes MuJoCo observations and recorded-state rendering with a Pillow dashboard and FFmpeg encoding. This agrees with `env/camera.py:12–50` and `render.py:48–52,249,278–279`. The form's fixed-cable and rigid-handling statements leave out the lack of wire, guy-line and canvas deformation. Outdoor vegetation is rigid scenery. The mug has a dark top disk and no simulated beverage. No liquid is scored.

### Object inventory

Each of the 32 rows answers questions a–f. Source numbers refer to `env/appearance.py` (A), `env/physics.py` (P), `env/controls.py` (C), `env/arm.py` (R) and `env/panda/panda.xml` (X). Visual additions default to zero mass and 0/0 masks in `env/art.py:67`. “Art” means a fixed visual with no matching collider. “Fixed” needs no mass or force test. “Rigid” is appropriate for a hard part. A question mark after a compiled mass means no independently weighed counterpart was available to establish the factor-of-three test. The reported grip gaps are the maximum absolute differences in first hits along finger contact normals at 20 Hz, starting 10 mm outside each contact on the finger side. Rays test the object’s primitives, excluding arm meshes.

| Object and count | Touch | Shape | Weight | Softness | Forces | Gives way | Source |
|---|---|---|---|---|---|---|---|
| Panda and hand ×1 | Yes | Separate meshes and fingertip boxes, link errors unmeasured | 17.452 kg ? | Rigid | Servos | 7 axes and jaws moved | X15–35,119–231 |
| Plank top ×1, 8 boards | Yes | One slab, 1.2 mm seams filled | Fixed | Rigid | Fixed | Fixed | A194–199, P15 |
| Crossbeams ×2 and legs ×4 | No | Art, legs end 73 mm above deck | Fixed | Rigid | Fixed | Fixed | A200–203,246–248 |
| Arm base plate ×1, bolts ×4 | Bench only | Up to 6 mm relief | Fixed | Rigid | Fixed | Fixed | A204–207, P15 |
| Battery ×1 | Yes | Two boxes, 0.85 mm grip gap | 100 g ? | Rigid | Yes | Free | P16–33, A45–74 |
| Bulbs ×5 | Yes | No, 659 of 9,447 rays at least 3 mm | 60 g each ? | Rigid | Yes | Free | P16–33, A75–84 |
| Battery docks ×2 | Yes | Open four-sided rims, thin trims | Fixed | Rigid | Fixed | Fixed | P34–44, A12–29 |
| Bulb sockets ×5 | Yes | Open rims, clamps extend 6 mm above walls | Fixed | Rigid | Fixed | Fixed | P34–44, A30–44,351–354,429–432 |
| Solar panels ×2 | Yes | Face relief under 2 mm | 240 g each ? | Rigid | Rack coupling | 0.573 rad in win, 0.581 under probe | P49–68, A160–179 |
| Solar supports ×8 | No | Art | Fixed | Rigid | Fixed | Fixed | A180–189 |
| Slider guide and dial base ×1 each | Yes | Same primitives with trim | Fixed | Rigid | Fixed | Fixed | C15–17,31–40,90–115 |
| Lead shuttle ×1 | Yes | 0 mm on sampled grip | 60 g ? | Rigid | Yes | 63.65 mm in win, 64.52 mm at 1 N | C18–30, A463–478 |
| Rotary isolator ×1 | Yes | 0 mm on sampled knob | 50 g ? | Rigid | Yes | 1.233 rad in win, 1.246 at 0.025 Nm | C41–70,105–118 |
| Test cap ×1 | Yes | 1.075 mm at fingers | 20 g ? | Rigid | Spring | 8.34 mm in win, 10.24 at 3.2 N | R57–69, A92–96 |
| Switch housing ×1 | Bench only | Art under cap | Fixed | Rigid | Fixed | Fixed | A85–91 |
| Bus wiring, clips and terminal block ×1 set | No | Art | Fixed | No cable flex | Fixed | No bending | A97–156,463–478 |
| Charge and status module ×1, seat lights ×5, control lights ×2 | Bench only | Art, raised up to 23 mm | Fixed | Rigid | Fixed | Fixed | A355–357,415–428,479–489 |
| Utility lamps ×3 and poles ×2 | No | Art | Fixed | Rigid | Fixed | Fixed | A381–403 |
| Hanging wire and feed ×1 run | No | Art | Fixed | No flex | Fixed | No sag response | A386–413 |
| Mug with handle ×1 | No | Art, center gap 88.7 mm | No body | Rigid | No | Immobile | A267–280 |
| Coiled wire ×1 | No | Art | No body | No flex | No | Immobile | A281–287 |
| Screwdrivers ×2 | No | Art | No bodies | Rigid | No | Immobile | A288–292 |
| Compass ×1 | No | Art | No body | Rigid | No | Immobile | A293–295 |
| Deck ×1 | No | Art | Fixed | Rigid | Fixed | Fixed | A246–248 |
| Log rails and stockade ×1 enclosure | No | Art | Fixed | Rigid | Fixed | Fixed | A208–217,227–229,249–255,298–315 |
| Stacked logs ×12 | No | Art | No bodies | Rigid | No | Immobile | A218–226 |
| Shelter poles and ridge ×1 frame | No | Art | Fixed | Rigid | Fixed | Fixed | A237,244–245 |
| Canvas panels ×2, guy lines ×2 | No | Art | No cloth mass | No flex | Fixed | No bending | A230–245 |
| Stump and axe ×1 each | No | Art | No axe body | Rigid | Fixed | Axe immobile | A316–324 |
| Supply case ×1 | No | Art | No body | Rigid | No | No lid joint | A325–332 |
| Tree trunks ×9 and branches | No | Art | Fixed | Rigid | Fixed | Fixed | A333–350 |
| Ground foliage ×236 blades | No | Art | No bodies | No flex | Fixed | Outdoor exception | A256–266 |

## 5. A model can play it

Two independent sessions, one with GPT-6.3 Astra and one with GPT-6.2 Sol, used separate player folders with starting views, controls, locations and game rules. Neither saw the winning plan. The scripts were read before execution in disposable copies with `--try` on seed 0. The official policy files were untouched. There were 6 attempts across the three robots. Panda, iiwa 14, Gen3 in order. Model 1 reached 10/10, 10/10, 10/10 and model 2 reached 10/10, 10/10, 10/10.

[Plans, feedback and a mark-by-mark table for each attempt](models/README.md). Best trials are selected by points, with a complete trial preferred. [Model 1 video](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/night-power/players/model-1-panda-r1.mp4) · [NPZ](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/night-power/players/model-1-panda-r1.npz) · [Model 2 video](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/night-power/players/model-2-panda-r1.mp4) · [NPZ](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/night-power/players/model-2-panda-r1.npz)

## 6. It is like the game

An independent viewer saw only anonymous image panels. Identified a forest power station, five lamps and a solar array, without naming the game. The comparison is **from memory and the written sources in [RULES.md](../RULES.md)**. No original-game video or personal playthrough was used to measure the percentage. Endnight’s Patch 11 notes cover grid wiring, large batteries at night and overload. The fuse countdown and 30 load-seconds are task parameters.

| In a camp power installation | In this workcell | Result |
|---|---|---|
| Put solar panels on a support or in the open | Pulling the plug deploys both hinged panels on existing stands | Changed |
| Collect a large battery in the world | A charged pack starts within reach | Left out |
| Connect the panel and the load with wire | A guided two-pin plug closes the cable run | Changed |
| A grid is defined by its connections | Follow the lead from a dock to the lamp rail | Kept |
| Connect storage to the grid needing it | Seat a battery on either branch | Kept |
| Add bulbs to a wired structure | Fit five separate modules in wired seats on a bench | Changed |
| Turn lights on | A spring switch starts the test and the crank sheds the auxiliary load | Changed |
| Daylight powers a connected grid | Both panels supply power before sunset | Kept |
| Solar production stops in the dark | At dusk the panels supply nothing | Kept |
| Night lighting needs storage on the same grid | Only the connected pack supplies this rail | Kept |
| Lights go dark without a working supply | The lamps extinguish and the watch resets on loss of supply | Kept |
| Time passes outdoors | The switch starts a compressed day and night | Changed |
| Heavy loads dim the lights or overload the grid | Eight loads dim the lamps. Sustained excess trips the grid | Kept |

7 kept, 5 changed, 1 left out. Counting each change at half weight gives 73% rounded. Level 2 of 5, pictures 3 of 5, 73% close from memory and written sources. Questions 1, 2, 5, 7 and 8 remain negative.

| Question | Finding |
|---|---|
| 1. Recognition | No. Identified a forest power station, five lamps and a solar array, without naming the game. |
| 2. Completeness | One camp power cycle. No. The setup begins with an existing camp, without collection and support construction. |
| 3. Critical rules | Yes. The wrong branch fails after dark. See lose-0-0.jsonl. |
| 4. Work | Yes. The winning trace and the robot view show the arm movements to pull the lead, press the switch and turn the isolator. |
| 5. Scoring | No. Timed demand and the 100-point scale are added. See the lower strip in win.mp4. |
| 6. Materials | Yes. The floor and work surfaces in scene.jpg have distinct textures. |
| 7. Lighting | No. The hard shadow edges are visible in scene.jpg. |
| 8. Shapes | No. The globes use square handling collars in parts.jpg. |
| 9. Surroundings | Yes. The wide view includes the camp and tree line. |
| 10. Model view | Yes. robot.jpg and the wrist view use the same [MuJoCo camera](../env/camera.py) as the replay, with the target visible. |

## 7. A person has looked at it

**Yes.** On 2 January 2027, Keyu Zhu (@KeyuZHU19) confirmed watching all 8 videos and reviewing all 9 distinct stills for this task, including the two independent player attempts. The author reported that everything looked good and raised no additional visual or gameplay issues. No further changes were requested. The limitations recorded in items 4 and 6 still apply.
