# Assets

Everything in the scene that was not made by code in this folder, plus rendered previews and external media archives. Nothing was taken from *Minecraft* (all voxel-inspired meadow grass, cobblestone walkway, and 3×3 crafting bench grid textures are generated procedurally in `env/scene.py`).

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/panda/panda.xml`, `env/panda/panda_assets.zip`, `env/panda/LICENSE` | Franka Emika Panda 7-DOF arm & parallel-jaw hand MJCF + STL/OBJ meshes (`sha256` zip: `4a1e806900aa...`) | Google DeepMind & Franka Emika | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) (commit `75baad4273c9baa79bbafd158a96098831a96b3a`) | Apache-2.0 (`env/panda/LICENSE`) | Packaged STL/OBJ meshes into `panda_assets.zip` loaded with flat basenames in `env/scene.py`; mounted `link0` on a `0.50 m × 0.50 m` planar wheeled rover base; configured fingertip pad friction (`2.0`) and `±100 N` gripper tendon limit; added `grip_site` and `wrist_cam` |
| `env/textures/brown_planks_03_diff_1k.jpg` | Oak shelter wall planks, pitched roof boards, Wooden Door slab, and oak chest panels 1K diffuse texture (`sha256`: `8dfae22286fa...`) | Rob Tuytel | [Poly Haven: brown_planks_03](https://polyhaven.com/a/brown_planks_03) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None (decoded to in-memory PNG in `env/scene.py`) |
| `env/textures/rough_wood_diff_1k.jpg` | Rough-hewn oak log bark, doorway posts, roof beams, split-rail fence, and woodpile curb 1K diffuse texture (`sha256`: `abc46d8e3163...`) | Rob Tuytel | [Poly Haven: rough_wood](https://polyhaven.com/a/rough_wood) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/wood_table_worn_diff_1k.jpg` | Crafting Bench carpentry frame, oak door stiles/rails, and heartwood log ends 1K diffuse texture (`sha256`: `092ab3465a6a...`) | Dimitrios Savva, Rico Cilliers | [Poly Haven: wood_table_worn](https://polyhaven.com/a/wood_table_worn) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/rock_surface_diff_1k.jpg` | Shelter cobblestone foundation courses, chimney, and wall bay plinths 1K diffuse texture (`sha256`: `07edda2bbe47...`) | Amal Kumar | [Poly Haven: rock_surface](https://polyhaven.com/a/rock_surface) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/lichen_rock_diff_1k.jpg` | Mossy cobblestone clearing boulder and bolster plinths 1K diffuse texture (`sha256`: `780128a57579...`) | Rico Cilliers | [Poly Haven: lichen_rock](https://polyhaven.com/a/lichen_rock) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/metal_plate_02_diff_1k.jpg` | Mobile rover deck and steel mounting pedestal 1K diffuse texture (`sha256`: `6e80877d0e9d...`) | Rob Tuytel | [Poly Haven: metal_plate_02](https://polyhaven.com/a/metal_plate_02) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/rusty_metal_02_diff_1k.jpg` | Iron timber log bands, doorway pintle hinges, door straps, bench mallet, and lantern trim 1K diffuse texture (`sha256`: `adaf09439151...`) | Rob Tuytel | [Poly Haven: rusty_metal_02](https://polyhaven.com/a/rusty_metal_02) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `results/preview.png` | 1280×720 mid-trial overview render from `main_cam` (seed 100, crafted Wooden Door closed on doorway, robot sealing shelter walls) | Rendered by `env/scene.py` in MuJoCo 4.2.0 | Generated in this task | Apache-2.0 | None |
| `results/wrist.png` | 640×480 robot eye-in-hand render from `wrist_cam` approaching oak timber logs on the woodpile (seed 100) | Rendered by `env/scene.py` in MuJoCo 4.2.0 | Generated in this task | Apache-2.0 | None |
| External release media (`win.mp4`, `lose.mp4`, `recordings.zip`) | 720p H.264 trial videos with `wrist_cam` PiP + HUD and 20 Hz state recordings for all 16 declared seeds (`100..115`) | Rendered from real MuJoCo 4.2.0 trials of this task | [GitHub Release `minecraft-first-night-shelter-v1`](https://github.com/yisuanwang/Game2Sim/releases/tag/minecraft-first-night-shelter-v1) | Apache-2.0 | Kept outside git to keep the task folder under 10 MB |

**How to get them.** Nothing to download to run simulations, unit tests, or replay trials: the pinned Franka Emika Panda MJCF/meshes (`env/panda/`, ~3.7 MB) and all 7 Poly Haven CC0 1K textures (`env/textures/`, ~5.0 MB) are committed directly inside the task folder (total task folder size ~9 MB, well below the 50 MB cap). Three additional procedural textures (`proc_meadow_grass.png`, `proc_cobble_path.png`, `proc_bench_top.png`) are synthesized in memory by `env/scene.py`. To download the external videos and 20 Hz recordings for review:

```bash
mkdir -p tasks/minecraft-first-night-shelter/downloads
curl -fsSL -o tasks/minecraft-first-night-shelter/downloads/win.mp4 \
  https://github.com/yisuanwang/Game2Sim/releases/download/minecraft-first-night-shelter-v1/win.mp4
curl -fsSL -o tasks/minecraft-first-night-shelter/downloads/lose.mp4 \
  https://github.com/yisuanwang/Game2Sim/releases/download/minecraft-first-night-shelter-v1/lose.mp4
curl -fsSL -o tasks/minecraft-first-night-shelter/downloads/recordings.zip \
  https://github.com/yisuanwang/Game2Sim/releases/download/minecraft-first-night-shelter-v1/recordings.zip
```
