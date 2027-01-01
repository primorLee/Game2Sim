# Dock development and limitations

The first prototype used a custom mobile lift. The review required a published wheeled robot and identical policy and preview scenes. The revision loads the vendor's RE1V0 with its standard gripper and replaces the alternate low-detail camera path. A head view comes from the optical frame and an additional wrist camera follows the yaw link.

## Contact and reach

The original robot description uses generous finger collision envelopes. A close view showed contact before the rendered pads reached a carton. Using convex hulls from the vendor finger and tip visuals moved the contact points back to the distal pads. The test checks for both sides under load. The payload remains a free body.

The [RE1 hardware guide](https://dev-docs.hello-robot.com/hardware_user_guide/) and [Stretch design paper](https://arxiv.org/abs/2109.10892) describe the differential drive, lift and sideways telescoping reach. Stroke limits follow the RE1V0 description. The four slides share total extension equally, each at most 0.13 m. At rest the grasp frame is about 0.350 m to the right of the base before extension. The [layout scan](results/layouts.csv) checks each required stroke. The 66 g mass is an experiment setting. It is not a hardware rating.

The planar actuator caps each horizontal drive component at 95 N and yaw at 24 N m. Each finger is limited to 0.85 N m. Lift and each extension actuator are capped at 90 N and 30 N, respectively. Lift targets move at up to 0.145 m/s and total reach targets at up to 0.22 m/s. These are simulator controls, not calibrated motor or safety specifications. A 3.5 mm base offset reduces overlap with the level surface. Wheel hulls still contact the floor intermittently as they turn. Constrained vertical motion can produce large wheel normal impulses, so contact forces there are unsuitable for estimating traction or payload. The clearance test allows wheel-to-ground contact only and checks the chassis, arm and gripper for unintended collisions. Wheel slip and stability on uneven ground, self-collisions, flexible rubber deformation and carton crushing are outside the model. The rolling base cannot tip. Forward and turn commands are separate, and there is no lateral tool.

## Calibration and scope

On development seed 0, the revised five-box direct pilot took about 138 simulated seconds. With the rule off the same deliveries via the bypass needed about 238 seconds. A rounded threshold between these times, 185 seconds, leaves margin for the paired placement perturbations. The earlier lift prototype used a different timer and speed. No reported seed was selected for timing. The deadline is fixed across evaluation and the single-item smoke test. A controller that makes an error can retry while time remains.

The 3D dock uses a 114 mm low divider. The raised carton clears it while the chassis travels along either side. Tests include a one-box direct and bypass trip. The rule experiment compares known routes, without learning or autonomous mapping. A future test could sample unknown bay locations and require visual navigation.
