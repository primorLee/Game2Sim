# Final soft-physics revision: Fixed-base Panda

The original rigid-face evidence is superseded. The actual new control environment uses the same scene and score across each robot model. The published Panda arm has 855 mm reach and nominal 3 kg payload; these rigid backings and deformable faces total 0.06 kg each. The physical fingers retain the 20 N actuator limit and 0.050 m/s per-jaw rate limit; arm torque/rate contracts are unchanged and measured on every solver tick.

Each flexible face uses actual 25-node explicit mass-spring and bending physics. A separate contact fixture with this same explicit deformable solver physically pressed its flexible head against a spring-guided coupon, independently recovered all three lateral bins using real contacts and measured reaction, and correctly rejected absent-head and standoff controls. The fully integrated final tool design is validated separately; historical calibration is a measurement of the simulator capability, **not** a claim that all final task runs succeeded.

The new rack adds low retaining lips and the reference physically corrects the grip offset when returning a tool. No task part is attached to, teleported by, or directly scored by a command. Source scenes, workload and seed lists match across all three robot embodiments.

The exposed cloth surface is drawn by TinyRenderer from its actual moving dynamic nodes. It is regenerated as a collision-free visual mesh from those exact positions on observation; the physical contact particles are the collision representation and are not replaced or teleported. The physics uses no native loadSoftBody claim. Review footage is recorded live through the exact same model-camera API, and each sample's mesh-state hash is verified against the raw recorded simulation states. The extra curtains/room utility details are outside the scored volume and do not enter the physical controller.

The current exact-runtime full official trial table and native raw-force/mobility measurements are included in the current evidence release; earlier rigid-surface or timed-out calibration revisions remain historical only.

The isolated physical measurements recovered the three lateral contact cells with actual peak reactions of 0.4193, 0.4454 and 0.4191 N and approximately 5.1 mm node deformation, zero rigid backing contact, and zero hover/release/absent-face scoring. The independently measured contact reaction agrees with the sum of native dynamic-particle contact normals. The tool surface is an actual triangulated rendering of the physical nodes, never used as a collision or scoring shortcut.

## KUKA LBR iiwa 14 R820 embodiment

Native vendor URDF and actual Franka Hand linked by physically sized rigid adapter. Distinct model, fixed model-specific pedestal, base (0,-0.51,0.115)m. Identical scene objects, rules, 16 seeds, low-level physical grasp/wipe/release, and tested rule. See ASSETS for actual model provenance and joint caps. No fixed attachment to task objects, placement resets or evaluation-state overrides.

A full physical pilot identified the original rack near-reach failure: elbow joint4 at its real limit, 27.5 mm forward and 12 mm low TCP error, tool tipping ~94 degrees. The modified mount and real rack dogleg were independently calibrated across 659 source-coordinate native kinematic targets (max 1.4 mm error, no self-contacts). The physical robot remains driven by motors; the separate kinematic model is planning only. The previous timed-out pilot and native rates are retained as diagnostic evidence, never presented as successful.
