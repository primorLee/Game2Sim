# V8.1 review · three carriers

[Body registration and hand motion](self-check/body.md) includes the source model comparisons, attachment changes and contact measurements.

This review covers the G1, GR-1 and G2 folders. It combines development checks with independent replays and a blind visual check. The authoring assistant did several items in parallel. It was not a fresh independent reviewer for all seven items. A local checker pass does not mean the submission is ready.

## 1 · Package · yes

| Requirement | Evidence or missing piece |
|---|---|
| Level | [Order comparison](../RULES.md). The open proposal described five deliveries. This is one six-case order and needs confirmation. |
| Length | Each successful trace has six ordered receipts. Loaded locomotion, hand pushing and switch pressing give three action types. The ladder and gate count once together. |
| Seeds and robots | Each task.json has seeds 0–15. All three results/trials.csv files contain 64 rows each. See the three ASSETS.md manifests for model sources and adapters. |
| Objects and scene | Item 4 identifies unresolved contact and mass questions. |
| Pictures | [Overview](self-check/overview.jpg), [detail](self-check/detail.jpg), [work](self-check/working.jpg), [intake](self-check/onboard.jpg). Isaac Sim 4.5 RTX on a 4090 provided all scene pixels. |
| Films | Seed 0 win and loss per carrier, two model films and two comparison films. FFmpeg decoded all ten. Eight full trials are 1280 × 720 at 20 fps with a sampled onboard inset and HUD. |
| Recordings | Full local pose logs include 16 wins per carrier, the losses and two model examples. The [release](https://github.com/liu-ming-hua/Game2Sim/releases/tag/ridge-v8.1) holds 12 ZIPs for the 48 complete winning logs, two model logs and nine films. The body comparison with a separate local hand assembly stays local. |
| Access | See item 5 and the API in each README. All three strict checks passed 25 tests each with the RGB-D queue. The public release returned all 24 assets anonymously. The first G1 ZIP passed a full checksum comparison and seed 0 contained 2,395 states ending in order_complete. |

## 2 · Repeatability · yes on this host

PR code 000e6ef, trial tables 44cb74a. The development clone used identical simulation code with a fresh Python 3.12 environment and a fresh asset fetch. The PR branch contains only the three task folders. The local merge with upstream 85b98c5 also reproduced all 192 rows with its latest Skill. In this CPU check 23 tests ran per carrier and two RTX-only tests were skipped per carrier. The prior RTX-enabled run on identical code exercised all 25. CPU replays in 32 shards per robot matched 192/192. compare_replay.py also matched all 192 event streams from the new gzip logs. Separate calls for seeds 2 and 9 matched another 24/24. On each robot the 16 additional layouts in results/extra.csv produced 16 wins, 16 interceptions and 16 rejected shortcuts. Disabling authorization also restored all 16 original shortcuts. These extra trials are separate from the 192 official ones.

| Seed | First crest x in m | First left rise in m | Patrol clear lane | Ladder y in m |
|---|---|---|---|---|
| 0 | 5.096 | 0.365 | right | 1.037 |
| 2 | 5.128 | 0.090 | right | −1.251 |
| 9 | 4.990 | 0.392 | left | 1.236 |

## 3 · Credit · yes for the attempts below

Each robot passed all three plan checks. Every idle run scored zero. See [attempts](self-check/attempts.py) and [G1](self-check/g1-tries.csv), [GR-1](self-check/gr1-tries.csv), [G2](self-check/g2-tries.csv). The six extra functions were added to temporary copies of policies/plans.py for separate seed 0 runs with the official --try flag. No score was credited for a missing delivery.

| Event and measurement | Probe and observed result |
|---|---|
| Lift requires sustained pad support and alignment, dispatch.py 29–94. No score. | A single hand misses. Open fingers also fail in test_reset.py. |
| Gate and ladder require hand contact, hinge displacement and deck contact for crossing, sim.py 210–252. | Withholding the push earns no points. Wrong bank or omitted deployment ends in river_bypass. |
| Pursuit uses measured separation and speed, encounters.py 114–180. | Always choosing center ends in interception. A timely side step rescued G1 and GR-1 on seed 0. G2 lost. |
| Tilt, trail boundary, lock, broken restraint and timeout can end a run, sim.py 142–166 and 350–368, rules.py 47–52. | Qwen's second trial ended by timeout on both bipeds and by a fall on G2. The overload fuse was not separately triggered. |
| Authorization uses contact and switch travel. Release requires docking, sim.py 260–284. | Pressing and collecting at spawn did nothing. The terminal shortcut scored zero. |
| Shell wear, impacts, acceleration and landing reduce condition. Settlement and position decide each unique receipt, sim.py 286–320, rules.py 53 onward. The benchmark averages delivered health over six slots, sim.py 738 onward. | Repeated confirmation plus early drops yielded only two qualifying cases on each robot. Six releases and extra calls could not earn completion. Likes were 71, 76 and 84 for G1, GR-1 and G2. |
| Completion needs all six and the second physical press. | Omitting the link leaves the six earned receipts and ends offline. |

## 4 · Physical inventory · no

Run [inventory.py](self-check/inventory.py) with the task directory on PYTHONPATH. The compiled view models contain [1094](self-check/g1.csv), [1095](self-check/gr1.csv) and [1091](self-check/g2.csv) MuJoCo geoms. Visibility is the export flag before occlusion. Contact is the type/affinity mask. Body mass repeats per shape. Procedural outdoor details are listed separately. Y means supported by the implementation, N a known gap, ? unverified and – inapplicable. The columns follow the six questions of the Skill.

| Kind and source in env/ | touch | fit | mass | softness | force | travel |
|---|---|---|---|---|---|---|
| Robot links and dexterous hands, porter.py 26–310 | N | ? | ? | N | Y | ? |
| Soles and wheel proxies, porter.py 340–411 | Y | N | ? | N | Y | Y |
| Rack, carriage and cable detail, porter.py 412–516, look.py 223 | N | N | ? | N | N | Y |
| Six rigid cases and surface trims, porter.py 472, look.py 40 | Y | ? | Y | ? | N | Y |
| Retracting table, porter.py 519, look.py 35 | Y | Y | ? | – | Y | Y |
| Hinged barrier and stripes, scene.py 145 | Y | ? | ? | – | Y | Y |
| Ladder and rungs, encounters.py 7 | Y | Y | ? | – | Y | Y |
| Patrol and sound tracker, encounters.py 52 | Y | Y | ? | – | Y | N |
| Slopes, paving and stepping rocks, scene.py 70 | Y | Y | – | – | – | – |
| Near-bank basalt, rocks.py 8 | Y | Y | – | – | – | – |
| Watchtower, station shells and fixed fittings, look.py 203, 282, 347 | Y | ? | – | – | – | – |
| Warning markings and lights, scene.py 97, 177 | N | ? | – | – | – | – |
| Conveyor, scene.py 187 | Y | ? | ? | N | Y | Y |
| Spring switch, scene.py 217 | Y | ? | ? | – | Y | ? |
| Trees, grass and shoreline detail, valley.py | N | N | – | N | – | – |
| Water and rain, valley.py and export.py | N | N | – | N | – | – |

The 1.8 kg payload is 36% of 5 kg. No mass or submillimeter accuracy claim is made for the entire robot. The rack weld activates only after a measured lift and can release on overload. Five cases start restrained. A powered winch and slider transport them. No case is welded to a finger. The trackers are constrained to a horizontal plane. Belts, webbing and wires have no deformable dynamics. Rain drives a numerical shell rule. Vegetation and water remain visual. A ground plane below the course catches falls.

The direct state writes in porter.py 562–576 and walk.py 26 initialize the pose. walk.py 76 applies bounded roll and pitch moments to bipeds. dispatch.py 93 and sim.py 284, 360, 679 change rack restraints. look.py 467 updates an independent display copy. The remaining motion commands set controls. [Motion check](self-check/motion.py) read 2395, 2529 and 2351 recorded samples, at most 50 ms apart. Peak consecutive case translations were 120, 111 and 95 mm. The largest body movement was a G1 ankle moving 313 mm during escape. This deserves visual review. Samples and selected frames cannot rule out all clipping between frames.

## 5 · Model play · yes

V8.1 reruns the existing scripts without new inference. In V8 two local text models received the [player brief](self-check/player.md) in independent directories with camera files, without reference plans or results. They consumed the text and numeric map only. Invalid drafts were rejected before play. Feedback explained the call order, safety checks and failed runs. Only executed scripts are retained. We used the official --try attempt on temporary task copies. Per-case Likes, qualified cases and network completion are in each results/models/rounds.csv.

| Script | G1 | GR-1 | G2 |
|---|---|---|---|
| Qwen3-8B q1 | 0, API error | 0, API error | 0, API error |
| Qwen3-8B q2 | 0, timeout | 0, timeout | 0, fall |
| DeepSeek-R1-Distill-Qwen-7B d1 | 6, connected | 0, intercepted | 0, unconfirmed |

The first Qwen policy called dock after a failed crossing. The second checked termination. All its results tied at zero, so the shorter G2 fall illustrates the failure. DeepSeek scored 93.014 on G1. Its G2 run regressed from a completed V8 run to an unconfirmed transfer with zero credit. [DeepSeek G1 film](https://github.com/liu-ming-hua/Game2Sim/releases/download/ridge-v8.1/g1-deepseek-0.mp4) and [record](https://github.com/liu-ming-hua/Game2Sim/releases/download/ridge-v8.1/g1-deepseek-0.jsonl.gz). [Qwen G2 film](https://github.com/liu-ming-hua/Game2Sim/releases/download/ridge-v8.1/g2-qwen-0.mp4) and [record](https://github.com/liu-ming-hua/Game2Sim/releases/download/ridge-v8.1/g2-qwen-0.jsonl.gz). A follow-up DeepSeek generation returned no complete function. No independent visual navigation was demonstrated.

## 6 · Resemblance · not checked against footage

A new reviewer saw fourteen unlabeled frames. It recognized Death Stranding from the tall cargo, rack and river crossing, but could not identify the order. The small 5 at the terminal did not resolve it. The reviewer called out the upright posture and rigid arms under load. [Comparison](../RULES.md) from memory and written guides, without a frame-by-frame game reference, gives 5 kept, 7 changed and 1 missing. That is 8.5/13 or 65.4% under the Skill convention, not measured visual similarity.

| Question | Answer | Evidence |
|---|---|---|
| 1 Recognition | No | Game recognized, order uncertain. |
| 2 Complete | Yes for one delivery round | From accepted shipment to receipt and link. Acceptance menus excluded. |
| 3 Outcomes | No | Theft and recovery absent. |
| 4 Physical work | Yes | Measured hand support, locomotion, hinge contacts and switch travel. Transfer is powered. |
| 5 Scoring | No | Damage and quantities are visible. Likes and failure conditions are adapted. |
| 6 Materials | Yes | Rock, gravel, trees, ground and structures have different surface detail. |
| 7 Lighting | No | Exterior shadows are visible but the rainy ground still looks dry. |
| 8 Shapes | No | Poses remain upright under load and the dark tracker limbs look disconnected. |
| 9 Surroundings | Yes | Stations, wooded valley, cliffs and river fill the approach. |
| 10 Camera | Yes | The intake shows the fingers and case. RTX draws both views. |

Conservative count for the delivery round is 2/5 for level and 3/5 for pictures. The scope change is unconfirmed.

## 7 · Human review · yes

Minghua Liu reported a disconnected Fourier head and arms, incorrect G1 colors and insufficient finger motion. After the changes in [the body and grasp check](self-check/body.md), Minghua accepted the revised appearance. On 2 January 2027 Minghua confirmed having finished the V8.1 films and stills and requested no further changes.
