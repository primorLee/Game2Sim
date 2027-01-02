# Assets and permissions

| Folder | Origin | Terms |
| --- | --- | --- |
| ur5e/ | MuJoCo Menagerie, adapted arm and link meshes | See ur5e/LICENSE |
| textures/ | Poly Haven scans | CC0 |
| results/media/ | MuJoCo views and demonstration films | Apache-2.0 |
| results/games/ | Trial recordings | Apache-2.0 |

The [published Universal Robots UR5e model](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/universal_robots_ur5e) from MuJoCo Menagerie is included in [ur5e/](ur5e/). The upstream [license](ur5e/LICENSE) is retained. BSD-style redistribution under the included notice. The arm description retains transforms, inertial parameters, joint limits and contact geometry. Meshes were welded and converted to binary STL with trimesh, with quadric reduction where the volume check permitted. Gravity compensation, servos, end tooling, cameras and the workspace are adaptations. The carrier, when present, is a simplified support. The gripper is an abstraction, not a certified hardware configuration.

The [Poly Haven](https://polyhaven.com/license) textures in [textures/](textures/) are CC0. Diffuse maps were resampled to 512 px and saved as PNG. [Hangar concrete floor](https://polyhaven.com/a/hangar_concrete_floor) by Dimitrios Savva, [painted plaster wall](https://polyhaven.com/a/painted_plaster_wall) by Amal Kumar, and [painted metal shutter](https://polyhaven.com/a/painted_metal_shutter) by Dario Barresi, Rico Cilliers and Charlotte Baglioni.

Room fixtures, prop designs, camera arrangement, simulation code, recordings and HUD are original task contributions under Apache 2.0. No game files, game music or third-party footage are included. Video labels use locally available fonts through Pillow. No fonts or encoders are redistributed. MuJoCo, NumPy, Pillow and imageio-ffmpeg are installed separately. The archive in [results/games/](results/games/) is part of this versioned task. No additional asset download is required.
