# Moving Day

The environment owns MuJoCo state, motion primitives, transport constraints and quilt physics. The plans in policies/plans.py choose assignments, routes and when to stop. The controller uses prescribed H1 motion. Door widths vary by seed. The controller uses threshold-based motion selection and does not evaluate learned locomotion or arbitrary floor plans.
