# Temple Gate · Self-check for three robot teams

Scope is the three task folders at `6414a7c`, including the rules merged from `85b98c5`. All trial results concern simulation. Here `<evidence>` denotes this folder's `self-check/` directory. Each team uses two copies of one arm model. “iiwa” includes the Allegro Hand. [Official steps](../../../skills/game2sim/references/self-check.md) and [object criteria](../../../skills/game2sim/references/objects.md) apply.

| Item | Finding | Evidence |
|---|---|---|
| 1 | **Not checked** for the live form. The file inventory, public media checks and folder checks passed. | [Point by point](self-check/inventory.md) · [66 URL checks](self-check/urls.csv) |
| 2 | **Yes for the sample.** All 42 replays matched, including the full event payloads. | [42 comparisons](self-check/replays.csv) · [Starting layouts](self-check/layouts.csv) |
| 3 | **Yes.** All 27 adversarial runs and three stationary trials respected the scoring conditions. | [Scoring, loss and end conditions](self-check/scoring.md) |
| 4 | **No.** Visible gaps have solid contact, some visible fixtures lack contact and flexible parts are rigid. | [40 kinds of things](self-check/objects.md) · [Motion and state writes](self-check/writes.md) |

## 1. Everything is there

The [inventory](self-check/inventory.md) maps every point in “What a task needs” to the task files and provides the pre-check form evidence, including the twelve picture links. I used the supplied merge and compared its rules locally. I did not contact the code host, edit the live form or verify author IDs and historical issue posts. A passing folder check does not establish the physical requirements of Item 4. The model sessions, fidelity assessment and human review remain open.

From the repository root, run `python3 tasks/fireboy-watergirl-temple-gate/results/self-check/recount.py`. This reads three different arm joint signatures, the seed arrays, trial tables, event logs, releases and recordings. In each folder, seeds 0–15 have 4 conditions each, plus wins on 100–103. That gives **68 rows per folder, 204 in total**. Seed 0 wins give **13** milestones each from two distinct button loads, two crossings, six supported deposits, a lever flip, a settled crate and a joint finish. All 60 wins show the same count and four action kinds outside grasp and place (drive, press and hold, pull lever, push crate).

All **6 MP4, 12 PNG and 48 full recording** links returned HTTP 200 after redirects and one retry. The three public seed-0 win downloads matched the release digests and stored copies. The recordings contain all 15 body poses and velocities, both robots' joints and targets, contact arrays, scores, timed events and actions. Each has 89 events.

For each folder `$d`, both environments ran `python3 skills/game2sim/scripts/check_task.py "$d" --strict`. Counts include skipped tests. The simulator run exercised all 255 tests. The local run lacked the simulator.

| Team | Simulator tests / skipped | macOS tests / skipped | Strict checks on each |
|---|---:|---:|---|
| Panda | 76 / 0 | 76 / 11 | 3/3 PASS |
| Jaco2 | 84 / 0 | 84 / 12 | 3/3 PASS |
| iiwa | 95 / 0 | 95 / 12 | 3/3 PASS |

### Media pre-scan for the author

In each task, `python <evidence>/scan_video.py <film-directory>` decoded the release-matched films and compared every frame with the recorded HUD state and the two saved 12 × 6 luminance grids. [Measurements](self-check/video.jsonl) cover **12,325 frames**, 1280 × 720 at 24 fps. The worst per-frame mean absolute errors on the 0–255 scale were 0.9707 for the redrawn score strip and 0.9167 for either onboard grid. No blackout was detected. The local contact sheets sample wins every 12 s and losses every 4 s, with additional shot midpoints and close-ups. I inspected samples alongside the twelve stills. These checks cannot establish continuous visual correctness.

- **Gate A occlusion.** In the losses, Fire and the carried crystal obscure part of Water at the closing gate. Check 15.25–16.21 s on Panda and iiwa, 17.29–18.21 s on Jaco2. The accelerated stall and two-second final hold are deliberate.
- **Caption and camera diverge.** Around 74.92 s on Panda and iiwa and 89.12 s on Jaco2, the main shot follows Fire in the ballast vault. The caption still reads “04 WINGS” as Water crosses a grate. The caption follows team events (`env/hud.py:117–130`). Check again near 104.42 s and 121.92 s respectively.
- **Visibility.** At 98.75–99.58 s the red crystal and fingers have low contrast against pipework and foliage, especially on iiwa. Its arm fills much of the head view near 132.33 s. The Jaco2 push shot crops the upper arm around 93–96 s and the fingers obscure part of the gem at 144 s. The samples show no conclusive floating, interpenetration or overlapping HUD elements.

## 2. The trials repeat

I cloned a local Git bundle into an empty directory and checked out `6414a7c` detached with a clean index and working tree. The existing Isaac Sim 5.1.0 / Isaac Lab 2.3.2 installation and asset caches were reused read-only. `python3 -m env.get_assets --verify-only` verified 209/209, 198/198 and 203/203 files respectively. This tests the checkout with verified assets, leaving a fresh network install untested. Physics uses the task's CPU solver at 200 Hz. The device namespace exposed one GPU, selected as renderer 0 with multi-GPU disabled. The six-core limit and separate scratch directories applied throughout.

For each task from the root of that clone, I used the requested three-seed sample plus two separate processes. The other 162 table rows were outside the replay sample.

```sh
S=skills/game2sim/scripts
python3 "$S/run_trials.py" "$d" --replay --seeds 0-2
python3 "$S/run_trials.py" "$d" --replay --only win --seeds 9
python3 "$S/run_trials.py" "$d" --replay --only lose --seeds 13
```

**42/42 matched** in the official runner and in a [separate comparison](self-check/compare_replays.py) of the new recordings to the table and traces. Run `python3 <evidence>/compare_replays.py` before clearing the recordings. The [row-level results](self-check/replays.csv) cover start digest, completion, timeout, seconds, source and benchmark scores, prohibited action, notes, metadata and ordered events. All 2,237 event payloads, including times, matched line by line. Each fresh JSONL SHA-256 also matched the corresponding committed trace independently. There were no prohibited actions in the sample.

| Team | Batch + singles | Completed / timed out / goo loss | Events | Simulated seconds | Differences |
|---|---:|---:|---:|---:|---:|
| Panda | 12 + 2 | 7 / 4 / 3 | 743 | 2,637.99 | 0 |
| Jaco2 | 12 + 2 | 7 / 4 / 3 | 743 | 2,897.71 | 0 |
| iiwa | 12 + 2 | 7 / 4 / 3 | 751 | 2,638.20 | 0 |

### What changes with the seed

`python3 <evidence>/compare_replays.py --layouts` calls each folder's `env.trial.describe` in a fresh interpreter. [All 12 descriptions](self-check/layouts.csv) agreed across teams and across environments. The first three examples keep Fire as the first holder, so I added seed 2. Coordinates and distances below are metres.

| Seed | Fire lane | Holder | Gate A x | Gate A y | Goo y | Lever y | Crate travel | Minimum transfer |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| 0 | −2.222 | Fire | 6.629 | +1.325 | −2.615 | −2.102 | 1.116 | 2.284 |
| 5 | +2.313 | Fire | 6.585 | −1.337 | +2.750 | −2.205 | 1.186 | 2.279 |
| 12 | −2.227 | Fire | 6.555 | +1.328 | −2.607 | −1.969 | 1.104 | 2.278 |
| 2 | +2.167 | Water | 6.651 | +1.329 | −2.701 | +2.087 | 1.203 | 2.087 |

From 0 to 5 the Fire lane moves +4.535 m, Gate A shifts (−0.044, −2.662) m and the sump moves +5.365 m. From 0 to 2 the lever changes sides by +4.189 m and crate travel increases 87 mm. The change of holder is physical. The first outer button event's Fire/Water loads switch from (44.04, 0) to (0, 43.83) N on Panda and iiwa, and from (44.05, 0) to (0, 43.81) N on Jaco2 (`results/traces/win-{0,2}-0.jsonl`, first `button_pressed`).

## 3. No points without the work

All three checks below passed in every folder. The table summarizes the declared seeds in `results/trials.csv`. [Scoring and controls](self-check/scoring.md) gives the physical predicate, threshold and line references for every award, revocation, loss and end, and distinguishes the stored bypass controls from the new trials.

| Team | Win vs loss, completed | Same loss with hold rule off | Shortcut vs win, mean benchmark | Stationary seed 0 |
|---|---|---|---|---|
| Panda | 16/16 vs 0/16 | 16/16 | 0 vs 100 | Timeout 300 s |
| Jaco2 | 16/16 vs 0/16 | 16/16 | 0 vs 100 | Timeout 329.22 s |
| iiwa | 16/16 vs 0/16 | 16/16 | 0 vs 100 | Timeout 300 s |

`python3 "$S/run_trials.py" "$d" --try nothing --seeds 0` yielded `completed=false`, `timed_out=true`, source score 0, benchmark 0, zero milestones and zero measured base displacement for each team.

I ran [17 challenges on Panda and five each on Jaco2 and iiwa](self-check/probes.md), all with the ordinary rules on. The [692 events and associated scores](self-check/probes.jsonl) come from the corresponding seed-0 recording. The additional plans existed only in a read-only per-process mount over `policies/plans.py`. The temporary source and mounts were removed. No trial table was changed.

- None of the nine requested challenges earned an unperformed milestone. Empty hands moved over both basins with no grips recorded. Hovering at a gap of 87.67–89.53 mm on the three robots gave zero bed load. The wrong bed actually supported the ruby at 3.433–3.434 N and earned zero deposits. Fire lifting blue triggered `wrong_element_gem` in each team.
- Two presses on A counted once. A wave 300 mm beside the lever left its angle below −44.99°. A 648.94 mm partial push peaked at 60.214 N spring load and never latched. A full push followed by a 272.28 mm overrun revoked credit despite a final spring load of 68.681 N. Six deposits with only Fire parked left 12/13.
- Regrasping a credited ruby took the source score from 1 to 0 and the milestone count from 5 to 4 on all three. The deposit → removal times were 47.710 → 51.040, 50.995 → 57.590 and 47.760 → 51.075 s respectively. A high drop onto the right bed was also rejected. The other controls tested a recross, wedging, underloading, incompatible lanes and blind driving.

## 4. The things are real

**No.** Of [40 rows](self-check/objects.md), 7 pass for the specified component, 14 have observed discrepancies, 9 lack full verification and 10 are candidates for the rule's “not decided yet” category. Three findings matter most.

1. The three barred gates and five gratings have solid contact across visible openings. In a gap between bars the mesh ray passes through while the gate box reaches 84 mm each side. The crate's visible handle extends 15.752 mm beyond its collider. The crystal's central grip face matches the box but near the crown the box projects 15.906 mm beyond the sampled facet. [Surface samples](self-check/surfaces.txt)
2. Visible attached fittings including pipes, valve wheels, sconces and winches lack matching shapes. The 69 decorative scans from 26 models also lack individual contact. The two ledges supporting them do collide. The background exception may apply to portable props. It does not resolve missing built-in machinery.
3. The scenes have no deformable bodies. Camera leads and wound cable are rigid. Ten indoor plants have rigid leaves. No sacks or cloth piles were found. Indoor foliage needs a background interpretation, since the explicit foliage exception concerns outdoor vegetation. Liquids are static under the grates. A base entering a marked region can lose, but no point measures liquid flow, volume or transfer.

### Built stages and movement

In each task, `python <evidence>/audit_usd_objects.py > stage.log` builds a rendered seed-0 TempleEnv. `grep '^USD ' stage.log | cut -c5- | gzip -n > stage.jsonl.gz` saves the composed tree including instance proxies. The [inspector](self-check/audit_usd_objects.py) reports visibility, purpose, owning body, live solver mass, collision state and approximation, rigid flags, soft schemas, joint limits, friction and drive attributes. Null joint friction means no readable USD value. Render-purpose counts precede occlusion. Many visible prims share one collider.

| Team and complete compressed JSONL | Prims | Visible / total shapes | Enabled / colliders | Boxes / hulls / spheres / capsules | Rigid bodies | Joints | Kinematic / soft |
|---|---:|---:|---:|---|---:|---:|---:|
| [Panda](self-check/panda-stage.jsonl.gz) | 1,909 | 560 / 723 | 163 / 163 | 127 / 28 / 8 / 0 | 47 | 40 | 0 / 0 |
| [Jaco2](self-check/jaco2-stage.jsonl.gz) | 1,461 | 588 / 767 | 179 / 179 | 137 / 34 / 8 / 0 | 55 | 48 | 0 / 0 |
| [iiwa](self-check/iiwa-stage.jsonl.gz) | 2,129 | 600 / 797 | 197 / 197 | 165 / 6 / 8 / 18 | 85 | 78 | 0 / 0 |

All 187 body masses were readable. Each scene reports six 0.35 kg gems, a 7 kg crate, three 1.5 kg platforms, a 0.24 kg fork, a 0.079 kg roller and three 32 kg gates. The 40 prim paths containing `/Equipment` in each scene have zero enabled colliders. Of 166 joint records, 76 have no friction value, 58 read 0 and 32 Allegro joints read 0.035.

The [write audit](self-check/writes.md) covers 42 / 48 / 47 matching source lines plus their callers. I found finite motor references, spring targets, robot gravity compensation and counterbalanced gates and decks. The recorded poses are restored for rendering on a separate stage. No live pose overwrite, velocity injection or attachment to a carried gem was found.

`python3 <evidence>/motion.py` scanned all 12,351 recorded states of the three seed-0 wins at 20 Hz. [All 15 moving bodies per team](self-check/motion.csv) are included. None of 14,659 gem samples between lift and release lacked the required grip. After deposit the minimum sampled bed load was 3.431 N and the recorded foot heights stayed at 0.725 m. Maximum frame steps were 37.359 mm for a gem, 12.915 mm for the crate and 14.990 mm for the lever roller. Each gate travelled about 1.82 m and the decks compressed about 30 mm. No unsupported carry or unexplained teleport appeared in the scan. This resolution cannot exclude brief intersections between samples.

The gate's measured peak vertical speed was **2.940625 m/s** on all teams, above the 2.55 m/s attribute in `env/temple_scene.py:227`. Panda Gate A moved 147.057 mm in the 50 ms ending at 41.95 s. The difference in speed equals one 5 ms step at 2,500 N on 32 kg, consistent with an impulse after velocity limiting. The exact solver ordering was not verified. The lever reached 49.0334°, 49.1306° and 49.0134° against a nominal +49° stop.

## 5. A model can play it

## 6. It is like the game

## 7. A person has looked at it
