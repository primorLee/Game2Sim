# Assets

The original loading dock, display, packing tape, barcode labels and supplemental wrist camera are generated from code. The task code and original footage are contributed under Apache-2.0. No commercial game files are used. Third-party packages and meshes retain their own licenses.

## Robot data

The [Hello Robot Stretch URDF repository](https://github.com/hello-robot/stretch_urdf) supplies the model `RE1V0/stretch_description_RE1V0_tool_stretch_gripper.urdf` and meshes. The pinned [0.1.2 data wheel](https://pypi.org/project/hello-robot-stretch-urdf/0.1.2/) includes Hello Robot's Clear BSD notice. The package is installed separately and no mesh is vendored in this folder.

```bash
python -m pip install --no-deps hello-robot-stretch-urdf==0.1.2
```

[env/stretch.py](env/stretch.py) reads the installed XML, resolves mesh paths, makes empty optical frames massless and prepends a force-limited planar drive. PyBullet estimates inertias from the collision bodies. The collision hulls for the four finger and tip links use the corresponding published visual meshes with the vendor scale. The arm and finger joints come from the URDF. The temporary physics description omits visual tags. [view/stretch.py](view/stretch.py) reads the original STL surfaces and applies each live link transform. It merges nearby vertices for CPU rendering, assigns materials, draws a simplified RGB camera housing and adds a virtual wrist sensor.

| Files | Source | Terms |
| --- | --- | --- |
| results/games/ | Generated simulation states and contacts | Apache-2.0 |
| results/media/ | Original images and silent movies from this simulator | Apache-2.0 with third-party asset notices above |

## Surface scans


| Folder | Origin | Terms |
| --- | --- | --- |
| view/surfaces/ | Poly Haven textures listed below | CC0 |

The 1K diffuse, OpenGL normal and roughness JPEGs in `view/surfaces/` come from [Poly Haven](https://polyhaven.com/license) under CC0. The renderer tiles, lights and tints the original maps at runtime. The scans are included and no additional account or download is needed.

- [hangar_concrete_floor](https://polyhaven.com/a/hangar_concrete_floor) by Dimitrios Savva.
- [painted_plaster_wall](https://polyhaven.com/a/painted_plaster_wall) by Amal Kumar.
- [painted_metal_shutter](https://polyhaven.com/a/painted_metal_shutter) by Dario Barresi, Rico Cilliers, Charlotte Baglioni.

The preview images in `results/media/` are generated from the live simulation. The renderer uses offscreen OpenGL 3.3 through ModernGL, with Mesa software rendering supported on Linux. The dynamics and trial checks run in PyBullet DIRECT. Labels use Pillow's built-in font.
