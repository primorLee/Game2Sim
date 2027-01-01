# Assets

Everything in the scene that was not made by code in this folder, plus rendered previews and external media archives. Nothing was taken from *7 Days to Die*.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/panda/panda.xml`, `env/panda/panda_assets.zip`, `env/panda/LICENSE` | Franka Emika Panda 7-DOF arm & parallel-jaw hand MJCF + STL/OBJ meshes (`sha256` zip: `4a1e806900aa...`) | Google DeepMind & Franka Emika | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) (commit `75baad4273c9baa79bbafd158a96098831a96b3a`) | Apache-2.0 (`env/panda/LICENSE`) | Packaged STL/OBJ meshes into `panda_assets.zip` loaded with flat basenames in `env/scene.py`; mounted `link0` on a mobile wheeled base; configured fingertip friction (`2.0`) and `±100 N` gripper tendon limit; added `grip_site` and `wrist_cam` |
| `env/textures/concrete_floor_worn_001_diff_1k.jpg` | Worn cracked concrete courtyard & forge floor 1K diffuse texture (`sha256`: `6e40c0fc908f...`) | Dimitrios Savva, Rico Cilliers | [Poly Haven: concrete_floor_worn_001](https://polyhaven.com/a/concrete_floor_worn_001) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None (decoded to in-memory PNG in `env/scene.py`) |
| `env/textures/brown_planks_03_diff_1k.jpg` | Weathered timber palisade walls, reinforcement planks, and crates 1K diffuse texture (`sha256`: `8dfae22286fa...`) | Rob Tuytel | [Poly Haven: brown_planks_03](https://polyhaven.com/a/brown_planks_03) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/rough_wood_diff_1k.jpg` | Rough-hewn bay framing posts, lintels, watchtower posts, and rack beams 1K diffuse texture (`sha256`: `abc46d8e3163...`) | Rob Tuytel | [Poly Haven: rough_wood](https://polyhaven.com/a/rough_wood) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/corrugated_iron_diff_1k.jpg` | Galvanized corrugated-iron Forge Shed walls & chimney 1K diffuse texture (`sha256`: `7f3649dd0d05...`) | Jenelle van Heerden, Dimitrios Savva | [Poly Haven: corrugated_iron](https://polyhaven.com/a/corrugated_iron) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/rusty_metal_02_diff_1k.jpg` | Oxidized iron fortification latches, bay cheek guides, and structural wall ribs 1K diffuse texture (`sha256`: `adaf09439151...`) | Rob Tuytel | [Poly Haven: rusty_metal_02](https://polyhaven.com/a/rusty_metal_02) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/metal_plate_02_diff_1k.jpg` | Forged-steel reinforcement plates and mobile base deck 1K diffuse texture (`sha256`: `6e80877d0e9d...`) | Rob Tuytel | [Poly Haven: metal_plate_02](https://polyhaven.com/a/metal_plate_02) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `results/preview.png` | 1280×720 mid-trial overview render from `main_cam` (seed 100, `bay_0` fortified, robot approaching `bay_1`) | Rendered by `env/scene.py` in MuJoCo 4.2.0 | Generated in this task | Apache-2.0 | None |
| `results/wrist.png` | 640×480 robot eye-in-hand render from `wrist_cam` approaching `bay_1` breach slot (seed 100) | Rendered by `env/scene.py` in MuJoCo 4.2.0 | Generated in this task | Apache-2.0 | None |
| External release media (`win.mp4`, `lose.mp4`, `recordings.zip`) | 720p H.264 trial videos with `wrist_cam` PiP + HUD and 20 Hz state recordings for all 16 declared seeds (`100..115`) | Rendered from real MuJoCo 4.2.0 trials of this task | [GitHub Release `7-days-to-die-horde-wall-v1`](https://github.com/yisuanwang/Game2Sim/releases/tag/7-days-to-die-horde-wall-v1) | Apache-2.0 | Kept outside git to keep the task folder under 10 MB |

**How to get them.** Nothing to download to run simulations or replay trials: the Franka Emika Panda MJCF/meshes (`env/panda/`, ~3.7 MB) and all 6 Poly Haven CC0 1K textures (`env/textures/`, ~3.2 MB) are committed directly inside the task folder (total folder size well below the 50 MB limit). To download the external videos and 20 Hz state recordings for review:

```bash
mkdir -p tasks/7-days-to-die-horde-wall/downloads
curl -fsSL -o tasks/7-days-to-die-horde-wall/downloads/win.mp4 \
  https://github.com/yisuanwang/Game2Sim/releases/download/7-days-to-die-horde-wall-v1/win.mp4
curl -fsSL -o tasks/7-days-to-die-horde-wall/downloads/lose.mp4 \
  https://github.com/yisuanwang/Game2Sim/releases/download/7-days-to-die-horde-wall-v1/lose.mp4
curl -fsSL -o tasks/7-days-to-die-horde-wall/downloads/recordings.zip \
  https://github.com/yisuanwang/Game2Sim/releases/download/7-days-to-die-horde-wall-v1/recordings.zip
```
