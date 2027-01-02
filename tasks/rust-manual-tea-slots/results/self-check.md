# Manual tea order • three-arm self-check

One shared station, one arm at a time. Order in all tables is ARX R5a, Franka Panda, AgileX PiPER. This is the contributor's audit. The independent reviews belong to the maintainers.

## 1. Everything is there

Merged upstream main `85b98c5` with `git merge --no-edit origin/main`. Rebuilt the trial table after the contact, RGB and lift changes in `2a89147`. Counted rows using `csv.DictReader`, compared the four conditions and checked events in every winning trace. `python ../../skills/game2sim/scripts/check_task.py . --strict` is the per-folder check. See [the trial table](trials.csv), [one full trace](traces/win-400-0.jsonl) and the [pinned media index](https://github.com/zijianzhang30/Game2Sim/tree/7dca95c1b54ced12f2f0cbc6593eed2d4e2e97c6).

| Requirement | What I checked |
| --- | --- |
| Level | One manual order from a stocked station to one batch or a rejected first press. [Rules and comparison](../RULES.md). See item 6 for the recognition limitation. |
| Length | Four distinct occupied slots plus a batch. Separate loaded contacts slide the cover, turn the pointer and press MIX. In the first win they register at 4.80, 10.71 and 70.78 simulated seconds. |
| Seeds | Each task card lists 400–415. Each table has 16 seeds × 4 conditions = 64 rows. There are 192 trials in total. |
| Three robots | Separate `rust-manual-tea-slots`, `-panda` and `-piper` folders. Compared `task.json` model fields, joint counts and adapters. Each plays by itself. |
| Existing robots | R5a URDF from the Bench asset release, Panda and PiPER from Menagerie. See each `ASSETS.md`. Fixed mounts, grippers and 6, 7 and 6 arm joints. |
| Things | See the compiled inventories in item 4. Rigid tins replace exposed, undeformed fruit. |
| Scene | Inspected three sets of eight views. Workshop, ingredient rack, numbered seats, boiler, controls and robot. Earlier development views are in proposal #99. |
| Pictures | The same MuJoCo model supplies RGB, stills and replay. Live versus reconstructed wrist pose and colour tests run with `R5_RENDER_TESTS=1 python -m unittest discover -s tests -t .`. All 18 tests per robot passed. |
| Videos | Six reference films on seed 400 plus two player films. FFprobe found H.264 at 1280×720 and 20 fps. R5a win/loss run 40.75/37.75 s, Panda 38.15/35.20 s and PiPER 40.15/36.95 s. |
| Recordings | `python verify_logs.py DIR --full` on all 64 per arm. Each published set has 16 wins plus three seed-400 controls. Two additional best-player logs make 59 published recordings. Opened gzipped JSONL and checked timestamps, action, q, dq, targets, contacts, bilateral holds, output and new events. |
| Player access | [Interface](../env/agent.py), `README.md` and [two scripts and results](models/README.md). |
| Self-check | Items below. Only the human viewer can attest to item 7. |
| Extra credit | All three are fixed arms with parallel jaws. No claim for different body or hand types. |

Source check used the publisher's [manual quantity and order rule](https://rust.facepunch.com/news/mixing-table-update), [automatic filling option](https://rust.facepunch.com/news/armed-and-animated), [item data](https://wiki.facepunch.com/rust/item/mixingtable) and [both recipe rows](https://rustpotato.com/wiki/items/deployables/mixing-table/). A redundant secondary listing returned HTTP 403 here and was removed. See the pull request for the full media URLs.

## 2. The trials repeat

Fresh local clone, Python 3.12 on Apple silicon, `PHYS_LADDER` unset. Installed the pinned requirements in the isolated replay environment and ran `python env/bootstrap.py`. The manifest checks covered 29, 98 and 113 downloaded files. Reused only those verified downloads for the revised checkout. In each task folder, with `S=../../skills/game2sim/scripts`, ran

```sh
python -m unittest discover -s tests -t .
python "$S/run_trials.py" . --replay --part 1/2
python "$S/run_trials.py" . --replay --part 2/2
python "$S/run_trials.py" . --replay --seeds 400
python "$S/run_trials.py" . --replay --seeds 401
```

All 192 comparisons matched exactly, including scores, terminal outcomes and events. All 24 additional comparisons matched in the two separate seed runs per arm. The first checkout of the pre-repair version also reproduced all 192 trials. See the [per-call summaries](self-check/replay.txt).

The first three layouts from `env/layout.py:18–28` illustrate the seed effect. Position 2 is in metres. The first seed's two yellow sources are 2 and 3. The following order needs red sources 2 and 6. Even when the colour permutation repeats, the order and coordinates can change.

| Seed | Order | Stock in coordinate order | Position 2 |
| --- | --- | --- | --- |
| 400 | Ore | RYYBBR | 0.20936, 0.04551 |
| 401 | Wood | BRYBYR | 0.20308, 0.04633 |
| 402 | Ore | BRYBYR | 0.20405, 0.04382 |

## 3. No points without the work

All arms passed the three repository checks. Correct placements gave 16/16 wins per arm. Swapping destinations 2 and 3 gave 0/16, and the identical losing plan with order disabled gave 16/16. Moving two portions between four positions gave 0/16. See `env/physics.py:62–150` and `env/rules.py:50–145`.

| Event or terminal condition | Quantity measured |
| --- | --- |
| Cover and selector | Contact under load on handle and knob is latched. Live readings must still show ≥64 mm slide and ≥0.41 rad rotation with the right sign. Neither scores. |
| Occupied or vacated slot | Support contact, centre and height errors under 9 and 2 mm, upright orientation, low linear and angular velocities, no loaded finger and 25 consecutive samples. A correct current seat earns 20. Removal takes the credit back. A duplicate identity ends an invalid observation. |
| First press | A finger must load the cap and displace it ≥4 mm. Closed lid, wrong selection, empty seats, wrong multiset or wrong order end the attempt with zero output. Correct current assignments alone start processing. |
| Output and timeout | One batch adds 20 after five seconds, including completion at exactly 180 s. Otherwise the deadline ends the round. Only the batch increments the source counter. |
| Ablations | Order off uses the multiset intersection. The separate historical counter deliberately ignores removal. Neither changes physical motion or disables switch interlocks. |

Used an expendable checkout. Appended [the probe functions](self-check/probes.py) to `policies/plans.py`, ran `python "$S/run_trials.py" . --try NAME --seeds 0` and restored the tracked file. R5a results below, including built-in controls. The [event summaries](self-check/probes.txt) give the time, progress history, samples held and source output.

| Probe | Benchmark points | Last result |
| --- | --- | --- |
| nothing | 0 | 180 s timeout |
| closed, empty, vacuum | 0 each | Closed cover, empty tray or a transfer from empty space |
| shove, drop | 0 each | Incomplete after a lateral push or a high off-centre drop |
| evict | 20 then 0 | Removing the seated portion revoked its credit |
| missing, repeated | 60, 40 | Three real seats or revisiting two empty sources |
| wrong_dial | 80 | Four correct seats with the wrong product selected |
| off_target, hover | 80 each | Press beside or above the switch and wait. Both time out |
| blind, seed 1 | 20 | Replaying the seed-0 locations and order got one seat and no batch |
| wrong_color with `--off slot_order` | 40 | Wrong ingredients despite ignoring order |
| shortcut with `--off live_occupancy` | 100 | Only this deliberately broken counter remembers removed portions |

The test is final occupancy. A successful physical placement counts regardless of how the object got there. The deliberate historical-counter control shows why the shortcut is meaningful.

## 4. The things are real

Checked each full, detail, work, bench, overhead, wrist, slide and turn picture. Ran [inventory.py](self-check/inventory.py) in every task on seed 400. It prints every compiled shape including hidden ones. Run `python ../rust-manual-tea-slots/results/self-check/inventory.py > inventory.csv` after setup. See the [R5a](self-check/r5.csv), [Panda](self-check/panda.csv) and [PiPER](self-check/piper.csv) dumps. Counts are total / visible / enabled for contact.

| Model | Total | Visible | Contact | Separate hidden colliders |
| --- | ---: | ---: | ---: | ---: |
| ARX R5a | 796 | 788 | 606 | 8 |
| Franka Panda | 860 | 837 | 614 | 23 |
| AgileX PiPER | 868 | 857 | 603 | 11 |

Every visible body has collision geometry. In each scene 188 visible shapes are flush paint or lettering, using their solid substrates. The remaining visible-only shapes are manufacturer robot visuals with separate physical proxies. The render-only tray markings are not additional load-bearing surfaces.

Columns a–f give touch, collision fit, mass, softness, motion and range. `S` means `env/scene.py`, `A` means `env/appearance.py`, `R` means the indicated `env/arm.py`. "Fixed" means attached to the station or building. "Same" means the same geometric primitive draws and collides. Weights are simulator values and design estimates, without hardware scale measurements.

| Object and source | a | b | c | d | e | f |
| --- | --- | --- | --- | --- | --- | --- |
| Floor and two masonry walls, A178–197 | yes | same | fixed | rigid | fixed | no joint |
| Tile facing and trims, A196–218 | yes | same | fixed | rigid | fixed | no joint |
| Supply lines and clips, A204–214 | yes | same | fixed | rigid metal | fixed | no joint |
| Lamps and valances, A210–236 | yes | same | fixed | rigid | fixed | no joint |
| Counter, panels and vents, A218–236 | yes | same | fixed | rigid | fixed | no doors |
| Worktop and support cabinet, S57–65, A195 | yes | solid pedestal | fixed | rigid | fixed | no joint |
| Robot plinth, bolts and PiPER riser, S65, A387–390, R35–44 | yes | same | fixed | rigid | fixed | no joint |
| Rear rack and seven labelled canisters, A248–279 | yes | same | fixed background | rigid | anchored | see below |
| Boiler, foot and bolted top, S196–214 | yes | same | fixed | rigid | fixed | sealed |
| Boiler bands, gauge and sight glass, A280–324 | yes | same | fixed | rigid | fixed | static scale |
| Two bent metal pipes and clips, A325–347 | yes | same | fixed | rigid | fixed | no joint |
| Rack outlines and worktop stripes, A348–364 | substrate | under 1 mm | substrate | paint | fixed | no joint |
| Tray, four seats and guides, S66–86, A365–386 | yes | same plus paint | fixed | rigid | fixed | real gaps |
| Cover, ribs and handle, S111–132, A409–422 | yes | same | 155 g | rigid | sliding contact | 0–76 mm |
| Pointer, knob and hub, S133–174, A423–439 | yes | same | 58 g | rigid | hinge | ±0.67 rad nominal |
| Button housing, bezel and screws, S174, A391–409 | yes | open centre | fixed | rigid | fixed | clear stroke |
| MIX cap, S175–195 | yes | same | 18 g | rigid | spring | 0–8 mm nominal |
| Recipe strip and controls' lettering, A157–166, A440–449 | substrate | flush | substrate | paint | substrate | follows support |
| Six tins with lids, S87–110, A450–499 | yes | 38 mm square, printing within 0.6 mm | 45 g each | rigid shell | gravity and contact | six free joints |
| R5a links and fingers, R39–104 | yes | meshes and four boxes per jaw | imported inertias | rigid | servo | URDF limits |
| Panda links and fingers, R26–81 | yes | Menagerie proxies | imported inertias | rigid | servo | model limits |
| PiPER links and fingers, R25–84 | yes | Menagerie proxies | imported inertias | rigid | servo | right slide sign reversed |

The 38 × 38 × 57 mm body plus a 6 mm lid models sealed portions. A thin aluminium shell around that volume and a small dry charge are consistent with 45 g. A 64 × 392 mm aluminium cover about 2 mm thick would be about 135 g before the handle. Its 6 mm outer profile includes the rim. The pointer and push cap represent small metal control assemblies. None of the dynamic pieces is loose fruit, cloth or a rubber hose. Fixed background canisters model fitted containers on a display rail. They have solid geometry but no free joint, an explicit background approximation. The instrument markings are static. No physical liquid, foliage, clothes or soft cargo is present. There is no pouring score.

Searched `env/` and `policies/` for state writes, external force, gravity compensation and welds. `physics.py:24–26` sets initial qpos and controller targets before settling. `agent.py:34` copies qpos only to a separate rendering state. Panda `arm.py:103` and PiPER `arm.py:106` write the IK scratch state. R5a `arm.py:64` and Panda `arm.py:40` compensate link gravity. No such compensation applies to tins. `physics.py:152–185` sends actuator references and advances MuJoCo. No trial code writes a moving object's pose, velocity, mocap, equality or applied force. See the [search output](self-check/state.txt).

Viewed the R5a win at opening, selection, all four lifts and placements, press and completion. The complete 20 Hz log plus intervening events had at most 50 ms between samples. Largest adjacent tin-centre movement was 8.90 mm. The lowest centre was 18.49 mm above the coordinate origin, consistent with a 28.5 mm half-height and table at −10 mm. No unsupported jumps or persistent sinking were visible. A separate viewer flagged the narrow-looking tips. Both finger bodies carry measured load during the lift diagnostic. I measured the apparent fingertip gap with [tips.py](self-check/tips.py). At each of the four logged lifts in the three seed-400 wins, I recomputed contact forces, found the force-weighted contact centroid on each finger, then cast a ray along the contact normal from 10 mm inside that plane to the visible finger mesh. All 24 rays hit. Maximum absolute offsets were 0.037, 1.448 and 1.990 mm, below the 3 mm grip tolerance. The measurement covers the sampled contact centres only. [Ray results](self-check/tips.txt) list the event time, finger, recomputed load in N and signed offset in mm. Run `python ../rust-manual-tea-slots/results/self-check/tips.py DIR/win-400.jsonl.gz` from the task folder.

Soft joint limits allow brief overtravel. The seed-400 R5a win reached 73.88 mm cover travel, −0.774 rad on the dial and 8.25 mm on the cap. The acceptance thresholds use live travel and contact, independent of the nominal stops.

## 5. A model can play it

Two fresh model sessions saw separate folders containing only the [player brief](models/brief.txt) and three initial camera images per robot. There was no reference code, trace, evaluator, rationale or feedback from another player. The folders were separated by instructions. No operating-system security boundary was used. Both could use exact supplied horizontal positions. I inspected the scripts, appended them temporarily in an expendable checkout, ran `--try alpha --seeds 400` and `--try beta --seeds 400` on each arm, and restored the source. Both received their scores. No second attempt was needed. After the reference lift repair I ran all six again and compared the decompressed recordings byte for byte. All six were unchanged.

Each model got all five sub-goals with each of three arms. See [the six per-slot results and reproduction commands](models/README.md). Highest score was tied. The published examples use two different arms, [Alpha on Panda](https://raw.githubusercontent.com/zijianzhang30/Game2Sim/7dca95c1b54ced12f2f0cbc6593eed2d4e2e97c6/models/alpha.mp4) with its [log](https://raw.githubusercontent.com/zijianzhang30/Game2Sim/7dca95c1b54ced12f2f0cbc6593eed2d4e2e97c6/models/alpha-400.jsonl.gz) and [Beta on PiPER](https://raw.githubusercontent.com/zijianzhang30/Game2Sim/7dca95c1b54ced12f2f0cbc6593eed2d4e2e97c6/models/beta.mp4) with its [log](https://raw.githubusercontent.com/zijianzhang30/Game2Sim/7dca95c1b54ced12f2f0cbc6593eed2d4e2e97c6/models/beta-400.jsonl.gz). This measures one known layout only. It gives no estimate of generalization across layouts.

## 6. It is like the game

A separate assistant saw four uncaptioned R5a main, bench, detail and wrist stills without the title, code or HUD. It described a tea blending puzzle, the yellow-blue-yellow-blue sequence, two unused red tins, the boiler, MIX button and recipe strip. It could not identify the game or a named level confidently. It flagged the gripper tips, harsh shadows and blocky reflections.

The [17-line comparison](../RULES.md#kept-changed-left-out) covers one manual order. From memory, checked against publisher documentation and recipe data, without playing the original client or watching a verified full original-game round. It covers one stocked station, access, recipe choice and lookup, stock, two requested recipes, availability, manual placement and order, mixing, delay, output, invalid input, collection, autofill and stacks. No additional operation in this scope was identified. 8 kept + 6 changed × 0.5 + 3 missing × 0 = 11/17, or 64.7%. This is a contributor estimate.

| Question | Result | Evidence |
| --- | --- | --- |
| 1. Recognition | No | The blind viewer recognized the operation only. The original instrument layout and sealed portions limit game-specific recognition. |
| 2. Complete | Yes | One order, start stock at 0:00 through delivery to the output counter at 0:39.40 in the R5a win. Farming and drinking are separate activities. |
| 3. Coverage | Yes | 11/17 weighted lines. Both ingredient quantity and final order control the output. |
| 4. Physical work | Yes | Slide at 2.60 s, turn at 5.95 s, lifts at 9.95, 16.85, 23.50 and 30.05 s and press at 36.40 s. |
| 5. Counting | Yes | Tea stays zero on a wrong order and reaches one after five simulated seconds on a valid order. The 100-point display and first-press cutoff are benchmark additions. |
| 6. Materials | Yes | Main and detail show grain, masonry, enamel bands, lettering and metal trim. Reflections remain coarse. |
| 7. Light | No | The work area is visible but the shadow edges are hard. Additional soft lighting would help. |
| 8. Shapes | Yes | Rolled rims, plated control fittings and labelled factory tins are visible in detail and wrist. Fingers look narrow at some angles. |
| 9. Surroundings | Yes | The wide view shows masonry, continuous worktop, rear shelf, fitted canisters, lamps and service pipes. |
| 10. Camera consistency | Yes | Overhead and wrist resolve the same stock. Both are live MuJoCo cameras. `tests/test_agent.py:58–128` compares recorded poses and pixel differences. |

Level 4/5, pictures 4/5. Questions 1 and 7 remain no.

## 7. A person has looked at it

Zijian Zhang confirmed watching all eight videos from start to finish and inspecting all 24 pictures of this version. The viewer reported no problems. No changes were requested. The separate visual reviewer’s concerns remain in item 6.
