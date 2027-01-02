# Asset provenance and licenses

| File or folder | Source | License / changes |
|---|---|---|
| env/materials | Original generated surface and tool textures | Apache-2.0; no copied game assets. |
| env/flexible-face.obj | Original generated triangular deformable tool mesh | Apache-2.0; custom mass-spring/bending deformable skin with physical Bullet particle contacts. |
| env/context_detail.py | Original procedural architectural finish, storage and utility context | Apache-2.0. |
| evidence | Native camera samples from actual simulation and exact runtime | Apache-2.0. |
| recordings | Native integration-state streams for this task | Apache-2.0; external immutable archive. |
| Franka Panda | Pinned PyBullet 3.2.7 packaged panda URDF, meshes and LICENSE.txt ([upstream](https://github.com/bulletphysics/bullet3/tree/master/examples/pybullet/gym/pybullet_data/franka_panda)) | Apache-2.0; unchanged assets downloaded from package, not copied into this task. |
| Simulation runtime | PyBullet 3.2.7, NumPy and Pillow pinned in requirements | Runtime upstream license. |

| UFACTORY xArm 6 native model | Pinned xarm/xarm6_robot.urdf + native xArm6 mesh files from PyBullet 3.2.7, licensed BSD-3-Clause upstream [xarm_ros](https://github.com/xArm-Developer/xarm_ros) and [description package](https://github.com/xArm-Developer/xarm_ros/blob/master/xarm_description/package.xml). Manufacturer [technical specification](https://docs.xarm.ufactory.cc/8.technical_specifications.html) includes its ISO tool flange and 180deg/s maximum. | Dependency from installed named vendor model; not copied into task. |
| env/arm_mount.py | Original runtime assembly source, 30 mm x 56 mm flange adapter, 0.09 kg | Apache-2.0; only source composition and physical adapter. Real published arm and commercial Franka Hand remain unmodified geometry; fixed adapter connection only to the robot, never game objects. |

Two supplied xArm6 source inertias (links 2 and 3) are physically invalid triangle tensors and Bullet otherwise assigns them zero inertial moments. env/xarm_inertia.py applies the minimal Frobenius principal-moment correction, with 1e-7 kg·m² strict interior numerical margin; tools/xarm6-inertia-receipt.json states the exact changes. Native meshes, mass, CoM, links, joint limits and torque limits remain unchanged. This is a disclosed simulation-parameter repair, not a measured hardware calibration.

| env/materials/vacuum_housing.obj and vacuum_nozzle.obj | Original beveled native visual meshes inside unchanged conservative physical collision shapes | Apache-2.0; no copied commercial or OEM art. |
| env/visual_upgrade.py | Original native arm material recolor for iiwa/xArm, with exact inertial/collision/joint/mesh path assertions | Apache-2.0; actual upstream geometry and license preserved. |
| env/vacuum.py | Original bounded suction model, actual Bullet grains and physical disposal cup | Apache-2.0; no game code copied. |
