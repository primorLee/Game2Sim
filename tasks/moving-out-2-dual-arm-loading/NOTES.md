# Bay 04 development and reproduction

## Brief

A large lift is followed by a scheduling problem. Two mobile robots (Franka Panda on both) collect a 772 mm cabinet at a warehouse bench, drive it through a dock door and set it down and push it past a line on the truck deck. Each mover makes two more trips to a narrow stand. A natural control is to let one mover do its work, then the other. Can the second leave earlier while keeping the same destinations and grasping motions?

The original [proposal](https://github.com/primorLee/Game2Sim/issues/17) began with a smaller fixed-base pilot. The first PR used a tabletop rail. The [maintainer requested travel and a more representative scene](https://github.com/primorLee/Game2Sim/pull/18#issuecomment-8276538086) and [confirmed the revised prototype and native view](https://github.com/primorLee/Game2Sim/pull/18#issuecomment-8281050525). This revision replaces the tabletop numbers. The two videos use native MuJoCo views throughout. No external beauty render supplies policy observations.

The [2 January review](https://github.com/primorLee/Game2Sim/pull/18#issuecomment-8299661023) prompted the change to three arm models and a separate push. One policy controls the pair. The left mover takes one end and L1/L2. Its partner takes the other end and R1/R2. The baselines fix these roles. Scoring is independent of robot identity. Both arms change together across variants.

## Paired results

[Trial table](results/trials.csv) · [trace and tape audit](audit.py) · [separate development runs](results/controls.csv)

On 6101–6116, mean completion times were 68.8648 s for staggered departures and 115.4172 s for serial departures with only the deadline disabled. The paired saving averaged 46.5525 s (sample SD 0.1558 s, range 46.26–46.84 s), about 40.33% of serial elapsed time. The timed serial runs stopped at 92 s with a mean 72.5/100. Using those censored times as serial completions would understate the gap. All eight additional layouts (6201–6208) were run with the staggered plan only.

Trip timing is nearly identical by design. One feedforward schedule is used on all three bodies. The physical settling time can differ. The matched runs measure dispatch on the same routes. They do not establish which arm is fastest or how well a vision model transfers. Seeds vary pickup Y positions over 150 mm for the cabinet and 154 mm for each carton, plus lateral offsets and destinations. Room geometry and the manifest are fixed.

## Plant and measurements

World +Y leads into the truck. All five free bodies start on a 0.535 m bench. The reference cabinet grip points are 0.520 m apart, facing upward. The robot origins start at x = ±0.76 m next to the cabinet. A shared transit to the truck is followed by two returns per mover. A single-file shelf admits cartons across its 0.336 m width. The x offsets of the bases change smoothly between the pickup bench and the truck. Motion never sets the pose of a load.

| Quantity | Choice and check |
|---|---|
| Reach | [200 layouts](results/layouts.csv) on seeds 5600–5799. Maximum horizontal reach to an initial grasp 0.613 m. Minimum nominal approach margin 0.042 m. These are geometric screens. IK checks joint ranges on the arm paths |
| Drive | Each 112 kg platform supports one arm and a Panda Hand. World-frame velocity requests are capped at 0.84 m/s and ±0.70 rad/s. A velocity servo clips the resultant drive force at 240 N and yaw torque at ±48 Nm. Velocity limits apply to commands. Impacts can disturb the base |
| Arms | [Arm adapter](env/arm.py). Franka Panda. The IK planner checks per-joint reference speeds and position limits. The [scripted plan](env/motion.py) interpolates at 500 Hz from 50 Hz IK samples |
| Grip | The maximum gap is 80 mm. Each lifting tab is 42 mm thick. The tendon stiffness is 1350 N/m and damping 32 N s/m. A 64 N tendon cap with an equal split yields at most 32 N per finger. The nominal two-pad friction bound per gripper is 2 × 32 × 1.35 = 86.4 N. This is an upper bound, separate from measured support |
| Cabinet carry | 2.45 kg, about 24.03 N. Across 24 staggered wins, each hand exerted upward force above 0.1 N on all 84,940 drive ticks. Per-hand trial means fall between 12.016 and 12.020 N. Peak tilt 0.063°. Minimum centre height minus 90 mm is 0.6938 m |
| Cabinet slide | After release the hands lower behind the cabinet with a 54 mm gap and push along +Y with both bases commanded to stop. Over 2.48 s the advance is 0.1861–0.2553 m. Minimum integrated forward impulse per gripper is 10.399 N·s. Both exceed 0.1 N together on 883–909 of 1,240 ticks. Deck contact is measured on 1127–1164 ticks. Solved contacts can unload briefly. The centre stays within 0.141 mm of 625 mm |
| Cartons | Each is 0.48 kg. Commanded rise is 263 mm. Grasp failures leave cartons free to fall |
| All 72 rows | Maximum arm speed 1.0076 rad/s. Peak ratio to individual joint speed ceilings 46.33%. Maximum base speed 0.7592 m/s and penetration 0.662 mm. No incidental contact flags. These exclude normal finger and work-surface contacts |
| Visibility | [Tests](tests/test_playback.py) compare inertias, limits, camera mounts and collision parameters between physics and textured models. The renderer copies the pose and cannot modify the trial |

The [Franka FER reference](https://frankarobotics.github.io/docs/robot_specifications.html) gives velocity limits of 2.175 and 2.61 rad/s for the first four and last three joints. Panda retains the Menagerie 87/12 Nm arm limits. The [iiwa 14](https://www.kuka.com/-/media/kuka-downloads/imported/8350ff3ca11642998dbdc81dcc2ed44c/0000246833_en.pdf?hash=DE684100A66E9D16E4777318889B67E4&rev=59bb52b77ea24187a00e205042b0114a#page=1) uses 85, 85, 100, 75, 130, 135 and 135 degrees/s. The [seven-axis Gen3](https://www.kinovarobotics.com/uploads/User-Guide-Gen3-R07.pdf#page=103) uses 1.39 rad/s for joints 1–4 and 1.22 for 5–7. Modelled servo torque ceilings in Nm are [120, 120, 80, 80, 30, 20, 20] and [39, 39, 39, 39, 9, 9, 9] respectively. These are simulation settings. The common hand fits the latter two models at fixed flange transforms. Mount strength, electronics and real driver compatibility are untested.

The cabinet and deck use a sliding friction parameter of 0.34. The lip extends the contact surface outside the marked zone. During development the hand could hook the cabinet on withdrawal, and close carton placements could bring iiwa links into contact. Adjusting the push height, moving the supports clear of the bases and spacing target centres 288 mm apart resolved those cases in evaluation. The geometric screen on 200 starts does not prove all seeds feasible. The planar drive has no tyre, tipping, suspension or delay model. Background pallets, trim and lights are fixed.

## Failure controls

The 58 runs in [controls.csv](results/controls.csv) include eight uncapped pairs on 5400–5407 to set the clock. Regenerate them with `python diagnostics.py --jobs 4` in this folder. Unless noted, the other probes use 5400–5403. The largest development penetration was 12.867 mm. Avoid interpreting these impacts as hardware forces.

| Intervention | Observation |
|---|---|
| Launch both at once | 0/4 complete. L1 hits R1 first in every case |
| Delay by 1.6 s | 4/4 complete. The reference's 2.4 s gap is one workable solution |
| Reverse the serial order, deadline off on 5400 | Finishes at 115.096 s |
| Hold the post-release poses through the push interval | 0/4 complete, all at 80 points. The cabinet remains short while the cartons qualify. A different direct-placement policy is legal |
| Park both bases | 0/4 complete, zero points |
| Idle one mover or leave one hand open | 0/4 per side and intervention, all at 40 points. Neither end grip alone completes the cabinet delivery on these paths. Other single-robot strategies remain untested |
| Keep the last carton held and remove the deadline | 0/4 complete, 80 points at the 135 s cap |
| Hold that carton and accept entry alone | 4/4 complete with five invalid credits each. Entry alone counts loads in flight |
| No action on 5400 | Zero points at 92 s |

### Verify the no-push comparison

The [review of 057baad](https://github.com/primorLee/Game2Sim/pull/18#discussion_r5121498470) identified a one-sided intervention. The old scheduler dropped the duplicate right-hand event **before** modifying the right trajectory. Those four development controls are withdrawn. Their score alone could not detect this error.

In 46c5b5e the trajectory change precedes event filtering. Both sets of 12 action channels stay at their post-release commands during the entire 3,540-tick interval (7.08 s). [The regression test](tests/test_reset.py) checks the two command streams at every tick and verifies that the ordinary push still works after the control. [The tape audit](check_no_push.py) compares the sampled actions against the schedule, checks the 500 Hz contact transitions, cabinet position and missing item, and identifies each tape by SHA-256. The old right-arm trajectory fails this comparison.

To repeat the check, run `python diagnostics.py --jobs 4` in this task and then `python check_no_push.py`. Alternatively, extract the [twelve corrected recordings](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v2/no-push-controls.zip) and run `python check_no_push.py /path/to/panda`. Compare with [no_push.csv](results/no_push.csv). The two grippers stay clear of the cabinet. All four cartons earn credit and only the cabinet stays short. All 58 controls and 72 trial rows were regenerated. The 72 scored trajectories and the filmed collision probe have the same file hashes as before.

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
- `qpos` and `qvel` contain two blocks of 12 robot coordinates. Each starts with x and y displacement from its base origin (±0.76, −1.45 m) and yaw. Seven arm angles and two finger slides follow. Velocities use the same order. `instruction`, `score` and `seconds_left` provide the public task state. The score comes from the previous physics tick.
- [driver](env/tools.py) takes seven joint targets in radians, full jaw opening in metres, optional `vx`, `vy` in world m/s and `turn` in rad/s. It returns seven targets, mean finger slide, drive velocities, turn and a reserved zero. Concatenate left then right. References are held for 100 ms while low-level feedback runs at 500 Hz. The robot can miss or slip. The callback gets no success bit.

A direct callable passed to `run` or `simulate` can now be recorded using the default options. [The recorder](env/record.py) gives a callback a neutral name and serializes only a structured schedule request. The callback's code and closure stay out of the tape. The interruption test exercises a partial recording.

## Reproduction

Code version `46c5b5e`, digest `dfb40b83b7`. See the [README setup](README.md#run-it). Replaying win 6101 took about 19 wall seconds on an AMD EPYC 7742 CPU after setup. A second checkout with an isolated Python 3.12 environment reproduced all 72 rows under the full official comparison. The separate tape audit checked 128,956 samples in 72 recordings. Verification used a local wheelhouse and a hash-checked cache on the compute host. An empty-cache download on another machine verified the 69 shared files, 15 iiwa files and 10 Gen3 files. A task fetches only the sets it needs.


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

The 23 tests per folder include an optional camera test (set BAY_CAMERA_TEST=1). Twelve skip without simulation packages. Both the policy and the films use MuJoCo's native renderer. A wrist or mast inset follows the active operation. The main picture has a movable spectator camera. Travel plays at up to 3× with the factor displayed. The tape contains 20 samples per second and the last simulation tick. Videos hold the final state for two seconds. Only the Panda loss adds the separately labelled collision excerpt. No external scene renderer supplies any frames.
