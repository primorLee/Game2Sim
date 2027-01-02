# Assets

Everything in the scene that was not made by code in this folder, plus rendered previews and external media archives. Nothing was taken from *7 Days to Die*.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/tidybot/tidybot.xml`, `env/tidybot/tidybot_assets.zip`, `env/tidybot/LICENSE_TIDYBOT` | Stanford TidyBot MJCF + 21 STL meshes (`sha256` zip: `38139de2b5b1...`): native Stanford holonomic mobile base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger parallel gripper | Google DeepMind, Stanford University (TidyBot), Kinova Robotics, and Robotiq | [google-deepmind/mujoco_menagerie: stanford_tidybot](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/stanford_tidybot) (commit `75baad4273c9baa79bbafd158a96098831a96b3a`) | MIT (`env/tidybot/LICENSE_TIDYBOT`) | Namespaced MJCF bodies/joints/meshes with `tb_` prefix and packaged 21 STL meshes into `tidybot_assets.zip` loaded with flat basenames in `env/scene.py`; mounted `tb_base_link` inside planar `robot_base` (`base_x`, `base_y`, `base_yaw`); enabled `condim="4"` torsional friction on `tb_pad_box1`/`tb_pad_box2` and widened `wrist_cam` `fovy` from `41.84` to `68` deg so both Robotiq 2F-85 jaws and the panel handle stay in frame |
| `env/textures/concrete_floor_worn_001_diff_1k.jpg` | Worn cracked concrete courtyard & forge floor 1K diffuse texture (`sha256`: `6e40c0fc908f...`) | Dimitrios Savva, Rico Cilliers | [Poly Haven: concrete_floor_worn_001](https://polyhaven.com/a/concrete_floor_worn_001) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None (decoded to in-memory PNG in `env/scene.py`) |
| `env/textures/brown_planks_03_diff_1k.jpg` | Weathered timber palisade walls, reinforcement planks, and crates 1K diffuse texture (`sha256`: `8dfae22286fa...`) | Rob Tuytel | [Poly Haven: brown_planks_03](https://polyhaven.com/a/brown_planks_03) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/rough_wood_diff_1k.jpg` | Rough-hewn bay framing posts, lintels, watchtower posts, and rack beams 1K diffuse texture (`sha256`: `abc46d8e3163...`) | Rob Tuytel | [Poly Haven: rough_wood](https://polyhaven.com/a/rough_wood) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/corrugated_iron_diff_1k.jpg` | Galvanized corrugated-iron Forge Shed walls & chimney 1K diffuse texture (`sha256`: `7f3649dd0d05...`) | Jenelle van Heerden, Dimitrios Savva | [Poly Haven: corrugated_iron](https://polyhaven.com/a/corrugated_iron) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/rusty_metal_02_diff_1k.jpg` | Oxidized iron fortification latches, bay cheek guides, and structural wall ribs 1K diffuse texture (`sha256`: `adaf09439151...`) | Rob Tuytel | [Poly Haven: rusty_metal_02](https://polyhaven.com/a/rusty_metal_02) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/metal_plate_02_diff_1k.jpg` | Forged-steel reinforcement plates and structural metal trim 1K diffuse texture (`sha256`: `6e80877d0e9d...`) | Rob Tuytel | [Poly Haven: metal_plate_02](https://polyhaven.com/a/metal_plate_02) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `results/preview.png` | 1280×720 mid-trial overview render from `main_cam` (seed 100, `bay_0` fortified, Stanford TidyBot carrying `timber_1` toward `bay_1`) | Rendered by `env/scene.py` in MuJoCo 4.2.0 (`MUJOCO_GL=egl`) | Generated in this task | Apache-2.0 | None |
| `results/wrist.png` | 640×480 robot eye-in-hand render from `wrist_cam` showing the Robotiq 2F-85 4-bar linkage and silicone pads aligned over `timber_0` handle (seed 100) | Rendered by `env/scene.py` in MuJoCo 4.2.0 (`MUJOCO_GL=egl`) | Generated in this task | Apache-2.0 | None |
| External release media (`win_tidybot.mp4`, `recordings_tidybot.zip`, `robot3_work.png`) | 720p H.264 winning trial video with `wrist_cam` PiP + HUD, 20 Hz full-state recordings for all 16 declared seeds (`100..115`), and Robot 3 live MuJoCo EGL working still | Rendered from live MuJoCo 4.2.0 EGL trials of this task | [GitHub Release `v3-7-days-to-die-horde-wall`](https://github.com/yisuanwang/Game2Sim/releases/tag/v3-7-days-to-die-horde-wall) | Apache-2.0 | Kept outside git to keep the task folder compact |

**How to get them.** Nothing to download to run simulations or replay trials: the Stanford TidyBot MJCF/meshes (`env/tidybot/`, ~2.9 MB) and all 6 Poly Haven CC0 1K textures (`env/textures/`, ~3.2 MB) are committed directly inside the task folder (total folder size well below the 50 MB limit). To download the external video and 20 Hz state recordings for review:

```bash
mkdir -p tasks/7-days-to-die-horde-wall-tidybot/downloads
curl -fsSL -o tasks/7-days-to-die-horde-wall-tidybot/downloads/win_tidybot.mp4 \
  https://github.com/yisuanwang/Game2Sim/releases/download/v3-7-days-to-die-horde-wall/win_tidybot.mp4
curl -fsSL -o tasks/7-days-to-die-horde-wall-tidybot/downloads/recordings_tidybot.zip \
  https://github.com/yisuanwang/Game2Sim/releases/download/v3-7-days-to-die-horde-wall/recordings_tidybot.zip
```
