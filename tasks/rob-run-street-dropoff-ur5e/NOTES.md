# Notes — rob-run-street-dropoff

Proposal issue: https://github.com/primorLee/Game2Sim/issues/120 (label `proposed`).
Draft pull request: https://github.com/primorLee/Game2Sim/pull/139
Branch: https://github.com/beili16796/Game2Sim/tree/rob-run-street-dropoff

## What this folder is

One street block from ROB RUN (Looty Bay): a shop counter holding five crates of goods, a drop-off table
beside a van, and one police officer walking a patrol loop over the lane between them. A wheeled robot
moves the crates one at a time. It is busted if the officer keeps it in view for one second, and it must
not push the crates along the ground or drop them into the bay from above. Two more action kinds sit on
top of the game rules: the base pushes open a spring-loaded yard gate before the drop-off table
(`opened`), and the closed gripper presses a counter bell to confirm the sale of a crate set down in the
bay (`pressed` — `delivered` only fires on the bell press).

The task is repeated for three different robot arms, one task folder each, all with the same scene,
rules, seeds, score and decision:

- `rob-run-street-dropoff` (this folder) - Franka Emika Panda with its parallel gripper
- `rob-run-street-dropoff-ur5e` - Universal Robots UR5e with a Robotiq 2F-85 gripper
- `rob-run-street-dropoff-kinova` - Kinova Gen3 with a Robotiq 2F-85 gripper

## How it was built

- The environment is MuJoCo 3.8.0 with the MuJoCo Menagerie Panda (`env/assets/panda`, pinned to commit
  75baad4273c9baa79bbafd158a96098831a96b3a, Apache-2.0) mounted on a wheeled base built by code. The
  UR5e and Kinova copies use the Menagerie `universal_robots_ur5e` + `robotiq_2f85` and `kinova_gen3` +
  `robotiq_2f85` models merged the same way (wheeled base, hand camera, wheel actuators) — see their
  `env/assets/`.
- The first attempt used Menagerie's TIAGo model. Its compliant hook gripper could not hold a crate: the
  fingers contact only the crate's back edge, the closing force is weak and the crate slipped out of
  every lift. The Panda's parallel gripper holds the same crate after the physics step was brought to
  2 ms and the arm target refined against the actual tip pose.
- A UFactory xArm7 was tried as the third arm and dropped: near full reach the IK jumped between
  branches and threw the crate. The Kinova Gen3 took its place and works on the first try once its
  unbounded joints were given a +-3.0 rad working range in IK.
- The UR5e needed two fixes: the gripper turned 180 degrees about the vertical axis so the arm stays
  clear of its own wrist in top-down grasps, and arm-arm self-collision rejection inside IK.
- The base is a free-joint wheeled platform; a station-keeping controller holds its pose while the arm
  works, otherwise the arm's reaction torques roll it away.
- One physics step is 2 ms; the control step is 20 ms.
- The seed sets the five of six rack slots, the five of six drop-off slots and the officer's patrol phase.
- The difference between the plans is one decision: `win` crosses the lane just after the officer has
  turned his back and walks up (+y), `lose` crosses the moment the officer starts walking down (-y)
  toward the lane, `shortcut` crosses like `win` but lets each crate fall 0.20 m into the bay.

## What was checked

- 24 unit tests per folder (rules and detectors without the simulator; two simulator tests skip when
  MuJoCo is absent).
- `check_task.py` per folder: the winning plan completes every trial, the losing plan completes none,
  the losing plan completes all trials with `noticed` off, the shortcut scores no more than the winning
  plan and always carries a prohibited event (`dropped_good`).
- Videos (game interface drawn by us: score, goal, time left): a win and a loss for the Panda, a win
  for the UR5e and a win for the Kinova Gen3, all seed 100, with the hand-camera inset.
- Recordings: 20 Hz state recordings of the winning plan for all 16 seeds × 3 robots, uploaded to the
  Hugging Face dataset (link in the README).

## What is left for the maintainer / author

- The pull request is a draft; mark it ready when the three folders' checkers are clean.
- The rules come from secondary sources (4Gamers FAQ article, thegameswiki, howtoplayhub, robrun-wiki)
  and were not checked against the game itself.
- OpenReview profile and name/affiliation/e-mail for the ICML author list.
