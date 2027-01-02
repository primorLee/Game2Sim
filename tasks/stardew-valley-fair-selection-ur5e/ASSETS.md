# Assets

All geometry, signs and labels except the robot were designed for this workstation. The game supplied no image, text file, level, mesh, sound or code. There is no asset download at run time. The contact-only replay and the camera use the same kinematic frames.

| File or folder | What | Author and source | License | Changes |
|---|---|---|---|---|
| `env/panda` | Panda MJCF, convex contact and visual meshes | [Google DeepMind MuJoCo Menagerie, Franka Emika Panda](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) | [Apache-2.0](env/panda/LICENSE) | XML and mesh contents unchanged, meshes grouped in two lossless ZIPs. Finger visuals shared with the contact archive. The loader adds a TCP site and edits servo and contact parameters in memory. |
| `media` | Images from the scripted development run on seed 11 | This task, rendered with the same assets and camera as an agent | Apache-2.0 | PNG exports at 1280 × 720. |
| `env/sets.py`, `env/mesh.py`, `env/props.py`, `env/camera.py`, `env/shaders.py` | Procedural props, materials, labels, lighting and RGB renderer | This task | Apache-2.0 | Original scene. |
| System fonts, not redistributed | Print on the props and video titles | [DejaVu project](https://dejavu-fonts.github.io/), Sans and Serif | [DejaVu license](https://github.com/dejavu-fonts/dejavu-fonts/blob/master/LICENSE) | Rendered text only. Pillow's default font is a fallback. |
| `env/surface` | brown planks 03 | Rob Tuytel via [Poly Haven](https://polyhaven.com/a/brown_planks_03) | [CC0](https://polyhaven.com/license) | Original 1k diffuse, ARM and normal JPEGs. Tinted, tiled and sampled by the shader. |
| `env/surface` | painted plaster wall | Amal Kumar via [Poly Haven](https://polyhaven.com/a/painted_plaster_wall) | [CC0](https://polyhaven.com/license) | Original 1k diffuse, ARM and normal JPEGs. Tinted, tiled and sampled by the shader. |
| `env/surface` | rough linen | colormass, Rico Cilliers via [Poly Haven](https://polyhaven.com/a/rough_linen) | [CC0](https://polyhaven.com/license) | Original 1k diffuse, ARM and normal JPEGs. Tinted, tiled and sampled by the shader. |
| `env/surface` | wood table 001 | Dimitrios Savva, Rico Cilliers via [Poly Haven](https://polyhaven.com/a/wood_table_001) | [CC0](https://polyhaven.com/license) | Original 1k diffuse, ARM and normal JPEGs. Tinted, tiled and sampled by the shader. |
| `downloads` | Win and loss films, paired runs, new layouts and camera-policy recordings | [Generated from this implementation](https://github.com/Bobyue0118/Game2Sim/releases/tag/fair-v1) | Apache-2.0 with the above third-party notices | Released separately. No original game assets. |

The adjacent JSON files preserve each texture's source URLs, credits, byte lengths and upstream checksums. The camera uses the same geometry, lighting and labels during live calls and replay. Quality 2 uses double-resolution sampling and a larger shadow map. The two inspection cameras can add depth of field. Surroundings and decorative details outside the manipulation lanes are visual only. Graspable units have separate free joints and simplified contact surfaces.

## Fixed release

The [`fair-v1` release](https://github.com/Bobyue0118/Game2Sim/releases/tag/fair-v1) is a public archive on the contributor's fork. All simulation and rendering assets are in this task. Only the evidence files are external. To fetch and verify them from the **task folder** run

```bash
mkdir -p downloads
base=https://github.com/Bobyue0118/Game2Sim/releases/download/fair-v1
for file in win.mp4 lose.mp4 evaluation.zip heldout.zip camera.zip; do
    curl -fL --retry 3 "$base/$file" -o "downloads/$file"
done
(cd downloads && sha256sum -c ../results/artifacts.sha256)
python audit_runs.py --archives downloads
```

[Recording layout and video generation](EVIDENCE.md) · [Controller and model source](env/panda/README.md)


## Published robot model
The Universal Robots UR5e and Robotiq 2F-85 gripper are downloaded by `env/get_assets.py` from MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a`. The script records SHA-256 values before writing files.
