# Assets

Original procedural geometry and simulation footage are contributed under Apache-2.0. The Franka Panda comes from the installed PyBullet data package under its [Apache-2.0 license](https://github.com/bulletphysics/bullet3/blob/master/examples/pybullet/gym/pybullet_data/franka_panda/LICENSE.txt). No model files from a game are used.

## Surface scans

| Folder | Origin | Terms |
| --- | --- | --- |
| view/surfaces/ | Poly Haven textures listed below | CC0 |
| results/media/ | Original camera recordings | Apache-2.0 |
| results/games/ | Simulated states from these trials | Apache-2.0 |

The 1K diffuse, OpenGL normal and roughness JPEGs in `view/surfaces/` come from [Poly Haven](https://polyhaven.com/license) under CC0. The renderer tiles, lights and tints the original maps at runtime. The scans are included and no additional account or download is needed.

- [hangar_concrete_floor](https://polyhaven.com/a/hangar_concrete_floor) by Dimitrios Savva.
- [painted_plaster_wall](https://polyhaven.com/a/painted_plaster_wall) by Amal Kumar.

The preview images in `results/media/` are generated from the live simulation. The renderer uses offscreen OpenGL 3.3 through ModernGL, with Mesa software rendering supported on Linux. The dynamics and trial checks run in PyBullet DIRECT. Labels use Pillow's built-in font.
