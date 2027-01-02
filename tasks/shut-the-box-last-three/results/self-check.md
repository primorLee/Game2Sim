# Evidence for a solo round of Shut the Box

The same game runs separately on the Panda, UR5e and iiwa 14. Commands below start in the repository root with the dependencies and robot assets installed, unless otherwise stated. [Recordings, pictures, videos and checksums](https://github.com/Undefinedx-Zhang/Game2Sim/tree/03d384a38d93af362a3582e7709fa12a54feb653) are in a separate branch.

## 1. Everything is there

**Yes.** The tests used upstream rules at `85b98c5` in a separate local checkout. This submission contains only the three task directories. The earlier submission at `42bb055` lacked the current form, two model trials, elapsed time in the observation and adequate background contact. The revision replaces the inaccessible rules PDF, uses a rigid instruction plaque and a hardwood deck, and removes the loose stationery and drink. Item 4 describes two further repairs. The checks below use the resulting trial tables at `11171c6`.

| Requirement from CONTRIBUTING.md | Evidence |
|---|---|
| Level | A full round starts with nine open numbers. It ends with an empty rack or the first impossible roll. See [the comparison](../RULES.md#kept-changed-left-out) and `env/rules.py:29–88`. |
| Length | Each of 96 controlled wins has 8 confirmed sets. I counted 8 presses, 9 flips and 8 pulls in each trace, for example [Panda 100](traces/win-100-0.jsonl). |
| Seeds | Each `task.json` declares 100–115. Each CSV also contains 16 extra winning trials on 200–215. |
| Three robots | The folders `shut-the-box-last-three`, `-ur5e` and `-iiwa` have 80 rows each. Each arm runs alone with the same rule and dice schedule. |
| Existing models | `env/robot.py:9–17,80–91` and the three ASSETS files identify the Franka Emika Panda (7 arm + 2 finger joints), Universal Robots UR5e (6 + 2) and KUKA LBR iiwa 14 R820 with Wonik Allegro (7 + 16). |
| Objects | Nine 35 g hinged tiles, a 40 g spring key and an 81 g drawbar. See the compiled inventory in item 4 for the fixtures and room. |
| Scene | [Room and table](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/panda/scene.jpg) and [board](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/panda/detail.jpg). The early [proposal](https://github.com/primorLee/Game2Sim/issues/101) predates this design. The first corner was not posted separately during development. |
| Pictures | 30 decoded JPEGs, ten per robot. `env/views.py:5–33` and `render_trial.py:115–217` use the same MuJoCo renderer. Pillow draws the score panel. |
| Movies | Six silent files at 1600 × 900, 20 fps and 1×. Panda win/loss, UR5e win and iiwa win contain 1,512, 1,252, 1,470 and 1,683 frames. Each movie contains one frame per state and a 40-frame final hold. See item 5 for the two model runs. |
| Recordings | Read 293 NPZs with `allow_pickle=False`. Per arm there are 32 wins, loss 100 and one run for each supplemental seed 300–363. Two additional files hold model trials. Checked finite floating-point data, final penalties and the offsets into the contact pairs. The [file layout](https://github.com/Undefinedx-Zhang/Game2Sim/tree/03d384a38d93af362a3582e7709fa12a54feb653#replay) names the fields. |
| Model interface | `env/trial.py:93–106` returns numeric observations including score and elapsed seconds, plus optional RGB. Camera-enabled win 100 reproduced the same event log with 16 image pairs per arm. See the [interface](../README.md#environment) and item 5. |
| Self-check | This report covers items 1–7. The PR links each group's evidence and reports the author's response. |
| Different hands | The parallel grippers and Allegro use different contact shapes. Allegro tracks a single pointing posture. This is a test of cross-hand transfer with a fixed finger controller. |

Run `python skills/game2sim/scripts/check_task.py tasks/<folder> --strict` per task. Each passes 17 tests. To verify the archive, run `sha256sum -c SHA256SUMS` in its root.

## 2. The trials repeat

**Yes.** A separate checkout of `shut-the-box-last-three`, refreshed to `11171c6` after both repairs, reproduced **240/240** trials and **24/24** separate repeats. All three tables identify `4f8b21c`. After moving the task changes to a branch without upstream workflow updates, all 240 freshly generated state archives matched the checked version byte for byte. I used a new Python 3.12.16 virtual environment and the README requirements, identical across the three tasks. The configured package mirror failed TLS, so I used public PyPI. Each `fetch_models.py` downloaded its models into an empty directory at Menagerie revision `75baad4`.

```bash
git clone --no-local --single-branch --branch shut-the-box-last-three Game2Sim replay-clean
cd replay-clean
git checkout --detach 11171c6
python3.12 -m venv ../replay-env
source ../replay-env/bin/activate
python -m pip install --index-url https://pypi.org/simple -r tasks/shut-the-box-last-three/env/requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
unset MUJOCO_GL
tasks=(tasks/shut-the-box-last-three{,-ur5e,-iiwa})
runner=skills/game2sim/scripts/run_trials.py
for d in "${tasks[@]}"; do (cd "$d" && python fetch_models.py) & done
wait
for d in "${tasks[@]}"; do
  for i in {1..6}; do python "$runner" "$d" --replay --part "$i/6" & done
done
wait
for d in "${tasks[@]}"; do
  for s in 100 106; do python "$runner" "$d" --replay --seeds "$s" & done
done
wait
```

I ran the 18 parts in parallel and then used six separate single-seed calls. Every condition and seed matched exactly once per pass. The runner compared starts, endings, times, both scores, prohibited actions and all 12,912 event lines in the 240 saved traces (`skills/game2sim/scripts/run_trials.py` lines 41, 115–128 and 222–235). Each arm had 48 `shut` endings (32 wins and 16 rule-off runs, penalty 0, score 45), 16 `no_move` (9, 36) and 16 `wrong_sum` (18, 27). No timeouts.

I measured `reset(model(direction(seed)), seed).body("tile8").xpos[1]` at time zero and checked lines 3–14 of each `results/traces/win-<seed>-0.jsonl`. All three arms gave the same measurements.

| Seed | Tile 1 y (mm) | Tile 8 y (mm) | First two rolls | First two tiles closed |
|---|---:|---:|---|---|
| 100 | −224 | +168 | 3+3, 2+1 | 6, 3 |
| 102 | −224 | +168 | 4+4, 5+2 | 8, 7 |
| 106 | +224 | −168 | 4+4, 1+2 | 8, 3 |

Seeds 102 and 106 both require tile 8 first, and the required reach targets are 336 mm apart. Tiles 1 and 9 move 448 mm between orientations (`env/scene.py` lines 80–88 and `env/control.py` lines 81–87).

## 3. No points without the work

**Yes.** All three robots passed all three comparisons and 17 tests each at `11171c6`. On seed 100 each arm faced 28 attempts under the normal rules and two trials with one rule disabled. All 84 normal-rule attempts earned points only for confirmed legal sets.

```bash
for d in tasks/shut-the-box-last-three{,-ur5e,-iiwa}; do
  python skills/game2sim/scripts/check_task.py "$d"
done
python tasks/shut-the-box-last-three/results/self-check/workcheck.py
```

The [checker](self-check/workcheck.py) runs `python skills/game2sim/scripts/run_trials.py "$copy" --try "$plan" --seeds 100` in disposable task copies. For individual stroke tests it alters only motor commands in the temporary plans. It checks each recording's events, penalties and final hinge angles (lines 92–127).

**Scoring.** The penalty starts at 45. Only `close` removes open numbers, after a nonempty, distinct, open set matches the active total. The benchmark earns their sum once. Nothing deducts points. An empty rack after a legal closure gives `shut` (`env/rules.py:29–52,71–88`, `env/trial.py:121–148,162–169`). The player sees open numbers, dice, time and both scores (`env/trial.py:95–106`, `render_trial.py:60–78`).

**Physical checks.** Every 2 ms, finger contact must accompany key travel over 5 mm or bar travel over 26 mm for ten consecutive samples. A tile needs eight contact samples above 1.12 rad with contact above 1.57 rad on or after the eighth. All strokes require 35 consecutive released, settled samples. The rack check measures every hinge's angle and speed (`env/detect.py:16–87`, `env/trial.py:66–91,109–148`). There is no loose tool or carried object. Tests cover contact, dwell, settling, omitted motions and rule finality (`tests/test_detect.py:7–55`, `tests/test_reset.py:50–66`, `tests/test_rules.py:18–65`).

| Seed 100 attempts on each arm | End and retained benchmark points |
|---|---|
| Stand still, wait after rolling, wait after closing 6 | `watchdog` at 120 s with 0, 0, 6 (`env/layout.py:6–7`, `env/trial.py:75–76,149–155`) |
| Press again before resolving 6 | `unrequested_roll`, 0 |
| Bank before rolling, bank 5 or 7 against 6, flip all nine and pull | `wrong_sum`, 0 even with all hinges down |
| Empty selection, 10, duplicate 3, reuse 6 after closing it | `not_open`, 0, 0, 0, 6 |
| Omit press, press 70 mm beside key, hold key down | `missed_press`, 0 |
| Omit flip or flip 5 instead of 6 | `missed_flip`, 0 |
| Flip 6 and an unrequested 5 | `rack_disturbed`, 0 |
| Pull 80 mm too high or hold bar drawn | `missed_pull`, 0 |
| Omit each of the eight pulls in turn after the correct flips | `missed_pull`, 0, 6, 9, 17, 24, 27, 36, 40. See `results/traces/win-100-0.jsonl:7–58` for the eight confirmed sets. |

**Controls.** Per arm on seeds 100–115, `win` completed 16/16 at 45. The losing plan pressed again after closing 4 and 5. No subset of the remaining 9 matched, giving `no_move` in 16/16 at 36. With `stop_on_miss` off the same plan skipped two misses and finished 16/16 at 45 (`env/rules.py:55–69`, `results/traces/lose-100-0.jsonl:40–48`, `lose_rule_off-100-0.jsonl:44–60`). The shortcut physically flipped 4, 5 and 9 and pulled, giving `wrong_sum` in 16/16 at 27 (`shortcut-100-0.jsonl:39–45`). On seed 100, `--try shortcut --off exact_sum` reached 45. Opening with 1 and 5 then exhausting the nine rolls via `--try exhaust --off stop_on_miss` stopped at 37 with `rolls_exhausted` (`env/trial.py:114–120`).

## 4. The things are real

**Yes, after two repairs.** I inventoried 19 groups from the three sets of scene, detail, action, press, flip, pull, final, player, preview and wrist pictures, then checked the compiled shapes, including hidden ones. At `0dd4d46` the UR5e base had no collider of its own and the Allegro fingertip visibly entered tile 5 by about 4 mm. At `4f8b21c` both base meshes have contact and the iiwa tiles have stiffer contact (`env/scene.py:109–115` in UR5e, `:100–106` in iiwa). Only the overlapping base/shoulder bearing pair is excluded by the new change.

```bash
for d in tasks/shut-the-box-last-three{,-ur5e,-iiwa}; do
  grep -nHE 'qpos|qvel|mocap|eq_active|applied|gravcomp|mj_step|ctrl|setState|xpos|xmat' "$d"/{env,policies}/*.py
  python skills/game2sim/scripts/run_trials.py "$d" --replay --only win --seeds 100
  python tasks/shut-the-box-last-three/results/self-check/objects.py "$d"
done
```

[objects.py](self-check/objects.py) prints every geom by name or ID, body, material, visibility, contact masks, type, size, mass, surface friction, joint range, friction loss, damping and stiffness. It checks finger mask compatibility and compares six outer bounds per body, including mesh vertices. These directional measurements cannot establish pointwise accuracy across curved housings. The stock arm colliders span adjacent joint housings to avoid gaps. I retained those approximations for compatibility with the source robot models and checked the working fingers separately. Totals count all 18 possible display pips. The three visibility and contact columns partition each total.

| Seed 100 | Geoms | Visible + contact | Visible only | Contact only | Steps at 2 ms | Samples matched | Peak key / bar mm |
|---|---:|---:|---:|---:|---:|---:|---:|
| Panda | 408 | 188 | 193 | 27 | 36,750 | 1,472 | 9.24 / 57.37 |
| UR5e | 378 | 190 | 162 | 26 | 35,700 | 1,430 | 9.13 / 57.24 |
| iiwa | 430 | 188 | 171 | 71 | 41,025 | 1,643 | 9.96 / 50.70 |

**Inventory.** Counts apply per scene unless a robot is named. References are in `env/` or the robot XMLs under `downloads/`. A fixed part needs no mass or motion. The shape column gives the contact surface or the offset of its decoration. Flat marks belong to the underlying solid. The 4 hidden rail boxes account for all hidden scene colliders outside the robots.

| Object and count | Physical model | Touch | Shape | Weight | Softness | Forces only | Gives way | Source |
|---|---|---|---|---|---|---|---|---|
| Floor, 1 | wood slab | yes | same box | fixed | rigid | fixed | fixed | decor.py:293 |
| Rear wall, 13 panels and 13 uprights | panelled wood | yes | same boxes | fixed | rigid | fixed | fixed | decor.py:282–285 |
| Side walls, 2, and trim | wood and brass rails | yes | same boxes | fixed | rigid | fixed | fixed | decor.py:286–292 |
| Desktop, 1, and 8 seams | oak slab | yes | box, seams 0.19 mm | fixed | rigid | fixed | fixed | scene.py:24–26, decor.py:298–299 |
| Legs, 4 | separate supports | yes | same boxes, open underneath | fixed | rigid | fixed | fixed | decor.py:294–296 |
| Deck, 1, and markings | lacquered board | yes | same box, tracks within 1.7 mm | fixed | rigid | fixed | fixed | scene.py:21–23, decor.py:103–108,170–187 |
| Rails, 4, including bottom edging | wood rim | yes | matching hidden boxes, caps 1 mm | fixed | rigid | fixed | fixed | decor.py:190–218 |
| Corner plates, 4, and 2 front fittings | fixed rail trim | yes | backed by rails, up to 7 mm relief | fixed | rigid | fixed | fixed | decor.py:219–231 |
| Hinge supports and pins, 10 pairs | metal pivots | yes | same boxes and cylinders | fixed | rigid | fixed | fixed | decor.py:159–169 |
| Numbered tiles, 9 | 70 × 42 × 12 mm wood, two faces | yes | box, print 0.2 mm | yes, 35 g each | rigid | yes | 0.79 to π rad | scene.py:80–105, decor.py:155–158 |
| Key surround, 1 | annulus of 96 blocks | yes | same blocks, open center | fixed | rigid | fixed | fixed | decor.py:239–259 |
| Roll key, 1 | spring plunger | yes | cylinder, dots 0.8 mm | yes, 40 g | rigid cap | yes | 11 mm to deck | scene.py:27–47, decor.py:260–265 |
| Confirm bar, 1, with 2 posts | metal core and sleeved handle | yes | capsule and cylinders, 0.3 mm sleeve, foot rims 3 mm | yes, 81 g total | rigid | yes | 60 mm slide | scene.py:48–79, decor.py:173–175,232–236 |
| Dice readout, 2 windows | electronic display | yes | 5 solid plates, pips 0.35 mm | fixed | rigid | fixed | fixed | decor.py:266–280 |
| Die emblem, 1 | inset ornament | yes | cylinders and box, pips 0.5 mm | fixed | rigid | fixed | fixed | decor.py:300–316 |
| Rules plaque, 1, with 4 screws | screwed-down tablet | yes | 3 boxes and 4 cylinders, slots 0.15 mm | fixed | rigid | fixed | fixed | decor.py:317–326 |
| Base and arm, 1 per robot | mounted industrial arm | yes | stock meshes or rounded proxies | yes, source inertias | rigid | servos | 7 / 6 / 7 axes | robot.py:9–17,56–91, panda.xml:119–209, ur5e.xml:63–116, iiwa14.xml:55–145 |
| Panda gripper, 1 on Panda or UR5e | palm and 2 linked jaws | yes | mesh and pads, finger bounds within 0.1 mm | yes, 760 g | rigid links | servo | coupled slides | panda.xml:209–241,253–261 |
| Allegro, 1 on iiwa | palm and 4 digits | yes | boxes and capsules, working tip extends 2.3 mm | yes, about 645 g | rigid links | servos | 16 joints | right_hand.xml:8–76,127–232, robot.py:58–69 |

**Weight and travel.** For the custom pieces I used size and material estimates. At assumed densities of 0.7 g/cm³ for wood, 1.2 for plastic and 2.7 for a light alloy, the tile, key and bar volumes imply roughly 25, 33 and 72 g respectively. Each compiled mass falls within a factor of three. These are estimates without a weighed prototype. The robot assemblies including hands weigh 17.45, 21.75 and 31.25 kg in MuJoCo. No loose object requires a drop test.

On a separate parked copy, 5.3 N down on the key and 2.2 N along the bar for 1 s gave 11.238 and 60.054 mm. The deck stops the key at 11 mm plus contact compliance, before its 12 mm joint limit. One second after release they rested at 0.872 and 0.000 mm. Spring rates are 450 and 35 N/m, damping 6 and 2.8 N·s/m. All eleven joints have zero friction loss. The nine hinges have 0.0012 N·m·s/rad damping, 14 mm between tiles and no spring. All finished within 0.00033 rad of π.

**Motion and playback.** Only reset places the robot and tiles (`trial.py:23–38`). IK writes a scratch state (`control.py:21–45`). The running controller updates bounded actuator targets (`control.py:48–94`), then MuJoCo steps (`trial.py:66–74`). The Panda equality links its two jaws. No prop is attached. Sensors and recorder only read state (`detect.py:73–87`, `record.py:15–32`). Plans issue discrete commands (`policies/plans.py:6–33`). I found no live pose, velocity, applied force, mocap, gravity compensation or attachment override.

I inspected the Panda win frame by frame in 10 × 10 sheets at 20 fps, using `ffmpeg -i win-100.mp4 -vf 'crop=1280:720:0:90,scale=128:72,tile=10x10' frames-%02d.jpg`. I also checked the other wins in sampled sheets and compared every array from fresh runs against `recordings/win-100.npz` on all three arms. The first key press at about 1 s, first flip around 4–5 s, bar pull around 7 s and final rack at 73.5 s in the Panda movie show the progression. No visible jump, unsupported motion or sinking occurred. Across 113,475 steps the only external robot contacts were fingers against the key, each numbered tile and the bar. The largest step was below 0.87 mm for either slider and 0.029 rad for a tile. Maximum solver overlap with a prop was 0.78, 0.74 and 1.50 mm respectively, with up to 2.59 mm between the parallel fingers themselves. At the iiwa's deepest tile contact (76.778 s) the solver overlap fell from the old peak of 6.24 mm to 1.22 mm. The visible fingertip vertices cleared the box by at least 0.61 mm at that instant.

**Form comparison.** MuJoCo 3.4.0 draws both camera views. Only playback restores saved poses and adds the score panel and 40-frame hold (`render_trial.py:177–217`). Display pips change opacity in the same camera code for play and film (`views.py:5–33`). The overlay and lighting are not physical props. No cloth, paper, plants, liquid or other deformable scene objects appeared. The green board is a hard surface and the instructions are on a rigid plaque.

## 5. A model can play it

**Both models won on all three robots.** On seeds 100 and 105, [Qwen3-VL-4B-Instruct, reply 1](models/vl3_round1.py) and [Qwen2.5-VL-3B-Instruct, reply 5](models/vl25_round5.py) each confirmed 8/8 sets for 45/45 points on Panda, UR5e and iiwa. These 12 wins cover two fixed roll sequences.

I verified the [model revisions and procedure](models/README.md), all four weight files against their saved SHA-256 hashes, and the six input images against the archived player and wrist views. Separate offline sessions started with those images and the [player brief](models/brief.txt). Neither received reference plans, results, seeds or future rolls. The scripts used numeric observations during play. All four distinct programs matched the generated Python. None set poses, time or points.

Each temporary wrapper passed `obs` to `player` in `policies/plans.py`. The command was `python skills/game2sim/scripts/run_trials.py "$copy" --try "$model" --seeds "$seed"` with `vl3` or `vl25`. The restored plans match the originals. I checked [all 18 runs](models/scores.csv) against recorded events and penalties (see [trial driver, lines 95–148](../env/trial.py#L95-L148)).

On seed 100, [Qwen2.5 reply 1](models/vl25_round1.py#L16-L25) omitted the full set and crashed after seven sets on each arm, with 40 points banked and a runner score of zero. Replies 2 and 3 repeated the same code byte for byte, so there were no extra runs. [Reply 4](models/vl25_round4.py#L19-L33) requested another roll at 6 points. [Feedback](models/feedback.txt) for reply 5 specified how to enumerate all subset sizes.

I checked both best trials against the full state files and decoded the films. Each starts at zero points and ends at 45 with all nine tiles down. The films hold the final state for 40 frames ([renderer](../render_trial.py#L205-L215)).

| Archive pair | Robot and seed | Simulation time | States | Video frames |
|---|---|---:|---:|---:|
| `models/vl3-105.{mp4,npz}` | iiwa 105 | 80.84 s | 1,618 | 1,658 |
| `models/vl25-100.{mp4,npz}` | UR5e 100 | 71.40 s | 1,430 | 1,470 |

[Qwen3-VL on iiwa](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/models/vl3-105.mp4) · [state](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/models/vl3-105.npz) · [Qwen2.5-VL on UR5e](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/models/vl25-100.mp4) · [state](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/models/vl25-100.npz)

## 6. It is like the game

**Yes. Level 5 of 5, pictures 4 of 5, 82% close to the game (from memory).** The comparison is one complete solo round. I checked the [Yorimichi settings](https://yorimichi-games.com/en/shut-the-box/) and [printed rules](https://www.flexcut.com/assets/Shut-the-box-rules.pdf). I did not have a film of a complete round under that exact configuration. The [14-line list](../RULES.md#kept-changed-left-out) counts 10 kept, 3 changed and 1 omitted. That gives (10 + 3 × 0.5) / 14. The score is a self-assessment.

| Question | Finding |
|---|---|
| 1. Recognizable? | Yes. A new observer saw five unnamed pictures without a title overlay and identified nine-tile Shut the Box from the hinged row, matching slots and a 3 + 3 beside the folded 6. The observer recognized the press and tip but was unsure of the slider contact. |
| 2. Complete? | Yes. A whole round has no separate levels. The [win](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/panda/win-100.mp4) goes from 45 penalty to 0 at 73.50 s. The [loss](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/panda/lose-100.mp4) stops when a 4 cannot be played at 60.52 s. |
| 3. Essential features? | Yes. Both terminal conditions remain. The paired schedules isolate the same choice at 49.19 s. The game hints are omitted, and dice, selection and confirmation have changed. |
| 4. Physical work? | Yes. The robot presses, rotates the selected hinges and draws and releases the bar. The first scored set completes at 8.91 s. The [side view](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/panda/pull.jpg) shows the contact obscured in the overhead view. |
| 5. Scoring? | Yes. The legal alternatives both take the penalty from 18 to 9. The right panel shows both the open sum and its complement. The loss keeps 9 penalty and 36 points. |
| 6. Materials? | Yes. The [close-up](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/iiwa/detail.jpg) shows the wood grain, inlaid numbers, rails and metal. The green finish can read as felt, though the modeled deck is rigid. |
| 7. Lighting? | No. The shadows on the board have hard, sometimes jagged edges. |
| 8. Shapes? | Yes. Rounded controls, hinge pins, tile thickness and 14 mm gaps are visible. The dice are a flat two-face display. Foreshortening can make the fixed iiwa mount hard to see. |
| 9. Finished setting? | Yes. [The wide view](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/iiwa/scene.jpg) shows the board, work surface, walls and floor. |
| 10. Same model view? | Yes. [Player](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/panda/player.jpg) and [wrist](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/panda/wrist.jpg) images come from the same cameras and geometry as the film. The player sees the row before the finger reaches it. |

## 7. A person has looked at it

**Yes.** Dongjie Zhang (`~Dongjie_Zhang5`) reported watching all six videos and viewing all thirty pictures, with no visual or gameplay issue requiring a change. After the contact repairs, he reviewed the two replacement iiwa videos and five changed pictures (action, side flip, side pull, scored preview and final rack) and reported no problems. No further changes were requested.
