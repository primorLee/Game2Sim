# 4 · Motion and state writes

At `6414a7c` the live trial sends bounded joint commands, adjusts the two base motors' limits and changes the gate and lever drives. **No direct in-trial body pose, velocity, added joint or object transport force was found.** The robot has an anchored planar guide and ideal gravity compensation. The decks and gates also have gravity disabled. The video renderer explicitly repositions bodies on a separate stage.

Run in each robot's task folder. The following search gives **42 / 48 / 47 matching lines** for Panda / Jaco2 / iiwa, all in `env/`. The tables group those lines by effect. Numbers in a model column are lines in that model's copy of the named file. A single reference in the text applies to all three unless marked.

```sh
rg -ni 'set_.*(pose|position|orientation|velocity|velocities|transform|force|torque|state)|write_root|write_.*_to_sim|FixedJoint|kinematic|gravcomp|gravity|apply_.*(force|torque)|\.actuate\(|\.drive\(|\.Set\((value\("gate_travel"\)|56\.0)|reset_pose\(|\.place\(|\.begin\(|\.reset\(|Create(Max.*Velocity|TargetPosition)|DriveAPI|\.Add(Translate|Orient|Scale)Op' env policies
```

Also checked the callers, USD relationship changes, generic `.Set` calls, controller buffers and policies. Zero matches for `set_world_pose`, `set_linear_velocity`, `set_angular_velocity`, `write_root`, `kinematic`, `gravcomp`, `set_dof_`, `apply_force`, `apply_torque` or `set_external_force`. The gravity switches below use different names.

## During a trial

| File and effect | Panda | Jaco2 | iiwa |
|---|---|---|---|
| `env/skills.py` stores desired q, finite-differences it into dq and yields commands. Waiting gives a zero speed reference. | 59,63–70 | 70,74–81 | 60,64–71 |
| `env/controls.py` interpolates external joint requests or consumes tool streams. At a call boundary it copies the measured base pose **into the planner** to start the next command. | 78–95,118–127 | 78–95,116–125 | 79–96,117–126 |
| `env/temple_env.py` routes step and paired plans into the same controller. It calls robot.drive then advances physics and the detectors. | 127,137–140,166 | 127,137–140,166 | 130,140–143,169 |
| `env/robot.py` allocates the planar budget between x and y based on requested direction, including an allowance for cross-axis disturbances. The axes share 150 N and 0.748 m/s after the 0.002 m/s margin. | 21–22,61–75 | 28–29,120–134 | 14–15,64–78 |
| `env/isaac/robot.py` copies commands into buffers, writes velocity and effort **limits** when the x/y split changes, then sets joint position and velocity **targets** and flushes them to the articulation. | 205–208,211,214,218–220 | 274–277,280,283,287–289 | 251–254,257,260,264–266 |
| `env/detectors.py` measures the lever angle from two body poses, dispatches the hinge event and calls actuate after the switch checks. | 130–132 | 134–136 | 134–136 |
| `env/isaac/sim.py` on a change in open state targets 0 or 1.82 m. After a valid flip with the latch enabled, the detent targets +56° against a +49° stop. Both write finite drive targets. | 136,139 | 142,145 | 140,143 |
| `env/isaac/sim.py` reads transforms and velocities into measurement arrays and advances PhysX. | 151–153,164 | 157–159,170 | 155–157,169 |

`policies/plans.py:12,64,75,140–145,171` call the paired runner for idle, entry, deposits, subsequent chambers and a solo approach. Additional test routes call the same runner at Panda and Jaco2 `194,205,215` and iiwa `195,206,216`. There is no simulator state setter in the plans.

## Before the first scored step

**All three** build the same mechanisms in `env/temple_scene.py`.

| Lines | Effect |
|---|---|
| 96–112 | World-referenced prismatic or revolute joint, local frames, limits, stiffness, damping, max force and initial drive target. |
| 139–142,145–161 | Place fork and roller, set roller inertia and connect by a free revolute bearing. The hinge range is −45° to +49° with −64° preload and 3.5 N·m cap. |
| 189–190,191–197 | Create each crystal 0.1 mm above its plinth and the crate 0.2 mm above the floor. Both retain gravity and have no guide. |
| 201–212 | Place both buttons and the scale at zero displacement with gravity disabled. Each has a spring and a 250 N force cap. |
| 218–229 | Place each gate at 3 mm, disable gravity to approximate counterbalancing, author a 2.55 m/s speed limit (measured peak 2.940625 m/s) and create a 2,500 N actuator. |

| File and effect | Panda | Jaco2 | iiwa |
|---|---|---|---|
| `env/isaac/stage.py` frame and placement helpers clear the transform order and author translation, orientation and scale. Calls create visual children, box and tyre colliders, lights or cameras. | 46,49,54,86,97,111,156,167,181,230–235 | 46,49,54,86,97,111,156,167,181,230–235 | 47,50,55,87,98,112,157,168,182,231–236 |
| `env/isaac/stage.py` sets rigid-body defaults including a 1 m/s depenetration cap and gravity on unless the caller opts out. | 105,118,120 | 105,118,120 | 106,119,121 |
| `env/isaac/robot.py` binds joint frames, turns off gravity for the guide, chassis and column, caps base speed at 0.75 m/s, fixes only the guide anchor to the world and creates driven x, y, yaw and lift joints. | 46–52,73,75,88,93–108 | 75–81,102,104,117,122–137 | 72–78,99,101,114,119–134 |
| `env/isaac/robot.py` places the imported arm, reuses its fixed pedestal joint to mount it on the column, compensates link gravity and caps depenetration at 1 m/s. iiwa additionally sets hand link masses, centers of mass and inertias. | 116,118,123–125,129–130 | 142,145,148–150,155–156 | 139,141,146–149,153–164 |
| `env/isaac/robot.py` mounts accessories once. Panda adds visual wrist hardware. Jaco2 also places pad and stereo case solids. iiwa adds rubber faces and a camera shell with solids. | 135–152 | 161–180,181–198 | 61–69,167–174,175–192 |
| `env/isaac/robot.py` sets initial joints and implicit actuator gains, speed and effort limits. | 157–185 | 203–254 | 197–231 |
| `env/isaac/sim.py` resets the context, calls begin and settles for 0.5 s by stepping PhysX. | 112,114,127,142–147 | 118,120,133,148–153 | 116,118,131,146–151 |
| `env/isaac/robot.py` begin calls reset_pose to write joint coordinates and zero velocities, then commands the same posture. Its other caller is playback below. | 197,199–203 | 266,268–272 | 243,245–249 |

## Rendering and calibration

- `env/visuals.py:25–120,140–178` places lights, meshes and cameras. Moving meshes inherit parent transforms. The live update in `env/temple_env.py:77` (iiwa `80`) calls `env/visuals.py:182–184`, which stores time and gate-height flags for rendering history. It changes no body. `env/isaac/sim.py:174–191` (Jaco2 `180–197`, iiwa `179–196`) forwards the scene and renders, resetting image history as needed.
- `env/render.py:28–44,50–77` interpolates measured joints, translations and quaternions. **Lines 66 and 68** restore the recorded joints and object link poses. Lines 69–77 adjust the view and render without stepping a game. Callers include stills at `env/render.py:123` (also iiwa `152`) and storyboard and film at `env/film.py:84,136`. No replayed pose feeds trial scoring.
- Jaco2 `env/calibrate_robot.py:92–95` selects a separate bench. `env/bench.py:45,52` places crystals and crate, `102` sends motor references and `114` changes the spring target on a measured flip. iiwa `env/calibrate_robot.py:84–90` selects its own bench. `env/isaac/bench.py:51,72` places the two kinds of loose body, `87` changes the detent target and `102` drives the arms. Neither bench is part of a scored trial.

**Scope of this finding.** Force-driven movement alone does not establish contact or softness. For example the robot leads are rigid visual geometry in `env/housing.py` (Panda `538,661,737,896,960,994`, Jaco2 `530,653,729,888,952,1002`, iiwa `539,662,738,897,961,991`). The iiwa fingertip spring and damping in `env/isaac/stage.py:264–266` supply compliant contact on rigid geometry.
