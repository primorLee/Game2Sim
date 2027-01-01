# Asset provenance

| File or folder | Content | Origin | License |
|---|---|---|---|
| env/world.py | Moving carton with sliding cover, work surface, outlines, five desk items and gripper | Original procedural geometry | Apache-2.0 |
| results/media/ | Silent recordings and previews of the desk | Live joint and body transforms through view/scene.py | Apache-2.0 |
| results/games/ | Compressed simulation states and events | Generated from this task | Apache-2.0 |

The outlined mat, bands and labels are visual elements. The work surface, carton walls and lid, individual item bodies, opposing fingers and their palm have collision geometry. The video uses Pillow's built-in font, with the display and counters composited over simulated views. No game files, external art or robot downloads are required. Runtime dependencies retain their own licenses.

## Surface scans

| Folder | Origin | Terms |
| --- | --- | --- |
| view/surfaces/ | Poly Haven textures listed below | CC0 |

The 1K diffuse, OpenGL normal and roughness JPEGs in `view/surfaces/` come from [Poly Haven](https://polyhaven.com/license) under CC0. The renderer tiles, lights and tints the original maps at runtime. The scans are included and no additional account or download is needed.

- [oak_wood_planks](https://polyhaven.com/a/oak_wood_planks) by Dimitrios Savva.
- [painted_plaster_wall](https://polyhaven.com/a/painted_plaster_wall) by Amal Kumar.

The preview images in `results/media/` are generated from the live simulation. The renderer uses offscreen OpenGL 3.3 through ModernGL, with Mesa software rendering supported on Linux. The dynamics and trial checks run in PyBullet DIRECT. Labels use Pillow's built-in font.
