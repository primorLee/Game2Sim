# Replaying the rooftop crossing

## Reproduction

Use the variables and installation in [the quick start](README.md#run-it). Start at the Game2Sim repository root. Allow a warm Isaac Sim installation, driver 570.133.07, an RTX 4090 and the bundled Python 3.10. The corrected runs used PhysX CPU TGS on an Intel Xeon Platinum 8358P. The headless runner loads AppFramework, PhysX and tensor extensions. The online client and offline renderer use SimulationApp and the same USD assets. Offline rendering never supplies motion or poses to a scoring run.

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

[response.py](response.py) replays the recorded 50 Hz gait outputs, arm requests and hand commands. Just before the 20 ms control interval containing the first recorded contact pair, it turns off collision on the selected boom and its face only. The run must record no contact with either disabled shape. The previous gate stays active when testing the second. Joint feedback, the 500 Hz torque loop, gravity and floor contacts remain enabled. Every 50 Hz sample before that interval must match torso pose, velocity, joint positions and joint velocities exactly. The replay keeps the motor requests fixed while feedback torques can change. These diagnostic replays cannot earn points.

An earlier control removed the shapes at reset. Heavy seed 13 then diverged 28 ms before the first reported pair at gate 2. We discarded that procedure for all 96 controls. All controls in the table use the late switch and pass the equality check. At most 84 ms separates the first pair, which can carry zero impulse, from the first loaded hand sample. Within that window the largest pre-load differences in the samples were 0.0000874 m/s and 0.009537 mm. The sample checks bound this pre-load drift by 0.0001 m/s and 0.01 mm. We retain both values per pair and the time offset in [the summary](results/response.csv).

Define Δv as forward torso velocity with the gate minus velocity without the gate. Take the mean of the five 50 Hz samples in [40, 140) ms after the first loaded left-hand contact. For displacement, take the first sample at or after 200 ms, within 20 ms. Each row below summarizes 16 seeds × 2 gates. Gates in a trial share a route.

| Beam wall | Mass excluding the face | Pairs with negative mean Δv | Median Δv | Median displacement difference |
|---|---:|---:|---:|---:|
| 0.8 mm | 1.797 kg | 32/32 | −0.0426 m/s | −7.34 mm |
| 1.2 mm | 2.685 kg | 32/32 | −0.0695 m/s | −10.94 mm |
| 1.8 mm | 4.002 kg | 32/32 | −0.0960 m/s | −14.30 mm |

For the first nominal gate of seed 0 the speed 104 ms after contact was 0.217 m/s with contact and 0.341 m/s without. A temporary speed reduction is measurable. The detector never requires reversing and no recoil animation is applied. These are simulated responses under an assumed beam section and joint model, without force-plate calibration.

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

The online callback [demo.py](demo.py) reads head RGB at 0 and 0.24 s, checks finger motion, restores the hand command, then runs the detour. With those extra commands seed 0 finished in 24.72 simulated seconds. Observation and model inference take no simulated time. The interface is a Python callback, with no process isolation. Run unfamiliar policies in isolation.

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

- Revision `777d7e3` used joint indices directly in the gravity vector. The vector begins with six floating-base entries. The corrected controller offsets all joint indices by six. We kept the route, limits, seeds and scoring fixed, added a regression test and regenerated all outcomes, motor controls, plots and movies. The first version remains available in Git history.
- [Seed 0](results/traces/win-0-0.jsonl) loaded the first plate at 2.120 s. The first left-hand load was at 3.836 s, the face compressed 11.279 mm and the gate cleared at 4.66 s. The UV interval was 9.92–13.06 s. The next plate fired at 14.808 s, the second hand load at 18.420 s and clearance at 19.44 s. The supported finish at 23.96 s left 2.48 s of immunity.
- The first pilot allowed a torso push. We added the sprung face, inertial beam and body-contact check. A later pilot missed the stop on reflected seed 10 with a 1.5 s stop window. The controller now allows 3 s and groups foot reports by physics step. That reflection finished in 24.00 s.
- The 16 official wins travelled 13.719–13.925 m, spent 2.86–3.24 s in UV and finished with 2.12–2.80 s left. All 32 openings required the left hand. Four wins had later right-elbow or upper-arm contact with the moving gate. Seed 4 registered 0.84124 N·s at the first gate, seed 8 registered 0.59770 N·s there, seed 10 registered 0.77987 N·s at the second and seed 12 registered 0.29771 N·s at the first. These contacts started at least 1.34 s after credit. This is a hand-opening test and does not require a contact-free exit.
- In the [352 extra runs](results/robustness.csv) there were 37 post-clearance brushes, up to 1.96269 N·s. The column `later_brush_Ns` retains them. All 64 reserved seeds (400–463) and the 16 reflections of seeds 0–15 finished. In a separate test we ran 64 more maps (4096–4159) twice, reversing the bay's lateral coordinate. All 128 finished in 23.84–24.82 s. These form 64 matched pairs. The route and game parameters were fixed before these tests. The index correction followed the first evaluation, so these maps are reused tests of this revision.
- Both alternative wall thicknesses passed 16/16. Halving the step to 1 ms preserved all 64 endings, completion and timeout flags. The scores matched in 63/64. The direct route on seed 6 exhausted health in both runs but scored 40 at 1 ms and 60 at 2 ms. The second tread at 2 ms fired at 14.324 s, before health ran out at 14.400 s. On the paired 1 ms decay-off route it fired at 14.403 s, three milliseconds too late for the timed route. Check `pad2_s` in the extra table. Durations differed by up to 0.38 s. A direct sprint without dwell failed 16/16. The unpowered body fell after 0.288 s. The [powered control](results/stress.json) stood, walked, turned and moved its fingers.
- The timer and fixtures were chosen for this crossing. The controls test specific shortcuts. They cannot exclude every feasible direct route. The bay position is supplied and the solver consumes no simulation time while the policy thinks. The task does not measure blind search, climbing, pixel recognition, transfer to a real G1 or an original-game outcome.
