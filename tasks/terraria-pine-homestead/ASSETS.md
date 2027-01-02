# Asset inventory

| File or folder | Origin | License and changes |
|---|---|---|
| robot | [MuJoCo Menagerie Panda](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) | Apache-2.0, robot/LICENSE. Bundled MJCF and meshes. The loader resolves paths, removes the home keyframe, adds a camera, configures the solver and builds the surroundings. |
| env/scene.py, env/timber.py, env/workshop.py | Procedural miniature, work cell and furniture. The material helpers build on the earlier Relay Panel prototype. | Original geometry. No game assets. |
| env/art4 | Original procedural meadow and mountain horizon | Created for the cabin clearing |
| env/materials/plywood.png | [Plywood](https://polyhaven.com/a/plywood) | [Poly Haven CC0](https://polyhaven.com/license). 1K diffuse map converted to PNG. |
| env/materials/painted_plaster_wall.png | [Painted Plaster Wall](https://polyhaven.com/a/painted_plaster_wall) | Poly Haven CC0. 1K diffuse map converted to PNG. |
| env/materials/rubber_tiles.png | [Rubber Tiles](https://polyhaven.com/a/rubber_tiles) | Poly Haven CC0. 1K diffuse map converted to PNG. |
| env/materials | Original window panoramas, inlaid rug, instrument labels and workshop surfaces. | Drawing primitives and synthetic noise. The graphic materials are reused from the local Pine / 20 prototype. |

The demonstration uses a locally installed font. No font files are distributed. All required simulator assets are included.

The base is original procedural geometry in env/mobile.py. The nominal wheel radius, track and wheelbase follow [Husky description](https://github.com/husky/husky/blob/noetic-devel/husky_description/urdf/husky.urdf.xacro). The offset mount, masses, tire contact approximation and motors are simulation assumptions. No base CAD or commercial game graphics, characters or audio are bundled.
