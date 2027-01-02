# Bilge watch · evidence for three robots

2 January 2027. [Films and stills](https://rawcdn.githack.com/Diffire/Game2Sim/83a3c35620f50a52eb612c14aa9268f2a9d153c3/index.html) · [G1](../README.md) · [Ridgeback with Panda](../../sea-of-thieves-bilge-watch-panda/README.md) · [Ridgeback with Gen3](../../sea-of-thieves-bilge-watch-gen3/README.md) · [Fresh replay data](self-check/replays.csv).

The comparison asks whether to make a short repair now or gain time by bailing first. The first choice separates **two specific scripts**. Some other job orders also succeed. The same author group ran the experiments and the checks.

## 1. Everything is there · yes for the submission files

Checked the task trees against [upstream 85b98c5](https://github.com/primorLee/Game2Sim/tree/85b98c5558986e1bb577890aec12ec49c1d33b2d). The pre-publication merge had exactly the same three task trees as the clean replay checkout. The later additions are links, source notes and evidence. No change to controls, physics, recorded scores or movies.

| Requirement | What I found |
|---|---|
| Level | [Rules and mechanic inventory](../RULES.md#kept-changed-left-out). A complete incident in a continuous game. The broader level criterion remains open in item 6. |
| Length | All 48 reference wins show six scored jobs, two sealed boards and four loads of nine, with walking or driving, pressing and pouring. Only a retained ball earns discharge credit. See the [G1 event trace](traces/win-40000-0.jsonl). |
| Seeds | Eight matched decks × two rate assignments. Every [trial table](trials.csv) has 16 seeds × four conditions. Total 192 rows and 192 traces. |
| Three robots | Unitree G1, Franka Emika Panda and Kinova Gen3 run separately on the same fixtures. Two mobile arms share a base. The [Dex3-1 swap](../../sea-of-thieves-bilge-watch-gen3/HAND.md) adds no fourth model. |
| Hardware | G1 has two Dex3-1 hands. The two Clearpath Ridgeback variants have real named arms and a Franka Hand. The simulated mounts and rolling contact approximations are described in the three READMEs. |
| Things | Paired USD inventories and exceptions below. Item 4 stays open. |
| Scene | Original cargo hold, hand mechanisms, wood maps and exterior. [Overview](media/deck.jpg) · [close-up](media/detail.jpg) · [work](media/work.jpg) · [live RGB](media/online.jpg). [Asset sources](../ASSETS.md). |
| Pictures | 5 + 7 + 8 stills, nine shared texture maps. Isaac Sim RTX RaytracedLighting draws both the live RGB and replay scene. Blender 4.5.3 built the geometry. [Camera code](../cameras.py#L91). |
| Videos | Six MP4s in the task folders. The gallery adds the displaced collector and two route comparisons. Wins run from reset to the result, with instruments and an onboard inset. [G1 win](media/win.mp4) · [G1 loss](media/lose.mp4) · [Panda](../../sea-of-thieves-bilge-watch-panda/results/media/win.mp4) · [Gen3](../../sea-of-thieves-bilge-watch-gen3/results/media/win.mp4). |
| Recordings | 18 archives per robot, 16 wins plus the two outcome controls on 40000. One extra [tool swap](../../sea-of-thieves-bilge-watch-gen3/results/hand/paired-win-40000.npz). Each primary archive contains commands, joints, poses, contacts, rack history, payloads, score and events. [State reader](../playback.py). |
| Access | [Camera interface](../capture.py), live gauges, proprioception and motor calls. Blind two-model play remains open in item 5. |
| Self-check | The seven entries here cover all three task folders. The first review of the station is superseded by the full-film review in item 7. |

Set `ISAAC_ROOT` and complete the [one-time G1 setup](../README.md#run-it). From the repository root, the three strict checks and 51 + 53 + 56 standard-library tests passed. The links in the form were opened separately. See [verification code](self-check/check.py) for the row, event, receipt and file checks.

```bash
ROOT=$PWD
B=sea-of-thieves-bilge-watch
I="$ISAAC_ROOT/python.sh"
S="$ROOT/skills/game2sim/scripts"
P="$ROOT/tasks/$B/results/self-check"
for T in "$ROOT/tasks/$B" "$ROOT/tasks/$B-panda" "$ROOT/tasks/$B-gen3"
do
  python "$S/check_task.py" "$T" --strict
  (cd "$T" && python -BS -m unittest discover -s tests -t .)
  python "$T/audit.py"
  python "$T/audit.py" --challenge
done
python "$P/check.py"
```

## 2. The trials repeat · yes

I replayed the committed candidate in an empty checkout. Linux x86-64, Xeon Platinum 8358P, Isaac Sim 4.5.0, CPU PhysX TGS at 500 Hz, commands at 50 Hz, ONNX Runtime CPU 1.22.0 for G1. The G1 file matched the [pinned digest](../ASSETS.md#fixed-controller). The simulator was preinstalled. Scoring required no renderer. The headless run reported unavailable GPU contexts. Every scoring process finished successfully on the CPU.

| Robot | Measurement revision and code | Full set | One process per seed, four conditions each | Exact archive matches |
|---|---|---:|---:|---:|
| G1 | `0a757d1` / `e7568c8ef6` | 64 | 8 | 72/72 |
| Panda | `df71744` / `f15256502f` | 64 | 8 | 72/72 |
| Gen3 | `35119ff` / `0471203126` | 64 | 8 | 72/72 |

The [ledger](self-check/replays.csv) has 216 replay rows, 33 controls and 144 map tests. [collect.py](self-check/collect.py) reads the new NPZ files with pickle disabled. [check.py](self-check/check.py) validates every replay against the table, canonical JSON event digest, [previous pair of file digests](repeat.json) and [prior EPYC 9354 rerun](portability.csv). It also checks the 54 primary archives included here. I separately ran each robot's `audit.inspect` on all 393 newly written states. All passed, including failures. A passing audit means the recorded events and score agree with the physics. It does not mean the ship survived.

| Seed | Tool x, pail y, far y (m) | Near, far inflow (units/s) | Board springs (N/m) | Return spring (N·m/rad) |
|---|---|---|---|---:|
| 40000 | 1.4769, −1.7426, −2.9607 | 0.040, 0.500 | 105.449, 98.409 | 0.5655 |
| 40001 | 1.4769, −1.7426, −2.9607 | 0.500, 0.040 | 105.449, 98.409 | 0.5655 |
| 40002 | 1.4708, +1.7029, +2.9083 | 0.496, 0.044 | 88.292, 97.199 | 0.5481 |

[Generation](../env/rules.py#L12) swaps just the rates within a pair. The first two seeds reverse the reference opening. The third moves the pail by 3.4455 m across the deck coordinate system. All start at 30, sink at 36 and have 64 s.

The commands below can run serially. I ran the six disjoint parts in parallel. Use a new writable location on a data volume for `OUT`. Keep it for the next sections.

```bash
: "${OUT:?Set OUT to a new directory on your data volume}"
mkdir -p "$OUT"
for key in g1 panda gen3
do
  T="$ROOT/tasks/$B"
  if [ "$key" != g1 ]; then T="$T-$key"; fi
  for n in 1 2 3 4 5 6
  do
    G2S_RECORD="$OUT/$key/part$n" "$I" "$S/run_trials.py" "$T" --replay --seeds 40000-40015 --part "$n/6"
  done
  for seed in 40000 40001
  do
    G2S_RECORD="$OUT/$key/single$seed" "$I" "$S/run_trials.py" "$T" --replay --seeds "$seed"
  done
done
```

Single-seed calls with all four plans took 199 and 216 s for G1, 165 and 182 s for Panda, 166 and 182 s for Gen3 under concurrent load. A previous isolated G1 win took 62.8 s. One extra Panda grid job for 40012–40015 failed when Kit could not allocate shared memory at startup. It wrote no state. I kept the failure log and repeated that group with the same settings. The four completed runs all sank and remain in the table.

## 3. No points without the work · yes in the tested cases

Each robot passed all three upstream comparisons. Of 16 trials, the reference rescued 16, the reversal rescued zero, the reversal with only ingress disabled rescued 16 and the skipped repair rescued zero. The last group ran to the bell for 60 points. The [prefix comparison](prefix.csv) checks commands and physical measurements until the earlier stop. On 40000 the reversed G1 seals near at 2.602 s and sinks at 11.792 s. With `inflow` disabled the identical opening ends in rescue at 45.476 s.

| Source | What can change the result | Test or observation |
|---|---|---|
| [Water and points](../env/rules.py#L93) | Start at 30. Each 2 ms increment uses only open inlets. The rim at 36 ends play before any work in that tick. Each seal gives 20. Distinct caught IDs give floor(40 × count / 36) in total. Rescue replaces the partial score with 100. Prior credit stays on failure. | Waiting or starting 11.2 s late sank all three at 11.112 s with zero. Repeating a repair with inflow off gave 20 once. |
| [Push](../env/trial.py#L144) and [contact filter](../env/rack.py#L82) | A hand or finger must generate at least 0.04 N·s and 18 ms of contact. Signed motion in the [4 ms response windows](../env/rules.py#L72) must cover 24 mm. The board must stay at or past 55 mm for 240 ms. A sealed board slipping below 48 mm fails. A body hit over 0.05 N·s fails. The wrist supplies no qualifying impulse. | Short board and short rocker approaches both scored zero for every robot. [A hip strike](media/contact.mp4) ends a lighter G1 trial on 40003. |
| [Filling and pouring](../env/trial.py#L188) | Nine assigned balls must rest in the upright pail within 4° for 80 ms. A tip needs 60° and at least 18° of hand-driven travel plus the same impulse and time thresholds. A ball must stay inside the [receiver](../env/rack.py#L49) for 120 ms. Credit is once per ID, even when the water removed is clipped at zero. | [Collector shifted by 0.69 m](https://cdn.jsdelivr.net/gh/Diffire/Game2Sim@0011f510cea5bc8c40ba7a443c1f6c0d89b599c1/films/catch.mp4). Seed 15100 tips to 103.0083° in both [G1 bench trials](bins.csv). Nine versus zero receipts. Requesting a fifth load in the new tests yielded four credited tips and at most 36 balls. |
| [Release](../env/trial.py#L229) | Retreat at least 205 mm, get behind x minus 0.775 m, break contact and restore the rocker within 4° for 120 ms. A discharged load with no receipts ends in `inboard`. | Omitting one bail on 40000 produced two seals, 27 balls, 70 points and a timeout on all three robots. Neither a second press at the same hole nor a fifth visit creates another job. |
| [End conditions](../env/trial.py#L276) | At most 8 units with both seals, no pending release and 200 ms stability rescues the ship. The bell is at 64 s. A plan returning early gets `stopped`. Root bounds, height and tilt are checked at 50 Hz. See also [Panda](../../sea-of-thieves-bilge-watch-panda/env/trial.py#L303) and [Gen3](../../sea-of-thieves-bilge-watch-gen3/env/trial.py#L304). | Going to the wrong side ended off deck. Moving beside the pail scored zero. In the empty-load intervention G1 earned 80 points on real work but still timed out without the final release. |

[Read G1's first load](traces/win-40000-0.jsonl) alongside the [film](https://cdn.jsdelivr.net/gh/Diffire/Game2Sim@0011f510cea5bc8c40ba7a443c1f6c0d89b599c1/tasks/sea-of-thieves-bilge-watch/results/media/win.mp4). Contact at 8.382 s, tip at 8.726, first three receipts at 9.300, ninth at 9.454, clear at 11.016. The far seal follows at 19.302, the near seal at 54.918 and rescue at 58.098 with 5.84772 units. A receiver check is separate from joint angle. The archived 50 Hz ball trajectories corroborate arrival. Only the online 500 Hz judge observes the full uninterrupted dwell. The offline audit also rejected eight deliberate record corruptions per robot.

### What changes when the chart is coarse?

The formal plan reads surveyed coordinates. I rounded only the chart given to the same script, keeping both inlet readings live. Grid size is the spacing between coordinates, not the absolute error. The 5 cm mode is the camera client's chart precision. This tests the effect of chart accuracy on these three controllers. It is not a vision test.

| Coordinate spacing | G1 | Panda | Gen3 |
|---|---:|---:|---:|
| Surveyed coordinates | 16/16 | 16/16 | 16/16 |
| 5 cm | 16/16 | 16/16 | 16/16 |
| 10 cm | 16/16 | 16/16 | 16/16 |
| 20 cm | 14/16 | 0/16 | 0/16 |

At 20 cm, G1 sank on 40000 and timed out on 40009. Both arm controllers sank on all 16 seeds. In this sample, x lies between 1.458 and 1.492 m, so the 20 cm grid always rounds it back to 1.4 m. Neither arm sealed a breach. On 40014 they still tipped the pail and retained eight balls. Controller calibration, route timing and hardware vary together. This result cannot isolate the effect of the body alone.

To separate the axes, I took both members of each pair with a G1 failure at 20 cm (40000, 40001, 40008, 40009) **after seeing those results**. The [24 extra trials](self-check/axes.csv) kept one axis exact at a time. These are selected diagnostics. All 24 passed the same state audit.

| Only coordinates rounded to 20 cm | G1 | Panda | Gen3 |
|---|---:|---:|---:|
| Approach depth, x | 4/4 | 0/4 | 0/4 |
| Position along the aisle, pail and far patch | 2/4 | 4/4 | 2/4 |

On depth alone the chart fell short by 76.9 or 72.7 mm. The largest board stroke reached only 6.482–11.258 mm per wheeled run, below the 55 mm threshold. G1 reached 126 mm on both boards on all four runs. With aisle coordinates alone rounded, Gen3 tipped only 55.70° on 40008 and 52.26° on 40009, short of 60°. See [G1 approach](../policies/plans.py#L19), [Panda](../../sea-of-thieves-bilge-watch-panda/policies/plans.py#L27) and [Gen3](../../sea-of-thieves-bilge-watch-gen3/policies/plans.py#L27).

To replay the controls, use the `OUT` directory from item 2. [probe.py](self-check/probe.py) installs a temporary player function in the runner process. The script does not write to the environment or policy files. The dry controls disable only inflow. The observations and fallback behaviors are unchanged.

```bash
for key in g1 panda gen3
do
  T="$ROOT/tasks/$B"
  if [ "$key" != g1 ]; then T="$T-$key"; fi
  G2S_RECORD="$OUT/$key/idle" "$I" "$S/run_trials.py" "$T" --try nothing --seeds 40000
  (
    cd "$T" || exit 1
    for name in short_board short_bail wrong_side outside late repeat save_trip empty repeat_dry empty_dry
    do
      G2S_RECORD="$OUT/$key/probe-$name" "$I" "$P/probe.py" "$S/run_trials.py" "$name" 40000
    done
    for name in grid05 grid10 grid20
    do
      for first in 40000 40004 40008 40012
      do
        G2S_RECORD="$OUT/$key/probe-$name-$first" "$I" "$P/probe.py" "$S/run_trials.py" "$name" "$first-$((first+3))"
      done
    done
    for name in depth20 along20
    do
      for first in 40000 40008
      do
        G2S_RECORD="$OUT/axes/$key/probe-$name-$first" "$I" "$P/probe.py" "$S/run_trials.py" "$name" "$first-$((first+1))"
      done
    done
  )
done
python "$P/collect.py" "$OUT" > "$OUT/replays.csv"
python "$P/collect.py" "$OUT/axes" > "$OUT/axes.csv"
python "$P/check.py" "$OUT/replays.csv" "$OUT/axes.csv"
```

Keep default Python assertions enabled. The collector reads exactly two directory levels above the archive name. It includes the 393 main checks in one table and the exploratory cases in the other. No supplemental case enters `trials.csv`.

## 4. The things are real · no

I compared the [hold](media/deck.jpg), [mechanism](media/detail.jpg), [hand view](media/head.jpg), [Panda mount](../../sea-of-thieves-bilge-watch-panda/results/media/mount.jpg), [Gen3 chassis](../../sea-of-thieves-bilge-watch-gen3/results/media/vehicle.jpg) and [hand swap](../../sea-of-thieves-bilge-watch-gen3/results/media/hands.jpg) with the composed stages. The contact stage is separate from the camera stage. [physics.py](self-check/physics.py) loads the authored stage and reports collision flags, body masses, limits and explicit material or joint friction. [view.py](self-check/view.py) composes the actual camera layers in a new USD stage, skipping render products. A blank coefficient means no explicit value there. These are authored masses, without a separate real-world weighing. The inventories below use the three primary configurations.

| Stage pair | Visible shapes | Colliders | Bodies with mass | Joints |
|---|---:|---:|---:|---:|
| G1 [camera](self-check/g1-view.csv) · [physics](self-check/g1-physics.csv) | 294 | 144 | 86 | 49 |
| Panda [camera](self-check/panda-view.csv) · [physics](self-check/panda-physics.csv) | 372 | 124 | 58 | 21 |
| Gen3 [camera](self-check/gen3-view.csv) · [physics](self-check/gen3-physics.csv) | 330 | 121 | 58 | 21 |

Repeat this block for each task folder after setting `T` to its absolute path, `key` to g1, panda or gen3, and the variables in item 1.

```bash
(
  cd "$T" || exit 1
  export PYTHONPATH="$T:$P${PYTHONPATH:+:$PYTHONPATH}"
  "$I" "$P/physics.py" "$OUT/$key-physics.csv"
  "$I" "$P/view.py" "$OUT/$key-view.csv"
  python tests/ground_probe.py
  if [ -e tests/mount_probe.py ]; then python tests/mount_probe.py; fi
)
```

The last two scripts use Python 3.10, NumPy 1.26.4, SciPy 1.15.3 and usd-core 24.11. The six columns below ask about touch, shape match, mass fidelity, compliance, force-driven motion and range. Y means supported for that function, N a known gap, ? an unverified physical match and – no applicable test. The hull is fixed. The sky and distant shore lie outside this inventory.

| Object | Touch | Fit | Mass | Softness | Forces | Range | Evidence or limit |
|---|---|---|---|---|---|---|---|
| Walkable deck | Y | ? | – | Y | – | – | [Flat support](../env/course.py#L48). Timber seams are visual. Measured overlap below. |
| Two backstops | Y | ? | – | Y | – | – | [Boxes behind the boards](../env/course.py#L55). Edge trim is finer than the blocks. |
| Two repair planks | Y | ? | ? | Y | Y | Y | [760 g each, 126 mm stroke](../env/course.py#L49), 88–110 N/m. The reference reaches the stop. Decorative trim can protrude by 3.00005 mm. |
| Retaining pawls and springs | N | N | – | – | Y | – | [Detent force](../env/rack.py#L68) capped at 17 N, no separate latch body. |
| Pail, side rails and lip | Y | ? | ? | Y | Y | Y | [440 g hinge](../env/course.py#L56), open compound mouth, 103° stop, seeded torsional spring. |
| Pail bars and round pegs | Y | Y | – | Y | Y | Y | [Contact rods](../env/course.py#L70) share the pail body. [Ray checks](surface.json) bound sampled peg trim to 2.475 mm. |
| Three feed slides | Y | ? | ? | Y | Y | Y | [145 g each](../env/course.py#L81), 166 mm linear travel. A drive capped at 9 N opens one after a released load. |
| Feed dividers | Y | ? | – | Y | – | – | [Thin fixed guides](../env/course.py#L87) keep each batch separated. |
| 36 blue payloads | Y | Y | ? | N | Y | – | [12 g, 19 mm spheres](../env/course.py#L92) under gravity. Friction 0.20/0.16, restitution 0.015. [Visible spheres](../cameras.py#L72) have the same radius. They cannot flow as liquid. |
| Collector with raised edges | Y | ? | – | Y | – | – | [Five boxes](../env/course.py#L113). A displaced box breaks catch without changing the score zone. |
| G1 body and feet | ? | ? | ? | N | Y | Y | [Model and sources](../ASSETS.md). Rigid collision hulls and foot spheres approximate compliant soles. |
| Dex3-1 palms and fingers | ? | ? | ? | N | Y | Y | Rigid pads. The [Gen3 swap](../../sea-of-thieves-bilge-watch-gen3/HAND.md) excludes one internal thumb–palm pair. External contact stays active. |
| Panda and Gen3 links | ? | ? | ? | Y | Y | Y | [Panda joints](../../sea-of-thieves-bilge-watch-panda/env/platform.py#L105) and [Gen3 joints](../../sea-of-thieves-bilge-watch-gen3/env/platform.py#L109). Hull approximations have no whole-arm distance bound. |
| Parallel grippers | Y | ? | ? | N | Y | Y | Both jaws move, with rigid contact pads. The two tools have different [wrist configurations](../../sea-of-thieves-bilge-watch-gen3/HAND.md). |
| Chassis, risers and mounting plates | ? | ? | ? | Y | Y | – | [Panda chassis](../../sea-of-thieves-bilge-watch-panda/env/platform.py#L180) · [Gen3 chassis](../../sea-of-thieves-bilge-watch-gen3/env/platform.py#L204). Mount support bounds below. |
| Tyres, hubs and rollers | N | N | ? | N | Y | ? | Four dynamic traction hubs replace the detailed roller assemblies. The motors react on the chassis. |
| Lining, ribs, overhead beams and windows | N | N | – | Y | – | – | [Hull dressing](../assets/build_hold.py#L473). Fixed geometry extends beyond the operating bounds. |
| Lamp housings and glass | N | N | – | Y | – | – | [Lanterns](../assets/build_hold.py#L227) and scene lights are visual. |
| Barrels and hoops | N | N | N | Y | – | N | [Staged props](../assets/build_hold.py#L656) have no independent inertia or roll. |
| Ropes and coils | N | N | N | N | – | N | [Cordage](../assets/build_hold.py#L689) is a static swept mesh. No strand solver. |
| Ladder, bolts, brackets, labels and trim | N | N | – | Y | – | – | [Metal details](../assets/build_hold.py#L200) on the display layer have no individual contacts. |
| Gauge faces, needles, indicators and sight glass | N | N | – | – | N | – | [Dials](../assets/build_hold.py#L208) and [column](../cameras.py#L242) report simulated signals. |
| Jets, spray, sea and pooled volume | N | N | N | N | N | – | [Volume balance](../env/rules.py#L93) and [water display](../cameras.py#L237). No free surface, hydrodynamic buoyancy or moving hull. |

**How things move.** I searched `env/` and `policies/` for transforms, poses, velocity writes, joints, kinematic flags and applied forces. The USD transform and scale writes in the stage constructors occur at reset. During play [G1](../env/body.py#L193) sets joint effort. [Panda](../../sea-of-thieves-bilge-watch-panda/env/body.py#L132) and [Gen3](../../sea-of-thieves-bilge-watch-gen3/env/body.py#L133) apply diagonal wheel torque with an opposite chassis reaction, then set joint position and velocity targets. [Rack forces](../env/rack.py#L68) move the detents and drawers. Gravity and contact move the payloads. No script fastens a payload to a hand. [Playback writes poses](../cameras.py#L187) in the separate display stage. The player observes the corresponding water, time, inlet and delivered counts. No clothing or plants are present.

**Frame check.** Rechecked 22,270 G1, 22,716 Panda and 22,713 Gen3 saved poses across 54 archives. No frame had its lowest support above the deck by more than 5 mm. [G1](ground.json) reached −6.52 mm, including 38 samples below −5 mm. Its most loaded foot reached −4.59 mm when supporting at least 100 N. The deepest tyre overlap was 3.45 mm on [Panda](../../sea-of-thieves-bilge-watch-panda/results/ground.json) and [Gen3](../../sea-of-thieves-bilge-watch-gen3/results/ground.json). The support footprint stayed inside the plate by at least [22.60 mm](../../sea-of-thieves-bilge-watch-panda/results/mount.json) and [40.12 mm](../../sea-of-thieves-bilge-watch-gen3/results/mount.json). These bounds cover the saved frames only.

The fixed hull, guided hardware and finite loads let a reviewer change inflow without changing the physical replay up to the first stop. Turning the water and ropes into deformable bodies, giving the cargo free motion and replacing the reduced wheels would change contacts and require new trials. The current evidence cannot certify all-object fidelity.

## 5. A model can play it · not checked

There were no two independent blind model players. Development was restricted to one assistant setting. The assistant already knew the solutions. The fixed G1 gait controller sees no task state. The 5 cm chart experiment above and [live camera example](online.json) establish scripted access to the interface. Neither counts as a new model session. There are no model scores, recordings or best-model films.

## 6. It is like the game · no

I used the [Xbox New Player Guide, page 14](https://news.xbox.com/en-us/wp-content/uploads/sites/2/2020/06/Sea_of_Thieves_Player_Guide-1.pdf#page=14) and [Xbox Wire](https://news.xbox.com/en-us/2018/03/16/sea-of-thieves-controls-feature-xbox-one-windows-10/) for bailing, patching and the risk of sinking. The [incident inventory](../RULES.md#kept-changed-left-out) is **from memory** for the rest. No timed source-game recording was measured. The comparison covers a damage-control incident within a voyage. The exercise starts and ends on its own, but does not reproduce a complete voyage or a named level.

Eight kept, five changed, three left out give (8 + 5/2) / 16 = 65.625% of that inventory. [Ten answers](../REVIEW.md) give 2/5 for the level and 4/5 for the pictures. Question 1 lacks a blind viewer. Questions 2, 5 and 8 remain negative because the incident has narrower scope, a local points scale and visible rigid water substitutes. The author knew the title. I did not ask a second assistant.

## 7. A person has looked at it · yes

On 2 January 2027 @Diffire confirmed watching all nine films through and looking at all the pictures, including the 20 stills and the shared texture maps in the [review gallery](https://rawcdn.githack.com/Diffire/Game2Sim/83a3c35620f50a52eb612c14aa9268f2a9d153c3/index.html). The author reported nothing requiring a change, confirmed checking the implementation and credits and agreed to publish under Apache-2.0 with the limitations above. The estimate is about two hours of human work across the three robots. Subsequent checks and links did not alter the level or the footage.
