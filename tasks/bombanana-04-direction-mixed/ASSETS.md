# Assets

The task includes the required simulator assets. No model, map, character, texture, logo, soundtrack or code from a commercial game is distributed. The labels and a fixed original chart are drawn in memory. Registered trials use the same chart. A separate manual seed supports transfer tests.

| File or folder | What it is | Author / provenance | License | Changes |
|---|---|---|---|---|
| env/robots/panda | Panda with Panda Hand | [Menagerie source and changes](env/robots/panda/SOURCE.md) | Apache-2.0 | Finger configuration fixed closed, meshes reduced, collision pads, servo tuning |
| env/robots/g1 | Standing Unitree G1 | [Model and modifications](env/robots/g1/SOURCE.md) | BSD-3-Clause | Reduced meshes, retuned posture servos, hand collision proxies, wrist cue |
| env/robots/stretch3 | Hello Robot Stretch 3 | [Model and modifications](env/robots/stretch3/SOURCE.md) | Apache-2.0 | Simplified wrist, driven wheels, lift and extension, camera calibration |
| [env/scene.py](env/scene.py), [env/interior.py](env/interior.py) | Case, chart stand, workbench, storage, tools and van | Task authors | Apache-2.0 | Recessed case deck, physical supports, sliding drawers and lockers, rotating shelf dials |
| [env/props.py](env/props.py) | Secured tray and three loose bananas | Original parametric meshes | Apache-2.0 | Free bodies with hinged sections and compressible centers |
| [env/drapes.py](env/drapes.py) | Four hanging curtains | Original pleated meshes | Apache-2.0 | Seven contact bands linked by passive hinges per curtain |
| [env/fixtures.py](env/fixtures.py) | Two balls, lamp, radio, targets, deck and lid wiring | Original geometry | Apache-2.0 | Free balls, guided spring plates and three flexible cable loops |
| [env/fixture.py](env/fixture.py) | Six plungers with guide bores, probe and mount tolerances | Original fixture model | Apache-2.0 | The rigid adapter attaches to A’s closed hand. The six plunger servos belong to the case. |
| [env/robot_contacts.py](env/robot_contacts.py) | Contact surfaces and exclusions applied at assembly | Task authors using the model assets above | Apache-2.0 for the code, model terms retained | Adapts link shells, contact pads and nested joints to the installed robot |
| env/decor/handle-edges.png, env/decor/lift-edges.png | Two small commissioning references | Original wrist camera, closed case | Apache-2.0 | Two cropped grayscale edges, no handout or game content |
| env/decor | Workbench and van interior textures | [Original materials and Poly Haven](env/decor/SOURCE.md) | Apache-2.0 except the CC0 background | Programmatic materials and reprojected Montorfano panorama |
| env/plates.py | Illustrated reference card and metal plates | Task authors | Apache-2.0 | Runtime drawing with Pillow, no game artwork |
| downloads/ | [Seed 0](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v2/mixed-win-0.npz) and [videos](https://github.com/2019wakeup/Game2Sim/releases/tag/field-relay-04-evidence-v2) | MuJoCo and this task | Apache-2.0 for original outputs, third-party terms retained | Optional recorded trajectories and rendered views for this configuration. |
| recordings/ | Newly generated simulation data | Local runs | Same terms as task | Not tracked in Git |

The geometry, visual textures and accompanying license texts travel with the task. Do not strip the notices. See the [model collection](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a) and the per-model manifests for the original revision.

The two closed-lid contour crops in `env/decor` were sampled from this simulator at nominal alignment. They support wrist registration and contain no handout, lamp value or puzzle solution. See [wrist registration](env/registration.py) for the coarse handle and fine rim matches. The panorama outside the open window frames is a skybox. The artwork and indicator colors are visual layers on physical supports. The cloth, fruit and lid cables use articulated contact geometry. The [object checks](../bombanana-04-direction/results/self-check/objects/) describe the approximations.

[Movie rendering](movie.py) uses local fonts and requires FFmpeg with libx264 for MP4 output. No font files are bundled. English output uses local sans-serif and monospace fonts. For Chinese output, set `RELAY_CJK` to a suitable local font if automatic detection fails.

## Optional review data

The environment runs without any download. The [versioned dataset](https://github.com/2019wakeup/Game2Sim/releases/tag/field-relay-04-evidence-v2) supplies individual NPZ files. This team has one for each seed in 0–15 and 200–207. Each file name follows `mixed-win-<seed>.npz`. The [data index](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v2/recordings.csv) also lists the two independent model demonstrations. Files include privileged evaluator fields. Keep them out of agent inputs and use `numpy.load(..., allow_pickle=False)`.

Run from the repository root. This example fetches one recording without authentication, checks its SHA-256 and regenerates the player view with the task renderer.

```sh
T=tasks/bombanana-04-direction-mixed
BASE=https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v2
mkdir -p "$T/downloads"
curl -fL "$BASE/mixed-win-0.npz" -o "$T/downloads/mixed-win-0.npz"
curl -fL "$BASE/SHA256SUMS" -o "$T/downloads/SHA256SUMS"
(cd "$T/downloads" && grep '  mixed-win-0.npz$' SHA256SUMS | shasum -a 256 -c -)
python -B "$T/movie.py" --input "$T/downloads/mixed-win-0.npz" --output "$T/downloads/player.mp4"
```

The 46 × 69 pixel edge crop `env/decor/bezel.png` comes from a simulated initial panel exposure. When the stage lights are hidden by the tool, a gradient match of the fixed rim can guide a new approach without reading the lamp color. The camera obtains a new reading after the movement. This crop is original work under Apache-2.0.

 textures.

## Collision meshes and evaluation material

`env/link_shells.py` instantiates locally generated convex pieces from `env/robots/<model>/shells.json`. The geometry is derived from each model’s distributed visual meshes under the same per-model terms listed above. These parts carry no independent mass. They replace coarse contact shapes while keeping the imported link inertias, joint limits and actual motion. See the [generation notes](../bombanana-04-direction/results/self-check/objects/recipe.md) and [surface checks](../bombanana-04-direction/results/self-check/objects/shape.md). The source notices in the robot folders describe the supplied models before these runtime substitutions.

The [model evaluation folder](../bombanana-04-direction/results/models/README.md) contains two independent model-authored policies, commissioning images from the simulator and per-action measurements. They are supplied for evaluation and are not inputs to the registered reference controller. Original task data and code are provided under Apache-2.0. Upstream robot and texture licenses remain in force.
