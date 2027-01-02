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

| KUKA LBR iiwa 14 R820 native model | Pinned model.urdf from PyBullet 3.2.7 kuka_iiwa, BSD 2-Clause notice retained in original upstream URDF. Model dimensions .36 + .42 + .40 and joint ranges match LBR iiwa 14 R820 data. KUKA [official technical data](https://my.kuka.com/s/product/lbr-iiwa-14-r820/01t58000002hnktAAA?language=en_US), [manufacturer technical sheet](https://www.kuka.com/-/media/kuka-downloads/imported/8350ff3ca11642998dbdc81dcc2ed44c/0000246833_de.pdf). | Dependency from installed named vendor model; not copied into task. |
| env/arm_mount.py | Original runtime assembly source, 30 mm x 56 mm flange adapter, 0.09 kg | Apache-2.0; only source composition and physical adapter. Real published arm and commercial Franka Hand remain unmodified geometry; fixed adapter connection only to the robot, never game objects. |

| env/materials/vacuum_housing.obj and vacuum_nozzle.obj | Original beveled native visual meshes inside unchanged conservative physical collision shapes | Apache-2.0; no copied commercial or OEM art. |
| env/visual_upgrade.py | Original native arm material recolor for iiwa/xArm, with exact inertial/collision/joint/mesh path assertions | Apache-2.0; actual upstream geometry and license preserved. |
| env/vacuum.py | Original bounded suction model, actual Bullet grains and physical disposal cup | Apache-2.0; no game code copied. |
