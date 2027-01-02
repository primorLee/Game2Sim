# Assets

Every external file, vendored robot model, rendered image, and published release artifact used by `outer-wilds-ash-twin-warp-core`. No models, textures, maps, audio, or code from Mobius Digital / Annapurna Interactive's *Outer Wilds* are used; all Nomai sandstone walls, carved glyph stones, Supernova schematic murals, cosmic starfield viewport, solar-pulse hazard bands, and Star-Gate emblems are procedurally generated in code (`env/scene.py`) with Pillow.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/panda/panda.xml` | Franka Emika Panda 7-DOF arm + 2-finger parallel gripper MJCF model | Google DeepMind MuJoCo Menagerie | [mujoco_menagerie (`75baad4`)](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) | Apache-2.0 (`env/panda/LICENSE`) | Loaded as XML body/asset fragment mounted on a 3-DOF wheeled expedition rover base in `env/scene.py` with a clip-free `wrist_cam` mounted on the narrow `+x` palm face of `hand`. |
| `env/panda/panda_assets.zip` | Compressed `.obj` visual/collision meshes for Franka Emika Panda | Google DeepMind MuJoCo Menagerie | [mujoco_menagerie (`75baad4`)](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda/assets) | Apache-2.0 (`env/panda/LICENSE`) | Zipped unmodified into one archive unpacked into MuJoCo's in-memory VFS at model load time. |
| `env/panda/LICENSE` | Upstream Apache-2.0 license for MuJoCo Menagerie Panda assets | Google DeepMind | [mujoco_menagerie LICENSE](https://github.com/google-deepmind/mujoco_menagerie/blob/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda/LICENSE) | Apache-2.0 | Unmodified copy. |
| `results/preview.png` | 1280×720 main-camera (`main_cam`) mid-trial preview of seed 100 | Task authors (`@yisuanwang`) | Rendered from `env/sim.py` (MuJoCo 4.2.0) | Apache-2.0 | None. |
| `results/wrist.png` | 640×480 robot wrist-camera (`wrist_cam`) close-up descending onto the Advanced Warp Core | Task authors (`@yisuanwang`) | Rendered from `env/sim.py` (MuJoCo 4.2.0) | Apache-2.0 | None. |
| `win.mp4` (external release) | 720p H.264 full winning trial video (seed 100) with `wrist_cam` PiP and live Supernova HUD | Task authors (`@yisuanwang`) | [Release `outer-wilds-ash-twin-warp-core-v1`](https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v1/win.mp4) | Apache-2.0 | Hosted in immutable GitHub Release to keep repository lightweight. |
| `lose.mp4` (external release) | 720p H.264 losing trial video (seed 100) showing real physical `thermal_pulse_strike` failure | Task authors (`@yisuanwang`) | [Release `outer-wilds-ash-twin-warp-core-v1`](https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v1/lose.mp4) | Apache-2.0 | Hosted in immutable GitHub Release to keep repository lightweight. |
| `recordings.zip` (external release) | 20 Hz `.jsonl.gz` full-state recordings for all 16 declared winning seeds (`100..115`) plus `lose-seed-100` | Task authors (`@yisuanwang`) | [Release `outer-wilds-ash-twin-warp-core-v1`](https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v1/recordings.zip) | Apache-2.0 | Hosted in immutable GitHub Release. |

**How to get them.** Nothing to download to run simulations, unit tests, or exact replays: the vendored Apache-2.0 Franka Emika Panda meshes (`env/panda/panda_assets.zip`, ~2.1 MB) are committed directly inside `env/panda/`, and all Ash Twin & Vessel textures are generated procedurally in memory by `env/scene.py`. To fetch the optional videos and 20 Hz state recordings from the immutable GitHub Release:

```bash
curl -fL -o win.mp4 https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v1/win.mp4
curl -fL -o lose.mp4 https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v1/lose.mp4
curl -fL -o recordings.zip https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v1/recordings.zip
```
