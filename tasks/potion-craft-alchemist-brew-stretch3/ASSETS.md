# Assets

Everything in the scene was built procedurally by the Python code in `env/` or loaded from the open-source MuJoCo Menagerie robot description listed below. Zero models, textures, icons, sounds, or files were taken from *Potion Craft: Alchemist Simulator*.

| File or folder | What it is | Made by | Source | License | Changes |
|---|---|---|---|---|---|
| `downloads/` | Optional local cache of `hello_robot_stretch_3` MJCF and meshes (ignored by git) | Hello Robot Inc. and MuJoCo Menagerie contributors | [MuJoCo Menagerie `hello_robot_stretch_3`][stretch] via [`robot_descriptions`][rd] (`feadf76`) | [Apache-2.0][stretch_lic] | Replaced freejoint on `base_link` with capped-force (`150 N`), speed-limited (`0.42 m/s`) planar mobile-base joints (`base_x`, `base_y`, `base_yaw`) while spinning the drive wheels; stiffened SG3 rubber fingertip pads (`condim=6`, `solref="0.004 1"`) |
| `hello_robot_stretch_3`, not in this folder | Hello Robot Stretch 3 wheeled mobile manipulator, Dex Wrist 3, SG3 parallel gripper, and D405/D435i cameras, fetched automatically by `robot_descriptions` when `downloads/` is absent | Hello Robot Inc. and MuJoCo Menagerie contributors | [`robot_descriptions.stretch_3_mj_description`][rd] | [Apache-2.0][stretch_lic] | Same runtime adjustments in `env/scene_builder.py` |
| `env/textures.py`, procedural in memory | 18 multi-tone 2D RGB textures (oak planks, dark timber, cobblestone, lime plaster, granite, cast iron, aged brass, leather, glowing coals, potion brew, vellum alchemy chart, outdoor herb garden, and botanical herbs) | Junwei He (`@jweihe`) | Built by code in this folder | Apache-2.0 | None |
| `env/scene_builder.py`, procedural in memory | 3D apothecary room, mullioned garden window, bottle shelves, workbench, cauldron, spoon, bellows, brass water ewer, stone mortar, counterbalanced pestle, four herbs, and live wall Alchemy Map | Junwei He (`@jweihe`) | Built by code in this folder | Apache-2.0 | None |
| `Menlo.ttc` or `DejaVuSans.ttf`, not in this folder | Monospace system font used only when overlaying HUD labels on rendered MP4 videos | Apple / DejaVu Fonts team | Operating system font or Pillow fallback | System / [DejaVu license][dejavu] | None |

**How to get them.** Nothing has to be downloaded manually before running trials:

```bash
pip install -r tasks/potion-craft-alchemist-brew-stretch3/env/requirements.txt
```

When `tasks/potion-craft-alchemist-brew-stretch3/downloads/mujoco_menagerie/hello_robot_stretch_3/stretch.xml` is not present locally, `env/robot_loader.py` imports `robot_descriptions.stretch_3_mj_description`, which fetches the pinned `feadf76d42f8a2162426f7d226a3b539556b3bf5` revision of `google-deepmind/mujoco_menagerie` automatically without an account. All scene textures and 3D workshop geometry are generated deterministically in memory by `env/textures.py` and `env/scene_builder.py`.

[stretch]: https://github.com/google-deepmind/mujoco_menagerie/tree/feadf76d42f8a2162426f7d226a3b539556b3bf5/hello_robot_stretch_3
[stretch_lic]: https://github.com/google-deepmind/mujoco_menagerie/blob/feadf76d42f8a2162426f7d226a3b539556b3bf5/hello_robot_stretch_3/LICENSE
[rd]: https://github.com/robot-descriptions/robot_descriptions.py
[dejavu]: https://github.com/dejavu-fonts/dejavu-fonts/blob/master/LICENSE
