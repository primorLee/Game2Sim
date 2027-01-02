# What has to be modelled, and how

Use this page when you build the scene, and again for [item 4 of the self-check](self-check.md#4-the-things-are-real). It answers one question for everything in the scene: is it really there, or is it only drawn?

## The rule

**Everything that can be seen is modelled. It has a weight, and it can be touched.** Only the sky and the far view are left out. What is soft in reality is computed as soft, also when the robot never touches it.

| Kind | How it is modelled | Examples |
|---|---|---|
| Fixed | It cannot be moved, so it needs no weight. Its contact shape follows the visible one, a few centimeters apart at most | Walls, floors, ceilings, shelves that are screwed on |
| Jointed | The same, and it moves along its joint when something pushes it | Doors, drawers, levers, buttons |
| Loose | It has the weight of the real thing. Its contact shape is within 1 cm of the visible one, and within 3 mm where fingers hold it. Only forces move it | Cups, boxes, tools, chairs |
| Soft | It is computed with deformables in Isaac Sim, or with flex or a chain of joints in MuJoCo. A stiff body that only looks soft does not count | Cloth, towels, curtains, carpets, leaves, ropes, cables, paper, oranges, tomatoes, bread, meat |
| Character | A body with a weight that forces move, so that it can be blocked and pushed | Customers, animals, enemies |

A simple test for "soft": two fingers press the real thing. If it changes its shape, it is soft. A carrot, an apple, a can, and a closed cardboard box are stiff. A cushion is soft.

Numbers on the screen, arrows, light beams, smoke, and marks that the game draws over the scene are no things. Pictures, labels, and dirt that lie flat on a surface belong to this surface.

**Not decided yet.** Say in the form how you model these, and it is no fault: water, soup, fuel, and other liquids that no points depend on, grass and the leaves of trees outdoors, the clothes and the hair of characters, and things that could be moved in reality and that stand in the background or are fixed to the furniture. If pouring gives points, something has to arrive in the target, such as [particles that are counted](physics.md#from-a-button-to-an-action).

## Where it shows

The names of things and the comments in the code do not tell you whether something is real. These places do:

| Question | In MuJoCo | In Isaac Sim |
|---|---|---|
| Can a hand touch it? | `contype` and `conaffinity` of the geom, also those that it takes from a `class`. With 0 for both, nothing touches it. Two geoms touch if the `contype` of one shares a bit with the `conaffinity` of the other | A collider on the prim or on one of its parts, and `collisionEnabled` |
| Is the contact shape the one that is seen? | A mesh is filled up to its convex hull, so a bowl has no inside and a mug has no handle, unless it is made of several parts | The approximation of the collider. A convex hull or a bounding cube fills holes, and a convex decomposition or an SDF keeps them |
| Does it weigh what the real one weighs? | `body_mass` of the compiled model, because the file may leave it out | The mass that the simulation reports, because a density may set it |
| Is it as soft as the real one? | `flexcomp` or `flex`, unless it says `rigid="true"`, or many short bodies with joints | A deformable body or a deformable surface |
| Do only forces move it? | Code that writes into `qpos`, `qvel`, `mocap_pos`, `eq_active`, or `xfrc_applied` during a trial, and `gravcomp` on a loose thing | Code that writes poses or velocities during a trial, a kinematic body, or a fixed joint that appears |
| Does it give way where the real one does? | `frictionloss`, `damping`, `stiffness`, and `range` of its joint, and what it touches while you push | The friction, the drive, and the limits of its joint, and what it touches while you push |

- **Measure it if you can.** Cast rays at each thing from all sides, and compare where they hit the visible shape and the contact shape. Drop each loose thing from a small height. Push each door and drawer along its joint. Press each soft thing from two sides. A small program does all of this in a few minutes.
- A motor or an actuator with a limited force is a force, also when it drives a character. Placing things before the first step is fine, and so is a thing that a rule lets appear or vanish.
- Two shapes for one thing are normal, one for the cameras and one for contact. Look for the second one before you say that something cannot be touched.

## The list

One line for each kind of thing. It goes into your evidence:

| Thing | Number | In reality | Here | Touch | Shape | Weight | Soft | Forces | Gives way | Where in the code |
|---|---|---|---|---|---|---|---|---|---|---|
| Cup | 4 | stoneware, 0.35 kg | 0.3 kg, 6 parts | yes | yes, 2 mm | yes | stiff in reality | yes | no joint | `env/scene.py:88` |
| Lettuce | 2 | soft leaves, 0.4 kg | one ball, 0.3 kg | yes | yes, 8 mm | yes | no | yes | no joint | `env/scene.py:120` |
