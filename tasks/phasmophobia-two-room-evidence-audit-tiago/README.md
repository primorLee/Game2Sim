# Phasmophobia: Two-room evidence investigation (PAL Robotics TIAGo)

## Task

Survey two rooms with a physically held thermometer, bring and deploy three instruments in the selected room, retreat to observe evidence, then physically press the corresponding ghost journal choice and confirm its identity. Eight scored sub-goals and three distinct action categories without counting grasping/placing: drive between locations, operate the held temperature instrument, and press the real spring-loaded selector. The paired wrong-room policy uses the same actions and chooses the warmer room; disabling only the local-evidence gate restores its observations. See [proposal #50](https://github.com/primorLee/Game2Sim/issues/50) and [RULES.md](RULES.md).

## Environment

PAL Robotics TIAGo, MuJoCo 3.3.7, with pinned native geometry, collision, inertia and actuator models. The planar base is a force-limited documented approximation, not a hardware driving claim. Instruments are free rigid bodies; real opposed contact is necessary for carrying and actual support contact for deployment. The journal buttons have 18mm physical stroke with spring and backing stop. Robot hand contact, at least 7mm actual travel, and a sustained press are required to register a selection.

The shared task rule has a 2.0× uniform robot timing factor (physical cutoff 330s) and the same seeds, layout, score and colder/warmer room choice. Native simulation step 0.008s; detector cadence 8ms. Grasps and placement are states of actual physical collision and motion, not flags or attachments. The model can use physical robot tools and native images, public proprioception, evidence and the journal state; no hidden room/ghost truth is exposed. Reference plan may use actual tool positions for geometry, not the hidden case. The physics clock advances in executed actions, paused during model computation and planning.

## Run it

From the repository root with Python 3.12 and a fresh virtual environment:

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r tasks/phasmophobia-two-room-evidence-audit-tiago/env/requirements.txt
(cd tasks/phasmophobia-two-room-evidence-audit-tiago && python env/fetch_tiago.py)
python skills/game2sim/scripts/run_trials.py tasks/phasmophobia-two-room-evidence-audit-tiago --again
python skills/game2sim/scripts/check_task.py tasks/phasmophobia-two-room-evidence-audit-tiago --strict
```

The model tool interface starts a fresh native episode; sending one JSON line invokes a tool and returns a PNG (base64) from the selected native renderer camera, measured proprioception, public equipment order, elapsed simulation time, acquired room and evidence readings, and physical journal selection. The solver can use the image and public observations; hidden ghost/room truth is not returned. On Linux the recorded native renders use EGL/Mesa.

```bash
cd tasks/phasmophobia-two-room-evidence-audit-tiago
MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python -m env.agent --seed 0
```

Example input lines (the model uses observations to choose subsequent real commands):

```json
{"tool":"observe","args":{"camera":"head"}}
{"tool":"drive","args":{"x_m":0.0,"y_m":0.1,"camera":"head"}}
{"tool":"observe","args":{"camera":"wrist"}}
```

Other documented tools are mast (extension_m, z_m, mode: reach/lift/scan/place/press), gripper (closed), home, wait (seconds), and submit (ghost). These execute the same native physical primitives as the reference policy. A separate reset is a new process. See NOTES.md for details/limits and ASSETS.md for licenses.

- Offline native model: [pinned model assets](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/tiago-native-model.zip) (extract into downloads/tiago; source digest receipt in results).
- Videos: native [winning trajectory](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/tiago-continuous-safe-win.mp4) (same physics renderer; [exact recorded seed1 native media input](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/tiago-continuous-safe-win-01.jsonl.gz)).
- Native Q10 camera evidence: [actual title-free pregrasp, emitted-clue and selector frames](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/tiago-continuous-safe-camera-evidence.zip).
- Full state recordings: all 16 seeds (three physical recordings per seed, eight immutable archives): [00–01](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/tiago-continuous-safe-recordings-seeds-00-01.tar), [02–03](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/tiago-continuous-safe-recordings-seeds-02-03.tar), [04–05](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/tiago-continuous-safe-recordings-seeds-04-05.tar), [06–07](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/tiago-continuous-safe-recordings-seeds-06-07.tar), [08–09](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/tiago-continuous-safe-recordings-seeds-08-09.tar), [10–11](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/tiago-continuous-safe-recordings-seeds-10-11.tar), [12–13](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/tiago-continuous-safe-recordings-seeds-12-13.tar), [14–15](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/tiago-continuous-safe-recordings-seeds-14-15.tar); [aggregate independent native audit](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/tiago-continuous-safe-aggregate-evidence.tar.gz) and [media provenance](https://github.com/2018cx/Game2Sim/releases/download/game2sim-ghost-three-robot-oem-20270102/tiago-continuous-safe-media-manifest.json).

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `colder_room` | 16/16 | 0 | 269.28 | 100 |  |
| Losing plan | `warmer_room` | 0/16 | 0 | 267.73 | 0 |  |
| Losing plan, tested rule off | `warmer_room` | 16/16 | 0 | 266.5 | 100 |  |
| Shortcut | `guess` | 0/16 | 0 | 0 | 0 |  |
<!-- /results -->

## Work record

Xiao Cui (@2018cx): common game-scope scene and rules, this native robot model/controller adaptation, physical causal validation and reproducible camera evidence, with AI-assisted implementation.

See [NOTES.md](NOTES.md), [scope inventory](SCOPED_PLAYER_FIDELITY.md), and [RULES.md](RULES.md). Native recordings preserve the physical state, score/events, contacts, actions and actual spring displacement.



Final native review video independently verified: exact recorded current seed1 raw SHA, decoded 720p timeline, actual HUD and native camera hashes. See [video timing audit](results/tiago-continuous-safe-independent-video-timing.json).
