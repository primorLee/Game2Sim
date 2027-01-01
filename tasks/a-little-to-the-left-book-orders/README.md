# Book orders

A wheeled manipulator moves six books from the back of a workbench to the front. The arrangement passes if the books are ordered by height or thickness. A full row can still fail, and a correctly chosen order can fail if the gripper misses a target.

## Task

[Proposal #25](https://github.com/primorLee/Game2Sim/issues/25) · `a-little-to-the-left-book-orders` · Understanding mechanisms. One run has **six reversible placement sub-goals** and **five action types** (drive, grasp, lift, carry, place). The final order determines binary success. The benchmark adds partial credit for current placements. See [rule sources and changes](RULES.md), [assets](ASSETS.md) and [measurements](NOTES.md). The [maintainer confirmed](https://github.com/primorLee/Game2Sim/issues/25#issuecomment-8276535231) this scope, category and count. We use one six-book arrangement.

## Environment

MuJoCo 3.3.7 simulates four driven wheels, a free chassis, a sliding arm and lift, coupled jaws and six independent rigid books. No rail or object attachment. The controller uses simulator pose and pad contact feedback. Motion is along a level workbench. The model omits flexible covers, wear, sensor latency and actuator heating. Decorative stitching and trim are visual. Real-world performance, navigation and learned policies are untested.

The reference scripts use initial object geometry. For a camera policy, replace `decide(tools)` in [vision.py](policies/vision.py). The survey RGB image is 960 × 720. Bench and hand RGB are 480 × 360. The supplied agent uses only two survey exposures with the arm in different positions. It knows the four registration points, slot layout, binding design, available lengths and height rule. It receives no seed or object metadata through `tools.observe()`. The Python interface is a convention, not a security boundary.

Commands block until finished. Use `drive(x,y)`, `lift(z)`, `grip(half_gap)`, `transfer(x,y,dest_x,dest_y)` and `wait(seconds)`. Distances are meters relative to the tabletop center. Positive y points to the rear. Bay centers run from x = −0.30 to 0.30 in steps of 0.12 at y = −0.115. Time pauses during inference. Return to submit.

### Scene sample for review

[Room corner](media/corner.jpg) · [Wrist camera](media/hand.jpg) · [Bench camera](media/bench.jpg). These are MuJoCo renders of the same seed-0 win at 1.40 s, before the first pinch. The room, lighting and more detailed bindings are a proposed visual update in `corner.py`. Only the videos and results below represent the evaluated environment. To regenerate the sample, run `python corner.py` in this task folder after the seed-0 replay. The renderer requires OpenGL. The two robot camera views use the original camera poses with a higher output resolution.

## Run it

From the repository root, use Python 3.12 and a virtual environment. Each invocation resets the world for every requested seed. The four main conditions run on CPU without graphics.

```bash
T=tasks/a-little-to-the-left-book-orders
S=skills/game2sim/scripts
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r "$T/env/requirements.txt"
python "$S/run_trials.py" "$T" --replay --only win --seeds 0
python "$S/check_task.py" "$T" --strict
python "$S/run_trials.py" "$T" --replay
```

Optional experiments use the same shell after the full replay. RGB and rendering need an OpenGL context. On headless Linux, use a compatible EGL backend or Xvfb. Video encoding needs FFmpeg.

```bash
python "$S/scan_layouts.py" "$T" --seeds 1000-1159
python "$S/run_trials.py" "$T" --try alternate --seeds 0-15
python "$S/run_trials.py" "$T" --try nothing --seeds 1000
python "$S/run_trials.py" "$T" --try shortcut --off unique --seeds 1000
python "$S/run_trials.py" "$T" --try agent --seeds 200-215,300-315
cd "$T"
python -m unittest
python single_view.py
python audit.py
python vision_audit.py
python diagnostics.py --archive recordings/all.zip
python render.py win 0 recordings/preview.mp4
```

Replays overwrite local recordings by plan, seed and switch. Audit after all producers finish. After changing a plan or the simulator, commit it, rerun with `--again`, and regenerate the table with `check_task.py --write`.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 40.03 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 40.01 | 0 | 50 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 40.01 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 32.74 | 0 | 8.33 |
<!-- /results -->

[Height win](media/win.mp4) and [palette loss](media/lose.mp4) use seed 0. [Two captures](media/agent.mp4) show seed 302. [One capture](media/single.mp4) shows a physical failure on seed 200. The cameras show simulation, with drawn telemetry and a final hold.

| Additional runs | Seeds | Completed | Mean simulated seconds | Worst pickup error per axis |
|---|---|---|---|---|
| One capture | 200–215 | 13/16 | 42.05 | 12 mm |
| Two captures | 200–215 | 16/16 | 44.29 | 1 mm |
| One capture, shifted appearance | 300–315 | 12/16 | 42.68 | 12 mm |
| Two captures, shifted appearance | 300–315 | 16/16 | 44.41 | 5 mm |

The separate thickness plan completed 16/16 trials. [Physical audit](results/physical-audit.csv) · [Perception](results/vision.csv) · [Motion and failures](results/diagnostics.csv) · [Main trials](results/trials.csv) · [Event traces](results/traces).

The [v3 archive](evidence/book-orders-v3.zip) holds one full win for each declared seed with a [checksum manifest](evidence/manifest.csv). Extract from this directory with `unzip -n evidence/book-orders-v3.zip 'recordings/*'`. The archive travels with the task. Use the link at a fixed commit to obtain an immutable copy. The local replay on the same machine matched all 64 main trials. Independent reproduction is pending.

## Work record

@luomingshuang selected the problem and approved the workbench design. Codex assisted with research, implementation, evaluation, rendering and writing. Human hours, final authorship and manual verification are pending. The maintainer confirmed scope and requested a visual sample. No implementation assistance from the core team. [Notes](NOTES.md) cover early failures, limits and measurements. Direct verification in the original game is pending.
