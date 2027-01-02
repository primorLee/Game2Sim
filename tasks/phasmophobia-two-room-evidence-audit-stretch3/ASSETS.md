# Asset provenance

| File or folder | Origin and changes | License | Retrieval |
|---|---|---|---|
| env/scene.py, env/graphics.py, env/journal.py | Original shared procedural domestic scene, spring-supported journal selector, tool materials, deterministic textures. No commercial game files. | Apache-2.0 | Included |
| downloads/stretch3, STRETCH_LICENSE.txt | Published [MuJoCo Menagerie robot model](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/hello_robot_stretch_3), pinned native links, inertias, joint bounds and contact elements; force-limited planar drive abstraction and named hand-contact geoms. | Apache-2.0, original notice included | Run the pinned fetch setup |
| env/physics.py, policies, tests | Original physical actuation, contact-qualified reference control, independent rule tests. | Apache-2.0 | Included |
| results, recordings, media | Actual trial endpoints, native full-state trajectories and same-renderer replay. | Apache-2.0 | Immutable final archive and checksum manifest linked in README |
