# Asset inventory

| File or folder | Source and terms | Changes and use |
|---|---|---|
| `assets/body.json.gz`, `assets/display.usdc` | [Menagerie Unitree G1](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/unitree_g1) and [Unitree hand model](https://github.com/unitreerobotics/unitree_ros/blob/247d4bb35c692b82bd83e39a9ef710d6747c9c53/robots/g1_description/g1_29dof_with_hand_rev_1_0.urdf). Retain the BSD-3-Clause [body](assets/G1-LICENSE.txt) and [hand](assets/DEX3-LICENSE.txt) notices and disclaimers | Replaced the simplified hands with jointed fingers. Combined palm and wrist inertias, kept the published body limits and eight foot spheres, derived collision hulls, simplified display triangles and bound materials. Frozen configuration values come from the deployment file below |
| `assets/hold.usdc.gz`, `assets/build_hold.py`, `assets/check_surface.py` | Original meshes and fixtures for this task, proposed under Apache-2.0 | Blender 4.5.3 generates the deck, the hull, lanterns, sea, barrels, cordage, pressure gauges, water column, guided boards, rocker, feed shutters and catch box. USD geometry moves with the recorded link frames. [Collision geometry](env/course.py) is separate |
| `assets/textures/` | [CC0 terms](https://polyhaven.com/license) for [Old Planks 02](https://polyhaven.com/a/old_planks_02) by Rob Tuytel, [Weathered Brown Planks](https://polyhaven.com/a/weathered_brown_planks) by Dimitrios Savva and Rico Cilliers, and [Wood Planks](https://polyhaven.com/a/wood_planks) by Amal Kumar | The 1K JPEG diffuse, roughness and OpenGL normal maps are supplied with [SHA-256 checksums](assets/textures/SHA256SUMS). Blender assigns physical UV scales to separate planks, ribs, beams and timber surfaces |
| `downloads/policy.onnx` | [Unitree RL Lab velocity controller](https://github.com/unitreerobotics/unitree_rl_lab/tree/4960b84732b0c2ec593dccbfe963fda1bcd7b1e3) and [configuration](https://github.com/unitreerobotics/unitree_rl_lab/blob/4960b84732b0c2ec593dccbfe963fda1bcd7b1e3/deploy/robots/g1_29dof/config/policy/velocity/v0/params/deploy.yaml) at immutable revision `4960b84732b0c2ec593dccbfe963fda1bcd7b1e3` | External download only. The [repository license](https://github.com/unitreerobotics/unitree_rl_lab/blob/4960b84732b0c2ec593dccbfe963fda1bcd7b1e3/LICENCE) is Apache-2.0. No separate weight grant is assumed. Verify upstream terms for your use. The weights remain outside the task |
| `downloads/runtime/` | [ONNX Runtime 1.22.0](https://github.com/microsoft/onnxruntime/tree/v1.22.0), MIT | Locally installed CPU runtime, excluded from git |
| `results/media/` | Rendered by this task in Isaac RTX from the trial states. Original camera work, HUD and lighting. The robot retains the source notices | JPEG views and silent H.264 videos. [DejaVu](https://dejavu-fonts.github.io/License.html) is used for captions. No font files are included |
| `results/states/`, `results/traces/`, `results/` | Measurements and analysis produced for this task | One complete win per seed, the matched failure and inflow ablation on 40000, four-condition traces, the motion audit and separate commissioning and stress measurements. The state reader uses `allow_pickle=False` |
| `env/`, `policies/`, `tests/` and top-level scripts | Original task implementation proposed under the repository's Apache-2.0 license | The project supplies no copy of Isaac Sim or its extensions |

All scenery is original. There are no game meshes, screenshots, voices, music, maps or source files in this folder. Obtain [Isaac Sim 4.5.0](https://docs.isaacsim.omniverse.nvidia.com/4.5.0/installation/install_workstation.html) separately under NVIDIA's license. The simulator loads the prepared data directly. Conversion tools are optional and run outside the scoring process.

## Fixed controller

The [downloader](prepare.py) retrieves [the exact ONNX file](https://raw.githubusercontent.com/unitreerobotics/unitree_rl_lab/4960b84732b0c2ec593dccbfe963fda1bcd7b1e3/deploy/robots/g1_29dof/config/policy/velocity/v0/exported/policy.onnx) without credentials. It refuses to overwrite mismatched files. Run `python "$T/prepare.py"` from the repository root with `T` as in the README. For a pre-staged copy set `G1_POLICY` to the full path and run `python "$T/prepare.py" --offline`. The runtime checks the same SHA-256 before inference.

| Input | SHA-256 |
|---|---|
| `policy.onnx` | `610c27e463a8f666aa50a06346678c00b4df3859f10b54bcc1f817c28251406f` |
| `deploy.yaml` | `64b04c0596a7010f39f8ac6e9ec46dc750141063cdcf2d42c83ecc444e57bc63` |

## Rebuilding the scene

All nine surface maps and all models needed for drawing are included. The camera process unpacks the display into a private temporary directory and links the texture folder. Where symbolic links are unavailable, it copies only the maps.
Check the meshes with `blender --background --factory-startup --python-exit-code 1 --python "$T/assets/check_surface.py"`. This casts rays against the exported meshes and writes [surface.json](results/surface.json). It covers four hand contact areas. It does not check edges, the robot or scenery.

## Optional conversion

In a separate copy of the project, put the Menagerie `unitree_g1` directory at `$SRC/g1`. Put the upstream hand URDF at `$SRC/dex/dex.urdf` with its [hand mesh files](https://github.com/unitreerobotics/unitree_ros/tree/247d4bb35c692b82bd83e39a9ef710d6747c9c53/robots/g1_description/meshes) in `$SRC/dex/meshes` and the [Unitree ROS license](https://github.com/unitreerobotics/unitree_ros/blob/247d4bb35c692b82bd83e39a9ef710d6747c9c53/LICENSE) in `$SRC/dex/LICENSE`. Place the pinned configuration at `$SRC/deploy.yaml`. Use MuJoCo 3.5.0 only to parse the model and compute its initial frames. The conversion also uses NumPy, SciPy, PyYAML, OpenUSD and fast-simplification 0.1.12. For the hold use Blender 4.5.3.

```bash
python "$T/assets/build.py" "$SRC"
python "$T/assets/display.py" "$SRC"
blender --background --factory-startup --python "$T/assets/build_hold.py"
```

Runtime reproduction uses the checked-in versions. USD encoding may vary between tool builds. Treat a changed physical model as a fresh experiment.
