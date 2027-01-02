# Night crossing · checks on all three robots

2 January 2027. These are author-side tests of the published task at `f1a8ae3`. This revision adds documentation, probes and measurements. The simulation, policies, formal tables and reviewed media are unchanged.

## 1. Contents and size · yes

| Requirement | Evidence |
|---|---|
| Level and scoring | [Rules](../RULES.md), [scope comparison](../REVIEW.md) and [first win](media/win.mp4). This is one game decision in a custom round. See item 6. |
| Length | [First trace, seed 12000](traces/win-12000-0.jsonl). Two loaded plates, two hand pushes and a supported stop give five advances. Travel, plate pressing and hand pushing are three kinds of action. Grasp and placement are excluded from the action kinds. |
| Models | Unitree G1, Ridgeback with Franka Panda and Ridgeback with Kinova Gen3. Each has its own [task card](../task.json) and runs alone. A second hand on Gen3 adds no robot. |
| Seeds and runs | Each folder has seeds 12000–12015, four conditions per seed, 64 [table rows](trials.csv) and 64 event logs. |
| Scene and objects | [Overview](media/overview.jpg), [contact detail](media/detail.jpg), [onboard view](media/onboard.jpg), [asset sources](../ASSETS.md) and the inventory in item 4. |
| Rendering | [Camera code](../cameras.py) uses Isaac Sim 4.5 RTX RaytracedLighting for live RGB and pose replay. Blender supplied meshes. |
| Films and pictures | Six 720p films and 18 result stills across the three folders. They include a complete G1 win and [loss](media/lose.mp4), both other wins and two extra comparisons. The PR includes online playback links. |
| Numeric recordings | 48 complete wins plus one loss and its rule-off run at seed 12000 per robot, 54 formal [recordings](states) in all. One additional hand comparison brings the file count to 55. Each [audit](audit.json) lists the 64 formal hashes. |
| Player and review | [Player entry point](../demo.py), [setup](../README.md#run-it), [controls](../NOTES.md) and items 4–7 below. |

Checked the task files against upstream `85b98c5` in an isolated checkout. Only the three task folders change in the PR. `check_task.py --strict` passed in all three folders. The test suites passed 27 + 23 + 26 tests. All three built-in comparisons passed in every folder. This row reports file and form completeness. The next rows assess the content.

## 2. Reproduction · yes on one host

Fresh clones at `f1a8ae3` ran PhysX CPU TGS at 2 ms. G1 used the pinned Unitree walking policy and ONNX Runtime 1.22.0 CPU. The [new ledger](self-check/extra.csv) covers all 192 official rows and separate launches for seeds 12000 and 12001 on each robot (24 more). All 216 archives reproduced their original SHA-256, including the sample histories and report. We checked the terminal state, points, source score, time and event order against the tables and traces. The [earlier repeat](repeat.json) is separate. All runs used the same host. Cross-machine agreement remains untested.

The [UV layout generator](../env/rules.py#L16) changes side, distance and radius. The three centres and radii in metres are (5.9981, −0.9948), 0.4763 at 12000, (6.0770, +1.0429), 0.5500 at 12001 and (5.8498, −1.0941), 0.5302 at 12002. The map also moves the treads and hinges. All robots get the same map for a given seed.

For each robot follow its README, setting `T`, `S` and `I` as shown there. Set `OUT` to a fresh absolute path on a data disk. From the repository root, run the following. The grouped replays used two shares for the first three seeds and four for the rest. The final calls start a separate process per seed.

```bash
ROOT="$PWD"
P="$ROOT/tasks/dying-light-2-uv-crossing/results/self-check"
RUN="$ROOT/$S/run_trials.py"
D="$OUT/$(basename "$T")"
mkdir -p "$D"
python "$S/check_task.py" "$T" --strict
(cd "$T" && python -S -m unittest discover -s tests -t .)
python "$T/audit.py"
for i in 1 2
do
  G2S_RECORD="$D/group$i" "$I" "$RUN" "$ROOT/$T" --replay --seeds 12000-12002 --part "$i/2"
done
for i in 1 2 3 4
do
  G2S_RECORD="$D/groupx$i" "$I" "$RUN" "$ROOT/$T" --replay --seeds 12003-12015 --part "$i/4"
done
for seed in 12000 12001
do
  G2S_RECORD="$D/single$seed" "$I" "$RUN" "$ROOT/$T" --replay --seeds "$seed"
done
python "$P/verify.py"
```

[verify.py](self-check/verify.py) compares the ledger to all three tables, event logs, published digests and the packaged formal states. A blank in `matches_archive` means the row is an extra test outside the table.

### Interrupted processes and recovery

The Gen3 shortcut process for 12003–12015 aborted in the Isaac runtime after eight completed captures. The assertion reported `pthread_setspecific` error 22. We reran all 13 shortcut trials in four shorter shares. All eight earlier files matched their replacements. The interrupt counts refer to process attempts. No incomplete trial received a score. The ledger lists one completed result per requested replay and omits these duplicate partial batches. CPU-only runs also logged unavailable graphics and CUDA contexts. The physical solver ran on the CPU. The cause of the thread failure is unresolved.

If a grouped run aborts, keep its incomplete folder separately and restart the affected condition. The following is the short-process fallback for the mobile Gen3. The replacement files go under the original group label.

```bash
label=groupx4
condition=shortcut
for i in 1 2 3 4
do
  G2S_RECORD="$D/$label" "$I" "$RUN" "$ROOT/$T" --replay --seeds 12003-12015 --only "$condition" --part "$i/4"
done
```

## 3. Can a shortcut buy points? · yes, the checks held

[The score](../env/trial.py#L373) counts each distinct plate or gate once for 20 points. A supported stop with all four gives 100. The source measure is remaining immunity in seconds. All three robots won 16/16 via UV, exhausted 16/16 on the direct route, escaped 16/16 with dark decay disabled on that same route and failed 16/16 when skipping the second tread. The bypass credited only three real contacts (60).

| Measured condition | Extra trial at 12000 | Outcome |
|---|---|---|
| [Plate](../env/rules.py#L73) travel over 1.2 mm, peak over 25 N and at least 0.05 N·s in at least 6 ms of continuous support. | Stand still. | All exhausted at zero points. |
| [Hand contact](../env/trial.py#L141) and [gate motion](../env/trial.py#L259) require at least 0.50 N·s, 6 ms, 2 mm slider motion and 60 mm forward reach, plus more than 25° rotation. | Remove the reach and hand opening. | All three body pushes failed after one loaded plate. Each kept only 20 points. |
| [Night exposure](../env/rules.py#L32) drains 13.4 s before the final 1.0 s of health. Inside the disk immunity rises by 7 s per second without healing. | Sprint directly, aim at the reflected bay or aim at one quarter of its lateral offset. | All nine exhausted. The sprint earned 80. The wrong side earned 40 or 60. The smaller offset earned 60. |
| [Landing](../env/trial.py#L289) requires x ≥ 12.7 m, lateral offset below 0.70 m, speed below 0.16 m/s and support above 120 N for 12 ticks at 50 Hz. | Move the final target 0.82 m earlier. | All stopped short with four fixture credits (80). |

The [G1 trace](traces/win-12000-0.jsonl) shows two registered plate presses at 1.816 and 14.690 s, pushes at 4.680 and 19.720 s, and a stable landing at 24.140 s. First contact preceded each push. Time outside UV, loss of support, falls, illegal contact, an unfinished plan and the 46 s limit are checked separately.

### Five seconds before moving

The probe calls `wait(5.0)` before the unchanged winning plan. Only simulated time passes. We first observed a split on 12000, then extended it to 12001–12015. These rows are exploratory. The official table and exposure budget stay unchanged.

| Robot | Normal first UV entry | First entry after waiting | Escapes after waiting |
|---|---:|---:|---:|
| G1 | 9.84–10.42 s | None | 0/16 |
| Ridgeback + Panda | 8.84–9.20 s | 13.82–14.20 s | 16/16 |
| Ridgeback + Gen3 | 8.84–9.18 s | 13.84–14.18 s | 16/16 |

G1 still earned the first 40 points and exhausted at 14.40 s on every seed. Both wheeled systems reached the disk before that deadline, sometimes after immunity hit zero. This compares complete robot and controller pairs. It cannot separate gait, drive speed, reach and braking. Filter [extra.csv](self-check/extra.csv) for captures beginning with `hesitate-` and compare to the 48 winning traces. The [16 s capacity test](../REVIEW.md#same-roof-different-travel-time) changes a different variable.

From the same shell, run these commands with each robot. The [probe](self-check/depart_uv.py) registers plans in memory without changing the measured source. It uses the same `--try` entry point and public robot actions. Each short test starts at seed 12000.

```bash
G2S_RECORD="$D/idle" "$I" "$RUN" "$ROOT/$T" --try nothing --seeds 12000
(
  cd "$T"
  for mode in bump sprint short_stop other_side miss_uv
  do
    G2S_RECORD="$D/$mode" "$I" "$P/depart_uv.py" "$RUN" "$mode"
  done
  G2S_RECORD="$D/hesitate" "$I" "$P/depart_uv.py" "$RUN" hesitate
  for first in 12001 12005 12009 12013
  do
    last=$((first+3))
    if [ "$last" -gt 12015 ]
    then
      last=12015
    fi
    G2S_RECORD="$D/delay$first" "$I" "$P/depart_uv.py" "$RUN" hesitate "$first-$last"
  done
)
```

After all three sets, `python "$P/verify.py" "$OUT"` also compares the raw files from all reruns to [the ledger](self-check/extra.csv), including extra tests.

## 4. What can be touched · no

The [physics scanner](self-check/scan.py) opens the contact stage. The [visual scanner](self-check/visual.py) composes the camera geometry on an in-memory USD stage, omitting render products. Both use seed 12000. Counts are visible geometry prims / enabled collision prims / distinct bodies with authored mass / joints. Many meshes can share one collision shape. Blank fields mean no explicit value on that prim. An empty joint-friction field leaves the material, drive and engine defaults to determine resistance.

```bash
(
  cd "$T"
  export PYTHONPATH="$PWD:$P:$PYTHONPATH"
  "$I" "$P/scan.py" "$D/physics.csv"
  "$I" "$P/visual.py" "$D/visual.csv"
)
```

[G1](self-check/g1-physics.csv) · [visible](self-check/g1-visual.csv) 166 / 61 / 50 / 49. [Mobile Panda](self-check/ridgeback-physics.csv) · [visible](self-check/ridgeback-visual.csv) 244 / 41 / 22 / 21. [Mobile Gen3](self-check/gen3-physics.csv) · [visible](self-check/gen3-visual.csv) 202 / 38 / 22 / 21.

Y means the stated mechanism is present. N marks a gap, ? means a tolerance or real-world comparison remains unverified and – means the property does not apply. Fit asks whether contacts match the visible shape. Mass asks about real-world scale. Motion asks whether forces account for movement. File links and named prim groups identify the evidence.

| Group and evidence | Touch | Fit | Mass | Softness | Motion | Travel |
|---|---|---|---|---|---|---|
| G1 links and shell, [body](../env/body.py) | ? | ? | ? | Y | Y | ? |
| Dex3-1 fingers, [contact close-up](media/detail.jpg) | Y | ? | ? | N | Y | ? |
| G1 soles with rigid supports, same body | Y | ? | ? | N | Y | ? |
| Two wheeled frames and arm mounts, [Panda](../../dying-light-2-uv-crossing-ridgeback/env/body.py) and [Gen3](../../dying-light-2-uv-crossing-gen3/env/body.py) | ? | ? | ? | Y | Y | ? |
| Arm links and gripper pads, same bodies | ? | ? | ? | N | Y | ? |
| Wheel shells and cosmetic rollers, same bodies | N | N | ? | N | Y | ? |
| [Deck slab](../env/course.py#L36) | Y | ? | – | Y | – | – |
| Two lateral boundaries, continuous boxes instead of individual rail gaps, [sides](../env/course.py#L38) | Y | N | – | Y | – | – |
| Two loaded treads, [1 kg each](../env/course.py#L40) | Y | ? | ? | Y | Y | Y |
| Two hollow beams, [nominal 2.685 kg each](../env/course.py#L30) | Y | ? | ? | Y | Y | Y |
| Two [moving push faces](../env/course.py#L87), 120 g each | Y | ? | ? | N | Y | Y |
| Hinge posts and separate housing detail, [bridge scene](../cameras.py#L48) | N | N | – | Y | – | – |
| Lamps, indicator housings and cables, [overview](media/overview.jpg) | N | N | – | ? | – | – |
| UV light, [painted disk](media/bay.jpg), landing marks and signs | – | – | – | – | – | – |

The visible rail profile does not reproduce every opening of the contact boundary. The treads have 2.8 mm travel with 48 kN/m return. The hinges have 112° travel. Each hand panel compresses a 26 mm slider against 1,850 N/m and 22 N·s/m. This is a rigid face on a spring. Rubber pads, soles and tyres have no distributed deformation. UV and landing are game regions painted on the deck. The far skyline and sky are backdrops. There are no simulated liquids, plants, cloth or clothes.

[G1](../env/body.py#L188) sends motor torques. The mobile [Panda](../../dying-light-2-uv-crossing-ridgeback/env/body.py#L163) and [Gen3](../../dying-light-2-uv-crossing-gen3/env/body.py#L168) send position and velocity targets. Policies request movement and hand configuration. Initial stage placement and later camera transforms are separate from the scored dynamics. Contact and joint drives move the fixtures. At 3.822 s in [the first G1 win](traces/win-12000-0.jsonl) the thumb contacts the panel. The first credited push follows at 4.680 s with 1.9027 N·s. [Paired responses](../REVIEW.md#what-a-hand-push-costs) compare against the same motor requests without resistance. The [mount check](../REVIEW.md#what-the-mounting-plate-and-hand-change) gives minimum edge clearances of 22.91 and 40.41 mm for Panda and Gen3. Contact gaps in the surroundings and unverified fit prevent a pass for this item.

## 5. Independent model play · not checked

The project owner limits assistant use to one specified model. There were no two independent blind players, attempts or best-trial recordings. The authoring assistant knows the solution. Neither the scripted plans nor any robot controller counts as a player. [demo.py](../demo.py) exposes head RGB for G1 and wrist RGB on the two arms, odometry, loads, time, immunity and health. Scripts control locomotion and arm motion. The map supplies fixture positions. A future blind review must withhold policies, tests, results and solution notes.

## 6. Resemblance to the game · no

[Ten questions](../REVIEW.md#ten-question-self-review) give level 2/5 and pictures 5/5 in the author's assessment. Question 1 is open because no blind identification was run. Questions 2 and 5 are no. The comparison is to managing night exposure in Dying Light 2. This custom rooftop has no verified matching mission. The source game has no equivalent of the two plate and two gate credits. For the selected interaction, [the rule list](../RULES.md) retains 8 elements, changes 4 and leaves out 4. Counting a change as half gives 10/16 or 62.5% for that interaction only. This reconstruction is from memory with the linked written sources, without a matched original-game playthrough. There is no percentage for a complete original level.

## 7. Human review · yes

On 2 January 2027, @Diffire confirmed watching all six videos through the end and viewing all images for this version. Asked what looked unnatural or unlike the game, the author reported nothing requiring a change. No media changed afterwards. The limitations in items 4–6 remain open.
