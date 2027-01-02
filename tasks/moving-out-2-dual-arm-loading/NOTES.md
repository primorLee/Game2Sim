# Bay 04 development and reproduction

## Brief

A large lift is followed by a scheduling problem. Two mobile robots (Franka Panda on both) collect a 772 mm cabinet at a bench inside the pickup room, drive it through a dock door and set it down and push it past a line on the truck deck. Each mover makes two more trips to a narrow stand. A natural control is to let one mover do its work, then the other. Can the second leave earlier while keeping the same destinations and grasping motions?

The original [proposal](https://github.com/primorLee/Game2Sim/issues/17) began with a smaller fixed-base pilot. The first PR used a tabletop rail. The [maintainer requested travel and a more representative scene](https://github.com/primorLee/Game2Sim/pull/18#issuecomment-8276538086) and [confirmed the revised prototype and native view](https://github.com/primorLee/Game2Sim/pull/18#issuecomment-8281050525). This revision replaces the tabletop numbers. The two videos use native MuJoCo views throughout. No external beauty render supplies policy observations.

The [2 January review](https://github.com/primorLee/Game2Sim/pull/18#issuecomment-8299661023) prompted the change to three arm models and a separate push. One policy controls the pair. The left mover takes one end and L1/L2. Its partner takes the other end and R1/R2. The baselines fix these roles. Scoring is independent of robot identity. Both arms change together across variants.

## Paired results

The 16 matched layouts give 77.08 s mean completion with the right departure delayed by 2.4 s and 130.22 s with serial trips and only the deadline off. The mean paired saving is 53.14 s (sample SD 0.98 s, range 51.72–54.78 s), or 40.81% of serial time. Under the 105 s clock, serial trips averaged 75 points and never finished. Timeout is a censored observation. Only the eight extra staggered wins use 6201–6208.

The same path generator serves all three pairs. Timing differences between robot models mostly reflect contact settling. This tests scheduling on matched paths. It does not rank arms. The room stays fixed. A seeded ±325 mm row displacement combines with independent grasp and target offsets. The cabinet moves 641 mm between seeds 6105 and 6116. [Table](results/trials.csv) · [audit](audit.py) · [controls](results/controls.csv).

## Plant and measurements

World +Y leads into the truck. All five free bodies start on a 0.535 m bench. The reference cabinet grip points are 0.520 m apart, facing upward. The robot origins start at x = ±0.76 m next to the cabinet. A shared transit to the truck is followed by two returns per mover. A single-file shelf admits cartons across its 0.336 m width. The x offsets of the bases change smoothly between the pickup bench and the truck. Motion never sets the pose of a load.

| Quantity | Choice and check |
|---|---|
| Reach | [200 layouts](results/layouts.csv) on seeds 5600–5799. Maximum horizontal reach to an initial grasp 0.613 m. Minimum nominal approach margin 0.042 m. These are geometric screens. IK checks joint ranges on the arm paths |
| Drive | Each 112 kg platform supports one arm and a Panda Hand. World-frame velocity requests are capped at 0.84 m/s and ±0.70 rad/s. A velocity servo clips the resultant drive force at 240 N and yaw torque at ±48 Nm. Velocity limits apply to commands. Impacts can disturb the base |
| Arms | [Arm adapter](env/arm.py). Franka Panda. The IK planner checks per-joint reference speeds and position limits. The [scripted plan](env/motion.py) interpolates at 500 Hz from 50 Hz IK samples |
| Grip | The maximum gap is 80 mm. Each lifting tab is 42 mm thick. The tendon stiffness is 1350 N/m and damping 32 N s/m. A 64 N tendon cap with an equal split yields at most 32 N per finger. The nominal two-pad friction bound per gripper is 2 × 32 × 1.35 = 86.4 N. This is an upper bound, separate from measured support |
| Cabinet carry | 2.45 kg including the rigid transport case. In 24 wins, both hands exert upward force above 0.1 N on all 104,410 transport steps. Across the three pairs the per-hand means span 12.015–12.020 N. Peak tilt at most 0.102°. Minimum centre height minus 90 mm at least 0.6937 m |
| Cabinet slide | The bases brake and open jaws push for 2.48 s. Across the three pairs the cabinet advances 185.1–256.9 mm with at least 10.238 N·s forward impulse per gripper. Contact can briefly unload. The centre stays within 0.158 mm of 625 mm during pushing |
| Cartons | Each is 0.48 kg with 263 mm commanded lift. The rigid tab is fixed to the sealed package |
| Evaluation | Across all 216 trials the fastest base reaches 0.7581 m/s, the highest measured joint speed is 1.2294 rad/s and the largest speed fraction is 88.445%. Maximum penetration 0.691 mm, zero incidental contact ticks. These figures exclude diagnostic failures |
| Visibility | [Tests](tests/test_playback.py) compare inertias, limits, camera mounts and collision parameters between physics and textured models. The renderer copies the pose and cannot modify the trial |

The [Franka FER reference](https://frankarobotics.github.io/docs/robot_specifications.html) gives velocity limits of 2.175 and 2.61 rad/s for the first four and last three joints. Panda retains the Menagerie 87/12 Nm arm limits. The [iiwa 14](https://www.kuka.com/-/media/kuka-downloads/imported/8350ff3ca11642998dbdc81dcc2ed44c/0000246833_en.pdf?hash=DE684100A66E9D16E4777318889B67E4&rev=59bb52b77ea24187a00e205042b0114a#page=1) uses 85, 85, 100, 75, 130, 135 and 135 degrees/s. The [seven-axis Gen3](https://www.kinovarobotics.com/uploads/User-Guide-Gen3-R07.pdf#page=103) uses 1.39 rad/s for joints 1–4 and 1.22 for 5–7. Modelled servo torque ceilings in Nm are [120, 120, 80, 80, 30, 20, 20] and [39, 39, 39, 39, 9, 9, 9] respectively. These are simulation settings. The common hand fits the latter two models at fixed flange transforms. Mount strength, electronics and real driver compatibility are untested.

The cabinet and deck use a sliding friction parameter of 0.34. The lip extends the contact surface outside the marked zone. During development the hand could hook the cabinet on withdrawal, and close carton placements could bring iiwa links into contact. Adjusting the push height, moving the supports clear of the bases and spacing target centres 288 mm apart resolved those cases in evaluation. The geometric screen on 200 starts does not prove all seeds feasible. The planar drive has no tyre, tipping, suspension or delay model. Background pallets, trim and lights are fixed.

## Failure controls

Regenerate [58 diagnostics](results/controls.csv) with `python diagnostics.py --jobs 4` in this task folder. Eight pairs use seeds 5400–5407 without the clock. The other controls use 5400–5403 unless stated otherwise. The largest reported penetration in this model's diagnostic runs is 11.969 mm. Impacts in intentionally failing runs can exceed the nominal reference speeds. These measurements are unsuitable for estimating hardware impact loads.

| Intervention | Observation |
|---|---|
| Launch both at once | 0/4 complete. L1 hits R1 first in each run |
| Delay by 1.6 s | 4/4 complete. The 2.4 s reference is one workable schedule |
| Reverse the serial order, deadline off on 5400 | Finishes at 129.816 s |
| Omit the push on both sides | All four tests end at 80 points with the case short |
| Park both bases | 0/4, zero points |
| Idle one mover or leave one hand open | 0/4 per side and intervention. The cabinet is missing. A different solo strategy might work |
| Keep the last carton held and remove the deadline | 0/4 at 80 points at the 175 s cap |
| Hold that carton and accept entry alone | 4/4 complete with five invalid credits each |
| No action on 5400 | Zero points at 105 s |

**Failure retained.** In development at `40f7a65`, the Gen3 pair on simultaneous seed 5402 continued squeezing after wrist contact. The maximum reported depth of 317.234 mm is nonphysical. In `dbd2042` opposing robot contact commands a joint hold, open grippers and zero base velocity. On that same attempt the stop fired at 41.748 s, peak depth fell to 7.846 mm and the trial still timed out. All three trial tables and all controls were regenerated. The trigger is independent of seed and plan. No rule, object pose, clock or score is overridden. See the [incident comparison](../moving-out-2-dual-arm-loading/results/self-check/incident.csv).

### Verify the no-push comparison

The [review of 057baad](https://github.com/primorLee/Game2Sim/pull/18#discussion_r5121498470) identified a one-sided intervention. The old scheduler dropped the duplicate right-hand event **before** modifying the right trajectory. Those four development controls are withdrawn. Their score alone could not detect this error.

Since 46c5b5e the trajectory change precedes event filtering. Both sets of 12 action channels stay at their post-release commands during the entire 3,540-tick interval (7.08 s). [The regression test](tests/test_reset.py) checks the two command streams at every tick and verifies that the ordinary push still works after the control. [The tape audit](check_no_push.py) compares the sampled actions against the schedule, checks the 500 Hz contact transitions, cabinet position and missing item, and identifies each tape by SHA-256. The old right-arm trajectory fails this comparison.

To repeat the check, run `python diagnostics.py --jobs 4` in this task and then `python check_no_push.py`. Alternatively, extract the [twelve corrected recordings](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v3/no-push-controls.zip) and run `python check_no_push.py /path/to/panda`. Compare with [no_push.csv](results/no_push.csv). The two grippers stay clear of the cabinet. All four cartons earn credit and only the cabinet stays short. All 58 controls and 72 trial rows were regenerated. The v3 archives supersede the shorter route and older camera views.

## Camera policy

In [policies/plans.py](policies/plans.py), a function may return a callback instead of a schedule request. For example, add the following stationary driver, or use the supplied `camera_idle`. For a headless Linux host install OSMesa and select `MUJOCO_GL=osmesa` before importing MuJoCo.

```python
def inspect_bay(robot):
    import numpy as np
    from env.tools import driver

    def act(obs):
        q = obs["qpos"]
        left = driver(q[3:10], 0.076)
        right = driver(q[15:22], 0.076)
        return np.concatenate([left, right])

    return act
```

Run `python "$S/run_trials.py" "$T" --try inspect_bay --seeds 5400` from the root. The library imports this function and calls its returned policy every 50 simulation steps. Adding code under `policies/` changes the version digest, so experiment on a copy. The existing `nothing` uses the fast state-only path for the stationary control.

- `rgb` contains four 480 × 320 uint8 colour frames named `Lcam`, `Lwrist`, `Rcam` and `Rwrist`. The first camera on each side looks over the load from a rigid mast. The wrist view is carried by the hand. Occlusions by the arms, fingertips and cargo are real.
- `qpos` and `qvel` contain two blocks of 12 robot coordinates. Each starts with x and y displacement from its base origin (±0.76, −2.68 m) and yaw. Seven arm angles and two finger slides follow. Velocities use the same order. `instruction`, `score` and `seconds_left` provide the public task state. The score comes from the previous physics tick.
- [driver](env/tools.py) takes seven joint targets in radians, full jaw opening in metres, optional `vx`, `vy` in world m/s and `turn` in rad/s. It returns seven targets, mean finger slide, drive velocities, turn and a reserved zero. Concatenate left then right. References are held for 100 ms while low-level feedback runs at 500 Hz. The robot can miss or slip. The callback gets no success bit.

A direct callable passed to `run` or `simulate` can now be recorded using the default options. [The recorder](env/record.py) gives a callback a neutral name and serializes only a structured schedule request. The callback's code and closure stay out of the tape. The interruption test exercises a partial recording.

## Reproduction

Recorded at `dbd2042`, digest `3460baf472`. Follow [README setup](README.md#run-it). The clean-clone test used Python 3.12, pinned wheels and hash-verified model downloads cached locally. See the [measurements](../moving-out-2-dual-arm-loading/results/self-check.md) for exact replay counts, hardware, runtime and evidence.

```bash
python "$S/scan_layouts.py" "$T" --seeds 5600-5799
python "$S/run_trials.py" "$T" --replay
python "$T/audit.py" --tapes "$T/recordings"
(cd "$T" && python -S -m unittest discover -s tests -t .)
(cd "$T" && MUJOCO_GL=osmesa BAY_CAMERA_TEST=1 python -m unittest discover -s tests -t .)
```

To generate the table in a fresh copy without results, use `run_trials.py` once with the declared defaults, then with `--only win --seeds 6201-6208`. Development diagnostics are stored separately. Rerunning does not require the published recordings.

**Video playback.** With Pillow, DejaVu Sans, FFmpeg with libx264 and a working MuJoCo renderer installed, put the [archived NPZ files](RECORDINGS.md) in `recordings/` in the task folder. Then run these commands from that folder.

```bash
export MUJOCO_GL=osmesa
python pictures.py recordings/win-6101-on.npz
python film.py recordings/win-6101-on.npz win.mp4 --jobs 2
python film.py recordings/lose-6101-on.npz lose.mp4 --jobs 2 --probe recordings/simultaneous-5400-on.npz
```

The 26 tests per folder include an optional camera test (set BAY_CAMERA_TEST=1). Tests requiring MuJoCo skip without simulation packages. Both the policy and the films use MuJoCo's native renderer. A wrist or mast inset follows the active operation. The main picture has a movable spectator camera. Travel plays at up to 3× with the factor displayed. The tape contains 20 samples per second and the last simulation tick. Videos hold the final state for two seconds. Only the Panda loss adds the separately labelled collision excerpt. No external scene renderer supplies any frames.
