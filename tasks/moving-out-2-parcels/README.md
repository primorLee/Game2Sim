# Dispatch 04 · five cartons before closing

A Hello Robot Stretch RE1 carries five small cartons across a loading dock. A point counts only while a released carton rests fully in the receiving bay. Taking the longer lane on each loaded trip leaves too little time, even though it reaches the same destinations with the same grasp and release routines.

[Proposal #20](https://github.com/primorLee/Game2Sim/issues/20) · [Robot and camera review](https://github.com/primorLee/Game2Sim/pull/23#issuecomment-8280382063) · [Rules and sources](RULES.md) · [Assets](ASSETS.md) · [Development notes](NOTES.md)

![Full model camera on the loading dock](results/media/station.png)

## Task

- **Time pressure.** The short route drives along the near side of the divider. The alternate route turns into the far lane and returns to the bay. Both use the same picking order, destinations and controls. The deadline diagnostic changes only the time budget.
- **Five scored sub-goals.** Five separate cartons need live delivery credit at the same time. **Three action types** are driving, grasping and placing.
- **Starts.** A seed changes each pickup's x and y position. Seed 0 was used for prototyping and camera framing. [Geometry checks](results/layouts.csv) cover 0–199. Paired evaluation uses 200–215. The one-carton pilot runs separately. No training set is used.

## Environment

One [Hello Robot Stretch RE1V0](https://github.com/hello-robot/stretch_urdf) uses its lift, four telescoping joints and the standard Stretch gripper. Contacts support the load throughout a trip. There is no fixed payload attachment. The drive approximation constrains the base to a level floor and applies force and torque limits. The wheels rotate with the drive commands. Wheel slip, tipping and the electronics of the onboard cameras are outside this model. Prop markings, lighting, trims and window frames are visual details. See [the changes to the robot description](ASSETS.md) and [limitations](NOTES.md).

The interactive policy sees a [1280 × 720 station view](results/media/station.png), [head](results/media/head.png) and [wrist](results/media/wrist.png) RGBA arrays at 640 × 360, plus delivery count, target, remaining seconds and end state. All views use the same textured geometry, poses and lighting as the videos. The wrist sensor is an added virtual camera. The head uses the URDF optical frame. Movie overlays are separate.

```python
from env.trial import Session

with Session(200) as game:
    initial = game.observation()
    next_view = game.act("drive", 0.05)
    print(next_view["display"], next_view["wrist"].shape)
```

Each tool runs until the next decision or the episode ends. Bullet and the motor loop run at 240 Hz.

| Tool | Input and effect |
| --- | --- |
| `drive(distance)` | Signed metres along the current heading. Initially +x. Up to 3.5 m per call with a 0.30 m/s target limit. |
| `turn(angle)` | Relative radians, positive counterclockwise. Turn in place within ±π at up to 0.65 rad/s. |
| `lift(z)` | Absolute lift joint position, 0–1.10 m. The grasp centre is about 30 mm higher. |
| `reach(length)` | Total telescoping extension, 0–0.52 m. The arm points to the right of the base. |
| `fingers(angle)` | Target per finger in radians, 0–0.5. Smaller values close the gripper. |
| `wait()` or `submit()` | Advance 0.4 s or end the attempt. |

For a new script add `def my_plan(scene)` to [policies/plans.py](policies/plans.py), yield tuples such as `("drive", 0.05)` and call `--try my_plan`. Scripts receive the privileged initial carton coordinates in metres. Camera-based policies can use `Session.observation()` and `Session.act()` without accessing those coordinates.

## Run it

From the repository root on Linux with Python 3.11 and a CPU, install the physics packages and the pinned URDF data wheel. The vendor's Python parser is unnecessary because this task reads its XML and meshes directly. Local evidence used a Windows i7-1260P, Python 3.12, NumPy 2.6.0 and conda-forge PyBullet 3.25. Linux uses the PyPI build 3.2.7. Contact times may differ across builds.

```bash
T=tasks/moving-out-2-parcels
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
python -m pip install --no-deps hello-robot-stretch-urdf==0.1.2
python "$S/run_trials.py" "$T" --try short_route --seeds 200
python "$S/run_trials.py" "$T" --try detour_route --seeds 200
python "$S/run_trials.py" "$T" --try detour_route --off deadline --seeds 200
python "$S/run_trials.py" "$T" --try carry_without_releasing_last_box --seeds 200
python "$S/run_trials.py" "$T" --try carry_without_releasing_last_box --off delivery --seeds 200
python "$S/run_trials.py" "$T" --try nothing --seeds 200
python "$S/run_trials.py" "$T" --replay --endings
python "$S/check_task.py" "$T" --strict
```

For a single delivery and optional camera work use the task folder. The first command after `cd` requires only the physics and robot packages. Headless Linux uses EGL and Mesa software rendering by default, for example Ubuntu's `libegl1` and `libgl1-mesa-dri`. An OpenGL 3.3 context is needed for pictures. The Python camera example above runs here after installing the view requirements.

```bash
cd tasks/moving-out-2-parcels
python -c "from env.trial import run; print(run('short_route', 200, count=1)['completed'])"
python -m pip install -r view/requirements.txt
python preview.py
python capture.py short_route 200 --trace recordings/example.jsonl.gz --video recordings/example.mp4
python capture.py short_route 200 --count 1 --video recordings/one.mp4
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `short_route` | 16/16 | 0 | 137.69 | 5 | 100 |
| Losing plan | `detour_route` | 0/16 | 16 | 185 | 3 | 60 |
| Losing plan, tested rule off | `detour_route` | 16/16 | 0 | 237.98 | 5 | 100 |
| Shortcut | `carry_without_releasing_last_box` | 0/16 | 0 | 135.94 | 4 | 80 |
<!-- /results -->

- Videos: [single delivery](results/media/one-box.mp4) · [direct route](results/media/win.mp4) · [time expires on the detour](results/media/lose.mp4). Both full trials use seed 200. The inset switches between the head during navigation and the wrist during manipulation. The speed label changes with the action. A timing pass brings the film to 1× before lifts, deliveries and the deadline.
- [Full recording dataset](results/games) with a win per seed and a loss plus both shortcut controls on 200. Each gzip JSONL has metadata, 20 Hz samples, a terminal state and the result. Samples include all controlled joint positions, speeds and commands, the base and sensor frames, carton poses, contacts, held items, score, events and the action in progress. The dataset is pinned by the same Git commit as [trials.csv](results/trials.csv) and the [event traces](results/traces).
- [Robot overview](results/media/pickup.jpg) · [Pad contact](results/media/grip.jpg) · [Carry](results/media/carry.jpg) · [Five cartons](results/media/delivered.jpg). The developer description and the Game2Sim starter guide the scenario. No commercial mission timer, hardware transfer, learned policy or human difficulty was evaluated.

## Work record

@weitao040702-coder proposed the five-carton task and directed the revision. Codex assisted with code, simulation, recording, review of evidence and documentation. Human hours were not recorded. The project team requested an existing mobile robot and matching cameras on [#23](https://github.com/primorLee/Game2Sim/pull/23). The [notes](NOTES.md) cover prototypes and failed approaches.
