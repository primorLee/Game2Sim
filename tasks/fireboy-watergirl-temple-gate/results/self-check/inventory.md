# Item 1 evidence

The audited merge `6414a7c` has parents `ebddc22` and `85b98c5`. A local diff against the latter was empty for `CONTRIBUTING.md`, the two self-check references, the form and `.github/gate.py`. The three task trees were unchanged from the former. No network pull or PR edit was part of this audit. The proposal number is from `RULES.md:15` in each folder. The live proposal and review history were outside scope.

## Task and simulation

Proposal **#31**, Fireboy and Watergirl, Temple Gate. The three folders below each run a team of two on wheeled bases with lifts, using Isaac Sim 5.1.0 and Isaac Lab 2.3.2. All paths in the tables are relative to each named task unless qualified.

| Task folder under `tasks/` | Arm and hand | Asset reference | CSV commit / code | Declared seeds | Rows |
|---|---|---|---|---|---|
| [fireboy-watergirl-temple-gate](../../README.md) | Franka Emika Panda, two-finger Franka Hand | `env/isaac/robot.py:114` | `8c6ec6d` / `5d8dc14df0` | 0–15 | 68 |
| [fireboy-watergirl-temple-gate-kinova-jaco2](../../../fireboy-watergirl-temple-gate-kinova-jaco2/README.md) | Kinova Jaco2 J2N7S300, three-finger gripper | `env/get_assets.py:127` | `17ea26e` / `198e69dc04` | 0–15 | 68 |
| [fireboy-watergirl-temple-gate-kuka-allegro](../../../fireboy-watergirl-temple-gate-kuka-allegro/README.md) | KUKA LBR iiwa 7 with 16-DoF Wonik Allegro Hand | `env/get_assets.py:128` | `dc2da43` / `2136f309ef` | 0–15 | 68 |

This audit used OpenAI Codex (GPT-6). The three README work records credit Gemini and Codex for prior assistance without precise version numbers. Author identifiers are left to the author. No OpenReview ID was verified. The local change from the previous task snapshot is the addition of self-check evidence.

## What a task needs

| [Contribution requirement](../../../../CONTRIBUTING.md#what-a-task-needs) | Evidence and limits |
|---|---|
| Level | `RULES.md`, “Six chambers” and “Kept, changed, left out”, `env/layout.py`, `env/hud.py:30–80`, the three complete win links below. Recognition and the 40% comparison remain for Item 6. |
| Length | `results/traces/win-0-0.jsonl` and every other win trace, counted below. Each README names 13 milestones and four action kinds under “Task”. |
| Seeds | `task.json` specifies 16 seeds per folder. Each appears once in each of the four conditions in `results/trials.csv`. |
| Three robots | The three folders above and arm signatures below. Same tested rule `button_requires_hold` and plans, with model-dependent grip tests and a calibrated 329.22 s Jaco2 deadline versus 300 s for the others. See each `RULES.md` and `env/rules.py`. |
| Robots that exist | USD references above, `ASSETS.md`, `env/robot.py` and the recorded joint names. Each README “Environment” discloses the added mobile chassis. |
| Things | `env/temple_scene.py`, `env/fixtures.py`, `env/visuals.py` and `env/galleries.py`. The detailed findings and exceptions are in [Item 4](../self-check.md). |
| Scene | `env/architecture.py`, `env/visuals.py:25–88`, `env/stuffs.json`, `ASSETS.md` and the whole-scene and detail links below. Past issue uploads were not checked. |
| Pictures | `env/isaac/sim.py:23` selects RTX RealTimePathTracing. `env/render.py` projects archived state into the same World for the first three plates and film. `env/live_cameras.py` captures the fourth plate from live sensors. |
| Videos | Six links below. `results/media.json` lists 1280 × 720 at 24 fps, durations 29.04–154.79 s. `env/film.py` renders the views and `env/hud.py` overlays plan, seed, playback rate, timer, goals, scores and onboard views. The main view is a moving cutaway. |
| Recordings | `results/release.json`, [all 48 addresses](urls.csv) and the three downloaded samples below. |
| A way in for a model | README “HTTP policy interface” and “Local Python interface”, `env/server.py:15–23,123–138`. The server returns head and wrist PNGs for each robot, joint positions and velocities, clock, deadline, gems, score, milestones and outcome. Task score follows from the milestone count. Two-model trials and their best-run links remain for Item 5. |
| Self-check | [Evidence](../self-check.md) for Items 1–4. Items 5–7 remain open. Only the human author can complete Item 7. |
| More than this | Two gripper types plus a dexterous hand, as listed above. No additional credit assumed. |

## Level and count method

The [Forest Temple guide](https://www.assets.fireboynwatergirl.com/?id=1&p=game) describes paired exits, momentary buttons, persistent levers, moving boxes and rank. The [gameplay description](https://en.wikipedia.org/wiki/Fireboy_and_Watergirl#Gameplay) covers coloured gems and hazardous liquids. [Coolmath](https://www.coolmathgames.com/0-fireboy-and-water-girl-in-the-forest-temple) describes switch cooperation. All three pages returned HTTP 200 on GET and their text was checked. The six-room plan is an adaptation. No specific numbered game level was established. Each rulebook has **3 kept, 3 changed, 4 left out** rows (Panda lines 88–97, Jaco2 91–100, iiwa 90–99).

A supported matching deposit earns one proxy point, removed when disturbed. Finishing together adds two. Loss of the counterweight also costs a milestone. The film's top bar separates this source proxy (0–8) from task score (100 × milestones / 13). In the game, time and collected diamonds affect rank. The eight-point scale and mandatory physical deposits belong to this benchmark.

Run `python3 tasks/fireboy-watergirl-temple-gate/results/self-check/recount.py` from the repository root. [The script](recount.py) uses the joint names between the lift and fingers in the three seed-0 recordings to distinguish `panda_joint*`, `j2n7s300_joint_*` and `iiwa7_joint_*`. Each CSV contains 64 declared pairs plus four extra wins on seeds 100–103. The 204 rows reference 204 distinct trace files.

All 60 win traces have **13** upward milestone changes and **4** action kinds. In each seed-0 trace, 21 drives, two matched press/hold pairs on different buttons, one lever pull and one crate push account for the four kinds. This excludes six grasps, six placements and the wait at the exit. Only changes in the milestone counter count for the following table. For example, the raw force event on plate C gives no credit until the load latches.

| Credited event | Count | Panda times (s) | Jaco2 times (s) | iiwa times (s) |
|---|---:|---|---|---|
| `button_pressed` | 2 | 11.645, 26.045 | 13.665, 28.065 | 11.645, 26.045 |
| `gate_a_crossed` | 2 | 19.82, 37.61 | 21.84, 39.63 | 19.82, 37.61 |
| `gem_deposited` | 6 | 47.66, 48, 96.33, 96.36, 190.86, 191.68 | 50.935, 51.28, 109.275, 109.3, 208.735, 209.565 | 47.7, 48.05, 96.42, 96.44, 190.93, 191.76 |
| `lever_flipped` | 1 | 56.735 | 64.5 | 56.85 |
| `plate_latched` | 1 | 116.65 | 131.295 | 116.69 |
| `completed` | 1 | 199.26 | 218.8 | 199.29 |

## Public pictures, videos and recordings

On 2027-01-02 (UTC+8), the [URL log](urls.csv) covered every public file listed in each release manifest. `curl -q -sIL -o /dev/null -w '%{http_code}' "$url"` followed redirects without credentials. **66 of 66** finished at HTTP 200. Panda seed 15 initially returned no status (000) and succeeded on retry. Only the three recordings below received a content check in this download test.

| Team | Scene | Close-up | Robot working | Model view | Win | Loss | Recording |
|---|---|---|---|---|---|---|---|
| Panda | [Scene](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v2/issue_01_whole_scene.png) | [Objects](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v2/issue_02_objects_closeup.png) | [Work](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v2/issue_03_robot_at_work.png) | [Cameras](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v2/issue_04_robot_camera.png) | [Win](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v2/win.mp4) | [Loss](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v2/lose.mp4) | [Seed 0](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v2/recordings/cooperate_and_hold-0.json.gz) |
| Jaco2 | [Scene](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/issue_01_whole_scene.png) | [Objects](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/issue_02_objects_closeup.png) | [Work](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/issue_03_robot_at_work.png) | [Cameras](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/issue_04_robot_camera.png) | [Win](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/win.mp4) | [Loss](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/lose.mp4) | [Seed 0](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kinova-jaco2/recordings/cooperate_and_hold-0.json.gz) |
| iiwa | [Scene](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/issue_01_whole_scene.png) | [Objects](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/issue_02_objects_closeup.png) | [Work](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/issue_03_robot_at_work.png) | [Cameras](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/issue_04_robot_camera.png) | [Win](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/win.mp4) | [Loss](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/lose.mp4) | [Seed 0](https://huggingface.co/datasets/lyang116/fireboy-watergirl-temple-gate/resolve/v3/kuka-allegro/recordings/cooperate_and_hold-0.json.gz) |

Each public seed-0 win, fetched with `curl -q -fsSL`, matched its release SHA-256 and `results/games/win-0.json.gz` byte for byte. All 89 events per `report.events` matched the corresponding JSONL trace, including timestamps and payloads. Each sampled frame contains 15 XYZ/quaternion poses (`bodies`), six-component velocities, joint `q` and `dq`, contact arrays, a HUD with score and milestones, two action labels and motor targets. The 20 Hz logs also include terminal samples. The three terminal HUDs show six gems, 8 points, 13 milestones and completion.

| Team | Bytes | Frames | Joints per robot | Contact array | Example red gem 1 finger loads (N) |
|---|---:|---:|---:|---|---|
| Panda | 1,080,590 | 3,987 | 13 | 15 × 13 | 5.70 s, 29.306 and 29.825 |
| Jaco2 | 1,440,011 | 4,377 | 17 | 15 × 15 | 7.30 s, 9.114, 4.370 and 4.748 |
| iiwa | 1,517,279 | 3,987 | 27 | 15 × 17 | 5.70 s, 1.573, 1.654, 1.700 and 5.052 |

## Visual and physical caveats for the form

The liquid channels have static surfaces behind gratings. Hazard outcomes depend on footprint overlap, with no transfer or flow measurement (`env/channels.py`, `env/detectors.py`). The most conspicuous mismatches are the filled grating and gate openings and the rigid cables. The two service galleries contain tools, containers, fixtures and indoor foliage, including five anthuriums and five calatheas (`env/galleries.py:31–88,116–151`). Their leaves are drawn meshes with no simulated bending. This indoor use requires separate consideration from the outdoor-leaf exemption. There is no character clothing system. The visible cables on the arms, lamps and winches have no deformable solver. See [Item 4](objects.md) for contact and softness findings.
