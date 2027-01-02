# Hello Robot Stretch 3

Derived from [Google DeepMind MuJoCo Menagerie, hello_robot_stretch_3](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/hello_robot_stretch_3) at revision `75baad4273c9baa79bbafd158a96098831a96b3a` under [Apache-2.0](LICENSE). This directory contains modified assets.

The base is a free rigid body. Drive wheels, rear support, head pan and tilt are active. The loader adds the lift and four extension joints to the reduced MJCF. Gripper aperture and wrist posture are fixed. The camera uses the head link with a recalibrated optical axis. Local pose feedback is used by the base servo. Wheel demand and acceleration, caster, friction, motor gains, lift and telescope transmissions are simulation choices. Contact uses simplified hulls and fingertip pads. Some interior arm and wrist surfaces use visual meshes only. No kinematic base positioning or carried-object constraint is used.

Geometry is welded, quadric-decimated and saved as MSH with edge-aware normals. The inertias are taken from the full compiled model before reduction. The model uses role-prefixed names. Logo textures were omitted. The yellow hearing protectors are visual trim. This is a simulation exercise without hardware validation.
