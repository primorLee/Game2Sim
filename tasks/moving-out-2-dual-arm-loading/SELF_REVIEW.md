# Bay 04 · AI self-review · 2 January 2027

**Level 3 of 5. Pictures 4 of 5. Close to an ordinary move, 63%** (8 kept, 3 changed, 4 missing). [Comparison](RULES.md#kept-changed-left-out). This is a self-assessment of one timed truck-loading job.

**Robots.** Two mobile Franka Pandas, two [KUKA LBR iiwa 14s](../moving-out-2-dual-arm-loading-iiwa14/) or two [Kinova Gen3s](../moving-out-2-dual-arm-loading-gen3/), each on a planar base with a Panda Hand. Each pair played all 72 rows including the eight extra wins.

**What works.** Both hands visibly support the cabinet and later push it along the deck. The three pairs reach the same outcome on the same layouts. The timed serial loss completes when only the clock is removed.

**What to improve first.** Carry objects out through room obstacles before reaching the dock to cover more of a move. Give the furniture and cartons less uniform grip fittings. Soften hard shadow edges in the shared renderer.

| Question | Answer | Evidence |
|---|---|---|
| 1. Recognizable from pictures? | No | A fresh assistant saw only the six task stills without the game title including [scene](media/scene.jpg) and [carry](media/carry.jpg). It guessed the series from joint transport, could not name a level and took Bay 04 to be a dock number. |
| 2. Complete game level? | No | The [start](media/scene.jpg) and [end](media/finish.jpg) cover the entire original loading job. A house exit and its obstacles are outside this adaptation. |
| 3. Essential work and endings? | Yes | [Rules](RULES.md#kept-changed-left-out) retain the manifest, shared truck and deadline. The [win](results/traces/win-6101-0.jsonl) and [loss](results/traces/lose-6101-0.jsonl) end on the fifth credit and the clock respectively. |
| 4. Physical work? | Yes | [Grip](media/close.jpg), [carry](media/carry.jpg) and [push](media/push.jpg). On the Panda trace the carry ends at 10.178 s, contact clears at 11.594 s and the separate push advances 251.7 mm by 18.160 s. No cargo welds or tool shortcuts. |
| 5. Same pass rule? | Yes | For the ordinary timed pass, the [win](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v2/win-panda.mp4) at 56.35 s of playback shows one star. The [loss](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v2/lose-panda.mp4) at 74 s shows zero and missing R2. The 0–100 progress scale is additional. Pro time and optional objectives are outside scope. |
| 6. Materials? | Yes | [Close](media/close.jpg) shows veneer, printed cartons and fasteners. [Scene](media/scene.jpg) shows worn floor, joints and markings. Some painted trim is plain. |
| 7. Lighting? | No | [Wrist views](media/onboard.jpg) and [close](media/close.jpg) show hard, stepped shadow edges in direct light. A softer shadow filter would help. |
| 8. Shapes? | Yes | [Close](media/close.jpg) shows distinct drawer pulls, label layouts, taped seams and finger pads. Identical rigid grip tabs are a conspicuous simplification. |
| 9. Complete place? | Yes | [Scene](media/scene.jpg) and [push](media/push.jpg) show a fitted dock, trailer, bumper rails, stacks, floor and walls. |
| 10. Same model view? | Yes | [Four views](media/onboard.jpg) show the cleats between the fingers. [Policy](env/tools.py) and [video](film.py) use the same textured scene and native renderer. The spectator camera is private. |

**Fault checks.** Reviewed 24 evenly spaced frames per film, additional samples at intervals of at most nine seconds and every grasp phase. Checked each model, seed variation, collision shapes, force traces, credit events, camera inputs, archive contents and source links. All five loads are rigid and visible. No soft loads or separate tools. [Failure controls](NOTES.md#failure-controls) include collisions and held cargo.

**Missing from the comparison.** No further required step identified for the scoped loading job. Other jobs, progression and network play were excluded.

**Not verified.** Exact in-game trigger thresholds, matching a named map, physical hardware, learned policies and independent reproduction on another compute host. The published results are simulation runs.
