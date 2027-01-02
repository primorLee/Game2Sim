# Assets and software

| Location | Origin and license | Changes and use |
| --- | --- | --- |
| downloads/bench-1e313bc96b/ | [LLM4Robot-Bench](https://github.com/LLM4Robot/LLM4Robot-Bench/tree/1e313bc96bced531e7f5cf82579a72e714c12e36) team software, Apache-2.0 including LICENSE and NOTICE | Selected Python modules and R5 simulation profile. The shared adapter loads the profile to initialise the Bench modules. Only lift and release diagnostics are used for this arm. |
| downloads/bench-1e313bc96b/assets/r5/ | ARXroboticsX [R5a](https://github.com/ARXroboticsX/ARX_Model/tree/74386441845f12af4da203843b6400951d6c5530/R5/R5a) via [PhysLadder-Assets](https://github.com/PhysLadder-Benchmark/PhysLadder-Assets/tree/96936831ea7d782a9c35d5e459920cb9ecc0fde1/r5). Manufacturer package.xml declares BSD without a variant. | Original package notice, source lock, URDF and nine STL files. Included in the common verified Bench cache. This version instantiates the Menagerie model below. No manufacturer files in this PR. |
| downloads/bench-1e313bc96b/assets/appearance/ | Poly Haven [Kitchen Wood](https://polyhaven.com/a/kitchen_wood) and [Concrete Floor 02](https://polyhaven.com/a/concrete_floor_02), CC0-1.0 via the same [asset lock](https://github.com/PhysLadder-Benchmark/PhysLadder-Assets/blob/96936831ea7d782a9c35d5e459920cb9ecc0fde1/appearance/source.lock.json) | Two 1k diffuse maps converted to PNG in memory. MuJoCo specular shading, no normal maps. |
| downloads/bench-1e313bc96b/menagerie/franka_emika_panda/ | [MuJoCo Menagerie Franka Emika Panda](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda), Apache-2.0. Preserve the supplied license and notices on redistribution. | Published meshes, MJCF, inertias, joints and collision shapes. In memory the task replaces actuator and coupling settings with two separately driven jaws, adds its own wrist sensor, gravity compensation and pad friction and adjusts the mount. See NOTES.md. |
| env/scene.py and env/appearance.py | Original by @zijianzhang30 with AI assistance, Apache-2.0 | Procedural station, portions, workshop, labels and lights. Pillow draws labels with its bundled default font. No game models, screenshots, code or audio. |
| recordings/ and downloads/evidence/ | Generated state logs, films and images by the contributor, Apache-2.0. The external inputs retain their terms above. | Derived from this simulation. Only generated outputs are distributed separately. |

Run `python env/bootstrap.py` in this folder with Git and HTTPS access to GitHub. This fetches the three public revisions above without login, stages only the files in [the Bench manifest](env/bench.json) and [the arm manifest](env/robot.json) and verifies each before use. It never installs into an existing checkout. An alternate root with all the identical files at these relative paths can be selected with `PHYS_LADDER`. Unset that variable to use the version in downloads.

The dependency versions in [requirements.txt](env/requirements.txt) cover CPU simulation and the Python renderer. Rendering also uses an OpenGL context and video export calls FFmpeg with libx264. Films have no audio.

## Versioned evidence

The fixed [evidence tree](https://github.com/zijianzhang30/Game2Sim/tree/7dca95c1b54ced12f2f0cbc6593eed2d4e2e97c6) lives on an independent branch in the contributor's fork. Use a fresh destination from this task folder.

```sh
git init -q downloads/evidence
git -C downloads/evidence fetch --depth=1 https://github.com/zijianzhang30/Game2Sim.git 7dca95c1b54ced12f2f0cbc6593eed2d4e2e97c6
git -C downloads/evidence checkout --detach FETCH_HEAD
(cd downloads/evidence && shasum -a 256 -c SHA256SUMS)
python verify_logs.py downloads/evidence/panda/recordings
```

The archive covers every declared seed with one complete win each, plus the loss, disabled-order control and shortcut for seed 400. Each gzipped JSONL sample contains seconds, the full generalized positions and velocities, commanded joint targets, current action, contact pairs and loads, bilateral gripper contacts, score and new events. At 20 Hz with extras on events, the qpos array plus forward kinematics recovers the body and camera poses. No interpolation or simulated motion is added in replay.

To render the same stills and silent films in a new directory with OpenGL and FFmpeg installed, run

```sh
mkdir -p recordings/preview
cp downloads/evidence/panda/recordings/win-400.jsonl.gz downloads/evidence/panda/recordings/lose-400.jsonl.gz recordings/preview/
python replay_view.py recordings/preview 400
python replay_movie.py recordings/preview 400
```

To regenerate all 64 logs from physics with an empty destination, run

```sh
R5_RECORDINGS=recordings/all python ../../skills/game2sim/scripts/run_trials.py . --replay
python verify_logs.py recordings/all --full
```

The verifier checks cover, selector and switch events, sample spacing, state dimensions, terminal time, output, winning grasps and releases, and every event against the committed trace. Floating-point differences on other processors can change contact details. Use the repository's `--endings` replay to compare outcomes across hardware.
