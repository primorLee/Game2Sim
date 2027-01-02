# Assets and licensing

All files for simulation and cameras are bundled. [Optional downloads](NOTES.md#done) use a pinned public revision. Arm and hand sources below are pinned to Menagerie revision `75baad4`.

| File or folder | Contents | Author and source | License | Changes |
|---|---|---|---|---|
| `env/panda` | Panda arm and hand, meshes and MJCF | Google DeepMind, [Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda), based on Franka ROS | [Apache 2.0](env/panda/LICENSE) | Local file references, keyframe omitted. Original collision geometry retained. |
| `env/textures` | Countertop and plaster | Poly Haven, [Wood Table 001](https://polyhaven.com/a/wood_table_001), [Concrete Wall 004](https://polyhaven.com/a/concrete_wall_004) | [CC0](https://polyhaven.com/license) | 1K diffuse JPEGs. Texture scale and tint are set in the scene. |
| `env/art.py`, `env/appearance.py`, `env/physics.py`, `render.py` | Kitchen set, selector, burner, tap, pitcher rack, food replicas, cans, cooking indicators and steam, camera insets and task display | KeyuZHU19 contribution with AI assistance | Apache 2.0 | Original procedural geometry, materials and overlays. |
| `downloads` | [Rendered trials, stills and records](https://github.com/KeyuZHU19/Game2Sim/tree/8622e9069e3a55d06f97d0e08fcd2dd6bbec0278/v4/soupception/panda) | This contribution | Apache 2.0 for original content, underlying licenses above | MuJoCo camera frames, original captions, silent H.264 and animated GIF replays. |

**Modification notice.** Panda visual OBJ surfaces were welded at shared vertices, reduced to at most 3,500 triangles per large mesh and exported to STL. The runtime adds tool sites and cameras, sets solver options and omits decorative geometry during headless trials. The seven arm servos use the Menagerie limits of 87 Nm on joints 1–4 and 12 Nm on joints 5–7. The native Panda hand uses its coupled finger tendon.

The food and cans can slip. The slider, dial, plunger and pitcher have physical joints. Only a completed recipe exchanges bodies. The water surface and stream visualize a state variable. Background decorations have no mass or contact. No assets, screenshots, sound or code from the original game are included.
