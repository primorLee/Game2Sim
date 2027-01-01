# Assets and licensing

Everything required for headless trials and camera views is in this task. There is nothing to download for the simulator. The videos and recordings are optional. [Download and checksum instructions](NOTES.md#done) pin them to a public archive revision.

| File or folder | What it contains | Author and source | License | Changes |
|---|---|---|---|---|
| `env/panda` | Panda arm and gripper, meshes and MJCF | Google DeepMind, [MuJoCo Menagerie at 75baad4](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda), based on Franka ROS | [Apache 2.0](env/panda/LICENSE) | The original collision geometry is retained. Modified visual meshes and XML are described below. |
| `env/textures` | Countertop and plaster | Poly Haven, [Wood Table 001](https://polyhaven.com/a/wood_table_001), [Concrete Wall 004](https://polyhaven.com/a/concrete_wall_004) | [CC0](https://polyhaven.com/license) | 1K diffuse JPEGs. Texture scale and tint are set in the scene. |
| `env/art.py`, `env/appearance.py`, `env/physics.py` | Diner, stovetop, faucet, stockpot, foods, cans, dishes, utensils and surrounding room | KeyuZHU19 contribution with Codex assistance | Apache 2.0 | Original procedural geometry and materials. Display-only details have no mass or contacts. |
| `downloads` | [Seed-0 videos, stills and 16 state records](https://github.com/KeyuZHU19/Game2Sim/tree/1c193bf64ea517ec6c8049e3836d4f71fe6009f0/soupception) | Original MuJoCo renders and traces from this contribution | Apache 2.0 for original work, underlying assets as above | Two cameras, playback speed, trial data and captions added by `render.py`. No sound. |

**Modification notice for the Panda files.** This distribution changes `panda.xml` to refer to the local mesh files and omits the bundled keyframe. Visual OBJ surfaces were welded at shared vertices, reduced to 3,500 triangles when larger and exported as STL. Mesh names preserve the original references. Collision files are unmodified. The runtime adds a tool site and wrist camera, sets the solver options and omits display-only geometry during headless runs.

The load-bearing scene includes the counter, pot floor, 24 rim segments, plate, storage shelf, faucet capsules, spring cap and movable ingredient and can proxies. Scenery outside the station is decorative. No models, textures, code, screenshots or audio were taken from the source game.
