# Reproduction and physical controls

## Repeat the measurements

Follow [setup](README.md#run-it) first. The warm one-seed win took 20.43 wall seconds on the machine above, including process startup. This is one observation on that setup. Use a fresh output folder for each pass. The packaged 18 recordings cover 16 wins, a loss and the matching rule-off run. The full audit inspects all 64. The CSV records the code version used for measurements. Only the environment, policies and relevant task settings enter the runner’s code digest.

```bash
OUT="$PWD/$T/recordings/check"
mkdir -p "$OUT"
G2S_RECORD="$OUT/official" "$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay
python "$T/audit.py" --all --folder "$OUT/official"
python "$S/scan_layouts.py" "$T" --seeds 0-159
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --try shortcut --off second_plate --seeds 12000-12015
"$I" "$PWD/$T/extras.py" run --folder "$OUT/extra"
python "$T/extras.py" summarize --folder "$OUT/extra" --csv "$OUT/robustness.csv"
"$I" "$PWD/$T/response.py" --records "$OUT/official" --extra "$OUT/extra" --profiles nominal light heavy --count 16 --out "$OUT/pairs"
python "$T/response.py" --summarize --out "$OUT/pairs"
"$I" "$PWD/$T/choice.py" "$OUT/budget"
python "$T/choice.py" "$OUT/budget" --collect "$OUT/choice.csv"
"$I" "$PWD/$T/stress.py" --out "$OUT/stress"
```

For a second pass, change the recording directory to `$OUT/repeat` when replaying. Compare with `python "$T/repeat.py" "$OUT/official" "$OUT/repeat"`.

The default audit requires NumPy and verifies the shipped subset. It reconstructs the detector outcomes, clock and stop from physical samples, and checks each recording against its trace and digest. Full mode expects this build for byte comparison. Keep any new-platform mismatch, then compare the endpoint and contact logs before interpreting it. We repeated the complete official table in independent processes on the same host. See [the comparison](results/repeat.json). This is one software and CPU stack.

## What does the barrier change?

The controller itself slows to 0.08 m/s for up to seven ticks when load first exceeds 0.25 N. Velocity before contact and velocity after it would mix commanded braking with resistance.

[response.py](response.py) replays the same 50 Hz gait outputs, arm requests and hand commands. At the last control boundary before the first reported contact pair, collision with the selected beam and face alone is disabled in the comparison run. The previous gate remains live. Gravity, ground contact and joint PD feedback stay active. Commands are matched, realized torques may differ. Each pre-intervention pose, velocity and joint sample must agree exactly. A contact on the disabled obstacle or earlier divergence aborts the comparison. No paired diagnostic scores a trial.

[Raw samples](results/response_samples.csv) cover 36 frames per pair. Average the five samples 40–140 ms after first loaded touch, excluding 140 ms. Report the median across two gates on each of 16 seeds at each wall thickness. Positive x is forward. Negative `mean_dv` means slower with contact. `dx_200_ms` measures the lag at the first 50 Hz tick at or after 200 ms. A pair can enter the collision manifold before it carries a positive load. Flag differences above 0.0001 m/s or 0.01 mm in the ten preceding samples and retain all pairs. See [all 96 comparisons](results/response.csv) and [the three-model analysis](REVIEW.md). The two gates of a run are paired observations.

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

The live [example](demo.py) samples RGB twice, moves the fingers and completes the detour. It took 24.64 simulated seconds on seed 12000 including the extra commands. The callback is ordinary Python with no process isolation. Run unfamiliar code in isolation.

Load recordings with `numpy.load(path, allow_pickle=False)`. Metres, seconds, newtons, radians and xyzw quaternions are used unless the key states another unit. At 50 Hz record root state, joints, commands, meters, benchmark score, hand signal, support loads and six fixtures (tread 1, beam 1, tread 2, beam 2, face 1, face 2). `links` is sampled at 25 Hz plus the final state. `link_index` indexes the 50 Hz trace. Contacts report the physical step, fixture index, robot link, impulse magnitude per second and travel in mm or degrees. `report` contains JSON events and the verdict. The 13 commands are three velocities, two hand fractions, arm weight and seven arm angles. The 29 gait outputs are in `actions`.

## Decisions and limitations

The formal schedule fixes the charge to isolate a same-dwell choice. The matched direct plan therefore pays for a wait outside UV. That design alone cannot show whether a faster direct trip could win. The 280 additional trials include a no-wait sprint, a body strike, a waived-plate control, reflected bays, thin and thick beams and four 1 ms repeats. Treat the 60 new layouts and their reflections as 60 pairs. Seeds 0–159 are for development scans. Seeds 12000–12015 are the public table and 13000–13059 test new geometry. The daylight cycle, boosting items, crowding and adversaries are omitted. We did not optimize a real game's fastest route.

[choice.py](choice.py) separately pairs the UV route with a direct sprint. Rank a survival above any failure, then prefer the faster survival. This additional objective is explicitly local. The initial comparison uses 13.4, 18 and 26 s of immunity on the declared seeds. After looking at sprint durations, we added an exploratory 16 s setting on new seeds 13060–13075. The optional launcher sets only the initial charge and refill ceiling before reset, restores both after each run and never disables darkness loss. It runs one stage at a time. The collector reconstructs the game meters from the full paths. Unlike the formal causal comparison, this practical baseline also changes the pace and dwell.

The first version used a torso strike. A later version indexed joint compensation without skipping the floating base wrench. [The regression test](tests/test_gravity.py) protects the six-entry offset. A reflected development run missed the earlier short stop window. The current plan permits three seconds to settle. Removing a gate at reset also changed motion before contact on an earlier heavy trial. The current control switches collision immediately before the contact interval. At 1 ms the seed 12000 loss no longer earned the second plate before expiry. At 2 ms that trigger came at 14.390 s, just before death at 14.400 s. The terminal verdict agrees but the partial score differs.

The Isaac AppFramework sometimes aborted with a thread-local storage error during concurrent batches. The CPU-only process can also emit graphics and CUDA initialization warnings. We resumed missing trials on the same seeds, retained their originals where complete and checked the merged table. The GPU renderer ran separately.

## Cameras and video

Live and recorded modes share the Isaac RTX scene. Blender made meshes only. With Pillow available to Isaac and NumPy, Pillow, DejaVu fonts and FFmpeg with libx264 for the encoder, run the following.

```bash
for PLAN in win lose; do
  LOG="$PWD/$T/results/states/$PLAN-12000.npz"
  "$I" "$PWD/$T/capture.py" "$LOG" --out "$OUT/frames" --movie --samples 4
  python "$T/movie.py" "$LOG" "$OUT/frames/$PLAN-12000" "$OUT/$PLAN.mp4" --crf 23
done
python "$T/contact_movie.py" "$T/results/states/win-12000.npz" "$OUT/frames/win-12000" "$T/results/response_samples.csv" "$OUT/push.mp4"
```

The player view includes an onboard head inset and external view. Films are silent H.264 at 1280×720 and 25 fps. The last pose is held for three seconds so the verdict is readable. The encoder and exposure can change pixels across machines.
