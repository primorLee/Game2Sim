# Step 2: The robot

## Take the simplest one that can do the work

| Choice | Question | Answer |
|---|---|---|
| Base | If every obstacle that a wheeled robot cannot pass were gone, how much of the work would be left? | Most of it: wheeled base. Little, because climbing, stepping over, or balancing is the work: humanoid |
| Hand | Is a firm grip enough? | Yes: gripper. No, because something has to be turned in the hand, soft material pinched, or fingers used one by one: dexterous hand |
| Number | Can one body get through? | Yes: one robot. No, whatever it does: several |

A multiplayer version of the same game is another task with more robots. It tests cooperation only if one robot alone cannot finish.

A more capable robot gives a different task. If you take one, say why.

## Use a robot that exists

- Take a robot that has a model name, such as Franka Panda, Stretch 3, TIAGo, or Unitree G1, and use its published 3D model. The Game2Sim repository [accepts no gantry and no robot of your own design](https://github.com/primorLee/Game2Sim/blob/main/CONTRIBUTING.md#what-a-task-needs). [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie) has models for MuJoCo, and [robot_descriptions](https://github.com/robot-descriptions/robot_descriptions.py) lists URDF files that PyBullet and other simulators can load. Check the license of each model. Some allow no changes or no commercial use.
- Start from a model with real limits for torque, speed, payload, and grip width. Compare them with the data sheet. Ready-made settings can be far too strong: in Isaac Lab 2.3.2 the arm joints of the Unitree G1 may use 300 Nm, while [Isaac Lab-Arena](https://github.com/isaac-sim/IsaacLab-Arena/blob/release/0.1.1/isaaclab_arena/embodiments/g1/g1.py) sets 25 Nm for the shoulder, the elbow, and the wrist roll, and 5 Nm for the other two wrist joints.
- A base that slides along two axes and turns, without rolling wheels, is a common simplification. It is fine if you say so and limit its force and speed.
- Turn on contact between the robot and everything else, between the arm and its own body, between two arms, and between robots.
- A humanoid that has to walk and work needs a controller for its legs. [Isaac Lab-Arena](https://isaac-sim.github.io/IsaacLab-Arena/release/0.1.1/pages/example_workflows/locomanipulation/index.html) has one for the Unitree G1. Test walking, standing under load, and the hardest arm movement before you design a level around it. Have a wheeled robot ready as a fallback.

## Measure before you design

Do this in an empty scene, and write the results into `NOTES.md`. The numbers decide the sizes, the weights, and the times of the level.

| Measure | Compare with |
|---|---|
| Grip: finger force × friction coefficient × number of fingers | Mass × 9.81, with a safety factor of at least 2 for jerks and turns |
| Push: force of the base | Force needed to roll or slide the heaviest object, measured |
| Reach: at the floor, at table height, on the highest shelf | Where the objects lie, with the base standing where it can stand |
| Grip width | The narrowest side of every object |
| Width of the robot with its load, and the space it needs to turn | Every door and passage |
| Speed, free and with a load | Distances of the level |
| Time for one grasp, one placement, one blow, one door | The time factor of step 3, and the time limit |

If something is too heavy to lift, it can often stay in the game as a different kind of work: push it on casters, roll it, tip it, or use a cart or a lever.

## What the robot sees

It gets what a player could see, and it may know where the things are. The main camera takes the view of the game.

| Give | Do not give |
|---|---|
| Pictures from its own cameras | Whether its grip holds, or what touches what |
| Its own joints, speed, and position | What the game hides from its player |
| What the screen of the game shows, such as clock, score, map, or health | The seed, or the timetable of a character |
| The instruction of the level, and where the things are | The way to solve it, or a hint at it |

- The clock runs while the policy thinks. If you stop it, say so next to the results.
- Your own plans from step 6 may read the true state. Say so in the README.
- Look through each camera at every angle of the head and with something in the hand. Parts of the robot often hide the work.
- Fill the numbers in the instruction from the scene by code. A door width typed by hand will be wrong after the next change.

## What the robot controls

Write down the units, the limits, and the rate. For a learned policy, this is usually the movement of the base and the hand, or joint targets, about ten times per second. For a robot-use agent that calls tools, offer a few actions that take time and can fail, such as driving to a point it picked in the picture or closing the gripper there. An action reports what a person would notice, and the agent has to look for itself whether it worked.

## Three robots

The Game2Sim repository asks for [at least three robots of different models](https://github.com/primorLee/Game2Sim/blob/main/CONTRIBUTING.md#what-a-task-needs) in every task, such as a Franka Panda, a TianJi Marvin, and a UR5e. With three, a level shows whether a policy has learned the task or only one body. The same arm on another base or with another hand is still one model. If the robot has a dexterous hand, this one robot is enough, and a [Unitree G1](https://github.com/google-deepmind/mujoco_menagerie/tree/main/unitree_g1) with fingers is an example.

If the robots are also of different types, such as one with a gripper and one with a dexterous hand, the task can earn [extra points](https://github.com/primorLee/Game2Sim/blob/main/AUTHORSHIP.md#points).

1. **Choose all three now, and measure them.** The widest one sets the doors, the shortest reach sets the shelves, and the weakest grip sets the weights. Then the scene does not have to change for the other two.
2. **Build the level with the first robot,** up to the finished look. Keep the code of the robot and its skills apart from the scene, the rules, and the detectors.
3. **Copy the task folder** for each of the other two, without `results/`, and name the copy after its robot, such as `<task-id>-ur5e`. Every script, and the tests on GitHub, then work for it as they are.
4. **Exchange only the robot.** In the copy, change `id` and `robot` in `task.json`, the model of the robot, its skills, such as drive, grasp, and place, and the pages that name it. Keep the scene, the rules, the seeds, the score, and the decision that tells the winning plan from the losing one.
5. **Commit the copies, and play all trials.** If a robot is slower or faster, scale all its times by one factor. Write this factor into its `RULES.md`, and anything in the scene that had to change.

If the level needs several robots at the same time, exchange all of them.

## Several robots

- Keep the roles of the game. Give each robot its own role or tool, and forbid swapping them. Write down whether one policy drives all of them.
- Let one robot try the level alone. Then let it try with the tools of both. The level is stronger if it still fails, because its body cannot be in two places or cannot apply the force.
- Try a fast single robot. If it can start a machine and still run through, the time in between is too long.

## Done when

- [ ] The table of measurements in `NOTES.md` is filled in.
- [ ] The robot can reach, hold, and carry every kind of object in an empty scene.
- [ ] The other two robots, if the task needs them, are chosen and measured too.
- [ ] What it sees and what it controls is written in `README.md`.
- [ ] The one-page brief is ready and stands in `NOTES.md`. **Show it and wait for a yes.**
