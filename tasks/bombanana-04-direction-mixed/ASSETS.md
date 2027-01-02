# Assets

All required assets are included. No model, map, character, texture, logo, soundtrack or code from a commercial game is distributed. The labels and a fixed original chart are drawn in memory. Only the separate transfer experiment varies the chart.

| File or folder | What it is | Author / provenance | License | Changes |
|---|---|---|---|---|
| env/robots/panda | Panda with Panda Hand | [Menagerie source and changes](env/robots/panda/SOURCE.md) | Apache-2.0 | Finger configuration fixed closed, meshes reduced, collision pads, servo tuning |
| env/robots/g1 | Standing Unitree G1 | [Model and modifications](env/robots/g1/SOURCE.md) | BSD-3-Clause | Reduced meshes, retuned posture servos, hand collision proxies, wrist cue |
| env/robots/stretch3 | Hello Robot Stretch 3 | [Model and modifications](env/robots/stretch3/SOURCE.md) | Apache-2.0 | Simplified wrist, driven wheels, lift and extension, camera calibration |
| env/props.py | Rigid lunch tray and curved fruit meshes | Original geometry | Apache-2.0 | Fixed visual dressing |
| env/drapes.py | Pleated shade with a sewn hem | Original parametric mesh and fabric | Apache-2.0 | Fixed visual dressing |
| env/fixtures.py | Loose props, receiver, lamp, spring plates and trim | Original geometry | Apache-2.0 | Physical and decorative surfaces |
| env/fixture.py | Six driven pins, gripper probe, insertion tolerances | Original fixture model | Apache-2.0 | The adapter is a simulated addition to a published robot. The six motors belong to the case. |
| env/decor/handle-edges.png, env/decor/lift-edges.png | Two small commissioning references | Original wrist camera, closed case | Apache-2.0 | Two cropped grayscale edges, no handout or game content |
| env/decor | Workbench and van interior textures | [Original materials and Poly Haven](env/decor/SOURCE.md) | Apache-2.0 except the CC0 background | Programmatic materials and reprojected Montorfano panorama |
| env/plates.py | Illustrated reference card and metal plates | Task authors | Apache-2.0 | Runtime drawing with Pillow, no game artwork |
| recordings/ | Simulation data | Generated from this task | Same terms as task | Separate local archive, not required to run |
| ../../media/ | Pictures and videos | MuJoCo headless RGB views from recorded trials | Same terms as task | Live Filament views with a spectator HUD, no audio in submission films |

The geometry, visual textures and accompanying license texts travel with the task. Do not strip the notices. See the [model collection](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a) and the per-model manifests for the original revision.

The two closed-lid contour crops in `env/decor` were sampled from this simulator at nominal alignment. They support wrist registration and contain no handout, lamp value or puzzle solution. The [49-position calibration sample](../../review/observations/commissioning.csv) records commanded displacements and their raster offsets.
