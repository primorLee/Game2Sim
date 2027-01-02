# Robot model matrix

The pull request now carries one independent task folder per published robot model. All three folders use the same fair layout generator, rules and 16 seeds.

| Folder | Model | Hand | Status |
|---|---|---|---|
| `stardew-valley-fair-selection` | Franka Emika Panda | Franka gripper | Existing verified Panda trials, MuJoCo renderer switched on |
| `stardew-valley-fair-selection-ur5e` | Universal Robots UR5e | Robotiq 2F-85 | Menagerie model and controller integrated, full replay pending |
| `stardew-valley-fair-selection-gen3` | Kinova Gen3 | Wonik Allegro Hand | Menagerie model and controller integrated, full replay pending |

The alternate folders are deliberately kept separate so a reviewer can run each model with the same command and seed set.
