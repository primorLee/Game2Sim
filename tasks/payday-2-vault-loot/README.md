# PAYDAY 2 · Five trips to the van

A **Clearpath Ridgeback + Franka Emika Panda** must pull a lever, take five heavy bags out of a steel vault and return to the loading bay. Each trip crosses two gaps in the marble cover. A guard and a camera watch the gaps on different schedules, so an opening on the first trip says little about the next one.

![The robot waits, opens the vault, lifts a bag and loads the van](results/win.webp)

## Task

| | |
|---|---|
| ID | `payday-2-vault-loot` · [Game2Sim proposal 34](https://github.com/primorLee/Game2Sim/issues/34) |
| Ability | Awareness of others |
| Decision | Leave cover now or wait until the next crossing is safe, including the slower return with a load. |
| Author | `@xsb2lyang` proposed the task, selected the robot and defined the experimental and visual requirements. |
| Basis | [Rules, sources and adaptations](RULES.md) · [Asset provenance](ASSETS.md) · [Robot measurements](NOTES.md#measurements-of-the-robot) |

**Goal.** Complete seven scored sub-goals with four kinds of action. Pull the vault release, deliver each of the five bags by its handle to the van deck and stop on the extraction mark. The lever earns 10 benchmark points, each settled bag 15, and escape 15. Five deliveries and escape give the full extraction score of 6. The shutter takes time to clear. A dropped bag can end the run. Breaking the service hall's light curtain triggers a separate alarm.

## Environment

The bank measures 15.8 × 7.6 × 3.8 m. Three marble columns separate the robot's route from an 80 kg articulated guard. The loading bay is screened from the patrol. A wall separates the laser route from the lobby. The 460 kg shutter, 0.48 kg lever and five 1.2 kg bags all respond to contacts. The hand closes on 54 mm handles and carries the bags by friction.

- **Robot.** One wheeled platform with the native NVIDIA RidgebackFranka articulation, seven arm joints and a two-finger Franka Hand. [Joint order and limits](env/robot.py) and [actuator settings](env/isaac/robot.py) use metres, radians, seconds, newtons and newton-metres.
- **Engine.** Isaac Sim 5.1.0 with Isaac Lab 2.3.2 and Python 3.11. PhysX runs on the CPU at 200 Hz. We used a Xeon Platinum 8558P host with an RTX PRO 6000 for camera and film work. The full simulator is required, so `on_github` is null.
- **Start.** The robot starts empty at the dock. A seed can mirror the floor plan across its long axis. It also changes portal width and position, pillar sizes and positions, lever side, two table locations, bag placements, dock alignment, patrol direction and time offsets of both observers. Seeds 20–35 set the clock, 0–15 form the declared test, and 100–103 test additional layouts. No policy was trained. The [layout scan](results/layouts.csv) covers 0–159.
- **Observations.** `observe()` returns measured `q`, `dq` and a HUD with clock, deadline, detection fraction, latch state, bag count, scores and termination. Construct with `render=True` and call `observe(render=True)` to add RGB uint8 arrays under `rgb`. The fixed lobby `overview` is 1280 × 720. The mast `robot_head` and hand `robot_wrist` are 640 × 360 each. No seed, timetable, object coordinates, force, grasp label or detector internals appear in observations.
- **Actions.** `step(q, dq)` accepts 12 target positions and feedforward velocities every 10 ms in [JOINTS order](env/robot.py). The first three are floor x, y and yaw, then seven arm angles and two finger openings. Velocities default to zero. Joint drives track the requests with finite force and speed. The clock pauses between calls, including during policy inference and rendering.
- **Approximations.** Three planar drives stand in for wheel and roller dynamics. The arm has gravity compensation. The bags and straps are rigid. The guard has a guided pelvis and driven limbs. Detection tests the chassis centre against solid cover. The laser monitors the projected chassis and bag footprints. The alarm ends the trial without a combat phase. [NOTES.md](NOTES.md) records limits and calibration failures.

### Connecting a policy

Start a fresh Python process per episode in this directory. Pass only the observation to the policy. A minimal controller that holds its start pose is shown below. Replace the target assignment with the policy output.

```python
from env.bank_env import BankEnv

bank = BankEnv(seed=0, render=True)
pose = bank.observe()["q"]
while not bank.over:
    obs = bank.observe(render=True)
    target = pose
    bank.step(target)
```

To use the shared runner, add a function taking one environment to [policies/plans.py](policies/plans.py) and use `--try NAME`. [The default worker](env/play.py) runs without cameras. For an RGB policy run `python -m env.play NAME --seed 0 --render --out recordings/example.json.gz` inside the task. Inspect the resulting state log only after the episode.

**Reference access.** The scripted plans have more information than an observation-only policy. They use taught floor marks, the lever pivot, dock slots, wall geometry and the [public patrol and sweep functions](env/security.py). They share four physical actions, `drive`, `pull`, `grasp` and `place`. The cautious plan delays departure at cover. The rush plan omits that single decision. Neither reads live bag poses or writes contact state. These scores measure the value of timing with a known schedule.

## Run it

Install [Isaac Lab 2.3.2 with Isaac Sim 5.1.0](https://isaac-sim.github.io/IsaacLab/v2.3.2/source/setup/installation/pip_installation.html) first. Run `python -c "import isaacsim"` interactively to review the simulator terms. Use that interpreter for the following commands from the repository root. Rendering also requires FFmpeg with libx264.

On shared hardware, put the **outer command** inside your device isolation environment, including `check_task.py`. It launches a new test interpreter that can start Kit even when the parent uses `-S`. Headless CPU physics can still initialise GPU drivers. The simulator process should see only the allocated device. A renderer index selects a visible device and does not isolate it.

```bash
task=tasks/payday-2-vault-loot
scripts=skills/game2sim/scripts
python -m pip install -r "$task/env/requirements.txt"
(cd "$task" && python -m env.get_assets)
(cd "$task" && python -S -m unittest discover -s tests -t . -v)
python -S "$scripts/scan_layouts.py" "$task" --seeds 0-159
(cd "$task" && PD2_TEST_RGB=1 python -m unittest discover -s tests -t . -v)
python "$scripts/run_trials.py" "$task" --try nothing --seeds 0
python "$scripts/run_trials.py" "$task" --replay --only win --seeds 0-1
PD2_TEST_RGB=1 python "$scripts/check_task.py" "$task" --strict
```

With an empty result directory, `python "$scripts/run_trials.py" "$task"` plays the four declared conditions. For parallel runs give each process a distinct `--part K/N` and run `--merge` when they have all exited. The runner resumes completed rows. On a checkout containing the published table, use `--replay` to compare new trajectories with the saved traces. See [the verification procedure](NOTES.md#reproducing-the-checks) for the additional controls.

### Render the evidence

Run inside the task after downloading the assets. The two small state recordings are sufficient to reconstruct the films without a trial rerun. The final command for the camera plate deliberately replays the policy in live physics. Use an isolated RTX device on shared hosts. The renderer uses one device, with `PD2_RENDER_GPU` selecting its index in the visible set.

```bash
python -m env.render results/games/win-0.json.gz
python -m env.eyes results/games/win-0.json.gz
python -m env.film results/games/lose-0.json.gz --name lose
python -m env.film results/games/win-0.json.gz --name win
python -m env.highlights
python audit.py media
```

The [wide view](https://huggingface.co/datasets/lyang116/payday-2-vault-loot/resolve/v1/issue_01_whole_scene.png) opens the near wall for inspection. The [detail plate](https://huggingface.co/datasets/lyang116/payday-2-vault-loot/resolve/v1/issue_02_objects_closeup.png) combines three close-ups. The [work view](https://huggingface.co/datasets/lyang116/payday-2-vault-loot/resolve/v1/issue_03_robot_at_work.png) captures the first lift. The [sensor plate](https://huggingface.co/datasets/lyang116/payday-2-vault-loot/resolve/v1/issue_04_robot_camera.png) puts native head images on the left and wrist images on the right at two instants. All four are 1280 × 720.

The media audit uses FFprobe and FFmpeg to decode the films and compare the six scoreboard fields with the state log on every frame. Run it with the same Pillow text layout engine used for rendering. These films used RAQM. If the glyph positions differ across machines, check `python -c "from PIL import features; print(features.check('raqm'))"` and make the FriBidi library visible to Pillow.

For a copy of the original renders, verify the transfer with `sha256sum -c results/media.sha256` in the task directory. The [checksums](results/media.sha256) cover four PNGs, two films and the preview. New renders can differ with GPU, denoiser history and encoder.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `wait_in_cover_and_haul` | 16/16 | 0 | 351.63 | 6 | 100 |
| Losing plan | `rush_in_sight` | 0/16 | 0 | 36.32 | 0.06 | 6.56 |
| Losing plan, tested rule off | `rush_in_sight` | 16/16 | 0 | 335.1 | 6 | 100 |
| Shortcut | `laser_express_bypass` | 0/16 | 0 | 7.55 | 0 | 0 |
| Winning plan, new seeds | `wait_in_cover_and_haul` | 4/4 | 0 | 351.34 | 6 | 100 |
<!-- /results -->

![In seed zero, the middle pillar blocks sight during the winning wait. Rushing exposes the chassis until the alarm fires.](results/crossing.svg)

The two overhead views show the last common sample before the alarm. The guard has the same position and heading. Waiting keeps the chassis behind the column until a brief glimpse is all the guard gets. The [figure script](crossing.py) reads both archived trials and checks the rays against the logged sight flags before plotting the meter.

The [command comparison](results/commands.csv) checks the proposed movement on all 160 layouts without running physics. Removing the stationary cover waits leaves 5,374,602 identical position, velocity and action commands. For each of the 16 declared starts the waits account for the entire time difference between the win and the rush with vision disabled, an average of 16.53 s.

Across the declared starts the camera caught the rushing robot 14 times and the guard twice. One episode got as far as delivering a bag before being seen. With just the laser rule disabled the service route finished on all 16 starts, saving 8.72–25.64 seconds per round. Holding still always timed out. The [paired controls](results/controls.csv) give the per-seed measurements.

Running all 64 trials again at [twice the physics rate](results/timestep.csv) preserved every outcome, score and event sequence. Event times shifted by at most 2.5 ms. The [calibration and stability checks](NOTES.md#heights-and-numerical-sensitivity) cover grip motion, set-down error, idle drift and camera use.

A fresh replay on the same host reproduced all 68 rows, including losses and extra layouts. Every compressed state log matched its [SHA-256 digest](results/recordings.sha256) byte for byte. [Verification commands](NOTES.md#reproducing-the-checks) cover both the two requested wins and the complete table.

- Videos: [Win](https://huggingface.co/datasets/lyang116/payday-2-vault-loot/resolve/v1/win.mp4) · [Loss](https://huggingface.co/datasets/lyang116/payday-2-vault-loot/resolve/v1/lose.mp4). Both MP4s, the four stills, and one full state recording per declared seed (`0–15`) are archived at fixed revision `v1` in [`lyang116/payday-2-vault-loot`](https://huggingface.co/datasets/lyang116/payday-2-vault-loot/tree/v1) (see [ASSETS.md](ASSETS.md) for the download command). The [win](results/games/win-0.json.gz) and [loss](results/games/lose-0.json.gz) state logs and [animated preview](results/win.webp) travel with the repository.
- Compare the films at 00:07.79 when the cautious robot stops. The guard catches the rushing robot at 00:09.29. In the win, look for the latch at 00:23.92, the first lift at 00:32.79, the first delivery at 00:44.08 and the fifth at 02:32.12.
- The two films cover the full simulation time with marked fast-forward segments and a two-second terminal hold. Exterior cutaways are for review. The inset is a mounted camera with the bank intact. The simulation clock excludes policy thinking time.
- The [trial table](results/trials.csv) records starts, revisions and trace paths. [Handling measurements](results/handling.csv) and [replay digests](results/replay.csv) are computed independently from the 20 Hz state logs. Only simulation was tested. The game sources describe the premise. No original-game trials, real-hardware trials or vision-policy success rates are claimed.

## Work record

The task owner supplied the design, acceptance criteria and compute access. Codex implemented the environment, controls, assets, tests and rendering, ran the experiments and inspected the outputs. The Game2Sim team's review motivated a named commercial robot. Their Arctic Station reference task informed the implementation. Human hours were not logged. Independent human verification remains open.

Early tests exposed excessive motion at the bag base during braking and overly fast finger commands. The final controller uses flat rubber pads, slower finger ramps and bounded yaw acceleration. [Measurements and limitations](NOTES.md) include the outlying cases and the difference between drive effort and a contact impulse.
