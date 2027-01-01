# Temple Gate · experimental record

## Design brief

The premise of [proposal 31](https://github.com/primorLee/Game2Sim/issues/31)
is that a momentary opener needs a **handover**. A copper and a marine-slate
Franka Emika Panda mobile manipulator start on separate lanes. Both can
depress a 35 N plate. Neither can cover the distance to Gate A before the
gate closes. Reaching a second button inside allows the partner to follow.

The same team must collect two pairs of colour-matched specimens by friction,
sweep a hinged lever through its detent, push a 7 kg ballast crate up a ramp,
and remain together in matching airlocks. The five action kinds are driving,
pressing or holding, grasping, pulling and pushing. The [rulebook](RULES.md)
maps source mechanics to measurements and explains the eight scored
milestones. The alternate passage is shorter but exposes both bases to a
toxic sump. Platform jumping, upper floors, visual assets from the game and
rank letters are outside this experiment.

One controller supplies both command streams. The demonstration plans know
the fixed survey, including the original docking points. They do not query
the moving crystal, roller, crate or door states. The live policy observation
has only encoders, HUD and optional RGB. The richer state log is an audit
artifact. Simulation time stops between control calls.

## Apparatus and checks

The code revision is `cb17f9d`, with Game2Sim code digest `2be524d1cd`.
The parent is the main-branch revision `568b6da`. The runs used a clean
sparse checkout made from the local commit. A reconstruction can use the
[README commands](README.md#run-it). The original tests used a Linux host,
Python 3.11.17, Isaac Sim 5.1.0, Isaac Lab 2.3.2, torch 2.7.0+cu128,
warp-lang 1.20.1, NumPy 1.26.0, SciPy 1.15.3, Pillow 11.3.0 and Matplotlib
3.10.3. FFmpeg 6.1.1 encoded the films.

CPU trials ran with cameras disabled and no GPU device nodes. The maximum
was 12 concurrent workers. Rendering used a single isolated RTX PRO 6000 GPU, with the
physical bus ID checked before launch and the one exposed GPU enumerated as
index 0 inside the isolated process. Multi-GPU was disabled. Kit temporary
state, data, cache, shaders and logs were redirected to the shared filesystem.
The host display and CUDA visibility override were unset.

Both [articulations](env/isaac/robot.py) reference the official
`panda_instanceable.usd`. Their self-collision and inter-robot contact
remain active. Base XY drives are bounded by a radial 150 N and 0.75 m/s
budget. The independent yaw drive is limited to 120 Nm and 1.6 rad/s.
The lift travels 0.30 m at up to 0.30 m/s. The arm limits are 87 Nm on
joints 1–4 and 12 Nm on 5–7, at 2.175 and 2.61 rad/s respectively.
Each finger is limited to 40 N and 0.20 m/s. The [published actuator
configuration](https://github.com/isaac-sim/IsaacLab/blob/v2.3.2/source/isaaclab_assets/isaaclab_assets/robots/franka.py)
provides the arm reference. The hand drive is deliberately capped lower.
Rubber uses a maximum friction combination with coefficient 2.0. The
nominal 80 mm opening clears a 50 mm waist by 15 mm on either side.

The arm and base use gravity compensation. The planar guide supports the
chassis. Four tyre contact shapes depress the sloped moving decks as the
base rolls over them. The gripper and the crate remain separate dynamic
bodies throughout manipulation. A fixed mount connects the arm to the lift. No joint attaches a specimen to a hand. No plan writes a
simulator pose. State writes during offline projection have a stopped physics
clock and are inaccessible to the plans.

### Calibration on build seed 20

[Measurements](results/calibration.json) come from independent processes.
The default 5 ms PhysX step gives two substeps per motor update. Four
sensitive probes also ran at 2.5 ms with the 10 ms control period unchanged.
Probe values are simulation measurements.

| Probe | 5 ms | 2.5 ms | Interpretation |
|---|---:|---:|---|
| Lowest lift during six turns and stops, A / B | 228.47 / 228.42 mm | 228.48 / 228.44 mm | Both clear 120 mm carrying height |
| Maximum displacement in moving gripper frame, A / B | 0.0845 / 0.0660 mm | 0.0037 / 0.0035 mm | Below 3 mm throughout the turns |
| Minimum measured force on either pad | 29.07 N | 29.60 N | Both contacts carry load |
| Maximum loaded speed, A / B | 0.728 / 0.726 m/s | 0.729 / 0.727 m/s | Travel includes braking and yaw reversals |
| Outer / inner / final deck stroke | 29.648 / 29.648 / 30.000 mm | 29.650 / 29.650 / 30.000 mm | 28 mm threshold, 30 mm travel |
| Specimen alone on outer switch | 2.747 mm, 3.433 N | 2.747 mm, 3.433 N | Never reached 35 N |
| Lever start to maximum | −45° to 49.03° | −45° to 49.01° | Latches above +45° |
| Peak single-pad contact with lever roller | 16.05 N | 41.97 N | Contact impulse varies with solver step |
| Peak bumper contact with crate | 72.49 N | 94.63 N | Recorded at every physics step |
| Crate travel / final centre error | 985.2 / 7.24 mm | 985.3 / 7.34 mm | Settles over the plate |
| Plate contact supporting crate | 68.67 N | 68.67 N | Consistent with 7 kg under 9.81 m/s² |
| Solo rush peak speed / closing time | 0.748 m/s / 0.695 s | 0.748 m/s / 0.730 s | Does not cross at either step size |
| Complete cooperative run | 80.645 s | 80.645 s | Same finish time on this build layout |

The 0.35 kg specimen weighs 3.4335 N. With measured pad force 29.07 N,
the ideal two-pad Coulomb estimate is 116.3 N. This is a margin estimate.
The moving-frame slip test is the empirical check. The straight-down
[IK](env/robot.py) uses 0.552 m reach and the same elbow branch at 0.088 m
above the deck, 0.863 m on a plinth, and 1.095 m for travel. The pedestal
is 0.805 m high. Crystal scoring uses a separate 80 mm clearance held for
300 ms. The actor places the specimen back. No object is deleted on pickup.

The spring has stiffness 1,250 N/m, damping 65 Ns/m and 30 mm stroke.
Thus 35 N corresponds to 28 mm compression. The mechanical stop supports
the excess after the spring reaches 37.5 N. The Gate B latch also requires
a still, centred crate and direct plate contact for 250 ms. Lever angle
uses the measured pivot-to-roller vector. Sliding gates are 32 kg driven
bodies with 1.82 m travel and a 2.55 m/s velocity cap.

![Measured ruby, lever, pressure and final gate traces](results/contacts.svg)

From the task directory, each line below starts fresh simulator processes.

```bash
for case in reset idle collision grip mechanisms solo_rush solo_latched gem_on_button wrong_element_gem wedge_gate_a short_circuit overheat; do
    python -m env.calibrate_robot --case "$case" --seed 20
done
for case in grip mechanisms solo_rush gem_on_button; do
    python -m env.calibrate_robot --case "$case" --seed 20 --dt 0.0025
done
python -m env.calibrate_time --workers 10
```

### Failure controls

- With both elemental permissions, the lone driver releases the switch at
  maximum commanded speed. It reaches x = 4.430 m with the door centre at
  x = 5.080 m. The other chassis moves less than one micrometre. With the
  outer latch enabled, the same driver crosses and reaches x = 5.883 m.
- The 160-layout lower bound subtracts a plate half-diagonal, two base
  radii and the wall half-thickness from the distance to the nearest
  doorway point. Even this optimistic trip takes about 1.129 s or longer at
  0.75 m/s. The physical gate closed in 0.695 s in every
  declared rush. This bound is for a base loading the switch on its own.
- Setting a single crystal on the outer switch never opens Gate A.
  Lifting the wrong specimen is disqualifying at 11.835 s in the
  corresponding probe. Parking a chassis under the gate and removing
  the outer load triggers `gate_wedged` at 12.54 s.
- Crossing the incompatible grate produces `short_circuit` at 4.82 s
  or `overheat` at 4.86 s. The common sump kills either role.
- Directly driving the bases at each other gives 0.49926 m minimum
  centre distance for 0.50 m hulls. The small difference is solver
  tolerance. The 60 s idle probe measured 0.000553 mm or less translational
  drift across the 13 recorded object origins. Two clean resets produced
  identical initial surveys, object poses and joint states at log precision.

## Survey, clock and trials

[The scan](results/layouts.csv) covers 160 distinct geometries and reports
no faults. It checks doorway width, object bounds, overlap, button distance,
partner lane access, crate approach, sump coverage and objective reachability.
The two-dimensional search uses 0.10 m cells, the 0.25 m radius plus 35 mm
margin and four successive opening stages. It is a base clearance check.
Arm and contact feasibility are established only by executed episodes.
The narrowest Gate A opening is 1.465 m. Both plates are at least 2.697 m
from the door centre. Nominal crate travel ranges from 0.916 to 1.059 m.

The deadline was derived only from [16 build runs](results/build.csv)
on seeds 20–35 with the clock consequence disabled. The slowest was seed 33
at 82.155 s. The 1.5× margin rounded up to five seconds gives 125 s.
All four declared treatments share a start signature for each seed.

| Comparison | Completed | Mean simulator time | End reason for every failure |
|---|---:|---:|---|
| Cooperate | 16/16 | 81.538 s | — |
| Rush | 0/16 | 125.000 s | `timed_out` |
| Rush with `button_requires_hold` off | 16/16 | 80.412 s | — |
| Bypass | 0/16 | 14.021 s | `goo_contact` |
| Bypass with `goo_fatal` off | 16/16 | 73.964 s | — |
| Idle | 0/16 | 125.000 s | `timed_out`, zero score |
| Cooperate, unseen 100–103 | 4/4 | 81.805 s | — |

Each robot was the first holder on eight declared seeds. In all 16
cooperative runs the second plate engaged before the first released,
with 2.285–2.370 s overlap. On seed 0, the first crossing was at 18.840 s
on the outer load and the return crossing at 31.615 s on the inner load.
The paired rush released at 13.725 s. Its gate was closed by 14.420 s
and the partner reported a blocked drive at 17.490 s. No simulated timeout
was shortened in the logs.

The [additional controls](results/controls.jsonl) retain both sets of
16 event streams and reset signatures. In every ablated bypass both bases
entered the sump, neither Gate A switch activated, and the run completed
7.23–8.02 s faster than its paired win. The mean saving was 7.574 s.
Bypasses earn 75 benchmark points because they skip the two doorway
milestones. Full results are in [the comparison table](results/trials.csv)
and [the paired times](results/counterfactuals.csv).

The official runner merged 12 shards for 64 entries. Four unseen wins were
added separately. `--replay --only win --seeds 0-1` matched both recorded
rows and event streams. A second pass with `--replay --part K/12` over
the whole table reproduced all 68 rows and traces. The 68 gzip files
also matched their [pre-replay SHA-256 digests](results/replay.csv)
on this host. The two fresh
wins used in the spot check are included in that coverage. There were no
trial retries or prohibited events in the comparison. The 32 controls
were checked separately. This tests repeatability on the same host.
Independent replication on different hardware is open.

## Camera and recording audit

The overview looks through the open roof. The head camera is fixed to
the base and the wrist camera to the Panda hand. Vertical fields of view
are 21.22°, 63° and 73°, respectively. The [rig definitions](env/cameras.py)
are shared by online and offline stages. All five cameras use the same
dressing and geometry. [The live check](results/live.json) sampled eight
points from the first grating through the joint exit. All HUD values
matched and maximum absolute joint and body translation differences were
below 0.000001 in their respective SI units. The comparison is against
a six-decimal log. RTX temporal sampling can change individual RGB values.

The first review image uses the full survey view at 2.66 s. The second
shows both crystals, lever, outer plate and crate at 1.12 s. The third
shows the loaded outer plate while the partner is within Gate A at 18.30 s.
The fourth is a 2 × 2 tile of unmodified native arrays from
`observe(render=True)` at 4.70 s, Fire then Water by row and head then
wrist by column. The poses for these images precede the final change to
the crate approach. They match the corresponding released trajectory.
The films use that final recording, a recorded simulation clock, labelled
speed changes and a two-second hold on the last frame. The losing film
accelerates the blocked wait to 24×. The HUD and two camera insets are
film overlays. Only the per-robot numeric observation and requested camera
arrays are returned by the simulator alongside the HUD.

[The media report](results/media.json) records resolution, timing, sizes
and content hashes. Both silent H.264 files have 1280 × 720 pixels, 24 fps,
4:2:0 colour and the movie header before the media data. The win contains
1,629 frames (67.875 s) and the loss 578 (24.083 s). The video checker
decoded every frame, compared six HUD fields against the state log and
tested both inset crops for contrast. The largest observed mean absolute
luminance error over light glyph pixels for any one field was below 4 on
a 0–255 scale. A visual pass covered all shot midpoints, the end frames
and the WebP excerpts. The 87-frame preview is 1,918,644 bytes.
Rendering and encoding can vary across driver and codec builds. Checksums
identify this release.

The [win](results/games/win-0.json.gz) and [loss](results/games/lose-0.json.gz)
are UTF-8 JSON in gzip streams. Each includes a revision, survey, seed,
joint order, body order, camera intrinsics and mounts, contact column names,
per-pair peak forces and times, a report and a sequence of frames. Frames
sampled at 20 Hz plus the terminal instant contain measured q and dq, motor
targets, action labels, world poses in xyz and wxyz order, contact magnitudes,
net force vectors, bilateral contact identities, lever angle and HUD.
Detector events use substep times. The state logger omits raw pixels and
meshes. [The projector](env/render.py) interpolates positions and normalized
shortest-arc quaternions and refreshes RTX history after sparse seeks. Camera
cuts receive additional warm-up frames. To validate a full local rerun with
all controls in the default record directory, use
`python -S -m analysis.audit --records recordings`. Use `--write` to rebuild
the extra control table and event file from fresh recordings. The base
table and two release logs must describe the same runs.

## Changes prompted by measurement

- The first lever housing blocked the stroke near −5°. Recessing the
  backing and retaining a free roller let the arm move the hinge past +45°.
- A shorter docking reach failed the discretised approach check on layout
  118. Using 0.552 m left clearance between the base and plinth and kept
  the tool within the joint envelope. All layouts were rescanned.
- Independent axis speed limits once permitted a measured 0.755 m/s.
  The actuator now apportions both radial budgets by direction and reserves
  0.002 m/s for solver tolerance. The solo rush was repeated.
- A first bypass path had three build timeouts and grazed a return switch.
  Staggering the second turn by 1.75 s and clearing the jamb before merging
  removed the conflict. The measured saving includes this wait.
- A 2.5 ms probe exposed a 257 N transient on initial crate contact.
  Motor effort and collision impulse are distinct. The final approach
  brakes 6 mm early, takes up contact at 0.022 m/s and pushes at 0.205 m/s.
  Peak contact is now sampled on every physics step. Both step sizes were
  retested and the build split was rerun to set the clock.
- Review views were reframed to retain the loaded switch, the crossing and
  the partner in one image. The detail panel avoids having to move props
  for the camera. The live feeds supersede a projected camera preview.
  The HUD check initially differed across machines because the Mac used
  basic font layout. Enabling the same RAQM engine used by the encoder
  restored agreement without changing the film.

The evidence supports the chosen scripted comparison in simulation.
It does not establish real-world water resistance, heat tolerance, safety,
visual-policy generalisation or the difficulty of the original game.
