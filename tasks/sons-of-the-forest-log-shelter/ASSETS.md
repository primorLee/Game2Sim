# Assets

Everything in the scene that was not made by code in this folder, plus rendered previews and external release media. Nothing was taken from *Sons of the Forest* — the mossy forest clearing ground, sawn log end-grain growth rings, notched pine bark, layered pine foliage, cabin wall frame, stone campfire ring, and Forest Raider scout are original procedural assets built in `env/scene.py`, paired with five CC0 Poly Haven material textures and the Apache-2.0 Franka Emika Panda model.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/panda/panda.xml`, `env/panda/panda_assets.zip`, `env/panda/LICENSE` | Franka Emika Panda 7-DOF arm & parallel-jaw hand MJCF + STL/OBJ meshes (`sha256` zip: `4a1e806900aa...`, `panda.xml`: `c047a49f3c77...`) | Google DeepMind & Franka Emika | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) (commit `75baad4273c9baa79bbafd158a96098831a96b3a`) | Apache-2.0 (`env/panda/LICENSE`) | Packaged STL/OBJ meshes into `panda_assets.zip` loaded with flat basenames in `env/scene.py`; mounted `link0` on a planar wheeled forestry rover; configured fingertip friction (`2.0`) and `±100 N` gripper tendon limit; added `grip_site` and `wrist_cam` |
| `env/textures/rough_wood_diff_1k.jpg` | 1K weathered timber bark diffuse texture (`sha256`: `abc46d8e3163...`) | Rob Tuytel | [Poly Haven: rough_wood](https://polyhaven.com/a/rough_wood) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | Resized to 512×512 PNG in memory at scene build time; also cedar-tinted in `bark_brown` material |
| `env/textures/brown_planks_03_diff_1k.jpg` | 1K rustic brown timber planks diffuse texture (`sha256`: `8dfae22286fa...`) | Rob Tuytel | [Poly Haven: brown_planks_03](https://polyhaven.com/a/brown_planks_03) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | Resized to 512×512 PNG in memory at scene build time |
| `env/textures/lichen_rock_diff_1k.jpg` | 1K moss- and lichen-covered boulder diffuse texture (`sha256`: `780128a57579...`) | Rico Cilliers | [Poly Haven: lichen_rock](https://polyhaven.com/a/lichen_rock) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | Resized to 512×512 PNG in memory at scene build time |
| `env/textures/rock_surface_diff_1k.jpg` | 1K natural forest stone diffuse texture (`sha256`: `07edda2bbe47...`) | Amal Kumar | [Poly Haven: rock_surface](https://polyhaven.com/a/rock_surface) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | Resized to 512×512 PNG in memory at scene build time |
| `env/textures/rusty_metal_02_diff_1k.jpg` | 1K wrought-iron timber bands & hardware diffuse texture (`sha256`: `adaf09439151...`) | Rob Tuytel | [Poly Haven: rusty_metal_02](https://polyhaven.com/a/rusty_metal_02) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | Resized to 512×512 PNG in memory at scene build time |
| `results/preview.png` | 1280×720 mid-trial overview render from `main_cam` (seed 100, both saplings felled, 2/5 shelter bays built, Panda carrying `log_2` along green boulder-screened treeline stealth corridor while Forest Raider patrols open central trail) | Rendered by `env/scene.py` in MuJoCo 4.2.0 | Generated in this task | Apache-2.0 | None |
| `results/wrist.png` | 640×480 robot eye-in-hand render from `wrist_cam` approaching `log_0`'s forestry carry bail beside the felled sapling stump (seed 100) | Rendered by `env/scene.py` in MuJoCo 4.2.0 | Generated in this task | Apache-2.0 | None |
| External release media (`win.mp4`, `lose.mp4`, `recordings.zip`) | 720p H.264 trial videos with `wrist_cam` PiP + HUD and 20 Hz state recordings for all 16 declared seeds (`100..115`) | Rendered from real MuJoCo 4.2.0 trials of this task | [GitHub Release `sons-of-the-forest-log-shelter-v1`](https://github.com/yisuanwang/Game2Sim/releases/tag/sons-of-the-forest-log-shelter-v1) | Apache-2.0 | Kept outside git to keep the task folder compact (~7 MB) |

**How to get them.** Nothing to download to run simulations or replay trials: the Franka Emika Panda MJCF/meshes (`env/panda/`, ~3.7 MB) and five CC0 Poly Haven diffuse textures (`env/textures/`, ~3.6 MB) are committed directly inside the task folder, while clearing ground, growth-ring end-grain, notched bark, and pine-needle textures are synthesized deterministically in memory by `env/scene.py` with Pillow. To download the external videos and 20 Hz state recordings for review:

```bash
mkdir -p tasks/sons-of-the-forest-log-shelter/downloads
curl -fsSL -o tasks/sons-of-the-forest-log-shelter/downloads/win.mp4 \
  https://github.com/yisuanwang/Game2Sim/releases/download/sons-of-the-forest-log-shelter-v1/win.mp4
curl -fsSL -o tasks/sons-of-the-forest-log-shelter/downloads/lose.mp4 \
  https://github.com/yisuanwang/Game2Sim/releases/download/sons-of-the-forest-log-shelter-v1/lose.mp4
curl -fsSL -o tasks/sons-of-the-forest-log-shelter/downloads/recordings.zip \
  https://github.com/yisuanwang/Game2Sim/releases/download/sons-of-the-forest-log-shelter-v1/recordings.zip
```
