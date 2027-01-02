# Unitree G1

Derived from [Google DeepMind MuJoCo Menagerie, unitree_g1](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/unitree_g1) at revision `75baad4273c9baa79bbafd158a96098831a96b3a`. See the [BSD 3-Clause license](LICENSE) and the included Unitree notice.

This is a modified simulation model. Role C retains a free pelvis, 29 actuators, the source inertias, joint and torque limits, and simplified sole and body contacts. The posture controller retunes the position gains. The feet stand on a rigid riser. There is no support weld or walking policy. Both hands use the original rigid shape with added convex collision surfaces on the palms and fingers. The visible luminous wrist band, role badge and indicators are weightless trim.

The meshes are welded, reduced using quadric decimation and exported as MSH with normals split at hard edges. The model uses role-prefixed identifiers and uniform shell finishes in place of image branding. The reference motion and simulated loads do not certify hardware performance.
