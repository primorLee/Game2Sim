# Seven-item self-check · Silo intake

The four folders share the same station. All measurements below are for MuJoCo 3.13.0 on Windows. Run the commands from the task folder unless stated otherwise. The first robot is Panda with parallel fingers.

## 1. Files and evidence

Merged upstream `85b98c5`. The first inventory found the plan missing from the header. The new films show the fourth intake choice or the model's name. The reference film, views and archives use the same renderer and recorded states. See [the station](../media/preview/front.jpg), [the metal tin](../media/preview/closeup.jpg), [the lift](../media/preview/detail.jpg), and [the wrist](../media/preview/wrist.jpg). Seed 22 at 9.85 s is a detail shot. The reference movies use seed 1000. This is an explicit difference between the camera study and test films.

Three arm models (Franka Emika Panda, Franka Research 3 and KUKA LBR iiwa 14) run separately. The fourth configuration adds an Allegro V3 hand to Panda. Each has 16 seeds × four conditions = 64 trial rows. Each dataset contains 16 complete wins and one loss. The series has five reference films and two model films. FFmpeg counted 1,055 and 812 frames for the first win and loss, 1,054 for Allegro, 1,065 for iiwa and 1,056 for FR3. The two model films have 1,054 and 1,052 frames. All lengths equal the number of samples plus 30 end frames.

Checked the proposal, pictures, task folders, films, datasets and sources. The [recipe](https://www.supercheats.com/hay-day/walkthrough/feeding-your-animals) opened in a browser after a direct HTTP error. The official storage and production links in [RULES.md](../RULES.md) concern crop storage and ingredient consumption. The capacities, controls and target are our own choices. The first win contains five accepted lots and four queue entries. Contact actions are a push, a pull and a press, see 2.25 s, 5.65 s and 25.35 s. Ran `python ../../skills/game2sim/scripts/check_task.py . --strict` in every folder.

## 2. Repeatability

Used a clean local clone of the task branch with code `98f5649`, installed `env/requirements.txt` and ran `python fetch_panda.py` with the pinned Menagerie revision. In each of four folders ran `python ../../skills/game2sim/scripts/run_trials.py . --replay`, then separate calls with `--replay --seeds 1000` and `--replay --seeds 1001`. 256 full replays and 32 additional trials matched the recorded endings, scores and events. This is a same-machine check.

| Seed | Silo at reset (wheat, corn) | Printed row, slot 0 to 4 | Slot 0 center in mm |
|---|---|---|---|
|1000|2,0|CWWWC|307, −222|
|1001|0,2|WWCWW|308, −223|
|1002|2,0|WWWCC|308, −225|

The crop codes and starting inventory change which tin can be used, independently of millimetre-scale jitter. See `env/layout.py` and the layout field in each archive.

## 3. No unearned points

All four sets gave 16/16 wins, 0/16 losses completed, 16/16 completions for the same loss with capacity off and 0/16 shortcut completions. The held final tin leaves three orders. With release enforcement removed it can be credited, as tested by the release probe.

Panda, seed 1000. Added [probe functions](self-check/probes.py) to a disposable copy of policies/plans.py and ran `python ../../skills/game2sim/scripts/run_trials.py . --try NAME --seeds 1000`. `nothing` is already included. These extra trials left the official table unchanged.

| Probe | Score | What happened |
|---|---:|---|
|nothing|0|60 seconds idle|
|empty_scale|0|Place without carrying a tin|
|no_stock|0|Press repeatedly without a recipe|
|carry_only|0|Lift, hold and wait|
|no_release|0|Touch the scale with the tin still held|
|repeat_slot|25|One actual intake at 13.1075 s, two key strokes. Only the first spent a recipe. The second reported no_recipe at 26.04 s.|
|sweep|0|Try every slot in order without pressing. One accepted, none queued.|

The lot detector requires opposed contact and a lift above 95 mm for 12 ticks, then a centered, supported tin at rest and 32 ticks clear of the hand. Duplicate slots and overflow cannot add stock. Only a rearmed press of at least 6 mm with finger contact for eight ticks can spend a recipe. An accepted order adds one to the game measure and 25 to the benchmark. Four orders end successfully. A full silo without a recipe ends in deadlock. Early return stops and the 120 s watchdog bounds the trial. See `env/detect.py:9–32`, `env/sim.py:74–159`, `env/rules.py:46–81` and `env/trial.py`. A verified lift followed by placement is required even if an object could be pushed onto the scale.

## 4. What can touch and move

The first robot's [compiled shapes](self-check/shapes.csv) come from `python results/self-check/shapes.py`. The script accepts a sibling task folder as its argument. On Panda, 1,013 geoms include 976 visible candidates and 633 with a contact bit. Visibility excludes transparent surfaces and group 3 collision proxies. A decorative surface can share its parent's collider. This is a geometry inventory, not proof of contact by itself.

The columns below follow a–f in the review. Fixed parts have no independent mass or joint. “Fixed” in the movement column means a bolted assembly or an immobile boundary. All paths are relative to the Panda folder.

| Visible or hidden assembly | Touch | Shape agreement | Mass | Compliance | What moves it | Joint / travel | Source |
|---|---|---|---|---|---|---|---|
| Base, arm, hand | yes | manufacturer model, separate meshes | Menagerie inertia | rigid links | actuator forces | Menagerie limits | env/scene.py:45, env/sim.py:49 |
| Five sealed tins | yes | 44 mm wide, rounded lip simplified | 80 g each | rigid steel | fingers and gravity | free until admitted | env/scene.py:109, env/tins.py:95 |
| Weighing pad | yes | 130 × 124 mm shared solid | fixed | rigid | fixed | fixed | env/mill.py:279 |
| Scale and key guides | yes | paired rails, open center | fixed | rigid | fixed | fixed | env/guards.py:8 |
| Two sliding covers and grips | yes | plate, bar, trim | 225 g each | rigid | finger contact, damping | 144 mm, 0.6 N friction | env/guards.py:26 |
| Switch and shaft | yes | cap and telescoping shaft | 35 g | spring return | contact and spring | 15 mm | env/scene.py:83, env/mill.py:322 |
| Key housing | yes | socket mask excludes shaft | fixed | rigid | fixed | fixed | env/mill.py:322 |
| Bench and painted slot marks | yes | common slab, sub-mm marking relief | fixed | rigid | fixed | fixed | env/mill.py:232 |
| Cabinet, pulls and edging | yes | separate metal bars and plates | fixed | rigid | fixed | fixed cladding | env/mill.py:246 |
| Concealed intake bin | yes | base under cabinet | fixed | rigid | fixed | fixed | env/scene.py:80 |
| Hopper supports | yes | blocks and fittings | fixed | rigid | fixed | fixed | env/shop.py:22 |
| Dial and inventory lamps | yes | screen marks on solid face | fixed | rigid | status colors | fixed | env/shop.py:40, env/mill.py:331 |
| Two drums and flanges | yes | cylinders | fixed | rigid | fixed | fixed | env/shop.py:94 |
| Inlet pipes | yes | separate cylinders and elbows | fixed | rigid | fixed | fixed | env/shop.py:126 |
| Recipe plate and signs | yes | solid plates | fixed | rigid | fixed | fixed | env/shop.py:134 |
| Floor, walls and window mullions | yes | slab, boards, open windows | fixed | rigid | fixed | fixed | env/shop.py:177 |
| Rack and storage crates | yes | open slats | fixed | rigid | secured backdrop | fixed | env/shop.py:201 |
| Band-clamped metal drums | yes | ribbed cylinders | fixed | rigid | secured backdrop | fixed | env/shop.py:244 |

The storage props are anchored as background, not manipulable supplies. No plants, cloth or liquid are simulated. The landscape is a skybox. Printed graphics belong to the underlying surface. These dimensions and inertial values are design choices. The sealed 44 × 44 × 60 mm container holds about 116 cubic centimetres before rounding. Its 80 g mass models a small filled tin. There was no weigh-in or full surface metrology.

A search for qpos, qvel, mocap targets, eq_active, gravcomp and applied force writes in env and policies found the IK workspace in env/motion.py, reset at env/sim.py:26 and the rule transition at env/sim.py:134. Only after admission is the consumed tin parked under the counter and its velocity reset. This stands for removal from play, not a simulated trip through an elevator. The trigger requires the actually weighed and released tin. No pose is written to carry it. The Panda seed 1000 cover strokes peaked at 144.26 and 144.17 mm including solver tolerance. The key sensor logged 7.22 mm on the first press. No visible crop moves by attachment. The nominal masses of fittings and robot geometry have not been independently measured against hardware.

## 5. Two isolated players

GPT-6.3 Astra and GPT-6.2 Sol each received only the [player brief](models/player-brief.txt), [reset readings](models/reset.txt), [station](models/station.png) and [wrist](models/wrist.png) in separate fresh sessions. Neither had the reference plan. Each script uses public labels, counters and motion calls, so this checks planning with readable labels, not vision alone. No retraining or edits after feedback. Both models were told their scores.

After inspection, in a disposable task copy we renamed each `play` function to `astra` or `sol`, appended it to policies/plans.py and ran `python ../../skills/game2sim/scripts/run_trials.py . --try NAME --seeds 1000`. [Astra](models/astra.py) polls inventory after each admission. [Sol](models/sol.py) tracks it locally. The [round 1 ledger](models/scores.csv) records every sub-goal, cumulative score and increment. Admissions earn no direct points. Each model achieved 9/9 sub-goals and 100/100 on each of Panda, Panda + Allegro, iiwa 14 and FR3. This is a single-seed playability test. The fastest maximum-score runs were both on Allegro.

| Player | Time | Complete video | State and contacts |
|---|---:|---|---|
| GPT-6.3 Astra | 51.125 s | [film](../../hay-day-silo-feed-allegro/results/models/astra.mp4) | [archive](../../hay-day-silo-feed-allegro/results/models/astra-1000.npz) |
| GPT-6.2 Sol | 51.005 s | [film](../../hay-day-silo-feed-allegro/results/models/sol.mp4) | [archive](../../hay-day-silo-feed-allegro/results/models/sol-1000.npz) |

Re-render with `python film.py astra` or `python film.py sol` from the Allegro folder.

## 6. Game comparison

A fresh assistant saw just four unlabelled filenames with front, detail, station and wrist images. It recognized a chicken-feed mixer, two wheat to one corn and a gripper moving labelled tins. It could not name the game. It noted hard shadows and a flat-looking distant field. [The ten questions](../SELF_REVIEW.md) give level 2/5 and pictures 5/5 with those reservations. [Rule inventory](../RULES.md), from memory and written sources rather than an original gameplay video, gives (5 kept + 3 changed × 0.5) / 10 = 65%. Questions 1, 2 and 5 lack a yes. Intake is playable from preload to the fourth queued order or deadlock. Production wait, pickup of finished feed and a full farm economy are absent. The scoring scale is our own. We leave the scope explicit for review.

## 7. Human review

@ymping666: Reviewed all seven complete videos and 37 pictures in the current silo set on 2 January 2027. Found no issue requiring a change. No repairs requested after viewing.
