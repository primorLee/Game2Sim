# Assets

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| downloads/ | Unitree G1 XML and meshes | Unitree and mjlab contributors | [mjlab 1.6.2 wheel](https://pypi.org/project/mjlab/1.6.2/) | Apache-2.0 as packaged, see wheel LICENSE | Runtime ground, cameras, armature, motors and switches. Files stay local. |
| env/ | Station, lighting and switches | Task contributor | Generated in Python | Apache-2.0 | Original |

From this folder run `python env/fetch.py`. It checks the SHA-256 of the pinned pure Python wheel, extracts only XML and STL files and never imports mjlab. The wheel license is in `mjlab-1.6.2.dist-info/licenses/LICENSE`. No game files are needed.
