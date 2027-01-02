# Phasmophobia: Two-room evidence investigation (Hello Robot Stretch 3)

## Task

Survey two rooms with a physically held thermometer, bring and deploy three instruments in the selected room, retreat to observe evidence, then physically press the corresponding ghost journal choice and confirm its identity. Eight scored sub-goals and three distinct action categories without counting grasping/placing: drive between locations, operate the held temperature instrument, and press the real spring-loaded selector. The paired wrong-room policy uses the same actions and chooses the warmer room; disabling only the local-evidence gate restores its observations. See [proposal #50](https://github.com/primorLee/Game2Sim/issues/50) and [RULES.md](RULES.md).

## Environment

Hello Robot Stretch 3, MuJoCo 3.3.7, with pinned native geometry, collision, inertia and actuator models. The planar base is a force-limited documented approximation, not a hardware driving claim. Instruments are free rigid bodies; real opposed contact is necessary for carrying and actual support contact for deployment. The journal buttons have 18mm physical stroke with spring and backing stop. Robot hand contact, at least 7mm actual travel, and a sustained press are required to register a selection.

The shared task rule has a 1.8× uniform robot timing factor (physical cutoff 297s) and the same seeds, layout, score and colder/warmer room choice. Native simulation step 0.008s; detector cadence 8ms. Grasps and placement are states of actual physical collision and motion, not flags or attachments. The model can use physical robot tools and native images, public proprioception, evidence and the journal state; no hidden room/ghost truth is exposed. Reference plan may use actual tool positions for geometry, not the hidden case. The physics clock advances in executed actions, paused during model computation and planning.

## Run it

From the repository root with Python 3.12 and a fresh virtual environment:

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r tasks/phasmophobia-two-room-evidence-audit-stretch3/env/requirements.txt
(cd tasks/phasmophobia-two-room-evidence-audit-stretch3 && python env/fetch_stretch.py)
python skills/game2sim/scripts/run_trials.py tasks/phasmophobia-two-room-evidence-audit-stretch3 --again
python skills/game2sim/scripts/check_task.py tasks/phasmophobia-two-room-evidence-audit-stretch3 --strict
```

The model tool interface starts a fresh native episode; sending one JSON line invokes a tool and returns a PNG (base64) from the selected native renderer camera, measured proprioception, public equipment order, elapsed simulation time, acquired room and evidence readings, and physical journal selection. The solver can use the image and public observations; hidden ghost/room truth is not returned. On Linux the recorded native renders use EGL/Mesa.

```bash
cd tasks/phasmophobia-two-room-evidence-audit-stretch3
MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python -m env.agent --seed 0
```

Example input lines (the model uses observations to choose subsequent real commands):

```json
{"tool":"observe","args":{"camera":"head"}}
{"tool":"drive","args":{"x_m":0.0,"y_m":0.1,"camera":"head"}}
{"tool":"observe","args":{"camera":"wrist"}}
```

Other documented tools are mast (extension_m, z_m, mode: reach/lift/scan/place/press), gripper (closed), home, wait (seconds), and submit (ghost). These execute the same native physical primitives as the reference policy. A separate reset is a new process. See NOTES.md for details/limits and ASSETS.md for licenses.

- Offline native model: [pinned model assets](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/stretch3-native-model.zip) (extract into downloads/stretch3; source digest receipt in results).
- Videos: native [winning trajectory](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/stretch3-win.mp4) (same physics renderer).
- Q10/interpretation evidence: [title-free native camera frames](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/stretch3-camera-evidence.zip), with exact raw SHA and native wrist targets in [manifest](results/stretch3-camera-evidence.json).
- Full state recordings: [native 16-seed full-state archive](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/stretch3-recordings-full-state.zip) and [media provenance](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/stretch3-media-manifest.json), [independent decoded packet/HUD audit](results/stretch3-independent-video-timing.json).

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `colder_room` | 16/16 | 0 | 232.19 | 100 |  |
| Losing plan | `warmer_room` | 0/16 | 0 | 231.13 | 0 |  |
| Losing plan, tested rule off | `warmer_room` | 16/16 | 0 | 228.72 | 100 |  |
| Shortcut | `guess` | 0/16 | 0 | 0 | 0 |  |
<!-- /results -->

## Work record

Xiao Cui (@2018cx): common game-scope scene and rules, this native robot model/controller adaptation, physical causal validation and reproducible camera evidence, with AI-assisted implementation.

See [NOTES.md](NOTES.md), [scope inventory](SCOPED_PLAYER_FIDELITY.md), and [RULES.md](RULES.md). Native recordings preserve the physical state, score/events, contacts, actions and actual spring displacement.
