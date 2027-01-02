# Asset credits

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/hello_robot_stretch_3` | Stretch 3 XML, robot meshes and textures | Hello Robot and MuJoCo Menagerie contributors | [Pinned Menagerie model](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/hello_robot_stretch_3) | [Apache-2.0](env/hello_robot_stretch_3/LICENSE) | Large meshes gzip-compressed losslessly. Runtime scene and material changes in station.py |
| `env/hello_robot_stretch_3/assets` | Ember floor, cut, rock, tuft, flame and fir meshes, bark, rings, forestfloor, ember_pine and ember_stone textures | Task authors | Original procedural scenery | Apache-2.0 | Added to model resources |
| `env/cast.py`, `env/station.py` | People, monster, fire and campsite geometry | Task authors | Procedural | Apache-2.0 | Generated on reset |

No downloads are needed after installing the Python packages. The environment decompresses meshes in memory before loading the model. The XML by itself expects unpacked mesh files. No game assets are bundled.
