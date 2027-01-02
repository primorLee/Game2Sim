# The suspended collectible

## Rules

The [publisher overview](https://store.steampowered.com/app/319450/Chariot/) describes transporting a load through caves and collecting loot. In the first two-person collectible shown in [GIGAZINE's illustrated playthrough](https://gigazine.net/gsc_news/en/20150704-chariot-review/), players occupy separate ledges. One draws the cart between them, the other takes a line, and they hold it under the overhead reward. Gems drop after a pause. These observations motivate the task. The account supplies no metrology. All dimensions, masses, thresholds, counts, timings, failure conditions, scoring and randomization below are benchmark choices unless marked as measured.

## Kept, changed, left out

The comparison covers that optional two-player interaction and the nearby approach. It does not cover a full campaign level.

| Source element | Here | Result |
|---|---|---|
| Underground passage | Rock gallery with timber shoring | kept |
| Two independently positioned players | Two independently driven bases and arms | kept |
| A shared vehicle between the two | One passive cart spanning the two lifting points | kept |
| One tension line per player | Two slack-capable lines ending in independent grips | kept |
| Pull up against gravity | Joint drives, contact and tensile load | kept |
| Pause below the suspended reward | Both axle ends and cart centre must stay in the capture region | kept |
| Jewels released from above | Loose stones fall from opening bins | kept |
| Separate scaffolds | Two operators travel on one straight supported roadway beside a gap | changed |
| One person hooks first and draws across to the partner | Both handles begin on forks, already tied to the cart | changed |
| Free route to a collectible | Two marked bays and an exit bed | changed |
| Collect loot from the cart | Keep physical stones in the cart through docking | changed |
| Two-person sign marking optional loot | No side-quest signage | missing |
| Player jumps and cart riding | No platforming | missing |
| Campaign destination and characters | No story or characters | missing |

For this inventory, 7 kept, 4 changed and 3 missing give (7 + 4/2)/14 = 64% under the review rubric. This is a scoped self-assessment.

## Scoring, start, and end

At reset the cart rests at 230 mm axle height. Two 68 g handles sit at 520 mm. Six free 14 g stones rest behind two closed slides. At each 2 ms tick [detect.py](env/detect.py) converts states and contacts to twelve measurements. [rules.py](env/rules.py) consumes those measurements and never reads the strategy label, arm model, seed number or motor commands. Lengths in the gate and dock tests are rounded to whole millimetres. The gem bounds use continuous local coordinates.

| Trigger | Effect |
|---|---|
| No cart contact except stones, centre within 25 mm on each horizontal axis of a bay and both ends within 14 mm of that bay's height | Accumulate time for that bay. A miss clears the streak. At 600 ms the latch requests its slide to move once. |
| Actual slide travel exceeds 62 mm after qualification | Arm the catch detector for the three stones at that bay. Gravity determines where they land. |
| Stone centre stays within local absolute x ≤ 55 mm, absolute y ≤ 386 mm, z from 30 to 58 mm | Once the stone touches the cart while contained, accumulate 300 ms of uninterrupted containment for a point. Leaving cancels the point and restarts the test. |
| Both exit supports each register over 0.15 N, no robot touches a handle or cart, centre within 38 mm per axis and ends within 5 mm of 230 mm for 640 ms | With all six present, award the landing goal and finish as delivered. Otherwise end as short delivery. |
| Either end or any stone falls below 135 mm | End immediately as fallen cart or lost stone. |
| Robot touches a stone directly, touches a gate, or a slide opens before qualification | End as direct transfer or forced gate. Contacts below 0.01 N are ignored by the detector. |
| 90 s elapsed without a terminal event, or a controller returns earlier | Report benchmark timeout or stopped. |

`source_score` records currently retained stones, 0–6. This is a loot-count proxy. The benchmark gives 100 × (retained stones + successful dock)/7. A failed attempt can keep partial credit. There is no time bonus.

### The intervention

With vertical lines and both grips loaded, request centre height hᵢ = axle target + 58 mm + lineᵢ + 32 mm. The long line needs the higher hand. The equal allocation uses the same mean for both hands. For the rule-off run only the two physical line limits and their markings become the pair mean. That mean is invariant, so the equal-allocation script still requests identical poses. The test keeps gravity, grip forces, cargo, direction, thresholds and pauses. The shortcut passes each bay without a stop and has a separate dwell-only control in [stress.csv](results/stress.csv).

## Physical choices and checks

| Element | Model and reason |
|---|---|
| Time and contacts | Isaac Sim 4.5.0, CPU PhysX TGS, enhanced determinism, gravity 9.81 m/s², 2 ms. Zero restitution, 0.5 mm contact offset and zero rest offset. A 1 ms repeat tests sensitivity. |
| Drive | Two unconstrained Kinova Gen3 bases on an 838 mm road, with four 75.9 mm radius driven wheels each. The drive uses a rolling approximation for the straight segment. No rail joint, root velocity override or kinematic tow. |
| Mount | Arm datum 412 mm above the road. The mesh seating plane is 336.10 mm above the base origin. [Measured](results/mount.json) footprint margin exceeds 86.98 mm at every saved frame. The tire-road discrepancy including quantization is under 0.14 mm. |
| Contact | Static and dynamic coefficients are equal per material. Pads 1.10, lining and grips 0.94, road 0.92, stones 0.40, steel slides 0.05. These are design values for repeatable grasps and free rolling. The simulator combines the two surfaces. |
| Grasp | A Unitree Dex3-1 right hand closes against each 74 × 42 × 64 mm handle. The normal command uses an effort budget of 8 in nominal newtons mapped to joint torque caps. Measured contact comes from solver impulses. The handle is never attached to the robot. |
| Cable | A USD distance joint connects a handle eye to the cart with an upper bound only. The 4.5 adapter allowed about 25 mm beyond its input in the calibration setup. The requested upper bound subtracts this offset. [Layout code](env/layout.py) and the excess columns in stress.csv make this assumption testable on another build. Cable sag is drawn from the endpoints. There is no wrapping, line mass or rope-body collision. |
| Cart | The 354–438 g tray has fixed wheel-like cylinders, side walls, a centre divider and a shallow V floor. The two eyes are 1.2 m apart. This is a hanging transfer. Cart wheels do not rotate. |
| Bin | A 185 g powered slide travels along x, with a 103 mm hard stop, 102 mm command and 580 mm/s speed cap. Each of the three stones has a 22 mm radius spherical collider. The tray contact and retained count are measured independently of the gate command. |

The [stress test](experiments.py) tries each side alone, passing the work from one end to the other with a single robot, parking one grip, a weak grip, an open grip, an inverted split, no input, faster sampling and removing the dwell rule on 52000 and 52001. A failed solo strategy is evidence about that attempt. Feasibility with an unseen strategy is open. No rule requires a named hand, a certain number of actors or a scripted approach.

## Seeds

[layout.py](env/layout.py) creates pairs using a private RNG seeded with 12071 + floor(seed/2). A common length from 242 to 248 mm is split by ±23–33 mm. Adjacent even and odd seeds exchange the two lines with all other values fixed. Travel direction is signed. Magnitudes are 940–1320 mm, 2280–2620 mm and 3650–4060 mm to A, B and the exit. The target heights are 328–356 and 303–323 mm. Mass varies by pair. Shape, material and gravity stay fixed to isolate the cooperation decision.

Development uses 0–9999, with 160 layout checks recorded. Seeds 10000–49999 are available for training. The sixteen official starts 52000–52015 and the extra reference check 53000–53015 each comprise eight layout pairs. The second series was run separately. A calibration correction followed an initial run on the same official starts. Both the correction and its rerun are recorded in [NOTES.md](NOTES.md). Treat mirrored starts as paired observations in any uncertainty estimate.
