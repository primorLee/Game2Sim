# Cold storage · checks on all three robots

2 January 2027. These are author-side tests of the published task at `ac98d9b`. This revision adds documentation, probes and measurements. The simulation, policies, formal tables and reviewed media are unchanged.

## 1. Contents and size · yes

| Requirement | Evidence |
|---|---|
| Level and scoring | [Rules](../RULES.md), [scope comparison](../REVIEW.md) and [first win](media/win.mp4). This is one game decision in a custom round. See item 6. |
| Length | [First trace, seed 12000](traces/win-12000-0.jsonl). One opening, five stable deliveries, a seal and a released departure give eight advances. Pull, push and press are three kinds of action. Gen3 also drives. Grasp and placement are excluded from the action kinds. |
| Models | Franka Panda, KUKA LBR iiwa 14 and Ridgeback with Kinova Gen3. Each has its own [task card](../task.json) and runs alone. A second hand on Gen3 adds no robot. |
| Seeds and runs | Each folder has seeds 12000–12015, four conditions per seed, 64 [table rows](trials.csv) and 64 event logs. |
| Scene and objects | [Overview](media/overview.jpg), [contact detail](media/detail.jpg), [onboard view](media/onboard.jpg), [asset sources](../ASSETS.md) and the inventory in item 4. |
| Rendering | [Camera code](../cameras.py) uses Isaac Sim 4.5 RTX RaytracedLighting for live RGB and pose replay. Blender supplied meshes. |
| Films and pictures | Six 720p films and 20 result stills across the three folders. They include a complete Panda win and [loss](media/lose.mp4), both other wins and two extra comparisons. The PR includes online playback links. |
| Numeric recordings | 48 complete wins plus one loss and its rule-off run at seed 12000 per robot, 54 formal [recordings](states) in all. Three slip trials and one hand comparison bring the file count to 58. Each [audit](audit.json) lists the 64 formal hashes. |
| Player and review | [Player entry point](../demo.py), [setup](../README.md#run-it), [controls](../NOTES.md) and items 4–7 below. |

Checked the task files against upstream `85b98c5` in an isolated checkout. Only the three task folders change in the PR. `check_task.py --strict` passed in all three folders. The test suites passed 20 + 20 + 21 tests. All three built-in comparisons passed in every folder. This row reports file and form completeness. The next rows assess the content.

## 2. Reproduction · yes on one host

Fresh clones at `ac98d9b` ran PhysX CPU TGS at 2 ms. The [new ledger](self-check/extra.csv) covers all 192 official rows and separate launches for seeds 12000 and 12001 on each robot (24 more). All 216 archives reproduced their original SHA-256, including the sample histories and report. We checked the terminal state, points, source score, time and event order against the tables and traces. The [earlier repeat](repeat.json) is separate. All runs used the same host. Cross-machine agreement remains untested.

In [the pair table](pairs.csv), seed 12000 starts at 23, 25, 77, 31 and 27 percent. Cells 2 and 5 form the only feasible salt pair. Seed 12001 has the same percentages with a different order of foods. Only 1 and 4 work. At 12002 the display reads 25, 86, 27, 28 and 24 percent and the answer is 4 and 5. Positions are one-based. Each seed has ten candidate pairs.

For each robot follow its README, setting `T`, `S` and `I` as shown there. Set `OUT` to a fresh absolute path on a data disk. From the repository root, run the following. The grouped replays used two shares for the first three seeds and four for the rest. The final calls start a separate process per seed.

```bash
ROOT="$PWD"
P="$ROOT/tasks/dont-starve-together-cold-storage/results/self-check"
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

The Panda loss and rule-off processes for 12003–12015 aborted in the Isaac runtime after six and one completed captures respectively. The assertion reported `pthread_setspecific` error 22. Four shorter shares reproduced all 13 loss trials. Two of the four shorter rule-off processes hit the same assertion after two and one completed trials. We reran all 13 rule-off seeds in separate processes. Each of the 16 earlier files, including files from the shorter shares, matched its replacement. The interrupt counts refer to process attempts. No incomplete trial received a score. The ledger lists one completed result per requested replay and omits these duplicate partial batches. CPU-only runs also logged unavailable graphics and CUDA contexts. The physical solver ran on the CPU. The cause of the thread failure is unresolved.

If a grouped run aborts, keep its incomplete folder separately and restart the affected condition. The following is the short-process fallback for Panda. The replacement files go under the original group label.

```bash
label=groupx2
condition=lose
for i in 1 2 3 4
do
  G2S_RECORD="$D/$label" "$I" "$RUN" "$ROOT/$T" --replay --seeds 12003-12015 --only "$condition" --part "$i/4"
done
for seed in $(seq 12003 12015)
do
  G2S_RECORD="$D/groupx3" "$I" "$RUN" "$ROOT/$T" --replay --seeds "$seed" --only lose_rule_off
done
```

## 3. Can a shortcut buy points? · yes, the checks held

The eight advances are preconditions. Points are awarded once on a valid departure. [The scorer](../env/rules.py#L102) subtracts time on the open rack and then the trip cost. Each portion with positive remaining life at day four earns 20. Repeated contacts do not add portions. No release by 75 s means timeout. The official outcomes were identical across the 16 seeds on each arm. All wins scored 100, all percentage-only choices scored 80, the same losses with the ice penalty disabled scored 100 and the four-case shortcut scored 0.

| Measured condition | What the experiment tried | What happened on all three arms |
|---|---|---|
| [Opening](../env/trial.py#L148) needs 255 mm travel, including 160 mm net with both pads above 0.10 N. | Press immediately. | Open box, 0. |
| A lift clears 115 mm with both pads above 0.01 N. [Storage](../env/trial.py#L99) needs an empty grip, a tray load above 0.02 N, a 22 mm horizontal and 5 mm vertical tolerance, upright cosine above 0.985, speed below 12 mm/s and spin below 0.18 rad/s for 100 ms. Movement revokes credit. | Skip all cases, target the first twice or lower grip to 0.12 N. | Incomplete storage in all nine tests, 0. |
| A closed grip pushes at least 160 mm under load. The lid has to return below 8 mm. A gap above 14 mm breaks the seal. Assignments must match at seal, press and release. | Leave the lid open after the fifth case. | Open box, 0. |
| [Press](../env/trial.py#L194) needs over 7 mm and 0.05 N for three successive 2 ms steps, then at least 150 ms and a return below 1 mm and 0.01 N. | Raise the press target 21 mm after packing all five and sealing. | Five stored, no release, 0. |
| A valid departure must occur before timeout. | Hold still. | Timeout, 0. |

In the [Panda trace](traces/win-12000-0.jsonl) the cover opens at 5.690 s, the fifth delivery settles at 32.790 s, the seal registers at 40.940 s and switch travel peaks at 9.093 mm. Press at 45.544 s and return to 0.971 mm at 45.866 s give one departure. [Slip footage](media/slip.mp4) shows a separate failure.

All 18 deliberate perturbations plus three idle trials scored zero. An earlier version of the probe omitted the Gen3 drive to the bench. Those six attempts stopped with zero and are retained under `undocked-` in the ledger. After docking, all six work-surface tests were repeated. These are targeted checks, with no claim of exhaustive coverage.

From the same shell, run these commands with each robot. The [probe](self-check/depart.py) registers plans in memory without changing the measured source. It uses the same `--try` entry point and public robot actions. Each short test starts at seed 12000.

```bash
G2S_RECORD="$D/idle" "$I" "$RUN" "$ROOT/$T" --try nothing --seeds 12000
(
  cd "$T"
  for mode in premature empty repeat_first weak unsealed hover
  do
    G2S_RECORD="$D/$mode" "$I" "$P/depart.py" "$RUN" "$mode"
  done
  if [ "$(basename "$PWD")" = "dont-starve-together-cold-storage-gen3" ]
  then
    for mode in premature empty repeat_first weak unsealed hover
    do
      G2S_RECORD="$D/undocked-$mode" "$I" "$P/depart.py" "$RUN" "undocked-$mode"
    done
  fi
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

[Panda](self-check/panda-physics.csv) · [visible](self-check/panda-visual.csv) 772 / 55 / 18 / 13. [iiwa 14](self-check/iiwa14-physics.csv) · [visible](self-check/iiwa14-visual.csv) 738 / 91 / 18 / 13. [Mobile Gen3](self-check/gen3-physics.csv) · [visible](self-check/gen3-visual.csv) 750 / 58 / 23 / 17.

Y means the stated mechanism is present. N marks a gap, ? means a tolerance or real-world comparison remains unverified and – means the property does not apply. Fit asks whether contacts match the visible shape. Mass asks about real-world scale. Motion asks whether forces account for movement. File links and named prim groups identify the evidence.

| Group and evidence | Touch | Fit | Mass | Softness | Motion | Travel |
|---|---|---|---|---|---|---|
| Arm links and wrists, [model](../env/stage.py#L94) | ? | ? | ? | Y | Y | ? |
| Opposed pads, same link model, no skin deformation | Y | ? | ? | N | Y | Y |
| [Pedestal, column and plate](../env/stage.py#L161), Panda and iiwa | Y | Y | – | Y | – | – |
| Bolts and washers, [overview](media/overview.jpg) and camera CSV | N | N | – | Y | – | – |
| Gen3 mobile frame and mounting hardware, [stage](../../dont-starve-together-cold-storage-gen3/env/stage.py#L8) | ? | ? | ? | Y | Y | ? |
| Wheels with simplified contact and no tyre compression, same stage | Y | ? | ? | N | Y | ? |
| Floor, worktop and legs, [table](../env/stage.py#L185) | Y | ? | – | Y | – | – |
| Rack and five tray positions, [supports](../env/stage.py#L196) | Y | ? | – | Y | – | – |
| Five rigid case envelopes, [45 g each](../env/stage.py#L227) | Y | ? | ? | Y | Y | – |
| Food relief, printed icons and trim, [detail](media/detail.jpg) | N | N | – | N | – | – |
| Sliding cover and welded pull, [190 g](../env/stage.py#L245) | Y | ? | ? | Y | Y | Y |
| Button base and 20 g cap, [switch](../env/stage.py#L229) | Y | ? | ? | Y | Y | Y |
| Room walls, window and shelves, [room mesh](../cameras.py#L43) | N | N | – | Y | – | – |
| Jars, bottles and plates, [shelf](media/overview.jpg) | N | N | N | Y | N | – |
| Lamp and housings, [bench](media/overview.jpg) | N | N | N | Y | N | – |
| Potted plant and leaves, same bench | N | N | N | N | N | – |
| Cloth and towel, same bench | N | N | N | N | N | – |
| Mortar, bowl, utensils and fruit dish, same bench | N | N | N | N | N | – |

The [opening view](media/overview.jpg) shows a dark column beneath each fixed arm's support plate. The [Panda footprint](mount.json) clears its edge by at least 35.91 mm and [iiwa](../../dont-starve-together-cold-storage-iiwa14/results/mount.json) by 28.88 mm. Both fixed models are anchored. The [travelling arm](../../dont-starve-together-cold-storage-gen3/README.md) sits on a moving chassis. Decorative meshes in the kitchen do not simulate loose objects or liquids. There is no clothing. The distant landscape is a backdrop.

[Fixed-arm control](../env/physics.py#L97) and [iiwa control](../../dont-starve-together-cold-storage-iiwa14/env/physics.py#L97) set force limits and joint targets. [Mobile control](../../dont-starve-together-cold-storage-gen3/env/physics.py#L114) does the same for the base and arm. The policies request tool and joint motion. Scene creation sets initial poses. During play the cases are free, the lid guide damps motion over 275 mm and the switch has a 12 mm spring return. The camera copy follows recorded transforms and has no input to scoring. The evidence establishes contact at the active fixtures. The decorative scenery and unverified tolerances prevent a pass for the entire room.

## 5. Independent model play · not checked

The project owner limits assistant use to one specified model. There were no two independent blind players, attempts or best-trial recordings. The authoring assistant knows the solution. Neither the scripted plans nor any robot controller counts as a player. [demo.py](../demo.py) exposes mast and wrist RGB, inventory, tool pose and finger feedback. A script can request motion, gripper width and waiting. The mobile model adds base travel. A future blind review must withhold policies, tests, results and solution notes.

## 6. Resemblance to the game · no

[Ten questions](../REVIEW.md#ten-question-self-review) give level 2/5 and pictures 5/5 in the author's assessment. Question 1 is open because no blind identification was run. Questions 2 and 5 are no. The comparison is to storing food for a trip in Don’t Starve Together. The robot ends a packing round at a four-day forecast. The original survival loop extends beyond this choice and has no matching 100-point scale. For the selected interaction, [the rule list](../RULES.md) retains 8 elements, changes 4 and leaves out 4. Counting a change as half gives 10/16 or 62.5% for that interaction only. This reconstruction is from memory with the linked written sources, without a matched original-game playthrough. There is no percentage for a complete original level.

## 7. Human review · yes

On 2 January 2027, @Diffire confirmed watching all six videos through the end and viewing all images for this version. Asked what looked unnatural or unlike the game, the author reported nothing requiring a change. No media changed afterwards. The limitations in items 4–6 remain open.
