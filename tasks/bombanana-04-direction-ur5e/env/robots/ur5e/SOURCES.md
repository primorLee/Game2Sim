# UR5e with a Robotiq 2F-85 in the closed configuration

The arm and gripper are adapted from Google DeepMind's MuJoCo Menagerie, revision `75baad4273c9baa79bbafd158a96098831a96b3a`.

- [Universal Robots UR5e](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/universal_robots_ur5e), including `ur5e.xml` and the visual meshes. Copyright 2018 ROS Industrial Consortium, BSD-3-Clause, reproduced in [LICENSE-ur](LICENSE-ur).
- [Robotiq 2F-85](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/robotiq_2f85), including `2f85.xml` and the visual meshes prefixed `rg_`. Copyright 2013 ROS-Industrial, BSD-2-Clause, reproduced in [LICENSE-robotiq](LICENSE-robotiq).

## Adaptations and limits

The arm has the six original revolute joints, link inertias, armatures, joint and actuator limits, and arm collision primitives. The root azimuth is zero in the local work frame. Position servos are retuned, and gravity compensation is enabled. The task controller can override the servo gains. These are simulation settings, not calibrated hardware gains.

The gripper is placed on the UR5e attachment frame. The fingers retain the closed geometry obtained by simulating the upstream model at full closure. All gripper links are fixed relative to the gripper mount, with combined mass, center of mass and inertia. This model cannot open its fingers. Its intended use is contact with the closed pads. The base, links and pads use simple solid collision shapes. The distal contacts are named `tip_l` and `tip_r`, spanning a combined 16.4 by 22 mm. The `tcp` site marks the midpoint of the distal contact plane, 173.5 mm from the wrist attachment frame. Its local +Z axis points from wrist to tip and +X runs along the closing axis.

Visual meshes were welded, simplified using quadric error decimation, given split normals at sharp edges and saved as MuJoCo MSH files in metres. Collision geometry is independent of those visual meshes.
