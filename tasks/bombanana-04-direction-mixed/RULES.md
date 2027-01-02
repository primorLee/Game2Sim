# Field Relay · Level 4

The reference is the van round of the original 30-level campaign in [BOMBANANA!](https://store.steampowered.com/app/4656000/BOMBANANA/). A timed puzzle must be cleared while the operator manages a separate rising slider. This benchmark uses its own case, symbols, handout, mechanisms and environment. The task concerns an abstract game puzzle and contains no real device procedure.

## Rules

The [campaign index](https://www.bombananahub.wiki/en/levels), [Level 4 entry](https://bombananahelp.com/campaign/level-4) and [level configuration](https://bom-banana.wiki/levels/level-4) place Color Slider, Direction and the first Slider interruption together. The first two are scored. The third stays active until the round ends. The linked clips come from different sessions and include edits. Their timestamps locate examples. The cited campaign listing gives the 180 s limit, 45 s outage onset and 10 s outage duration. Use [the simulation rules](env/rules.py) for the adopted numbers. Motion thresholds, time scaling, fault handling and reset behavior are benchmark choices where player evidence is incomplete.

| Mechanic | Player evidence and number | Event and consequence in this task | Basis or adaptation |
|---|---|---|---|
| Opening | [A’s open case](https://www.bilibili.com/video/BV1GCsQ6wEdZ/?p=4&t=5) | A makes contact, starts a hinge and clears the cover. No score. | The exact game input is unconfirmed. A spring-assisted lid is a robot affordance. |
| Observations | [Three roles](https://store.steampowered.com/app/4656000/BOMBANANA/) and [player account](https://www.taptap.cn/moment/852683274139468634) | A sees nearby edges, B sees colors but receives no speech, C reads the private manual and cannot speak. | Short directional packets substitute for voice. A 10 Hz cuff trajectory substitutes for interpreting fingers and head movements. |
| Color Slider | [Four slots](https://www.bilibili.com/video/BV1GCsQ6wEdZ/?p=4&t=32) and [reference page](https://www.bilibili.com/video/BV1jotD65Eff/?p=1&t=337) | Every first correct detent in the current sequence advances the module. Four complete it. | The controller orders colors deterministically after visual inspection. No order is mandated. The handout has two up and two down settings by design. |
| Direction | [Dot cue and stage lights](https://www.youtube.com/watch?v=iBSQ5rYwxhc&t=1104s), [observer](https://www.bilibili.com/video/BV1Cdtm67Efj/?t=552) and [direction guide](https://bombananagames.com/how-modules-work/direction-module/) | For each of four successive cues, cross the number from A with the lamp color from B. Register one real pad stroke. A held key cannot repeat. | Four advances follow the observed indicator count. The tactile probe is a robot adaptation. The exact four pairs are sampled. The frame of reference is A's panel. |
| Manual | [Nine-row grid](https://www.bilibili.com/video/BV1jotD65Eff/?p=1&t=391) and [reader view](https://www.youtube.com/watch?v=iBSQ5rYwxhc&t=850s) | The same original nine-by-four chart and four color arrows apply to all official trials. The reference controller decodes a new camera image on each lookup. | No source table or art is included. An optional transfer test changes the manual seed independently of the case seed. |
| Wrong entry | [A visible fault](https://www.bilibili.com/video/BV1Cdtm67Efj/?t=522) and [early-level guide](https://www.destructoid.com/bombanana-walkthrough-all-level-solutions/) | A wrong slider or direction costs one strike. Reset the affected unsolved module. Leave the other module untouched. | Exact reset scope, completion latching and the treatment of simultaneous events are explicit benchmark choices. |
| Rising slider | [Physical return in the reference](https://www.youtube.com/watch?v=iBSQ5rYwxhc&t=820s) and [module description](https://bom-banana.wiki/modules/slider) | A continuously driven slide rises after opening. A can push it back while B and C exchange information. Each return earns zero. | The trip point is 166 mm on a 170 mm guide. The chosen drive takes about 24 s of unopposed motion to reach it. Only measured position triggers a loss. |
| Slider stop | [Red stop and three marks](https://www.youtube.com/watch?v=iBSQ5rYwxhc&t=796s) followed by [failure report](https://www.youtube.com/watch?v=iBSQ5rYwxhc&t=803s) | A measured stop consumes the remaining strike budget and ends play immediately. | The report shows 0:24 and three mistakes. One example does not establish a universal rise speed or exact penalty. |
| Time and strikes | [Campaign values](https://bom-banana.wiki/levels/level-4) | 180 s from the first tick, maximum three strikes. Reaching zero time is a timeout. Reaching three strikes is a failure. | One game second per simulation second across all models. The precise start tick and event priority are engineering choices. |
| Blackout | [Lighting change](https://www.bilibili.com/video/BV1Cdtm67Efj/?t=522) and [campaign schedule](https://bom-banana.wiki/levels/level-4) | One failure at 45 s elapsed, ending at 55 s or on a valid ball strike. The lamp goes dark and the chart loses contrast. | The schedule comes from a community source. Filament lights and the page material approximate the loss of readability. |
| Radio | [Reported player effect](https://www.taptap.cn/moment/852683274139468634) and [campaign schedule](https://bom-banana.wiki/levels/level-4) | One simultaneous failure at 45 s, with the same 10 s maximum. It blocks short messages until restored. | In player accounts, audio becomes disruptive. A hard loss of packets is stronger. No voice recognition, music or original audio is used. |
| Environmental response | [B uses a thrown prop](https://www.taptap.cn/moment/844909082082018477) | The reference plan lets B bat a loose ball at each device. A matching ball strike and measured spring travel can end that fault early. The detector accepts a launch by any robot. | Table-mounted devices and rigid balls replace overhead throwing. They are optional interventions, never extra stages. |
| Operator boundary | [Role description](https://store.steampowered.com/app/4656000/BOMBANANA/) | An unauthorized control stroke costs a strike and earns no advance. Any detected B or C contact with the rising tab ends play immediately. | Role-specific controls in a video game become an explicit anti-shortcut rule in an open physics scene. |
| Finish | [Completion at 2:25](https://www.youtube.com/watch?v=iBSQ5rYwxhc&t=1109s) and [another at 2:35](https://www.bilibili.com/video/BV1GCsQ6wEdZ/?p=4&t=165) | Both modules must clear before the deadline and before a terminal fault. The first terminal event ends the trial. | Both examples show zero mistakes and A+. A loss shows F-. The full grading formula has not been established. |

## Kept, changed, left out

The counts use gameplay function. A new material or a different chassis does not count as a separate mechanic. The hinge is an implementation choice on the existing case.

| In the reference level | Assessment | What the reviewer can check |
|---|---|---|
| Workbench inside a vehicle | Kept | An enclosed van with an operator station and an opposite reading position. |
| Single shared case and separate controls | Kept | The controls stay accessible after opening. |
| Three players with mutually restricted senses | Kept | A, B and C have different camera and message ports. |
| Player characters | Changed | Original robot team with role signs in place of the game characters. |
| Operator's short-range view | Changed | Edge-only registration of a closed case, a physically actuated six-dot cell and a ten-segment drift meter. |
| Observer's color information | Kept | B must read the cap arrangement and the lamp from RGB. |
| Reader's reference page | Changed | A fixed printed chart, with an original mapping, has the same lookup function. |
| Spoken reports | Changed | Delayed, bounded role-specific packets. |
| Nonverbal answers | Changed | C moves its wrist, B tracks it, and the acknowledgement uses two short lifts. |
| Four color settings | Kept | Four distinct controls move by contact. |
| Four directional cues | Kept | Four distinct number and lamp pairs are drawn without replacement. Their answers can repeat. |
| Ongoing rising slider | Kept | It rises while teammates talk, look up or move. |
| Three-minute countdown | Kept | The lid and spectator HUD show the same time. |
| Mistakes and terminal loss | Changed | Three strikes with explicit local reset and terminal-stop assumptions. |
| Blackout | Kept | Loss of light can interrupt the reader's observation. |
| Radio disruption | Changed | Packet loss models the effect of noise. |
| B's physical response to a fault | Changed | The target faces are on the lamp base and radio. Balls travel under contact and gravity. |
| Two cleared modules end play | Kept | A separate victory event requires both. |
| Time and mistakes in the final report | Kept | The video shows elapsed time, marks, progress and completion. |
| Letter grades | Left out | No invented grade curve. |

There are 11 kept lines, 8 changed lines and 1 omitted line. With half weight for a changed line the comparison is 15 of 20. This is an estimate of mechanical coverage only. The [shared self-check](../bombanana-04-direction/results/self-check.md) tracks the separate review items.

## Scoring, start, and end

The case starts closed at 0 of 8 advances with zero strikes. The first 10 ms controller tick starts spending the 180 s budget. All four configurations use 1.0 game second per simulation second. Opening enables drift and fault checks. The 45–55 s fault window is measured from the start of the trial, even if opening is delayed. The clock and automatic recoveries update before contact events on each tick. At zero time, a simultaneous stroke cannot win.

A correct setting adds one advance per distinct slot. A correct direction adds one per successive cue. A wrong input costs one strike and clears only that unfinished module’s progress. A completed module stays latched. The modules can be interleaved. The third strike, a drift trip or helper contact with the rising tab ends play in failure. A helper operating the lid, a selector or a key incurs one strike per unauthorized input. Both kinds of unauthorized action emit `unlicensed_input`.

The [event traces](results/traces) use `score` for current advances (0–8) and `source_score` for the binary outcome (1 on clearance, otherwise 0). The [trial table](results/trials.csv) reports `benchmark_score` as 100 × current advances / 8. Replaying lost progress cannot raise the maximum. Opening, probing, repairs, travel, gestures, packets and maintenance yield zero advances. The lid shows remaining time rounded up to whole seconds. Trace field `t` gives elapsed simulation seconds.

## Physical inputs

These are design values for the simulated case. The ranges in [scene.py](env/scene.py) and [fixtures.py](env/fixtures.py) describe mechanical travel. [detect.py](env/detect.py) checks contact and position at 100 Hz. The separate thresholds allow a stroke to register before the compliant stop and prevent a sustained press from counting twice.

| Mechanism | Joint range | What registers |
|---|---|---|
| Assisted lid | 0–1.74 rad | Contact with the lid or lift above 0.012 rad arms the detector. Opening assistance starts above 0.059 rad. The opening event requires more than 1.38 rad. |
| Four selectors | ±36 mm each | At least 26 mm from neutral in either direction, with contact in the last 85 ms. Each selector rearms inside 16 mm. |
| Four direction keys | 0–9 mm down in separate recessed wells | At least 4 mm of travel, with contact in the last 85 ms. Release below 1.6 mm rearms the key. A short stroke gives neither progress nor a strike. |
| Rising handle | 0–170 mm | A constant 0.0249 N drive opposes 3.6 N·s/m damping after opening. A return requires contact above 37 mm and subsequent motion below 29 mm. At 166 mm the detector uses the remaining strike budget. |
| Six tactile pins | 0–7.2 mm on a 12 mm grid | The case commands 0 or 6.8 mm. The touch probe reads the cue. Pin motion alone earns no progress. |
| Lamp and radio targets | 0–18 mm each | Robot contact with a free 72 g ball, then contact between that ball and its plate, then more than 0.7 mm deflection within 50 ms of plate contact. The first valid strike per ball emits `device_restored` during a fault or `prop_hit` otherwise. Automatic restoration emits `auto_recovery`. |

## Fixture and cue variation

- The case seed selects the insert, slot colors, four clue pairs and transmission jitter. The message delay is 125 ms plus zero, one or two increments of 20–80 ms, rounded to the 10 ms simulation control period. The official manual key is `manual_seed=0`. A row maps the four colors to a permutation of the four directions. A separate top strip contains two up and two down arrows.
- [Fixture fitting](env/fixture.py) uses a separate random stream. The standard `shifted` profile displaces A’s mount by ±5–14 mm in X and ±4–11 mm in Y on a 1 mm grid. The `refit` profile negates the offsets and adds independently signed 0.19 mm and 0.17 mm corrections. The agent does not receive the offsets.
- The key recess varies by 0–5.25 mm, the key springs by 320–520 N/m, selector friction by 0.32–0.75 N and pin servo gains by 390–600 N/m. These variations challenge registration, contact and depth control. The six case servos have ±4 N force limits and are absent from the robot action vector.
- [A’s controller](env/operator.py) samples a single rigid probe extending 8 mm below the closed fingers. It takes five samples at 100 Hz. A median below 0.055 N indicates a low pin. A median at or above 0.32 N indicates a raised pin. An intermediate value prompts one deeper probe. The nominal and deeper key commands put the tip at 87 and 83.5 mm above the worktop. Force and progress guide the adaptive stroke.

## What the test separates

The [reference plans](policies/plans.py) share sensors and motion skills. `win` queues maintenance when the gauge reaches five of ten segments and A is available. `lose` disables preventive returns and waits for the color module to finish before attempting service. The paired control disables only `slider_drift`, removing the drive and trip. `shortcut` directs B to press the first direction. Switching off `operator_only` tests whether the helper can do it physically. Separate `lamp_fault` and `radio_fault` switches suppress the individual interruptions.

A player who memorizes the fixed chart can bypass repeated lookups. The terminal rule tests physical puzzle progress and enforces operator permissions. It does not require a particular exchange, repair or itinerary. See [controller and observation limits](NOTES.md) and the [review record](../bombanana-04-direction/results/self-check.md).

## What remains uncertain

The full grade boundaries, original stop penalty, drift acceleration, timing on later game patches and reset details remain uncertain. The scripts operate only in simulation. No test here establishes performance in the commercial game or on a physical robot.
