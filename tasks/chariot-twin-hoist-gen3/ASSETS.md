# Asset register

Everything needed to run the supplied Kinova Gen3 team is in this folder. Original code, geometry, signs and recording scripts are offered under the repository's [Apache-2.0 terms](../../LICENSE). The linked notices remain with the derived robot data.

| File or folder | Origin and terms | What was changed |
|---|---|---|
| `assets/dex3.json.gz`, `assets/dex3.usdc`, `assets/build_dex3.py` | [Unitree model](https://github.com/unitreerobotics/unitree_ros/blob/247d4bb35c692b82bd83e39a9ef710d6747c9c53/robots/g1_description/g1_29dof_with_hand_rev_1_0.urdf) and [meshes](https://github.com/unitreerobotics/unitree_ros/tree/247d4bb35c692b82bd83e39a9ef710d6747c9c53/robots/g1_description/meshes) under the [BSD-3-Clause notice](assets/DEX3-LICENSE.txt) | Right hand only. Original adapter, pads, colliders, joint drives and materials. [Comparison](HAND.md) |
| `assets/model.json.gz`, `assets/robot.usdc`, `assets/build_arm.py` | [Kinova Gen3](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/kinova_gen3) under the [BSD-3-Clause notice](assets/ARM-LICENSE.txt) and [Franka Hand](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) under its [Apache-2.0 notice](assets/PANDA-LICENSE.txt) | Converted seven arm joints, rigid links, inertia tensors, limits and collision hulls from Menagerie. Fitted the two-finger hand at the flange in simulation. The adapter, hand choice and drive gains are task choices |
| `assets/build_mine.py`, `assets/mine.usdc.gz`, `env/robot.py` | Original scene and mobile geometry. [Ridgeback description](https://github.com/ridgeback/ridgeback/tree/7f2489993f1369906e808402e8f45e4c2aebf5b3/ridgeback_description) for dimensions with [BSD-3-Clause notice](assets/RIDGEBACK-LICENSE.txt) | Built the galleries, road, lighting fixtures, placards, bins, cart, footprints, mounts and wheels. The straight-running chassis omits the individual mecanum rollers. Camera-facing labels and line geometry follow the recorded state. |
| `assets/textures/rock_face_03_diff_1k.jpg`, `assets/textures/rock_face_03_nor_gl_1k.jpg`, `assets/textures/rock_face_03_rough_1k.jpg` | [Rock Face 03](https://polyhaven.com/a/rock_face_03) by Dario Barresi and Rico Cilliers, [CC0](https://polyhaven.com/license) | Colour, tangent-space OpenGL normal and roughness maps for the rock faces. |
| `assets/textures/old_planks_02_diff_1k.jpg`, `assets/textures/old_planks_02_nor_gl_1k.jpg`, `assets/textures/old_planks_02_rough_1k.jpg` | [Old Planks 02](https://polyhaven.com/a/old_planks_02) by Rob Tuytel, [CC0](https://polyhaven.com/license) | Colour, OpenGL normal and roughness for the timber set. |
| `results/media` | Original silent Isaac RTX recordings and frames using the assets above | Wrist images come from the observation probe. Other frames show replayed physical states. Pillow adds timings and readouts using the host's DejaVu fonts. FFmpeg encodes H.264. |
| `results` | Measured data, original scripts, same repository terms | Four-condition trajectories, events, commissioning measurements, manifest and auxiliary tests. |

No game files, extracted scenes, soundtrack, character models, external footage or learned policy weights are included. The simulation installation and its license are separate.

## Optional rebuild

Use a scratch copy. The supplied runtime reads the compressed parameter bundles and USD layers directly. The mesh construction script ran in Blender 4.5.3. Isaac Sim does all camera rendering.

~~~bash
T=tasks/chariot-twin-hoist-gen3
blender --background --factory-startup --python "$T/assets/build_mine.py"
~~~

For robot conversion point SRC at the pinned Menagerie checkout linked above. Use a separate conversion environment with NumPy 1.26.4, SciPy 1.15.3, mujoco 3.5.0, usd-core 24.11 and fast-simplification 0.1.12. Set DEX to a directory with the pinned hand-equipped URDF named dex.urdf, the meshes/ directory and LICENSE. The supplied scripts regenerated the parameter dictionaries from the pinned inputs. Compare decompressed JSON. USD serialization and gzip headers can vary with tooling.

~~~bash
python "$T/assets/build_arm.py" "$SRC/kinova_gen3/gen3.xml" "$SRC/franka_emika_panda/panda.xml"
python "$T/assets/build_dex3.py" "$DEX"
~~~

The Gen3 converter stores the optional Franka interface. The default runtime splices in the right Dex3-1 hand at each flange. Run the two tools in separate processes. See [NOTES.md](NOTES.md) for checks after rebuilding.
