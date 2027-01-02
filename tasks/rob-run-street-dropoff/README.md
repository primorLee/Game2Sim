# ROB RUN: carry five crates past a patrolling officer

A wheeled robot fetches five crates of goods from a shop's goods table, drives through the yard gate and
sets them down on a drop-off table beside a van, pressing the counter bell to sell each one. A police
officer walks a patrol loop over the lane in between, watching the street. The robot has to cross the
lane only while the officer has turned his back and walks away; if the officer keeps the robot in view
for one second the attempt is busted. A high score means all five crates were carried through, sold at
the bell and set down in the drop-off bay without being seen.

The task has three robots, one task folder each, all with the same scene, rules, seeds, score and
decision:

- `rob-run-street-dropoff` - Panda arm (this folder)
- `rob-run-street-dropoff-ur5e` - Universal Robots UR5e arm with a Robotiq 2F-85 gripper
- `rob-run-street-dropoff-kinova` - Kinova Gen3 arm with a Robotiq 2F-85 gripper

Each folder keeps its own `results/` table for its own robot and runs the full 16 seeds x 4 conditions.

## Task

- Task ID: `rob-run-street-dropoff` (Panda); `rob-run-street-dropoff-ur5e` (UR5e); `rob-run-street-dropoff-kinova` (Kinova Gen3)
- Proposal: https://github.com/primorLee/Game2Sim/issues/120
- Authors, three at most, and what each one did: @beili16796 - chose the game and the part, checked the rules and the evidence, will check every number; an AI assistant drafted the code, ran the trials and wrote the notes; every number is checked by @beili16796.
- Others who helped: none yet
- Ability: Awareness of others
- Decision being tested: whether the robot waits behind cover until the officer has turned away and walks up the lane before crossing, or starts crossing when the officer is at the far end and begins walking down toward the lane.
- Length of a winning trial: 5 scored sub-goals (one `delivered` event per crate) and these kinds of action: driving, opening the yard gate (`opened`), pressing the counter bell (`pressed`). Grasping and placing also happen, but do not count as kinds of action.
- Changes to the rules of the game: see [RULES.md](RULES.md). Five crates instead of a backpack haul; the police are one scripted officer with a sight cone; the yard gate and the counter bell are our counterparts of the game's doors and sell points; combat, vehicles and the rest of the city are left out.

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 3.8.0, CPU physics, on a Windows 11 laptop with an RTX 5080 16 GB (used only to draw pictures and videos), Core Ultra 9 275HX, 32 GB RAM. `env/requirements.txt` installs `mujoco==3.8.0`, `numpy` and `pillow`.
- Robots: three different models, each in its own task folder, each on the same wheeled platform built by code (`env/assets/<robot>/<robot>_mobile.xml`): a Franka Emika Panda with its parallel gripper (MuJoCo Menagerie `franka_emika_panda`, Apache-2.0); a Universal Robots UR5e with a Robotiq 2F-85 gripper (Menagerie `universal_robots_ur5e` + `robotiq_2f85`, Apache-2.0); a Kinova Gen3 with a Robotiq 2F-85 gripper (Menagerie `kinova_gen3` + `robotiq_2f85`, Apache-2.0). Each is a wheeled base with one arm and a gripper; the arms and grippers are unchanged from the Menagerie models.
- What the policy sees: the robot's own camera (`robot_cam`, 70 degree field of view, mounted at the hand looking down along the gripper), the pose of the robot and of the crate it holds, the position of the crates, and the officer's position and facing direction. The reference plans read the true state and do not use the camera.
- What the policy controls: the wheels (differential speed command in m/s turned into rad/s actuator commands at 50 Hz), the arm joints (position commands through the model's position actuators), and the gripper (open/closed command to its actuator). The same plans call the robot skills `drive_to`, `turn_to`, `grasp`, `place`, `drop`, `press_bell`, `back_off`, `arm_stow`, `wait` and `wait_for_patrol`.
- Start and seeds: a seed chooses five of six goods slots on the goods table, five of six slots on the drop-off table, and the phase of the officer's patrol (20 s period). Seeds 100-115 are the reported table; 0-99 and other seeds were only used while building.
- Your own policy: a policy is a generator function of `policies/plans.py` that receives the `Robot` object of `env.sim.Sim`; `run_trials.py tasks/rob-run-street-dropoff --try <name>` plays it and leaves the table alone. The robot object allows `drive_to(x, y)`, `turn_to(yaw)`, `grasp(crate)`, `place(x, y, table_z)`, `drop(...)`, `press_bell()`, `back_off()`, `arm_stow()`, `wait(s)`, `wait_for_patrol('up_start'|'down_start')`, and exposes `sim`, `sim.layout`, `sim.game`, `tip_pose()` and `base_xy()`.
- What is simplified: the crates are light boxes (0.08 kg) that slide and tip but never break or spill; the gripper friction is raised so the light parcels are held; the goods are carried one at a time in the gripper instead of a backpack; the officer is a mocap figure with no collision body and a drawn vision cone (the cone is only a picture of the sight test, not a sensor); a crate counts when it has rested in the bay for 0.5 s and the counter bell has been pressed; the yard gate is a light spring-loaded swing barrier the base pushes open and the bell is a 12 mm spring button pressed by the closed gripper; the base is a free-joint wheeled platform held in place by a station-keeping controller while the arm moves; there is no other character, no combat and no alarm.

## Run it

```bash
pip install -r env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/rob-run-street-dropoff --try nothing
python skills/game2sim/scripts/run_trials.py tasks/rob-run-street-dropoff --replay
python skills/game2sim/scripts/check_task.py tasks/rob-run-street-dropoff
```

The same commands work for `tasks/rob-run-street-dropoff-ur5e` and `tasks/rob-run-street-dropoff-kinova`.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 381.26 | 5 |  |
| Losing plan | `lose` | 0/16 | 0 | 33.27 | 0 |  |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 380.19 | 5 |  |
| Shortcut | `shortcut` | 0/16 | 16 | 1200 | 0 |  |
<!-- /results -->

- Videos: [win, seed 100](results/videos/win-seed100.mp4) - one whole winning trial from start to the win, sped up 10x on the long drives and back to real time 2 s before every delivery and bell press; [lose, seed 100](results/videos/lose-seed100.mp4) - the losing plan, real time from 2 s before the officer notices until the bust. Both draw the game interface on screen ourselves (score, goal, time left), the plan, seed, robot and current speed, with the hand-camera inset in the top-right corner. Rendered from the MuJoCo state only: the yellow cone is the drawn sight test and the HUD text is an overlay; nothing else is added.
- Videos of the other robots: [UR5e win, seed 100](../rob-run-street-dropoff-ur5e/results/videos/win-seed100.mp4), [Kinova Gen3 win, seed 100](../rob-run-street-dropoff-kinova/results/videos/win-seed100.mp4).
- Recordings: a 20 Hz state recording of the winning plan for every seed and every robot is in the dataset `recordings/` (not committed; each row holds the full `qpos`, base pose, crate positions, score and events; the trial table and traces under `results/` hold the reported numbers). Link: https://huggingface.co/datasets/kfsaghak/rob-run-street-dropoff-recordings
- What was checked in the original game, and what only in simulation: the written sources are secondary (a news article quoting the official FAQ, a wiki page citing the help center, a review, a news article and wiki guides); ROB RUN is not installed here, so the rules were checked against those written sources only, not in the game. Everything else was checked in simulation only.
- What was not tested: play in the original game - no; a learned policy - no; a real robot - no.
- Checks that do not pass or do not apply, and why: see below, filled by the checker.

## Work record

- Human hours: 0 so far (AI assistant drafted the task while the owner reviews)
- What an AI assistant did, and who verified it: an AI assistant (DeepSeek Harness desktop assistant, model deepseek-v4.1-flash-1214) drafted the environment, ran the trials and wrote the notes; @beili16796 is to check every number.
- Attempts that failed, and what fixed them: TIAGo's hook gripper could not hold a crate (the crate slipped in every lift); replaced by the Menagerie Panda arm on a wheeled base, 2 ms physics step, station keeping of the base while the arm moves. A UFactory xArm7 was tried as the third arm and dropped: its IK jumped between branches at full reach and threw crates; replaced by the Kinova Gen3. The UR5e needed the gripper turned 180 degrees about the vertical axis to stay clear of its own wrist, and a self-collision check inside IK.
- Help from the core team: none yet
- Known limits: the officer is a scripted patrol; the goods are light and friction is raised; only the standing station-keeping and the skill-based plans are used (no learned policy).
