# Asset inventory

| File or folder | Origin | License and changes |
|---|---|---|
| robot | [Menagerie KUKA LBR iiwa 14](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/kuka_iiwa_14) plus [Panda hand](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) | BSD terms in robot/LICENSE for the arm, Apache-2.0 in robot/LICENSE-hand for the hand. Retained arm inertias, links, joint limits and meshes. Adapted servo gains, fixed flange pose, cameras and class names. This simulated adapter is untested on hardware. |
| env/scene.py, env/workshop.py, env/controls.py | Original laboratory, electronics and console geometry | Procedural geometry in MuJoCo. No extracted game files. |
| env/materials/plywood.png | [Plywood](https://polyhaven.com/a/plywood) | [Poly Haven CC0](https://polyhaven.com/license). 1K diffuse map transcoded from JPEG to RGB PNG. |
| env/materials/painted_plaster_wall.png | [Painted Plaster Wall](https://polyhaven.com/a/painted_plaster_wall) | Poly Haven CC0. 1K diffuse map transcoded from JPEG to RGB PNG. |
| env/materials/rubber_tiles.png | [Rubber Tiles](https://polyhaven.com/a/rubber_tiles) | Poly Haven CC0. 1K diffuse map transcoded from JPEG to RGB PNG. |
| env/materials | Remaining maps are original instrument labels, anodized metal, polymer, perforated wall, printed circuit board and gridded mat | Generated offline with drawing primitives and synthetic surface noise. Included as PNG. No third-party marks or font files. |
| env/boards.json | Original enumerated endgames | No copied levels |

Video titles use a locally installed font. No font is distributed. The task requires no extra asset download.

The tray, swing gate, pennant, contact shapes and telemetry graphics are original. No external rendering or extracted game art.

## Optional evidence

[Full win recordings](https://github.com/AetherNoah/Game2Sim/tree/a2dc93cd6123c64e98d4fd69b7f0ea22b9ed65b3/evidence/relay-panel-iiwa) and [films](https://github.com/AetherNoah/Game2Sim/tree/13cbb3d5e037282ec75d9ea05dc71090be1ef426/media/relay-panel-iiwa) are hosted separately on the author's GitHub fork. They are not needed to run the simulator. Download a seed by replacing 0 with the wanted seed in the following commands.

```sh
python -c "from pathlib import Path; Path('recordings').mkdir(exist_ok=True)"
curl -fL https://raw.githubusercontent.com/AetherNoah/Game2Sim/a2dc93cd6123c64e98d4fd69b7f0ea22b9ed65b3/evidence/relay-panel-iiwa/win-0.npz -o recordings/win-0.npz
```
