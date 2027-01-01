# Assets

The floor, bay markers, divider, robot and cartons are original box primitives generated in `env/world.py`. Source files are contributed under the repository's Apache-2.0 license. Demo footage is rendered from that simulation; it has no audio, imported game assets or third-party artwork. No external scene downloads are needed.

PyBullet is a runtime dependency under its own zlib license. The renderer uses the default font distributed with Pillow for the video overlay. FFmpeg is an optional recording dependency.

| Files | Source | Terms |
|---|---|---|
| results/media/ | CPU recordings of this task, rendered from the same PyBullet poses as the cameras | Apache-2.0 |

## Surface scans

The 1K diffuse, OpenGL normal and roughness JPEGs in `view/surfaces/` come from [Poly Haven](https://polyhaven.com/license) under CC0. The renderer tiles, lights and tints the original maps at runtime. The scans are included and no additional account or download is needed.

- [hangar_concrete_floor](https://polyhaven.com/a/hangar_concrete_floor) by Dimitrios Savva.
- [painted_plaster_wall](https://polyhaven.com/a/painted_plaster_wall) by Amal Kumar.
- [painted_metal_shutter](https://polyhaven.com/a/painted_metal_shutter) by Dario Barresi, Rico Cilliers, Charlotte Baglioni.

The preview images in `results/media/` are generated from the live simulation. The renderer uses offscreen OpenGL 3.3 through ModernGL, with Mesa software rendering supported on Linux. The dynamics and trial checks run in PyBullet DIRECT. Labels use Pillow's built-in font.
