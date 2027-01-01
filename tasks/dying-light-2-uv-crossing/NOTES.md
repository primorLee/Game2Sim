# Replaying the rooftop crossing

## Reproduction

Use the variables and installation in [the quick start](README.md#run-it). Start at the Game2Sim repository root. Allow a warm Isaac Sim installation, driver 570.133.07, an RTX 4090 and the bundled Python 3.10. We ran PhysX CPU TGS on an AMD EPYC 9354. The headless runner loads AppFramework, PhysX and tensor extensions. The online client and offline renderer use SimulationApp and the same USD assets. Offline rendering never supplies motion or poses to a scoring run.

Run the following on a writable data volume. Choose a new output directory for each complete pass. The optional sweeps produce hundreds of megabytes. The checkout includes 19 state recordings and all 64 official traces. No remote recordings are needed.

```bash
OUT="$PWD/$T/recordings/check"
mkdir -p "$OUT"
G2S_RECORD="$OUT/official" "$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay
python "$T/audit.py" --all --folder "$OUT/official"
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --try shortcut --off second_plate --seeds 0-15
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --try bump --seeds 0
"$I" "$PWD/$T/stress.py" --out "$OUT/stress"
"$I" "$PWD/$T/extras.py" run --folder "$OUT/extra"
python "$T/extras.py" summarize --folder "$OUT/extra" --csv "$OUT/robustness.csv"
"$I" "$PWD/$T/response.py" --records "$OUT/official" --extra "$OUT/extra" \
    --profiles nominal light heavy --count 16 --out "$OUT/pairs"
python "$T/response.py" --summarize --out "$OUT/pairs"
```

The first command replays the four declared conditions. For a short motor comparison, run just `"$I" "$PWD/$T/response.py" --out "$OUT/quick"` followed by `python "$T/response.py" --summarize --out "$OUT/quick"`. This uses the included seed-0 state for both gates. The full sweep writes `summary.csv` and `samples.csv` for comparison with [the 96 summaries](results/response.csv) and [their time series](results/response_samples.csv).

The default `audit.py` verifies the included states against the [manifest](results/audit.json), including all 16 wins and three seed-0 controls. It reconstructs hand and plate credit, samples, scores and the clock from measurements. The full audit checks all seeds, including exact comparisons between the losing plan and its rule-off control up to exhaustion. Add `--write "$OUT/audit.json"` to record hashes after the numerical checks. The public table and event checks still run. Report the first mismatch if a platform changes the trajectory. The upstream `--replay --endings` option isolates changes of outcome. With `on_github` set to null an equipped reviewer must repeat the physical tests.

## What slows the robot down?

The feedback policy reduces requested speed to 0.08 m/s for up to seven control ticks when hand load first exceeds 0.25 N. That intervention and ordinary footfall both affect the speed trace. A before-and-after graph alone cannot identify obstacle resistance.

[response.py](response.py) replays the recorded 50 Hz gait outputs, arm requests and hand commands. It disables collision on the selected boom and its face only. The previous gate stays active when testing the second. Joint feedback, the 500 Hz torque loop, gravity and floor contacts remain enabled. The test rejects any pre-contact mismatch in torso pose and velocity or joint positions and velocities. Each pair therefore has identical targets but can develop different torques after contact. These diagnostic replays cannot earn points.

Define Δv as forward torso velocity with the gate minus velocity without the gate. Take the mean of the five 50 Hz samples in [40, 140) ms after the first left-hand contact. For displacement, take the first sample at or after 200 ms, within 20 ms. Each row below summarizes 16 seeds × 2 gates. Gates in a trial share a route.

| Beam wall | Mass excluding the face | Pairs with negative mean Δv | Median Δv | Median displacement difference |
|---|---:|---:|---:|---:|
| 0.8 mm | 1.797 kg | 32/32 | −0.0758 m/s | −9.88 mm |
| 1.2 mm | 2.685 kg | 32/32 | −0.1033 m/s | −12.94 mm |
| 1.8 mm | 4.002 kg | 32/32 | −0.1354 m/s | −17.03 mm |

For the first nominal gate of seed 0 the speed 104 ms after contact was 0.161 m/s with contact and 0.267 m/s without. A temporary speed reduction is measurable. The detector never requires reversing and no recoil animation is applied. These are simulated responses under an assumed beam section and joint model, without force-plate calibration.

## Controller and state

`env.gait.Gait` checks the network digest before creating a CPU session. Each 20 ms tick packs five samples grouped by observation term into 480 numbers. Each sample holds angular velocity, projected gravity, three requested velocities, 29 joint offsets, 29 joint velocities and the previous 29 outputs. The gait input zeros the seven left-arm position offsets and velocities because a separate controller operates those joints. Actual arm state feeds that controller. Torso motion, balance, contact forces and the other joints still affect the simulation. One inference produces joint offsets scaled by 0.25. The hands add 14 targets. PD torques are clipped to the hardware model's limits. The arm blends in gravity compensation. Only reset authors a starting pose.

| Call | Effect |
|---|---|
| `body.command(vx, vy, yaw_rate, seconds=.02)` | Request forward −0.5 to 1 m/s, lateral ±0.30 m/s and yaw rate ±0.20 rad/s. Duration 0.02–46 s, nearest 20 ms tick |
| `body.arm(angles, weight=1.)` | Latch seven left shoulder, elbow and wrist angles in radians within model limits and a weight from 0 to 1. Subsequent ticks blend the arm targets and open the left hand. Setting the target consumes no time |
| `body.curl(left, right, seconds=.20)` | Set independent hand closure fractions from 0 to 1 and request a stop for the duration. Left-arm blending can override that hand |
| `body.wait(seconds)` | Request zero base velocity for the duration. Dynamic balance remains active |
| `body.read()` | Read ideal planar odometry, velocity, joint positions, loads, wrist reach, time and game meters |
| `body.pass_x(x, y, speed)` and `guide(body, x)` | Compose the controls into waypoint tracking and a contact-sensitive reach. Only the environment recognizes a successful press |

The online callback [demo.py](demo.py) reads head RGB at 0 and 0.24 s, checks finger motion, restores the hand command, then runs the detour. Seed 0 finished in 24.50 simulated seconds with those extra actions. Observation and model inference take no simulated time. The interface is a Python callback, with no process isolation. Run unfamiliar policies in isolation.

Read NPZ files with `numpy.load(path, allow_pickle=False)`. World poses use metres and xyzw quaternions. `t`, `base`, `velocity`, `q`, `dq`, `fixtures`, `feet`, `hand_N`, `reach_m`, `stroke_mm`, `incidental_Ns`, `immunity`, `health`, `actions` and `commands` use the 50 Hz clock. `actions` holds 29 gait outputs. The 13 command fields are three velocities, two hand commands, blend weight and seven arm targets. `links` contains the 44 link poses at 25 Hz plus the terminal sample, with `link_index` mapping into `t`. The six fixtures are pad 1, gate 1, pad 2, gate 2, face 1 and face 2. A contact row gives physics step, fixture index, robot link index into `names`, impulse magnitude divided by dt in N, and travel in mm or degrees. Ground loads are aggregated per foot. `report` and `off` contain JSON.

## Cameras and video

The main films are silent H.264 at 1280×720, 25 fps. A first-person view accompanies an onboard head view and an external inset that switches to the hand. The HUD and route diagram are drawn from the recording. The last state is held for three seconds. The contact film repeats each 25 Hz sample four times. It uses the nominal seed-0 traces in the supplied CSV. Camera sampling and font rasterization can vary across machines.

Use Isaac's Python for capture and a separate environment with NumPy 1.26.4, Pillow 11.3.0, FFmpeg with libx264 and system DejaVu Sans and Mono for encoding. Capture also requires Pillow. Use the `OUT` directory above.

```bash
for PLAN in win lose; do
    LOG="$PWD/$T/results/states/$PLAN-0.npz"
    "$I" "$PWD/$T/capture.py" "$LOG" --out "$OUT/frames" --movie --samples 5
    python "$T/movie.py" "$LOG" "$OUT/frames/$PLAN-0" "$OUT/$PLAN.mp4" --crf 23
done
python "$T/contact_movie.py" "$T/results/states/win-0.npz" "$OUT/frames/win-0" \
    "$T/results/response_samples.csv" "$OUT/push.mp4"
```

## Results and development failures

- [Seed 0](results/traces/win-0-0.jsonl) loaded the first plate at 2.120 s. At 3.876 s the left thumb touched the first panel. It compressed 9.953 mm. Clearance followed at 4.86 s. UV exposure ran from 9.92 to 13.12 s. The second plate fired at 14.872 s, the second hand contact at 18.744 s and clearance at 19.50 s. The supported finish at 24.26 s left 2.24 s of reserve.
- The first pilot let the torso move a light boom. We replaced it with a hand-operated sprung face, an inertial tube model and an explicit body-push failure. The next pilot exposed a missed stop on reflected seed 10 with a 1.5 s stop window. It also counted multiple shapes on a foot too readily. The frozen version allows up to 3 s to settle and groups contacts by physics step. The reflected run now finishes in 24.58 s. The original diagnostic runs are development data.
- The 16 official wins travelled 13.723–13.903 m, spent 2.82–3.20 s in UV and finished with 2.14–2.72 s left. Neither gate registered a subsequent non-hand brush on those wins. Two additional trials recorded later brushes. Light-beam seed 6 registered 0.72763 N·s and reflected seed 4145 registered 1.40329 N·s. Both contacts came after clearance. Both rows remain in the table.
- On 64 further maps (4096–4159) we ran the policy twice per map and only changed the sign of the bay’s lateral coordinate. All 128 finished, from 23.74 to 24.46 s. The 64 maps are paired observations. These 128 are separate from the first 64 held-out trials on 400–463 and the 16 reflections on 0–15.
- Both alternative wall thicknesses passed 16/16. At 1 ms the 64 nominal endings, completion flags, timeout flags and benchmark scores all matched the 2 ms tests. Durations differed by at most 0.34 s. Trajectories are step-sensitive. Standing still failed at 14.40 s. A direct sprint without dwell failed 16/16. Unpowered balance failed after 0.288 s. The [powered control](results/stress.json) stood, walked, turned and moved its fingers.
- The timer and fixtures were chosen for this crossing. The controls test specific shortcuts. They cannot exclude every feasible direct route. The bay position is supplied and the solver consumes no simulation time while the policy thinks. The task does not measure blind search, climbing, pixel recognition, transfer to a real G1 or an original-game outcome.
