# Asset inventory

| File or folder | Source and terms | Changes and use |
|---|---|---|
| `assets/panda.json.gz`, `assets/arm.usdc`, `assets/wrist.usdc` | [Franka Emika Panda in MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda), [Apache-2.0 notice](assets/PANDA-LICENSE.txt) | Stored fixed frames, masses, inertia, limits and collision shapes in a compact parameter file. Converted display meshes into two USD layers split along the kinematic chain, in local link frames. Preserved notices apply to the modified model |
| `assets/room.usdc`, `assets/tex/` | Original project geometry, lights and seeded procedural materials, proposed under Apache-2.0 | Prepared static layer with timber worktop, window, cabin props and relative JPEG texture paths. The layer carries no external scene dependency |
| `assets/station.usdc`, `assets/build_station.py` | Original geometry and materials prepared in Blender 4.5.3, proposed under Apache-2.0 | Five rigid food cases, trays, rack, panel and switch. The scored collision representation is in [env/stage.py](env/stage.py) |
| `results/media/` | Rendered by this task in Isaac RTX from the trial states. Original camera work, HUD and lighting. The robot retains the source notices | JPEG views and silent H.264 videos. [DejaVu](https://dejavu-fonts.github.io/License.html) is used for captions. No font files are included |
| `results/states/`, `results/traces/`, `results/` | Measurements, events, score tables and audits produced by this implementation | Numeric recordings are read with pickle disabled |
| `env/`, `policies/`, `tests/` and top-level scripts | Original task implementation proposed under the repository's Apache-2.0 license | The project supplies no copy of Isaac Sim or its extensions |

All scenery is original. There are no game meshes, screenshots, voices, music, maps or source files in this folder. Obtain [Isaac Sim 4.5.0](https://docs.isaacsim.omniverse.nvidia.com/4.5.0/installation/install_workstation.html) separately under NVIDIA's license. The simulator loads the prepared data directly. Conversion tools are optional and run outside the scoring process.

## Optional model conversion

The USD layers, textures and physical parameters are included. No asset download is required for a trial. To inspect the parameter conversion in a separate copy, obtain the directory `franka_emika_panda` at the Menagerie revision above. With MuJoCo 3.5.0 and NumPy 1.26.4 installed, run the first command below. It reads model parameters and computes the home frames. Use a Blender 4.5.3 executable for the second command.

```bash
python "$T/assets/build_panda.py" "$SRC/franka_emika_panda"
blender --background --factory-startup --python "$T/assets/build_station.py"
```

These commands rebuild the physical parameter file and station layer. The static cabin, texture set and split display meshes ship as finished USD/JPEG assets. A clean checkout needs no Blender installation. Changing a physical input requires rerunning the experiments. The optional [Newton](https://github.com/newton-physics/newton) contact probe is separate from the scored runtime.
