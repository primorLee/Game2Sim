# Native Kinova Gen3 provenance

The source is the seven-axis Kinova Gen3 arm in [Stanford TidyBot, pinned Menagerie commit 75baad4](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/stanford_tidybot), MIT. The deterministic translator preserves source transforms, collision/visual meshes and inertia and mounts a native Franka Hand via a documented 30 mm fixed adapter. Continuous axes are bounded to ±2π for this benchmark.

Actual Bullet 3.2.7 native link poses were compared against independent source XML homogeneous-chain FK for 12 configurations × 7 links (worst position 5.8017e-8 m; rotation-matrix Frobenius 4.4403e-7). Native arm/fixed/hand/finger/TCP indices verified (7 revolute 0–6, fixed adapter/hand 7–8, fingers 9–10/TCP 11). This is static FK, not cross-simulator dynamics parity.

The active motor force and generated URDF effort are limited to 39 Nm (J1–4) / 9 Nm (J5–7), the [OEM Vision V12 ROS URDF](https://github.com/Kinovarobotics/ros_kortex/blob/noetic-devel/kortex_description/arms/gen3/7dof/urdf/GEN3-7DOF-VISION_ARM_URDF_V12.urdf) envelope. A 1.10 rad/s command and 1.20 rad/s native speed cap are below 1.3963 / 1.2218 rad/s OEM URDF values. The [Gen3 R07 guide, p.20](https://www.kinovarobotics.com/uploads/User-Guide-Gen3-R07.pdf#page=26) separately lists 54/34 Nm actuator peaks; fault thresholds are not motor ratings. The attached [Franka Hand, page 164](https://download.franka.de/Product-Manual-Franka-Emika-Robot_EN_10_2021.pdf#page=164) specifies 50 mm/s per finger. The simulator uses 0.044 m/s finger commands, and physically supports 0.049 articulation-wide joint-speed limiting close to exposed fixture contacts. Not hardware certification.

## Asset table

| File or folder | Origin and modifications | License |
|---|---|---|
| env/models/ | Original authored mineral and ore/coal carrier meshes, MTL and color palette; not commercial game assets. | Apache-2.0 |
| env/materials/ | Original authored concrete and brushed-metal procedural textures; no source-game textures. | Apache-2.0 |
| env/source/gen3/ | Original pinned Stanford TidyBot Kinova Gen3 STL native arm mesh assets, unchanged source SHA documented in env/source/robot_assets.json. | MIT, preserved env/source/LICENSE |
| env/source/tidybot.xml | Original pinned Menagerie TidyBot source; native Gen3 arm extracted by deterministic build_gen3.py preserving transforms/mesh/inertia. | MIT, preserved env/source/LICENSE |
| env/build_gen3.py, env/panda.py | Original converter, physical flange adapter and native control code; genuine installed pinned PyBullet Franka Hand assets are loaded from dependency, not redistributed. | Apache-2.0 for original code; native dependency asset license from pinned PyBullet package |
| env/mechanisms/, env/selector.urdf, env/visuals.py | Original authored shared physical fixtures, scene and visual context. | Apache-2.0 |

## Official replay compatibility (console output only)

Current runtime digest `f18650a509`; native evidence media were produced on the previous digest `b2aa9cae67` and remain untouched. The compatibility change adds an output line boundary after `sim.close()` because Bullet leaves a warning mid-line; it also makes physical unit test discovery conditional on installed native dependencies. There is no simulator, robot, policy, scene, scoring, or rule change. [Independent validation run](https://github.com/2018cx/Game2Sim/actions/runs/53271634029) regenerated all 64 official rows, verified *every* non-source-metadata field and every event trace byte against the preceding run, independently replayed all 64 again through the upstream runner, and measured 3,869,831 real solver ticks with zero rate or effort overruns. All 16 genuine winning raw recordings and the recorded losing trajectory were regenerated and their entire decompressed bytes are SHA-256 identical to the prior immutable recordings. Consequently the original direct footage remains native source-state evidence for the physically identical current runtime; its original recording SHA and source digest are explicitly retained. [Complete current compatibility audit](results/native-stdout-compatibility-audit.json).
