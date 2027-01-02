# Assets

No files, textures, sounds, models, or code come from Papa's Burgeria. The robot is the published Hello Robot Stretch 3 model from MuJoCo Menagerie; surface textures are CC0 scans from Poly Haven; all diner geometry and food props are generated in `env/world.py`.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/hello_robot_stretch_3` | Hello Robot Stretch 3 MJCF model, meshes, and ArUco sticker textures (98 files, ~73 MB) | Hello Robot Inc. & MuJoCo Menagerie authors | [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/hello_robot_stretch_3), commit `75baad4273c9baa79bbafd158a96098831a96b3a` | Apache-2.0 (`LICENSE` beside model) | Files unchanged. At load time `env/world.py` replaces `freejoint` with bounded planar `(base_x, base_y, base_yaw)` joints, removes the caster collision sphere, and sets unit-gain PD tracking keeping the published `±70 N` lift / `±56 N` arm force limits |
| `env/textures/diner_tile.png` | Checkered diner floor tile (512×512) | Amal Kumar | [Poly Haven `checkered_pavement_tiles`](https://polyhaven.com/a/checkered_pavement_tiles) | CC0 | Downscaled from 1K PNG; tinted into cream/charcoal checkerboard |
| `env/textures/subway_wall.png` | Diner backsplash tile (512×512) | Jenelle van Heerden, Sergej Majboroda | [Poly Haven `long_white_tiles`](https://polyhaven.com/a/long_white_tiles) | CC0 | Downscaled from 1K PNG |
| `env/textures/stainless.png` | Brushed stainless counter & hood metal (512×512) | Rob Tuytel | [Poly Haven `metal_plate`](https://polyhaven.com/a/metal_plate) | CC0 | Downscaled from 1K PNG; lightened with subtle horizontal brush streak |
| `env/textures/dark_wood.png` | Walnut cabinet base wood (512×512) | Jenelle van Heerden | [Poly Haven `american_walnut_veneer`](https://polyhaven.com/a/american_walnut_veneer) | CC0 | Downscaled from 1K PNG; darkened slightly |
| `env/textures/griddle_iron.png` | Cast-iron flat-top griddle plate (512×512) | Rob Tuytel | [Poly Haven `metal_plate_02`](https://polyhaven.com/a/metal_plate_02) | CC0 | Downscaled from 1K PNG; darkened into matte iron |
| `env/textures/menu_board.png` | Slate menu chalkboard (512×256) | Dimitrios Savva | [Poly Haven `slate_floor`](https://polyhaven.com/a/slate_floor) | CC0 | Downscaled from 1K PNG; darkened with `BURGERIA` rules text overlay |
| `env/world.py` | Enclosed diner room, counters, gastronorm prep pans, hood, ticket rail, clock, shelf, pendants, condiments, service bell, and multi-part food props | Code in this folder | Original MJCF XML | Apache-2.0 | None |
| `results/media/preview/` | Five 1280×720 / 640×480 preview PNGs (`1_whole_scene.png`, `2_handled_items.png`, `3_robot_at_work.png`, `4_robot_camera.png`, `5_wrist_camera.png`) | Code in this folder | MuJoCo OSMesa render | Apache-2.0 | `4_robot_camera.png` rotated 90° CCW upright from portrait-mounted `d435i_camera_rgb`; `5_wrist_camera.png` from Stretch 3 `d405_rgb` |
| `results/media/scene.png` | 1280×720 overview image (copy of `preview/1_whole_scene.png`) | Code in this folder | MuJoCo OSMesa render | Apache-2.0 | None |
| `results/media/win.mp4` | 720p H.264 video of `interleaved_grill` on seed 0 with Stretch 3 `d435i_camera_rgb` PiP and HUD | `capture.py` | MuJoCo OSMesa + `ffmpeg` | Apache-2.0 | 4x cruise, 1x flips/bell/events |
| `results/media/lose.mp4` | 720p H.264 video of `serial_tickets` timeout on seed 0 with Stretch 3 `d435i_camera_rgb` PiP and HUD | `capture.py` | MuJoCo OSMesa + `ffmpeg` | Apache-2.0 | 4x cruise, 1x flips/bell/events |
| `results/games/` | 19 gzipped 20 Hz simulation state logs (`win-0..15`, `lose-0`, `shortcut-0`, `shortcut-off-0`) | `capture.py` | MuJoCo physics rollout | Apache-2.0 | None |

**How to get them.** Textures, previews, videos, and recordings are committed in this folder. Download and verify Hello Robot Stretch 3 into `downloads/hello_robot_stretch_3/` before running MuJoCo:

```bash
python env/get_robot.py
```
