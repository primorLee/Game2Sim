# Assets

Every external file, vendored robot model, rendered image, and published release recording used by `baba-is-you-rule-blocks` (Robot 1 sibling of [`tasks/baba-is-you-rule-blocks-ur5e-allegro/`](../baba-is-you-rule-blocks-ur5e-allegro/)). No sprites, fonts, textures, maps, audio, or code from Hempuli's *Baba Is You* are used; all word-block lettering, Baba figurine faces, Skull monolith graphics, stone floors, brick masonry, vault doors, and rule banners are procedurally generated in code (`env/scene.py`) with Pillow.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/panda/panda.xml` | Franka Emika Panda 7-DOF arm + 2-finger hand MJCF model | Google DeepMind MuJoCo Menagerie | [mujoco_menagerie (`75baad4`)](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) | Apache-2.0 (`env/panda/LICENSE`) | Loaded as XML fragment mounted onto a 3-DOF wheeled rover base in `env/scene.py` with a wrist camera (`wrist_cam`) attached to `hand`. |
| `env/panda/panda_assets.zip` | Compressed `.obj` visual/collision meshes for Franka Emika Panda | Google DeepMind MuJoCo Menagerie | [mujoco_menagerie (`75baad4`)](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda/assets) | Apache-2.0 (`env/panda/LICENSE`) | Zipped unmodified into one archive unpacked into MuJoCo's in-memory VFS at model load time. |
| `env/panda/LICENSE` | Upstream Apache-2.0 license for MuJoCo Menagerie Panda assets | Google DeepMind | [mujoco_menagerie LICENSE](https://github.com/google-deepmind/mujoco_menagerie/blob/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda/LICENSE) | Apache-2.0 | Unmodified copy. |
| `results/preview.png` | 1280×720 main-camera (`main_cam`) mid-trial preview of seed 100 | Task authors (`@yisuanwang`) | Rendered from `env/sim.py` (MuJoCo 4.2.0) | Apache-2.0 | None. |
| `results/wrist.png` | 640×480 robot wrist-camera (`wrist_cam`) close-up approaching the `WIN` Word Block | Task authors (`@yisuanwang`) | Rendered from `env/sim.py` (MuJoCo 4.2.0) | Apache-2.0 | None. |
| `win.mp4` (external release) | 720p H.264 full winning trial video (seed 100) with `wrist_cam` PiP and live rule HUD | Task authors (`@yisuanwang`) | [Release `baba-is-you-rule-blocks-v2`](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/win.mp4) | Apache-2.0 | Hosted in immutable GitHub Release to keep repository lightweight. |
| `lose.mp4` (external release) | 720p H.264 losing trial video (seed 100) showing physical `skull_defeat_contact` collision | Task authors (`@yisuanwang`) | [Release `baba-is-you-rule-blocks-v2`](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/lose.mp4) | Apache-2.0 | Hosted in immutable GitHub Release to keep repository lightweight. |
| `whole_scene.png`, `closeup_object.png`, `robot_at_work.png`, `model_camera_view.png` (external release) | Four live MuJoCo 4.2.0 review stills on seed 100 (whole chamber, handled Word Block close-up, Panda grasping, raw `env/agent.py` camera view) | Task authors (`@yisuanwang`) | [Release `baba-is-you-rule-blocks-v2`](https://github.com/yisuanwang/Game2Sim/releases/tag/baba-is-you-rule-blocks-v2) | Apache-2.0 | Hosted in immutable GitHub Release. |
| `recordings.zip` (external release) | 20 Hz `.jsonl.gz` full-state recordings for all 16 declared winning seeds (`100..115`) plus `lose-seed-100` | Task authors (`@yisuanwang`) | [Release `baba-is-you-rule-blocks-v2`](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/recordings.zip) | Apache-2.0 | Hosted in immutable GitHub Release. |

**How to get them.** Nothing to download to run simulations or replay trials: the vendored Apache-2.0 Franka Emika Panda meshes (`env/panda/panda_assets.zip`, ~2.1 MB) are committed directly inside `env/panda/`, and all chamber/word textures are generated procedurally in memory by `env/scene.py`. To download the optional videos and 20 Hz replay recordings from the immutable GitHub Release `baba-is-you-rule-blocks-v2`:

```bash
curl -fL -o win.mp4 https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/win.mp4
curl -fL -o lose.mp4 https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/lose.mp4
curl -fL -o recordings.zip https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/recordings.zip
```
