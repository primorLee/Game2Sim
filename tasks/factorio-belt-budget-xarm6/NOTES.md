# Development and validation notes

The current workcell is the same catalog-scoped first-belt decision for all three distinct native articulated arm models. Original authored industrial geometry and the shared 76 mm drawer retain identical physical gates and benchmark rules. Model-specific controller choices account for actual joint kinematics, effort and rate limits.

The final xArm6 uses pinned PyBullet native model geometry and a mounted native Franka Hand. Two invalid source inertia tensors are projected onto the physically valid triangle cone without changing link masses, centers of mass or geometry. The flange is an original 30 mm rigid adapter. The native four-condition matrix reruns exact same sixteen seeds after correcting the low-clearance fixture departure. Actual joint/hand rates are separately measured every solver tick. The hand settle guard reflects native proximity and measured velocity, not a task outcome.

The prior task version had genuine causal successes, but not all native finger rate limits were met during low-clearance departures. The current exact c6602d7598 controller has fresh independently measured 64 cases and passes the 0.05 m/s hand bound. Historical outputs are not part of current qualification.

Source game facts and adaptation are in RULES.md. The simulation models timed resource transformations and physical station access, not the interior furnace chemistry or the entire game. This is calibrated native-simulation feasibility evidence, not a hardware experiment, learned-policy evaluation, formal maintainer acceptance or original-game performance comparison.
