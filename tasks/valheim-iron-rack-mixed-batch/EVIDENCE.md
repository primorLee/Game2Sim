# Evidence index · An iron cooking station

The table below links the ten review questions to the submitted evidence. [Rule coverage](RULES.md#kept-changed-left-out) and [controls](NOTES.md) document assumptions separately.

**Robots.** Hello Robot Stretch 3 (wheeled), Franka Emika Panda and UFACTORY xArm7 (fixed arms), all with two-finger grippers. Each ran [80 trials](results/trials.csv) including 16 extra wins. A win takes one loaded pull, one push, one press and 11 transfers. Stretch also drives.

**What works.** Two cuts need different cooking times. The choice of which one to watch can cost a serving. In [16 comparisons](results/pairs.json) the same recorded movements deliver five edible portions when charring is disabled and four with it enabled.

**What to improve first.** The five grates and bright serving inlays make this look like purpose-built equipment. A hanging arrangement would bring it closer to the source. Fire tongues repeat in [the active rack](evidence/cook.jpg). The external shape changes under pressure but does not shrink during cooking. A calibrated moisture and shrinkage model would improve the cook transition.

| Question | Evidence |
|---|---|
| 1. Recognizable? | An independent inspection of untitled pictures identified Valheim's five-place iron station with moderate confidence. The clues were five hooks, a timber hall, shields and the change from meat to coal. The cooking activity was clearer than the game. [Room](evidence/scene.jpg) · [Burn transition](../valheim-iron-rack-mixed-batch/NOTES.md#timing-and-causality). |
| 2. Complete activity? | A mixed batch starts cold, takes five raw portions through two waves and ends with all five outcomes on the platter. [Start](evidence/stock.jpg), [finish](evidence/finished.jpg), [entire run](https://raw.githubusercontent.com/ZSHYC/Game2Sim/b79c758a067041943b4cab4b73e98843b7da91db/movies/stretch-win/film.mp4). A built station and supplies are given. |
| 3. Main rules? | [Coverage](RULES.md#kept-changed-left-out) includes five places, a fire requirement, both species, four time limits, recovery of food and irreversible coal. |
| 4. Physical work? | [Lighting](policies/plans.py#L27), [tending](policies/plans.py#L68), [measured contact](env/detect.py#L176), [each grip](https://github.com/ZSHYC/Game2Sim/tree/b79c758a067041943b4cab4b73e98843b7da91db/movies/stretch-win/grips.jpg). The bellows, drawer, log and food move by contact. |
| 5. Counting? | Stretch delivers five at 161.3 s in [the win](https://raw.githubusercontent.com/ZSHYC/Game2Sim/b79c758a067041943b4cab4b73e98843b7da91db/movies/stretch-win/film.mp4). The first boar becomes coal at 64.65 s in [the loss](https://raw.githubusercontent.com/ZSHYC/Game2Sim/b79c758a067041943b4cab4b73e98843b7da91db/movies/stretch-lose/film.mp4), leaving four edible portions. Film times differ from simulation time. The [platter](env/rules.py#L121) counts current edible items. The 100-point meter is a separate benchmark. |
| 6. Materials? | [Stock](evidence/stock.jpg) shows marbled cuts, worked timber and iron bars with wear. [Asset inventory](ASSETS.md). |
| 7. Lighting? | [The hall](evidence/scene.jpg) has warm lamps, a cool window and shadows under the bench. [Samples](https://github.com/ZSHYC/Game2Sim/tree/b79c758a067041943b4cab4b73e98843b7da91db/movies/stretch-win/sheet.jpg) show the hand and the glowing grate together. Fire is an animated visual cue. |
| 8. Shapes? | [Five profiles](env/cuts.py) determine contact geometry and silhouettes, with different tapers, shoulders and lean. They remain compact. [Before, under load and released](NOTES.md#soft-bodies) show the deformation. |
| 9. Surroundings? | [Wide view](evidence/scene.jpg) includes stone flooring, supplies, furniture, a timber wall and a forest outside. |
| 10. Same camera scene? | [Inspection view](evidence/work.jpg) and [wrist](evidence/delivery.jpg) at the same tick. The [other grip](evidence/wrist.jpg) shows both fingers. [Live comparison](results/cameras.json) · [Decoded film audit](results/screen-win.json) · [Scoreboard readback](results/readback-win.json). The hand partly occludes the target beneath it. |

**Other faults checked.** [Layout scan](results/layouts.csv) covers 160 starts. Held food requires two-sided pad contact. No weld carries it. [Full-rack starts](results/stress.json) test simultaneous contact and coals. [Recordings](https://github.com/ZSHYC/Game2Sim/tree/b79c758a067041943b4cab4b73e98843b7da91db/recordings/stretch) include contacts, body poses, deforming vertices and controls. [Replay differences and earlier failures](NOTES.md#repeatability) are reported separately.

**Scope and limits.** Original timings were checked against [published references](RULES.md#not-found-or-sources-disagree). No client capture, trained policy, independent human review or physical robot run is claimed. The scripts have privileged state. Wrist RGB is available to an agent and does not drive the scripted plans.
