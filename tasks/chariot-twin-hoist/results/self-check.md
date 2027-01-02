# Self-check for the three twin-hoist teams

Author and reviewer of the material: @Diffire. The three teams retain the trial code and footage from the author's review of local `6b830e2` ([public copy](https://github.com/Diffire/Game2Sim/commit/a93be8399dd70407be9de396910b3799d52d3c25)). The [review form](https://github.com/primorLee/Game2Sim/blob/4731c127f0f3e73fe12a7cacfb303081c8c6e980/skills/game2sim/references/self-check.md) separates scripted experiments from independent model trials. Items 4, 5 and 6 remain open for a human decision.

## 1. Everything is there

This submission was tested against upstream `4731c12` and packaged on its ancestor `813cfda` to leave workflows untouched. The measurement revision in every row is the local `7133100`. The [public measurement snapshot](https://github.com/Diffire/Game2Sim/commit/82b7da2bee36834b8b6593e1639f53cf50d038d0) contains identical Git trees under the three task paths. The checker validates the digest of the actual trial inputs independently of a change to documentation. The three hashes below come from the tables. The runner and checker used for the clean repeat are identical between `1aae740` and `4731c12`. The only change between them concerns the GitHub gate workflow.

| Pair of mobile arms | Code digest | Seeds | Rows | Movies | Stills | Full numeric captures |
|---|---|---:|---:|---:|---:|---:|
| [Panda](../task.json) | 527d296af6 | 16 | 64 | 4 | 19 | 64 |
| [iiwa 14](../../chariot-twin-hoist-iiwa14/task.json) | 71335b5ccf | 16 | 64 | 1 | 19 | 64 |
| [Gen3](../../chariot-twin-hoist-gen3/task.json) | 56f99a5877 | 16 | 64 | 2 | 19 | 64 |

Counts exclude texture maps, duplicate thumbnail frames, additional stress captures and trial event lists. Each entry models a team of two identical arms on separate four-wheel Ridgeback approximations. Changing the hand on Gen3 adds a paired experiment. It does not increase the model count.

| Requirement | Evidence |
|---|---|
| Source and scope | [Side interaction](https://gigazine.net/gsc_news/en/20150704-chariot-review/) and the 14 rows in [RULES](../RULES.md#kept-changed-left-out). A complete source level is missing, see item 6. |
| Length and actions | In [Panda 52000](traces/win-52000-0.jsonl), three catches at 15.138–15.332 s, three more at 27.638–27.796 s and docking at 46.468 s give 7 scored sub-goals. Three physical actions are pulling a shared load under tension, driving it to the bays and catching free-falling material with the suspended tray. The lift has two different heights. The catch requires moving the receiver below the outlet and stabilising it through the fall. Simple grasping, release and placement add no action types. |
| Seeds and teams | [Trial rows](trials.csv) cover 52000–52015 under four conditions. All three folders contain their own [rules](../RULES.md), model parameters, actions, results and asset notices. |
| Robots and hands | [Panda](../README.md), [iiwa](../../chariot-twin-hoist-iiwa14/README.md) with Franka Hands, [Gen3](../../chariot-twin-hoist-gen3/README.md) with two right Unitree Dex3-1 hands. The [swap](../../chariot-twin-hoist-gen3/HAND.md) also measures two-finger tools on Gen3. |
| Objects and surroundings | See item 4, [station](media/station.jpg), [hardware](media/close.jpg) and [team](media/team.jpg). Soft contact and some set colliders are missing. |
| Renderer and observations | [Camera composition](../cameras.py#L194) is shared by the [viewer and observation bridge](../capture.py). Isaac RTX renders the view. Blender generates geometry. [Wrist image](media/live-05-left.jpg) and [HUD values](readout.json). |
| Film and recording | [Panda win](media/win.mp4), [loss](media/lose.mp4), [iiwa](../../chariot-twin-hoist-iiwa14/results/media/win.mp4), [Gen3](../../chariot-twin-hoist-gen3/results/media/win.mp4). All four have 931 frames at 20 Hz and 1280 × 720. [One full capture](states/win-52000.npz) contains joint and body states, actuator signals, contact data, action requests, an integer measurement ledger, points and the event report. |
| Model interface | [live.py](../live.py) exposes a trusted local script interface. Independent model play is missing, see item 5. |
| Files, credits and limitations | [Assets](../ASSETS.md), [work record](../README.md#work-record), [mechanisms](../RULES.md), [failures](../NOTES.md) and this inventory. The extra hand and matched cases use the same rule for scoring. |

Run at the repository root with NumPy and the licensed simulator environment described in [NOTES](../NOTES.md).

~~~bash
S="$PWD/skills/game2sim/scripts"
I="$ISAAC_ROOT/python.sh"
for T in "$PWD"/tasks/chariot-twin-hoist*; do
  python3 -B "$S/check_task.py" "$T" --strict
  (cd "$T" && python3 -B audit.py)
done
~~~

All three checkers passed, 45 tests per team. The independent audit reconstructed the score over 4,431,333 measured ticks.

## 2. The trials repeat

The same-machine repeat in each `replay.csv` matched 64 of 64 files. An additional clean clone of local integration commit `e33a852` with the current runner repeated three seeds and then two isolated seeds per team. One timed startup and Panda win took 50.568 s on a Xeon Platinum 8358P. A serial repeat of 192 episodes exceeds an hour. The [new comparisons](self-check/fresh.csv) include 36 batched and 24 individual-call comparisons. All 60 files matched by SHA-256, including the scored events. There were no changes to the trial code or the contents of the official tables.

~~~bash
# In a new clone, use the S and I settings above. Use a fresh output directory.
OUT=$(mktemp -d)
for T in "$PWD"/tasks/chariot-twin-hoist*; do
  for part in 1 2 3 4; do
    G2S_RECORD="$OUT/$(basename "$T")/repeat$part" "$I" "$S/run_trials.py" "$T" --replay --seeds 52000-52002 --part "$part/4"
  done
  for seed in 52000 52001; do
    G2S_RECORD="$OUT/$(basename "$T")/single$seed" "$I" "$S/run_trials.py" "$T" --replay --seeds "$seed"
  done
done
~~~

| Seed | Line lengths (mm) | A, B, dock (mm) | Axle targets (mm) | Cart (g) |
|---|---|---|---|---:|
| 52000 | 218, 270 | 1078, 2361, 4004 | 331, 323 | 369 |
| 52001 | 270, 218 | 1078, 2361, 4004 | 331, 323 | 369 |
| 52002 | 222, 274 | −1019, −2551, −3796 | 351, 323 | 396 |

The first two starts reverse which hand must be 52 mm higher. The third also reverses travel. These are eight mirrored layout pairs. On the second processor the [Panda](cross_host.csv), [iiwa](../../chariot-twin-hoist-iiwa14/results/cross_host.csv) and [Gen3](../../chariot-twin-hoist-gen3/results/cross_host.csv) repeats agreed on terminal outcome, score and opened bins for 192/192. Exact event lists matched 63/192. Exact numeric files matched 0/192. Maximum absolute change to finish time was 14 ms. See [restart and version notes](../NOTES.md) for the CPU change, driver issue and the alias for the idle policy.

## 3. No points without the work

Per team the checker found 16/16 completions for the coordinated plan, 0/16 for equal heights, 16/16 for equal heights with equal lines and 0/16 for passing through without stopping. All 48 winning trials reached 7 goals. The two comparison plans earned zero. [Detection](../env/detect.py#L50) reduces measured transforms, slide travel and impulses to a row at 500 Hz. [Scoring](../env/rules.py#L63) reads the row. It cannot identify a plan.

| Test in the scorer | What it measures | Attempt to collect without doing the work |
|---|---|---|
| Qualification, zero points | Both axle ends within 14 mm of the request and the free tray within 25 mm in each horizontal axis for 600 ms in one stretch. The physical gate must travel over 62 mm. | Near miss at both bays, empty hands, inverted lengths, drive through. All score zero. The separate experiment that removes the dwell requirement does change the shortcut result. |
| Each of six stones, one point each | The relevant bin opened. The stone first touched the cart while inside it, then remained inside for 300 ms. Each stone has one bit. Leaving clears it. | Returning to A after a 280 mm excursion produced three unique catches in total. Releasing after the first catch group left three points at failure. Neither gave credit for B. |
| Loaded landing, one point | Each exit support takes over 0.15 N. Both tools are clear. The horizontal centre error is at most 38 mm per axis, with both ends within 5 mm of the seat for 640 ms. All six stones must be retained. | Landing 250 mm short after catching all six finished at 6/7. An empty cart docked after a near miss finished at 0/7. |
| Early endings | Direct robot contact with a stone or slide, premature gate opening, a low axle or stone, timeout at 90 s, early script return or a short delivery. A fall can end the episode before earlier catch credit is lost. | Shoving then releasing caused a fall. Remaining still timed out. Separate [tests](../tests) exercise event precedence, invalid measurements and repeated scoring. The tests do not establish that every possible physical shortcut has been excluded. |

All three teams had the same results in the fresh interventions on seed 52000. The command adapter in [probe_actions.py](self-check/probe_actions.py) registers one temporary plan for `--try` in its Python process. It uses public motor requests. It leaves the environment, saved tables and scorer intact.

| Action | Points out of 7 | Ending |
|---|---:|---|
| Stand still | 0 | benchmark_timeout at 90 s |
| Keep both hands open | 0 | stopped |
| Stop 95 mm short of each bay | 0 | short_delivery |
| Accelerate and let go | 0 | fallen_cart |
| Return to A instead of B | 3 | short_delivery |
| Release after A | 3 | fallen_cart |
| Stop 250 mm before the exit | 6 | fallen_cart |

~~~bash
P="$PWD/tasks/chariot-twin-hoist/results/self-check"
OUT=$(mktemp -d)
for T in "$PWD"/tasks/chariot-twin-hoist*; do
  (cd "$T"
   export G2S_RECORD="$OUT/$(basename "$T")"
   "$I" "$S/run_trials.py" "$T" --try nothing --seeds 52000
   for test in empty beside twice shove drop_early miss_bed; do
     "$I" "$P/probe_actions.py" "$S/run_trials.py" "$test"
   done)
done
~~~

[Raw comparisons and intervention summaries](self-check/fresh.csv) include hashes of the new captures. Full numeric files in the three `states/` directories cover the official matrix. For the 21 extra runs, regenerate the numeric files with the commands above. See also [stress.csv](stress.csv) and [experiments.py](../experiments.py) for the earlier solo attempts on both sides, hand exchange in both orders, resting a handle on the saddle, a weak grip, one grip open, a reversed split, finer integration and removal of the dwell rule.

## 4. The things are real — no

The physical stage and the view stage are separate. The physics engine advances bodies and joints. The camera stage instantiates the visual meshes, copies the measured poses and draws the hanging line between its attachment points. A camera mesh therefore never establishes that a matching collider exists. The following counts come from a traversal of the loaded USD stages on 52000. Visibility refers to enabled display geometry, including parts that may be occluded. A visual group can span more than one object.

| Team | Visible shapes | Contact shapes | Bodies with a mass | Joints | Minimum foot margin (mm) | Low-support frames |
|---|---:|---:|---:|---:|---:|---:|
| Panda | [435](self-check/chariot-twin-hoist-camera.csv) | [141](self-check/chariot-twin-hoist-physics.csv) | 45 | 36 | [34.6902](mount.json) | 0 |
| iiwa 14 | [367](self-check/chariot-twin-hoist-iiwa14-camera.csv) | [213](self-check/chariot-twin-hoist-iiwa14-physics.csv) | 45 | 36 | [11.6591](../../chariot-twin-hoist-iiwa14/results/mount.json) | 0 |
| Gen3 | [393](self-check/chariot-twin-hoist-gen3-camera.csv) | [139](self-check/chariot-twin-hoist-gen3-physics.csv) | 55 | 46 | [86.9807](../../chariot-twin-hoist-gen3/results/mount.json) | 0 |

The [inventory program](self-check/scene_probe.py) enumerates prim paths, shape types, body mass, joint limits and friction where authored. A blank joint friction field means the file supplies no value. Contact material friction is a separate column. Each distance joint has its own row. The [headless geometry pass](self-check/usd_scan.py) loads the same camera constructor through USD, uses an in-memory stage and skips RTX product creation. It measures stage membership only. It generates no replacement frames. The camera option in the inventory program can also load the full renderer.

~~~bash
P="$PWD/tasks/chariot-twin-hoist/results/self-check"
OUT=$(mktemp -d)
for T in "$PWD"/tasks/chariot-twin-hoist*; do
  (cd "$T"
   export PYTHONPATH="$T:$P"
   "$I" "$P/scene_probe.py" physics "$OUT/$(basename "$T")-physics.csv"
   "$I" "$P/usd_scan.py" "$OUT/$(basename "$T")-camera.csv")
done
~~~

In this inventory, Y means supported by the design or measurements, N means a known gap, ? means unverified, and – means inapplicable. Columns a–f refer to contact, correspondence to the image, mass, deformability, motion by forces and permitted travel. An approximate geometry or mass is not a measurement of a real counterpart. References are to the respective task folder.

| What is visible | a | b | c | d | e | f | Source and limitation |
|---|---|---|---|---|---|---|---|
| Two seven-joint arms | Y | ? | Y | Y | Y | Y | [Robot construction](../env/robot.py#L101) and [origins](../ASSETS.md). Converted inertias and colliders. No whole-mesh distance test. |
| Two end tools and grip pads | Y | ? | ? | N | Y | Y | [Finger drives](../env/skills.py#L52). Pad compliance is approximated by rigid contact. Full 3 mm agreement is unverified. |
| Two chassis and arm mounts | Y | ? | ? | Y | Y | – | [Chassis](../env/robot.py#L217). Robot feet sit on the supports within a 0.224 mm bound. No independent tolerance survey of trim. |
| Eight driven wheels | Y | N | ? | N | Y | Y | [Wheel geometry](../env/robot.py#L200). Rigid cylinders, no individual angled rollers or tyre deflection. |
| Two 68 g handholds, painted markings | Y | ? | ? | Y | Y | – | [Facing](../env/stage.py#L95). 74 × 42 × 64 mm proxy. Labels and surface detail are part of the appearance. |
| Two hanging lines | N | N | N | N | Y | N | [Distance constraints](../env/stage.py#L97), [calibration](../env/layout.py#L110) and [sag](../cameras.py#L51). Only tensile load is solved. The 193 and 245 mm inputs on 52000 account for an observed 25 mm allowance. No span mass, distributed contacts, wrapping or bending stiffness. |
| Tray, divider, rails and liner | Y | ? | ? | Y | Y | – | [Tray](../env/stage.py#L77). Compound collision geometry with an open top. Empty mass 369 g on this seed. |
| Locked cart rollers | Y | ? | – | N | Y | N | [Two cylinders](../env/stage.py#L94) share the cart body. The benchmark covers suspended travel only. |
| Six ore pieces | Y | ? | ? | Y | Y | – | [Free bodies](../env/stage.py#L126). Each faceted stone uses a sphere of radius 22 mm and mass 14 g. |
| Two slide gates and fixed motor housings | Y | ? | ? | Y | Y | Y | [Prismatic drives](../env/stage.py#L105). Each moving plate weighs 185 g. Travel 0–103 mm, requested 102 mm, force limit 16 N. |
| Two bin shells and indicators | N | N | – | Y | – | – | [Walls](../env/layout.py#L88) and [renderer](../assets/build_mine.py#L572). The falling-stone channel has walls. Outer ornaments and instruments lack detailed contact. |
| Starting cradles and exit supports | Y | ? | – | Y | – | – | [Separate forks, necks and beds](../env/layout.py#L65) and [appearance](../assets/build_mine.py#L513). Openings and two support contacts matter to release. |
| Deck and its trim | N | N | – | Y | – | – | [Drive surface](../env/layout.py#L64) and [trestle](../assets/build_mine.py#L682). One slab supports the wheels. Small raised details have no independent collisions. |
| Lamps and timber arches | N | N | – | Y | – | – | [Lanterns](../assets/build_mine.py#L669) and [arches](../assets/build_mine.py#L723) are fixed set geometry. |
| Rock walls and embedded crystals | N | N | – | Y | – | – | [Gallery](../assets/build_mine.py#L628) and the `/Mine/rocks` group have no matching contact surfaces. |

No liquid, clothing or vegetation is used. The rig and slide start poses are authored at reset in [robot.py](../env/robot.py#L27) and [stage.py](../env/stage.py#L125). The runtime writes actuator force limits and joint targets in [physics.py](../env/physics.py#L85). A latched sensor [starts the gate drive](../env/trial.py#L67). The control loop has no body-pose write or grasp weld. [Display transforms](../cameras.py#L382) copy physics output into a separate view.

Across the three audits, both grips had support at all 145,057 sampled carry instants. The largest recorded projection error was 0.614 mm. These checks cover the measured path. They cannot rule out collisions along an unmodelled cable or certify every visual mesh. Adding line contact would change the dynamics tested by the existing control pairs. That revision would require new trajectories, films and comparison runs. These omissions remain a failure of the object check.

## 5. A model can play it — not checked

A local observation client received paired wrist RGB, proprioception, engraved dimensions, target positions, elapsed time, hold timers, retained count and dock feedback. [Panda](observation.json), [iiwa](../../chariot-twin-hoist-iiwa14/results/observation.json) and [Gen3](../../chariot-twin-hoist-gen3/results/observation.json) completed seed 52000 with ten camera reads each. With and without the reads, each team's capture had the same digest. To repeat the probe, run `"$I" "$T/live.py" --full --seed 52000 --out "$T/recordings/online"` on RTX, once per team.

The agent interface is a trusted local callback. The successful controllers are deterministic scripts supplied with the task. The project was restricted to one development model. The developer already knows the reference solution. No pair of independent, blinded models played the three teams, so there are no best model trials, videos or model success rates.

## 6. It is like the game — no

The [source overview](https://store.steampowered.com/app/319450/Chariot/) and the [illustrated two-player sequence](https://gigazine.net/gsc_news/en/20150704-chariot-review/) show shared traction and a timed pause under a falling reward. The source comparison is limited to this optional interaction, illustrated in the account of stage 1-2. See [the rule-by-rule inventory](../RULES.md#kept-changed-left-out) and [the ten answers](../REVIEW.md). Seven retained, four changed and three missing yield (7 + 4 × 0.5)/14 = 64.3% within that scope. **No full-level fidelity percentage has been established.**

Level 2/5 and pictures 4/5 in the scoped self-assessment. Question 1 is open because there was no blind observer. Question 2 fails because this mine has its own route and end condition. Question 5 fails because the retention and docking score is original. Question 8 fails on the simplified shapes. Original jump routes, the campaign endpoint, an exact game timing comparison and a blind recognition result are absent.

## 7. A person has looked at it — yes

On 2 January 2027, @Diffire confirmed watching the seven videos in full and inspecting all images in the review set. The author reported no issue requiring a change, verified the implementation and attribution and agreed to Apache-2.0 publication with the limitations disclosed. No scene or trajectory was changed after this review. The three animated thumbnails are reduced copies of the 11.9–16.7 s interval of the reviewed wins. Human time was about two hours. The author did not supply an OpenReview ID.
