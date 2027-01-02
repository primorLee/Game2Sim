# Assets and license
| File | Source | License | Changes |
|---|---|---|---|
| Named native arm | [KUKA LBR iiwa 14 R820 manufacturer specifications](https://my.kuka.com/s/product/lbr-iiwa-14-r820/01t58000002hnktAAA?language=en_US); pinned [PyBullet 3.2.7](https://pypi.org/project/pybullet/3.2.7/) model at `kuka_iiwa/model.urdf`, [Bullet native data](https://github.com/bulletphysics/bullet3/tree/master/examples/pybullet/gym/pybullet_data) | BSD-3-Clause, embedded in original shipped URDF; Robert Krug & Todor Stoyanov/AASS Research Center copyright | None to mass, inertial origin, native kinematics, or collision geometry. |
| Franka Hand | Pinned `franka_panda/panda.urdf`, native meshes, source license | Apache-2.0 | Native hand mounted with authored 30 mm physical inertial metal adapter; arm and hand are named real models. |
| env/ | Original procedural engine-bay scene from the same task/base source; independently generated mechanical objects and visual materials. | Apache-2.0 | Native new arm controller and fixed-base mount; same game layout, scene, seed draws, rules, scoring and parts. No copied game media or assets. |
| evidence/ | Actual native simulator images and receipts. | Original content Apache-2.0; third-party model attribution retained | Native views from actual robot physics. |
| results/ | Actual native simulator scenes and trials. | Original content Apache-2.0; third-party model attribution retained | Recorded from actual corresponding model physics. |
Full SHA-256 pins for the installed source URDFs, referenced mesh files and Hand license: [ROBOT_ASSETS.json](ROBOT_ASSETS.json). No robot mesh, game texture or source-game code is redistributed in this task.


## Original authored visual materials

The authored `env/materials/visual-polish/` diffuse maps and label textures were created procedurally by the supplied `tools/build_visual_polish.py` (original Apache-2.0 art; no source-game image, manufacturer photograph or redistributed font). The hood OBJ carries the exact existing 52 vertex locations and 72 ordered triangles, with UVs/normals added for the native renderer, not a collider or new physical surface. The old stencil visual geometry is retained at its exact positions, with transparent appearance; the same literal text is applied to the existing plaque. No new condition cue, target state, grasp face, collision body, rule or motor control is added. Native rendering and physical state evidence are independently tied to the exact runtime results.

The task adds an original authored URDF bonnet with finite inertial panel and actual collision-bearing handle, plus original authored constrained snap-retainer guides with collision rails. The earlier 11-goal revision replaced the old static decorative hood and two retainer pushbuttons with physical mechanisms, but retained a TEST button. The current complete Normal Order instead uses physically captive JOB and PROP controls; the old TEST workflow is historical only. Native arm assets and their independent source provenance are unchanged. No factory vehicle geometry or copyrighted game art is claimed.


## Current complete-order fixture additions

The two native captive physical spring pushbuttons, authored rigid filter frame with native compliant paper faces, mounted rubber radial sectors, and original full-order HUD are generated from the current env source and remain original project-authored assets. Real named robot sources and embedded licenses remain pinned above. Current evidence is native from actual results; earlier descriptions refer to historical development.
