# Seven-item self-check · Greenhouse harvest

MuJoCo 3.13.0 on Windows. Run the commands from the relevant task folder. The four folders use the same task rules, one robot per run.

## 1. Files and evidence

Reviewed [proposal #60](https://github.com/primorLee/Game2Sim/issues/60), all 24 original links in the draft and the task folders. The earlier draft lacked the model trials and this report. [Maigoo](https://www.maigoo.com/citiao/239103.html) describes warehouse storage, market prices and the 40% cap. [China News](https://www.chinanews.com/cj/cj-cfgs/news/2009/12-16/2020177.shtml) describes one taking per ripening and an exception due to a bug. The single 14.10 s visit, 20% loss and 2:1 price ratio are experimental. See [the rule inventory](../RULES.md).

The [Panda](../ASSETS.md), Franka Research 3 and KUKA LBR iiwa 14 supply three arm models. A fourth configuration puts an Allegro V3 right hand on Panda. Each has 16 seeds × four conditions and 17 reference archives (16 wins and one loss). The five credited deliveries follow a [push at 0.45 s](../media/preview/push.jpg), [press at 1.25 s](../media/preview/press.jpg) and rail travel. See [the first win on seed 6](traces/win-6-0.jsonl). The first harvest at 5.82 s leads to 10 points at 8.71 s. The second at 13.21 s is safe before the visit but reaches storage only at 16.13 s. The last delivery brings the score to 32 at 40.02 s.

The [greenhouse](../media/preview/greenhouse.jpg), [vine](../media/preview/vine.jpg), [grip](../media/preview/gripper.jpg) and [robot view](../media/robot.png) use the in-simulator renderer. Both pickup views use the same recorded lift. The original [overview](../media/greenhouse.jpg) and [starting camera](../media/start.png) previously showed an older scene. They now mirror the current reset images. [The regression test](../tests/test_media.py) compares the files byte for byte. The trial and camera models use the same joints. The robot can read pixels and public indicators via `observe()`. The films add labels and a camera inset. FFmpeg counted 832 and 781 frames in the Panda win and loss, 830 for Allegro, 836 for iiwa, 834 for FR3 and 812 for each model film. All seven lengths match the seed 6 recording plus 30 end frames at 20 Hz. Ran `python ../../skills/game2sim/scripts/check_task.py . --strict` in every folder.

## 2. Repeatability

Clean local clone at code revision `61878e7`, set up from the pinned requirements and `python fetch_panda.py`. Copied in the newly recorded table and traces for comparison. Ran `python ../../skills/game2sim/scripts/run_trials.py . --replay --seeds RANGE` with 0, 1, 2–7 and 8–15 in every folder. Repeated 0 and 1 in separate calls. All 256 replayed trials and 32 additional single-seed trials matched the recorded endings, scores and events. All 256 saved NPZ archives matched byte for byte on this machine. Each of the 68 packaged reference archives also matched its local recording.

| Seed | Premium plots, zero-based | Effect on the first choice |
|---|---|---|
| 0 | 0 and 2 | Plot 0 is premium |
| 1 | 0 and 3 | The second premium is farther away |
| 6 | 2 and 3 | Both near plots are ordinary |

In [env/layout.py](../env/layout.py), premium locations change the decision independently of docking jitter. Across all four configurations the latest second lift was 13.96 s and earliest third lift 19.79 s. The visitor time was fixed before these checks. It leaves only 0.14 s for the slowest second lift. The same layouts were used during development.

## 3. No unearned points

On each configuration, 16/16 wins, 0/16 row-order wins, 16/16 row-order wins with visitor removal disabled and 0/16 successes holding the final crop. `python audit.py --full` compares paired physical recordings with the visit rule on and off. `python verify_contacts.py --full` recomputes contact pairs for the saved poses. All 197,471 poses in the 256 local archives reproduced their contact pairs. The per-folder counts are 49,290 for Panda, 49,307 for Allegro, 49,482 for iiwa and 49,392 for FR3.

With only release enforcement disabled the held-fruit plan succeeded 16/16 in each folder. [Panda](release-off.csv), FR3 and iiwa each logged 80 credits while touching fruit across 16 probes. Allegro logged 21. Multiple earlier deliveries can also qualify before release in this diagnostic. The [balanced layouts](balanced.csv) include the first two beds being premium. The camera plan won 10/10 and a sweep won 1/10 per configuration. The main 16 layouts deliberately exclude the aligned pair.

Seven extra Panda probes used seed 6 and `python ../../skills/game2sim/scripts/run_trials.py . --try NAME --seeds 6`. Added [these functions](self-check/probes.py) in a disposable policy copy. The idle plan was already present.

| Probe | End time (s) | Points | Attempt |
|---|---:|---:|---|
| nothing | 60 | 0 | Watchdog |
| beside | 5.98 | 0 | Pick away from a bed |
| empty_tray | 7.20 | 0 | Deposit with no crop |
| lift_only | 8.76 | 0 | Carry and wait |
| held | 7.78 | 0 | Keep fingers closed |
| repeat_plot | 15.45 | 0 | Work the same bed twice |
| drive_past | 8.81 | 0 | Visit each station without picking |

[Detection](../env/detect.py) requires six consecutive 100 Hz samples with a detached, elevated fruit and opposed finger contact. Lifting protects yield without awarding points. [Storage](../env/sim.py) requires 15 consecutive samples inside the matching tray, supported by its floor, below the speed threshold and clear of the hand. [The ledger](../env/rules.py) revokes invalid storage, credits each plot once and charges the visit to exposed yields. Five deliveries worth at least 32 win. A return with an incomplete set gives up, and the watchdog bounds idle play.

## 4. Physical objects

**Result — no.** The tomatoes now compress and recover under load. The shoots, trusses and nursery plants bend at spring hinges. The visible skin still follows each fruit centre. The largest measured side discrepancy between a skin and the contact boxes is 3.666 mm at rest, above the 3 mm grip criterion. Individual leaflets, petals and flexible fittings keep their shape. The pots and filled trays are fixed to the nursery bench. Real mass and compliance of these objects have not been measured. These are residual limits of the reduced model.

### Reproduction

Run in each robot folder with the pinned assets installed. The shared inspector lives in the Panda folder. The recording option reads an archive made with the new joints. Omit it for a reset-only inventory.

```sh
python -m unittest tests.test_passive tests.test_vine tests.test_reset.Reset.test_grasp_release_and_rest tests.test_reset.Reset.test_only_release_changes
python ../qq-farm-harvest-priority/results/self-check/inspect_scene.py --seed 6 --recording recordings/win-6.npz > shapes.csv
```

The inspector prints every compiled shape, body, contact flag, alpha visibility, joint type or name, limits, friction loss and stiffness. The counts below are from scanning the seed-6 camera models. Alpha visibility is a material property, independent of camera occlusion. The camera and trial models have identical position and velocity dimensions, joint addresses, initial poses, body masses and spring stiffness. In every model, each crop has a 38 g centre and four 12 g side pieces. Both opposed pairs compressed 0.400 mm per side under 10 N per joint and recovered on unloading. The shoot, nursery plant and sunflower reversed their bend under reversed test torques. All seven targeted tests passed on all four configurations.

| Robot | Positions / velocities | Headless / camera geoms | Visible contact | Visible only | Contact only | Neither |
|---|---:|---:|---:|---:|---:|---:|
| Panda | 150 / 145 | 2636 / 3257 | 1992 | 686 | 578 | 1 |
| Panda + Allegro | 164 / 159 | 2666 / 3278 | 2001 | 698 | 578 | 1 |
| FR3 | 150 / 145 | 2634 / 3234 | 1990 | 665 | 578 | 1 |
| iiwa 14 | 150 / 145 | 2672 / 3259 | 2028 | 652 | 578 | 1 |

The 578 invisible contact pieces include 553 ellipsoidal leaf proxies and 25 fruit boxes. The old cart block supplies inertia only. The contact housing follows its visible primitives. Visible-only parts include the robot meshes with Menagerie collision geometry, 553 leaf meshes, ten skin and calyx meshes, and 65 raised tray ribs sharing the floor collision plane 1.2 mm below the peaks.

### Inventory and limits

An initial inspection used the previous stills. The final media and numerical checks use the revised truss profile. File references use the Panda variant. The fixed pieces are mounted fixtures in the simulation, so mass, force-driven movement and travel checks do not apply to them. For moving parts, weights below are model inputs. No independent mass calibration was available.

| Kind | Touch and shape | Mass and softness | Forces and travel | Code |
|---|---|---|---|---|
| Paving, foundation and drain | Same slab and grate primitives | Fixed, rigid | Fixed | env/structure.py 27–43 |
| Glass, posts, seals, braces and rafters | Same solid shapes, open near roof | Fixed, seals rigid | Fixed | env/structure.py 46–108 |
| Rails, stops and bolts | Same contact primitives | Fixed, rigid bumpers | Guided travel | env/hardware.py 17–41 |
| Trolley housing, plate and covers | Rounded housing and fasteners | 72 kg chassis | Bounded slide ±1.24 m | env/hardware.py 69–166, env/scene.py 38–63 |
| Wheels, ribs and hubs | Cylinders visible and touchable | Chassis mass, rigid tyres | Wheels move with chassis without rotation | env/hardware.py 43–67 |
| Red stop cap | Solid contact | Part of chassis | Fixed, no switch travel | env/hardware.py 108–113 |
| Robot links and fingers | Menagerie contact meshes and pads | Model inertias, rigid | Bounded actuators and joint ranges | env/scene.py 29–80, variant env/arm.py or env/allegro.py |
| Key pedestal, guides and bezel | Same boxes | Fixed | Fixed | env/dispatch.py 9–42 |
| Key | Same box | 60 g | Spring slide 0–16 mm, 360 N/m, dispatch requires >6 mm | env/dispatch.py 14–28, env/sim.py 76–87 |
| Shield and handle | Same boxes | 155 g | Passive 0–152 mm slide with 0.8 N friction loss, dispatch requires ≥112 mm | env/dispatch.py 43–71 |
| Five bed stands, timber, braces and feet | Same boxes and cylinders | Fixed, rigid | Fixed | env/hardware.py 168–200 |
| Five soil beds and surface clods | Solid blocks with contact ellipsoids | Fixed, no granular displacement | Fixed | env/scene.py 100–117, env/garden.py 151–171 |
| Five collection bins | Floor and separate walls leave opening, ridges share floor | Fixed, rigid | Fixed | env/scene.py 109–126, env/hardware.py 199–218 |
| Signs, pips and 25 lamps | Same shapes, flat artwork on sign | Fixed | Lamp colour follows state | env/hardware.py 220–228, env/plots.py 11–47, 95–108 |
| Five fruit, calyces and stems | Five boxes per fruit and a stalk capsule. Maximum neutral axis differences X 2.743, Y 3.666 and Z 4.124 mm | 86 g total each, four radial spring slides, static skin approximation | Free body, release by vertical load on point constraint, slides −3 to +0.5 mm | env/compliance.py 13–67, env/botany.py 332–344, env/sim.py 63–75 |
| Five shoots, flower clusters and five trusses | Stem capsules and petal ellipsoids | 23 g shoot and 3 g truss each, lumped at pivots | Independent spring hinges ±1.1 rad. Bed anchor supports the fruit independently of the truss hinge | env/botany.py 251–330, env/compliance.py 70–95 |
| 553 leaf surfaces | One ellipsoid per compound leaf, leaflet gaps approximate | Shares branch mass | Moves with shoot, no local blade flexion | env/botany.py 201–223 |
| Irrigation pipes, clips and emitters | Same cylinders and boxes | Fixed, rigid | No hose flexion or water | env/garden.py 171–185, 271–303 |
| Two nursery benches, six propagation trays and 28 filled pots | Same shapes, soil covers pots | Fixed fixtures | Cannot be knocked over | env/garden.py 200–246 |
| 64 nursery plants | Visible stems and separate leaf contacts | 4 g or 40 g, hinge at stem base | Passive ±1.1 rad | env/botany.py 224–249 |
| Bamboo stakes, ties and markers | Same primitives | Fixed, rigid ties | Fixed | env/garden.py 240–274 |
| Picket fence | Two rails, individual pickets | Fixed, rigid | Fixed | env/plots.py 48–68 |
| Nine sunflowers | Stalk, petals, centre have contact | 75 g each, rigid petals | Spring hinge ±1.1 rad | env/plots.py 69–92 |
| Sky and distant landscape | Skybox | Far view exempt | Static | env/garden.py 14–69, env/optics.py 6–32 |

The greenhouse uses live MuJoCo rendering for the cameras and replays. The overlay reports the rule ledger. The visitor is an inventory event. No liquid is simulated. The greenhouses use collision filters for hand and fruit interaction, so plant-to-plant contact and full interaction between flexible fittings are outside the model.

### Movement and pilot evidence

A scan of `env/` and `policies/` found initial joint placement in `env/sim.py` 18–27 and IK scratch states in `env/motion.py` 9–26. `env/sim.py` 42–50 copies a scratch state for exact saved contacts, and 132–149 copies the camera pose. At 63–75 a negative vertical reaction beyond 1 N disables only the fruit’s own hanging constraint. At 112–131 control targets drive five physics steps per tick. No policy sets a live fruit pose, velocity or grasp weld. The colour updates in `env/plots.py` 95–108 affect material appearance.

I ran `plans.win(Tools(Sim(layout(seed))))` with the normal completion exception handled, on seeds 6 and 0 in every folder. Each started without a contact, delivered all five fruit, and scored 32. The table gives simulated seconds and peak inward slide displacement in the 20 Hz samples. Elapsed wall time varied with load. Four concurrent pilots took 12.66–22.41 seconds each in the final set.

| Robot | Seed 6 seconds | Seed 0 seconds | Peak compression seed 6 / 0 (mm) |
|---|---:|---:|---:|
| Panda | 40.02 | 38.17 | 1.034 / 1.044 |
| Panda + Allegro | 39.92 | 38.14 | 0.448 / 0.445 |
| FR3 | 40.14 | 38.30 | 1.044 / 1.055 |
| iiwa 14 | 40.24 | 38.38 | 1.082 / 1.114 |

A separate Panda seed-6 run through `env.trial.play` in a temporary recording folder passed `audit.check_file`. Recomputing every contact from every saved pose matched all 802 samples. The largest fruit centre displacement between consecutive 20 Hz samples was 22.263 mm. The deepest saved penetration was 1.792 mm at 28.75 s between truss 1 and crop 1 (zero-based). This checks saved steps only.

### Where the fingers touch

Run `python ../qq-farm-harvest-priority/results/self-check/grip_gap.py` from each robot folder. For every saved pose of the seed 6 win, reconstruct the camera model and the hand contacts. Take the fruit side of each contact pair and find the nearest triangle on the tomato skin in mesh coordinates. Each point counts once per sampled frame. These are geometric distances, not penetration depths, and multiple points can belong to a single grip.

| Robot | Points | At least 3 mm | Median mm | 95th percentile mm | Max mm |
|---|---:|---:|---:|---:|---:|
| Panda | 10,747 | 1,202 | 1.453 | 3.532 | 5.816 |
| Panda + Allegro | 966 | 192 | 1.189 | 4.571 | 5.616 |
| FR3 | 10,905 | 1,034 | 1.418 | 3.371 | 4.772 |
| iiwa 14 | 10,432 | 1,198 | 1.435 | 3.547 | 5.094 |

Each robot has contacts outside the 3 mm tolerance. Passing the delivery checks does not establish a faithful tissue model.

## 5. Two isolated players

GPT-6.3 Astra and GPT-6.2 Sol worked in fresh, separate sessions. Each received a [brief](models/player-brief.txt), [reset readings](models/reset.txt) and a [camera image](models/robot.png). Neither received our policies, results or the winning order. Both read the public prices and called dock, pick and deposit. This tests planning with public numbers. A separate [balanced camera experiment](balanced.csv) uses image observations.

I inspected the scripts, renamed each play function to astra or sol and appended it to policies/plans.py in disposable copies. I ran `python ../../skills/game2sim/scripts/run_trials.py . --try NAME --seeds 6` per configuration. Both models received the outcome. No edits after feedback. [Astra](models/astra.py) prioritizes price and breaks ties by proximity. [Sol](models/sol.py) seeks premium fruit on its first two trips and then chooses the nearest plot. Both produced the same zero-based order 2, 3, 4, 1, 0 and identical motions on this seed. I compared both saved runs and verified identical poses, velocities, controls, ticks and contact pairs. Recomputing contacts at the 782 poses matched all 7,462 pairs. The [round 1 ledger](models/scores.csv) lists every sub-goal and increment.

Both players achieved five deliveries and 32 points in all four configurations. The theoretical ceiling without a visit is 35. Panda took 39.16 s, Panda with Allegro 39.03 s, iiwa 14 took 39.36 s and FR3 took 39.26 s. This single seed establishes playability, not generalization. The fastest maximum observed score for each was on the Allegro configuration.

| Player | Complete video | State and contacts |
|---|---|---|
| GPT-6.3 Astra | [film](../../qq-farm-harvest-priority-allegro/results/models/astra.mp4) | [archive](../../qq-farm-harvest-priority-allegro/results/models/astra-6.npz) |
| GPT-6.2 Sol | [film](../../qq-farm-harvest-priority-allegro/results/models/sol.mp4) | [archive](../../qq-farm-harvest-priority-allegro/results/models/sol-6.npz) |

Re-render with `python film.py astra` or `python film.py sol` from the Allegro folder.

## 6. Game comparison

A fresh assistant saw four images with anonymous filenames. It recognized a rail-mounted greenhouse arm picking a red tomato at plot 03, numbered signs, stars and indicators. It could not name the game. It noted dark shadows, repeated angular leaves and shading bands on the gripper. [Ten questions](../SELF_REVIEW.md) give the round 3/5 and the pictures 5/5 with reservations. Questions 1 and 5 lack a yes. The [rule inventory](../RULES.md), from memory and written sources, gives (5 kept + 4 changed × 0.5) / 11 ≈ 64%. This is a whole harvest round with one visit from maturity to storage, excluding cultivation and sale. The benchmark has its own values and deadline.

## 7. Human review

@ymping666 reviewed the seven videos and 41 images on 3 January 2027. Reported a missing star sign in picture 01. Found two old reset images, 01 and 13, replaced both with current MuJoCo outputs and added an automatic consistency test. The reviewer checked the correction and reported no other issues.
