# UFACTORY xArm7 with xArm gripper

Adapted from [MuJoCo Menagerie, ufactory_xarm7](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/ufactory_xarm7).
The package includes a derivative of `xarm7.xml` and the referenced STL meshes, except the unused `link7.stl`. UFACTORY Inc. retains its [BSD 3-Clause license](LICENSE).

The source model's seven arm joint axes, inertial properties, joint ranges, passive damping, armature, friction loss and actuator force limits are retained. The base is located at the mounting surface origin. Joint position servos are retuned for contact, and the moving bodies receive gravity compensation. These are simulation controller choices and do not characterize the hardware controller.

The gripper linkage is fixed at its published 0.85 rad closed limit for the pointing and pressing task. Finger collisions use two pad boxes and one capsule per finger, with the distal contacts named `tip_l` and `tip_r`. The TCP is midway between the distal ends of the two pads. Its local +z points out from the flange, and x follows jaw opening. Grasping is not modeled. Materials are lightly tinted. Binary STL meshes were simplified using triangle decimation with fast-simplification 0.2.0. All frames and original units (meters) are retained.
