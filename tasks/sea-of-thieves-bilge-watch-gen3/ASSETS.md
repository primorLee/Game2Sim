# Asset inventory

| File or folder | Source and terms | Changes and use |
|---|---|---|
| `assets/dex3.json.gz`, `assets/dex3.usdc`, `assets/build_dex3.py` | [Unitree model](https://github.com/unitreerobotics/unitree_ros/blob/247d4bb35c692b82bd83e39a9ef710d6747c9c53/robots/g1_description/g1_29dof_with_hand_rev_1_0.urdf) and [meshes](https://github.com/unitreerobotics/unitree_ros/tree/247d4bb35c692b82bd83e39a9ef710d6747c9c53/robots/g1_description/meshes) under the [BSD-3-Clause notice](assets/DEX3-LICENSE.txt) | Right hand only. Original adapter, pads, colliders, joint drives and materials. [Comparison](HAND.md) |
| `assets/model.json.gz`, `assets/robot.usdc`, `assets/build_arm.py` | [Kinova Gen3](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/kinova_gen3) under the [BSD-3-Clause notice](assets/ARM-LICENSE.txt) and [Franka Hand](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) under its [Apache-2.0 notice](assets/PANDA-LICENSE.txt) | Converted seven arm joints, rigid links, inertia tensors, limits and collision hulls from Menagerie. Fitted the two-finger hand at the flange in simulation. The adapter, hand choice and drive gains are task choices |
| `assets/carrier.usdc`, `assets/build_carrier.py`, `assets/RIDGEBACK-LICENSE.txt` | [Clearpath Ridgeback description](https://github.com/ridgeback/ridgeback/tree/7f2489993f1369906e808402e8f45e4c2aebf5b3/ridgeback_description), [BSD-3-Clause notice](assets/RIDGEBACK-LICENSE.txt). Original Blender meshes under Apache-2.0 | Chassis dimensions, wheel stations, mass properties and radius informed a reduced contact model. Added the arm mount and visual roller assemblies. No Clearpath meshes included |
| `assets/hold.usdc.gz`, `assets/build_hold.py`, `assets/check_surface.py` | Original meshes and fixtures for this task, proposed under Apache-2.0 | Blender 4.5.3 generates the deck, the hull, lanterns, sea, barrels, cordage, pressure gauges, water column, guided boards, rocker, feed shutters and catch box. USD geometry moves with the recorded link frames. [Collision geometry](env/course.py) is separate |
| `assets/textures/` | [CC0 terms](https://polyhaven.com/license) for [Old Planks 02](https://polyhaven.com/a/old_planks_02) by Rob Tuytel, [Weathered Brown Planks](https://polyhaven.com/a/weathered_brown_planks) by Dimitrios Savva and Rico Cilliers, and [Wood Planks](https://polyhaven.com/a/wood_planks) by Amal Kumar | The 1K JPEG diffuse, roughness and OpenGL normal maps are supplied with [SHA-256 checksums](assets/textures/SHA256SUMS). Blender assigns physical UV scales to separate planks, ribs, beams and timber surfaces |
| `results/media/` | Rendered by this task in Isaac RTX from the trial states. Original camera work, HUD and lighting. The robot retains the source notices | JPEG views and silent H.264 videos. [DejaVu](https://dejavu-fonts.github.io/License.html) is used for captions. No font files are included |
| `results/states/`, `results/traces/`, `results/` | Measurements and analysis produced for this task | One complete win per seed, the matched failure and inflow ablation on 40000, four-condition traces, the motion audit and separate commissioning and stress measurements. The state reader uses `allow_pickle=False` |
| `env/`, `policies/`, `tests/` and top-level scripts | Original task implementation proposed under the repository's Apache-2.0 license | The project supplies no copy of Isaac Sim or its extensions |

All scenery is original. There are no game meshes, screenshots, voices, music, maps or source files in this folder. Obtain [Isaac Sim 4.5.0](https://docs.isaacsim.omniverse.nvidia.com/4.5.0/installation/install_workstation.html) separately under NVIDIA's license. The simulator loads the prepared data directly. Conversion tools are optional and run outside the scoring process.

## Rebuilding the scene

All nine surface maps and all models needed for drawing are included. The camera process unpacks the display into a private temporary directory and links the texture folder. Where symbolic links are unavailable, it copies only the maps.
Check the meshes with `blender --background --factory-startup --python-exit-code 1 --python "$T/assets/check_surface.py"`. This casts rays against the exported meshes and writes [surface.json](results/surface.json). It covers four hand contact areas. It does not check edges, the robot or scenery.

## Optional conversion

A clean checkout already contains the display layers, textures and physical parameters. To inspect the conversion in a separate checkout, put the directories above from [Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a) under `$SRC`. Use MuJoCo 3.5.0 as an XML reader with NumPy, SciPy and usd-core 25.5.1. The assets intended for Blender were authored in 4.5.3. Run the following from the repository root with `T` set as in the README.

```bash
python "$T/assets/build_arm.py" "$SRC/kinova_gen3/gen3.xml" "$SRC/franka_emika_panda/panda.xml"
blender --background --factory-startup --python "$T/assets/build_carrier.py"
blender --background --factory-startup --python "$T/assets/build_hold.py"
```

Rebuilding these inputs is optional. Changing a physical input calls for new measurements. All dynamics in the table are computed by PhysX.
