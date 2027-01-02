# Assets and licensing

All files for simulation and cameras are bundled. [Optional downloads](NOTES.md#done) use a pinned public revision. Arm and hand sources below are pinned to Menagerie revision `75baad4`.

| File or folder | Contents | Author and source | License | Changes |
|---|---|---|---|---|
| `env/gen3` | Kinova Gen3 arm and MJCF | Kinova Inc., [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/kinova_gen3) | [BSD 3-Clause](env/gen3/LICENSE) | Retained arm STL files. Adapted the wrist, finite continuous-joint window and position gains. |
| `env/gen3/hand*`, `env/gen3/finger*` | Parallel hand and finger meshes, hand MJCF section | Google DeepMind, [Panda model](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda), based on Franka ROS | [Apache 2.0](env/gen3/LICENSE.hand) | Reused coupled jaws and adjusted the mount and file references. |
| `env/textures` | Worktops and walls | Poly Haven, [Wood Table 001](https://polyhaven.com/a/wood_table_001), [Concrete Wall 004](https://polyhaven.com/a/concrete_wall_004), [Weathered Planks](https://polyhaven.com/a/weathered_planks) | [CC0](https://polyhaven.com/license) | 1K diffuse JPEGs. Texture scale and tint are set in the scene. |
| `env/art.py`, `env/appearance.py`, `env/physics.py`, `render.py` | Two rail carriages, workshop furniture, tool and enclosure, barred checkpoint, cell furniture, cistern, lighting and three-station camera layout, camera insets and task display | KeyuZHU19 contribution with AI assistance | Apache 2.0 | Original procedural geometry, materials and overlays. |
| `downloads` | [Rendered trials, stills and records](https://github.com/KeyuZHU19/Game2Sim/tree/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/gen3) | This contribution | Apache 2.0 for original content, underlying licenses above | MuJoCo camera frames, original captions, silent H.264 and animated GIF replays. |

**Modification notice.** Panda visual OBJ surfaces were welded at shared vertices, reduced to at most 3,500 triangles per large mesh and exported to STL. The runtime adds tool sites and cameras, sets solver options and omits decorative geometry during headless trials. The seven-axis arm uses the Menagerie force bounds of 105 Nm on the first four axes and 52 Nm on the remaining three. Continuous joints use a ±4π software window. The joint gains are tuned for position tracking. The controller lengthens large joint moves and Cartesian transfers. The flange carries the Panda parallel hand.

The wrench can slip or fall. The bin and grille move along guides. Both rail bases have mass and force-limited drives. The cistern is a solid collider. The scanner is a detection region. The wrench head uses simple collision proxies. Background decorations have no mass or contact. No assets, screenshots, sound or code from the original game are included.
