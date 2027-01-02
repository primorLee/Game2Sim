# Assets

Everything in the scene that was not made by code in this folder, plus rendered previews and external media archives. Nothing was taken from *Deep Rock Galactic*.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `env/panda/panda.xml`, `env/panda/panda_assets.zip`, `env/panda/LICENSE` | Franka Emika Panda 7-DOF arm & parallel-jaw hand MJCF + STL/OBJ meshes (`sha256` zip: `4a1e806900aa2ebbac0e1ae0c76380f05c0a1afbb3a46ac8bacb028cc1297ba6`) | Google DeepMind & Franka Emika | [google-deepmind/mujoco_menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/franka_emika_panda) (commit `75baad4273c9baa79bbafd158a96098831a96b3a`) | Apache-2.0 (`env/panda/LICENSE`) | Packaged STL/OBJ meshes into `panda_assets.zip` loaded with flat basenames in `env/scene.py`; mounted `link0` on a Clearpath Ridgeback-class planar wheeled base; set fingertip friction (`2.2`) and `±100 N` gripper tendon limit; added `grip_site` and `wrist_cam` |
| `env/textures/rock_surface_diff_1k.jpg` | Dark volcanic Hoxxes IV cavern floor and perimeter rock wall 1K diffuse texture (`sha256`: `07edda2bbe4715b01aae2e4bac9f21f204cf4aae37b4733ef01de33281e5e60e`) | Amal Kumar | [Poly Haven: rock_surface](https://polyhaven.com/a/rock_surface) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None (decoded to in-memory PNG in `env/scene.py`) |
| `env/textures/lichen_rock_diff_1k.jpg` | Textured basalt cover pillars and Aquarq mineral pockets 1K diffuse texture (`sha256`: `780128a5757920a7e30c50042e8975e8333ef4ae5809b30bb5be6a2f9fec3ec5`) | Rico Cilliers | [Poly Haven: lichen_rock](https://polyhaven.com/a/lichen_rock) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/metal_plate_02_diff_1k.jpg` | Industrial Minehead hull, deck apron, launch console, and rover chassis 1K diffuse texture (`sha256`: `6e80877d0e9d5973d96298c6091df7ace906b0a6760afc4f3592e4855f3f1d4c`) | Rob Tuytel | [Poly Haven: metal_plate_02](https://polyhaven.com/a/metal_plate_02) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/rusty_metal_02_diff_1k.jpg` | Weathered Minehead deposit hopper collar, landing legs, floodlight masts, and divider ribs 1K diffuse texture (`sha256`: `adaf094391518b6afe787a123942110aa88ef521c844f970b124420f5ed5d3d9`) | Rob Tuytel | [Poly Haven: rusty_metal_02](https://polyhaven.com/a/rusty_metal_02) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `env/textures/corrugated_iron_diff_1k.jpg` | Central Minehead extraction rocket silo casing 1K diffuse texture (`sha256`: `7f3649dd0d056a55a910146f09b1d5298370696a90f511a255fb4c5715bb4b58`) | Jenelle van Heerden, Dimitrios Savva | [Poly Haven: corrugated_iron](https://polyhaven.com/a/corrugated_iron) | CC0 ([polyhaven.com/license](https://polyhaven.com/license)) | None |
| `results/preview.png` | 1280×720 mid-trial overview render from `main_cam` (seed 100, robot carrying glowing Aquarq behind South cover while Glyphid Praetorian sweeps central Minehead bay) | Rendered by `env/scene.py` in MuJoCo 4.2.0 | Generated in this task | Apache-2.0 | None |
| `results/wrist.png` | 640×480 robot eye-in-hand render from `wrist_cam` observing the Glyphid Praetorian's green perception cone crossing in front of the Minehead deposit chutes (seed 100) | Rendered by `env/scene.py` in MuJoCo 4.2.0 | Generated in this task | Apache-2.0 | None |
| External release media (`win.mp4`, `lose.mp4`, `recordings.zip`) | 720p H.264 trial videos with `wrist_cam` PiP + HUD and 20 Hz full-state recordings for all 16 declared winning seeds (`100..115`) plus losing seed `100` | Rendered from real MuJoCo 4.2.0 trials of this task | [GitHub Release `deep-rock-galactic-aquarq-extraction-v1`](https://github.com/yisuanwang/Game2Sim/releases/tag/deep-rock-galactic-aquarq-extraction-v1) | Apache-2.0 | Kept outside git to keep the task folder compact (< 10 MB) |

**How to get them.** Nothing needs to be downloaded to run simulations, unit tests, layout scans, or deterministic trial replays: the Franka Emika Panda MJCF/meshes (`env/panda/`, ~4.8 MB) and all 5 Poly Haven CC0 1K textures (`env/textures/`, ~3.7 MB) are committed directly inside the task folder. To download the external videos and 20 Hz state recordings for review:

```bash
mkdir -p tasks/deep-rock-galactic-aquarq-extraction/downloads
curl -fsSL -o tasks/deep-rock-galactic-aquarq-extraction/downloads/win.mp4 \
  https://github.com/yisuanwang/Game2Sim/releases/download/deep-rock-galactic-aquarq-extraction-v1/win.mp4
curl -fsSL -o tasks/deep-rock-galactic-aquarq-extraction/downloads/lose.mp4 \
  https://github.com/yisuanwang/Game2Sim/releases/download/deep-rock-galactic-aquarq-extraction-v1/lose.mp4
curl -fsSL -o tasks/deep-rock-galactic-aquarq-extraction/downloads/recordings.zip \
  https://github.com/yisuanwang/Game2Sim/releases/download/deep-rock-galactic-aquarq-extraction-v1/recordings.zip
```
