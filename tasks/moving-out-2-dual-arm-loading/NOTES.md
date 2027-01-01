# Bay 04 development and reproduction

## Brief

A large lift is followed by a scheduling problem. Two mobile Pandas collect a 772 mm cabinet at a warehouse bench, drive it through a dock door and put it on a wide platform in the truck. Each mover makes two more trips to a narrow stand. A natural control is to let one mover do its work, then the other. Can the second leave earlier while keeping the same destinations and grasping motions?

The original [proposal](https://github.com/primorLee/Game2Sim/issues/17) began with a smaller fixed-base pilot. The first PR used a tabletop rail. The [maintainer requested travel and a more representative scene](https://github.com/primorLee/Game2Sim/pull/18#issuecomment-8276538086) and [confirmed the revised prototype and native view](https://github.com/primorLee/Game2Sim/pull/18#issuecomment-8281050525). This revision replaces the tabletop numbers. The two videos use native MuJoCo views throughout. No external beauty render supplies policy observations.

## Paired results

Run [audit.py](audit.py) on [the trial table](results/trials.csv) and its traces. Each layout has one reset digest shared by the four conditions. Each pair compares the same dispatch plan with a different wait, using uncensored completions. The 75 s timeout records how long play was allowed to continue.

| Measure | Result |
|---|---|
| Staggered, seeds 6101–6116 | Mean 55.236 s, range 54.964–55.414 |
| Serial, same seeds with the deadline disabled | Mean 95.946 s, range 95.518–96.336 |
| Within-seed seconds saved | Mean 40.710, sample SD 0.168, range 40.420–40.980 |
| Within-seed percentage saved | Mean 42.43%, using each uncensored serial time as denominator |
| Final state of the timed serial policy | Three items delivered in every trial. For [6101](results/traces/lose-6101-0.jsonl), R1 enters at 72.694 s and starts lowering at 74.100 s. The deadline arrives before release and R2 is still at pickup |
| Additional layouts | Eight staggered trials on seeds 6201–6208. These do not enter the paired estimates |

The scripted baseline has access to the initial layout. The gains apply to these fixed paths, grasping skills and speed limits. An alternative controller could reduce the number of trips, try a different grasp or use other landing positions. No result here proves that the schedule is optimal or that every solo policy must fail.

## Plant and measurements

World +Y leads into the truck. All five free bodies start on a 0.535 m bench. The reference cabinet grip points are 0.520 m apart, facing upward. The robot origins start at x = ±0.76 m next to the cabinet. A shared transit to the truck is followed by two returns per mover. A single-file shelf admits cartons across its 0.336 m width. The x offsets of the bases change smoothly between the pickup bench and the truck. Motion never sets the pose of a load.

| Quantity | Choice and check |
|---|---|
| Reach | [200 layouts](results/layouts.csv) on seeds 5600–5799. Maximum horizontal reach to an initial grasp 0.613 m. Minimum nominal approach margin 0.060 m. These are geometric screens. IK checks joint ranges on the arm paths |
| Drive | Each 112 kg platform supports one Panda. World-frame velocity requests are capped at 0.84 m/s and ±0.70 rad/s. A velocity servo clips the resultant drive force at 240 N and yaw torque at ±48 Nm. Velocity limits apply to commands. Impacts can disturb the base |
| Arms | [Franka FER limits](https://frankarobotics.github.io/docs/robot_specifications.html) give 2.175 rad/s for the first four joints and 2.61 for the last three. All reference paths use the smaller bound. The Menagerie actuator limits are 87 and 12 Nm respectively. Position and speed feedforward at 500 Hz interpolate IK samples at 50 Hz. The third joint reference stays at zero |
| Grip | The maximum gap is 80 mm. Each lifting tab is 42 mm thick. The tendon stiffness is 1350 N/m and damping 32 N s/m. A 64 N tendon cap with an equal split yields at most 32 N per finger. The nominal two-pad friction bound per gripper is 2 × 32 × 1.35 = 86.4 N. This is an upper bound, separate from measured support |
| Cabinet | Mass 2.45 kg, weight 24.03 N. The drive interval covers 88,490 physics ticks across the 24 staggered wins. Both grippers supplied upward force above 0.1 N at every one of those ticks. Per-trial mean upward forces ranged from 12.016 to 12.019 N on the left and 12.016 to 12.020 N on the right. Peak tilt 0.064°. Minimum centre height minus 90 mm was 0.6938 m |
| Cartons | Each weighs about 4.71 N at mass 0.48 kg. The reference raises each by 0.263 m. Contact and dynamics determine the actual trajectory |
| Numerical checks | Across the 72 evaluation rows, maximum measured arm-joint speed 1.514 rad/s, base speed 0.7581 m/s and penetration 0.439 mm. No incidental contact flags. These exclude cargo contacts with the three work surfaces and gripper fingers |
| Visibility | 423 collision geoms are shared by the scoring and textured models. [Tests](tests/test_playback.py) compare collision masks, transforms, friction, masses, inertias, camera mounts and limits. Meshes, textures and cosmetic primitives are rendered on a separate copy of the recorded pose |

The base is a planar approximation with decorative wheels. There is no drivetrain, suspension, traction loss model, hardware latency or certified safety controller. The truck is stationary at the height of the warehouse floor. There is no physical deployment claim.

## Failure controls

[54 development runs](results/controls.csv) were kept out of the trial table. Recreate the controls with `python diagnostics.py --jobs 4` in the task folder. The two calibration plans use eight development seeds each. The grouped probes below use 5400–5403 unless otherwise marked.

| Intervention | Observation |
|---|---|
| Both carton routines leave at once | 0/4 complete. L1 and R1 first make contact at 27.022–27.454 s. The hard contact cases reached 11.96 mm penetration, so we do not interpret their impact forces as hardware measurements |
| Reduce the departure gap to 1.6 s | 4/4 complete with no incidental contacts. The conservative 2.4 s choice is one workable schedule |
| Reverse the serial order on 5400, deadline off | Finishes in 95.904 s |
| Hold the bases at the pickup bench | 0/4 complete, zero points |
| Idle one worker, either side | Neither side delivered the cabinet alone. Each trial finished with 40 points. The active worker retained its assigned two carton trips |
| Leave either gripper open but keep both robots moving | No cabinet delivery in eight attempts. These are end-grasp ablations. Other uses of a single robot remain untested |
| Keep R2 in the right hand and remove the clock | 0/4 complete, 80 points at the administrative cap |
| Keep R2 held but award entry alone | 4/4 complete with five invalid credits each. The weaker detector rewards carrying items through the footprint while still in the air |
| Leave both robots stationary on 5400 | Zero points at 75 s and no discernible drift of the cargo centres in the saved states |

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

## Reproduction

The recorded code version is `379d3af`, code digest `044383fc51`. Use the [README setup](README.md#run-it). A CPU replay of seed 6101 took about 16 seconds after installation on an AMD EPYC 7742. This is elapsed wall time. The benchmark measures simulation seconds. A second checkout reproduced all 72 entries with the official replay comparison. The separate tape audit checked all 105,300 saved samples across the 72 runs. A rerun uses the installed packages and the checked robot cache. The isolated Python 3.12 verification used local wheels and a verified cache after the server's remote download timed out. A separate empty-cache check downloaded and verified all 69 public files. The standard scoring and replay commands require no OpenGL render context. The 19 tests include an optional camera callback test that runs only with BAY_CAMERA_TEST=1. Eight tests skip when the simulation packages are absent.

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
python film.py recordings/win-6101-on.npz win.mp4 --jobs 2
python film.py recordings/lose-6101-on.npz lose.mp4 --jobs 2 --probe recordings/simultaneous-5400-on.npz
```

The main view follows the movers, with a mast or wrist view in the corner. Selected travel intervals play at 3×. Close interactions and the ends of the trials play at 1×. The source is sampled at 20 Hz plus the exact terminal tick. The published MP4s use an additional two-pass compression step to stay below 10 MB each.
