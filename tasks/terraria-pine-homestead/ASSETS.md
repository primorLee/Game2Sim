# Asset inventory

| File or folder | Origin | License and changes |
|---|---|---|
| results/models/inputs | Six original seed-zero JPEGs from MuJoCo 3.3.7, using Trial.read with the wide and wrist cameras on Panda, [iiwa 14](../terraria-pine-homestead-iiwa/ASSETS.md) and [Gen3](../terraria-pine-homestead-gen3/ASSETS.md). The brief and stock data describe the same initial scene. | Task-authored material under Apache-2.0. Mesh sources retain their own terms (Apache-2.0 Panda and hand, BSD iiwa and Gen3). The 640 × 360 frames were encoded directly from the simulator. |
| robot | [MuJoCo Menagerie Panda](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) | Apache-2.0, robot/LICENSE. Bundled MJCF and meshes. The loader resolves paths, removes the home keyframe, adds a camera, configures the solver and builds the surroundings. |
| env/scene.py, env/timber.py, env/workshop.py | Procedural miniature, work cell and furniture. The material helpers build on the earlier Relay Panel prototype. | Original geometry. No game assets. |
| env/art4 | Original procedural meadow and mountain horizon | Created for the cabin clearing |
| env/materials/plywood.png | [Plywood](https://polyhaven.com/a/plywood) | [Poly Haven CC0](https://polyhaven.com/license). 1K diffuse map converted to PNG. |
| env/materials/painted_plaster_wall.png | [Painted Plaster Wall](https://polyhaven.com/a/painted_plaster_wall) | Poly Haven CC0. 1K diffuse map converted to PNG. |
| env/materials/rubber_tiles.png | [Rubber Tiles](https://polyhaven.com/a/rubber_tiles) | Poly Haven CC0. 1K diffuse map converted to PNG. |
| env/materials | Original window panoramas, inlaid rug, instrument labels and workshop surfaces. | Drawing primitives and synthetic noise. The graphic materials are reused from the local Pine / 20 prototype. |

The demonstration uses a locally installed font. No font files are distributed. All required simulator assets are included.

The base is original procedural geometry in env/mobile.py. The nominal wheel radius, track and wheelbase follow [Husky description](https://github.com/husky/husky/blob/noetic-devel/husky_description/urdf/husky.urdf.xacro). The offset mount, masses, tire contact approximation and motors are simulation assumptions. No base CAD or commercial game graphics, characters or audio are bundled.

## Optional evidence

[Full win recordings](https://github.com/AetherNoah/Game2Sim/tree/93de0da934927a59ea81089874bd1d11c7159395/evidence/terraria-pine-homestead) and [films](https://github.com/AetherNoah/Game2Sim/tree/13cbb3d5e037282ec75d9ea05dc71090be1ef426/media/terraria-pine-homestead) are hosted separately on the author's GitHub fork. They are not needed to run the simulator. Download a seed by replacing 0 with the wanted seed in the following commands.

```sh
python -c "from pathlib import Path; Path('recordings').mkdir(exist_ok=True)"
curl -fL https://raw.githubusercontent.com/AetherNoah/Game2Sim/93de0da934927a59ea81089874bd1d11c7159395/evidence/terraria-pine-homestead/win-0.npz -o recordings/win-0.npz
```

The simulator records at 50 Hz plus event frames. Seeds 0–3 retain the original double-precision archives. For seeds 4–15 the download retains 25 Hz plus every event boundary and the last frame. It stores joint positions, velocities and controls as float32. Contacts, progress and event counts follow the retained frames. Timestamps, start data and event details are preserved. Replaying with PINE_RECORDINGS set writes the original 50 Hz data locally.
