# Hardspace: Shipbreaker: sort one cut-apart section, and keep the fuel tank out of the Furnace

A wheeled robot with one arm works one shift in a salvage bay. Six loose parts of a cut-apart ship section lie on a work table: a steel hull plate, a nanocarbon panel, an aluminium interior panel, a glass pane, a computer, and an aluminium fuel tank. Along the walls stand the three machines of the game: the Furnace melts aluminium panels and glass, the Processor shreds hull plates and nanocarbon, and the Barge takes intact components. The robot drives to each part, picks it up, carries it across the bay, and lowers it into the intake well of one machine. A part in the right machine earns its credits, a part in the wrong one earns nothing. The fuel tank is made of aluminium like the panels that go into the Furnace, but it is volatile: in the Furnace it explodes and ends the shift. A high score means every part in its right machine and the contract met: 1700 credits, a benchmark score of 100.

## Task

- Task ID: `hardspace-shipbreaker-salvage-gen3`
- Proposal: [#178](https://github.com/primorLee/Game2Sim/issues/178)
- Authors, three at most, and what each one did: Henry Shen, who asked for the task, set its limits, and is responsible for it. An AI assistant chose the game and built the task, see the work record
- Others who helped: none
- Ability: Understanding mechanisms
- Length: in every trial of the winning plan, 7 scored sub-goals (six parts salvaged into the right receptacle, and the contract met when the section is cleared) and 1 kind of action that counts: driving, between the table and the three machines. The robot also grasps each part, lifts and carries it, and lowers it into an intake well; these are simple grasping and placing, which the list of 2 January 2027 no longer counts. So the winning plan falls short of the three kinds that CONTRIBUTING.md asks for, see the checks below
- Decision being tested: whether the robot sends the volatile fuel tank intact to the Barge, or sorts it by its metal, aluminium, into the Furnace, where it explodes
- Changes to the rules of the game: the bay is on the ground with gravity, the section is already cut, the parts are small, and an explosion ends the shift. See [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and numpy 2.6.0 on Python 3.12 (`env/requirements.txt`). Trials need only a CPU, one or two minutes of wall time each on one core for about 205 s of simulated time. Videos need OpenGL through EGL, and Pillow and imageio with ffmpeg
- Robot: wheeled base, gripper, 1 in total. A Kinova Gen3 arm (7 joints) with a Robotiq 2F-85 two-finger gripper on its flange (both the models of [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie)), on the same Clearpath Ridgeback as the Panda, on a column of 0.45 m, 0.30 m ahead of the middle of the base and 0.15 m to its right. Everything that belongs to the arm and its hand stands in `env/robot.py`
- The other robots that play this level: a Franka Emika Panda with the Franka Hand, in [`hardspace-shipbreaker-salvage`](../hardspace-shipbreaker-salvage) and a Universal Robots UR5e with a Robotiq 2F-85 gripper, in [`hardspace-shipbreaker-salvage-ur5e`](../hardspace-shipbreaker-salvage-ur5e). All three stand on the same base, in the same scene, with the same rules, seeds, plans, and skills. Three models, one type: each is an arm with a two-finger gripper on a wheeled base. The three folders differ only in `env/robot.py`, `env/assets.json`, `task.json`, and the pages
- What the policy sees: through `agent/tools.py`, the picture of the robot's head camera or of a fixed camera (720 × 1280 RGB), and the screen of the game: the shift clock, the credits, the section's value, the quota, the score, and the scanner label of each part (its material, its value, and the receptacle it has gone into). Our scripted plans read where the parts lie instead, see below
- Renderer: the renderer of MuJoCo 4.2.0 (OpenGL through EGL) draws everything, live while a trial runs: the pictures of `look` for a model, the pictures in the proposal, and the videos. `tools/render.py` plays a recording back through the same renderer, with the textures of the scene. Nothing is rendered again in another program
- What the policy controls: through `agent/tools.py`, tools that take time in the simulation: `look`, `go` (to a place of the table or of a well), `pick`, `place_in_well`, `release`, and `wait` (at most 30 s). They report what a person would notice, such as the gap of the fingers. `pick` aims with the true pose of a part that lies within 8 cm of where the hand works, in place of a grasp detector on the picture. This is privileged information for the controller, and a result has to say so. Underneath, the base follows velocity commands and the arm follows joint targets at 100 Hz, physics at 500 Hz
- Start and seeds: a seed mixes which of six places on the work table each part lies on, shifts each by up to 1 cm, and turns it. The robot starts in the middle of the bay. Seeds 0 to 15 are the seeds of the table and were also used while building. Seeds 100 to 115 are for testing the winning plan and were not used while building. Nothing is trained
- Your own policy: add a function `def my_plan(task)` to `policies/plans.py`. It gets the running task (`env/trial.py`, class `Task`) and returns nothing. A policy for a model should only use `agent.tools.Tools(task)` and `task.hud()`. `task.skills`, `task.sim`, and `task.layout` are for scripted plans. `agent/play.py` connects a function that gets an observation (instruction, picture, screen) and returns a tool call. `run_trials.py tasks/hardspace-shipbreaker-salvage-gen3 --try <its name>` plays a function of `policies/plans.py` and leaves the table alone
- What is simplified:
  - The gripper is the Robotiq 2F-85 of Menagerie, a position servo on its tendon, unchanged. Its pads have friction 2.0 and stiffer contacts, as references/physics.md asks. The arm has gravity compensation within the torque limits of Menagerie, as for the Panda. Its mount, its column, its carrying pose, and how far the gripper opens are in `env/robot.py`
  - The position servos of the Gen3 have less damping than in Menagerie (kv 20 and 10 in place of 100 and 50), with the same stiffness and torque limits, so that the joints follow their targets as the real arm does
  - The game's bay is in orbit and without gravity; here it stands on the ground with gravity. There is no grapple, no cutter, no thrusters
  - The section is already cut into six loose parts, small models of 60 to 80 mm that fit the hand
  - A part is taken by a receptacle when it has lain in its intake well, let go of and at rest, for 0.3 s. The machines do not move
  - The explosion is a rule that ends the shift. Nothing flies, and the video draws only a flash
  - The base slides and turns without wheels, with speed and acceleration limits of our own below those of the Ridgeback. It cannot tip, and it floats 2 mm above the floor
  - The arm has gravity compensation, as the real Panda's controller does. The finger pads are stiffer and rougher than in Menagerie
  - The look of the bay (deck plate, wall panels, signs, lamps, a window of stars) is made by code. It is drawn only, so the trials of the table run without it

## Run it

```bash
cd tasks/hardspace-shipbreaker-salvage-gen3
pip install -r env/requirements.txt
python env/fetch_assets.py        # the robot of env/robot.py from MuJoCo Menagerie, at a fixed commit, checked by SHA-256
cd ../..
python skills/game2sim/scripts/run_trials.py tasks/hardspace-shipbreaker-salvage-gen3 --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/hardspace-shipbreaker-salvage-gen3 --replay
python skills/game2sim/scripts/check_task.py tasks/hardspace-shipbreaker-salvage-gen3
```

The fastest way to repeat one row: `python skills/game2sim/scripts/run_trials.py tasks/hardspace-shipbreaker-salvage-gen3 --replay --seeds 0 --only lose`, under a minute on one CPU core.

Recordings and videos, from the task folder, with Pillow and imageio-ffmpeg installed:

```bash
python tools/record.py win 0                      # recordings/win-0.npz and .json: poses, joints, contacts, credits, score, events, actions at 20 Hz
MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 203.68 | 1700 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 102.3 | 450 | 28.57 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 204.5 | 1450 | 85.71 |
| Shortcut | `shortcut` | 0/16 | 0 | 225.3 | 700 | 28.57 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 203.67 | 1700 | 100 |
<!-- /results -->

- Videos: [a win of the Gen3, seed 0](https://huggingface.co/datasets/HanyueShen/hardspace-shipbreaker-salvage/resolve/v2/gen3/win-0.mp4), 1280 × 720, on the same seed as the win of the Panda. The losing plan and the shortcut are shown with the Panda in [its folder](../hardspace-shipbreaker-salvage). The main picture follows the work from behind the robot, and a small one shows the robot's own head camera. The recordings of all 16 seeds of the winning plan are in [the same dataset](https://huggingface.co/datasets/HanyueShen/hardspace-shipbreaker-salvage/tree/v2/gen3/recordings), tag `v2`
- What was checked in the original game, and what only in simulation: nothing was checked by playing the game. The rules rest on guides, forum answers, press pages, and update notes that a second assistant (Codex) found and quoted, see RULES.md, and Henry Shen has checked them and the task before submission. Everything else was checked only in simulation
- Checks that do not pass or do not apply, and why: the three checks of `check_task.py` pass. One requirement of CONTRIBUTING.md is not met: since 2 January 2027 simple grasping and placing do not count as kinds of action, and without them the winning plan has one kind, driving, not three. We did not redesign the task for this; a next version could add pulling parts free of their mounts or pressing the button of a machine
- How the trials ended: the winning plan by `shift_complete` in all 16, with 1700 credits, and on all 16 new seeds. The losing plan by `explosion` in all 16, when the fuel tank, the third part, came to rest in the Furnace, with 450 credits. With `volatile_explodes` off the tank only melts and earns nothing, and the losing plan completed all 16 with 1450 credits (85 % against a quota of 75 %); its trace has `wrong_receptacle` once, for the tank. The shortcut by `quota_missed` in all 16, with 700 credits. No part was dropped in the table. The plan `nothing` ended by `shift_over` after 900 s
- Shortcuts tried: dropping every part into one receptacle, the Processor, to clear the section without sorting. Four parts earn nothing and the quota is missed. With `wrong_receptacle_no_credit` off it completes, with `wrong_receptacle` in the trace, which `task.json` lists as prohibited. Not tried: throwing parts into a well from afar, or pushing them along the table

## Work record

- Human hours: not recorded for the build. Henry Shen reviewed the task and its verification results before submission
- What an AI assistant did, and who verified it: This is prepared with the assistance of Claude Code and Codex. Claude Code (Opus 5.5) implemented the task; Codex found rule sources. Claude Code (Opus 5.5) also moved the robot into `env/robot.py`, added the folders of the UR5e and the Gen3, and ran their trials, recordings, and videos. Henry Shen verified the task and the AI-assisted work before submission.
- Attempts that failed, and what fixed them: see NOTES.md
- Help from the core team: none
- Known limits: the rules were checked against their sources by Henry Shen before submission; they were not checked by playing the game. That the Furnace sets off a fuel tank is our reading of a source. No model has played the tools. The decision is the same on every seed: the fuel tank is always the one volatile part and always goes to the Barge, so a fixed habit wins. One level only. Three robot models of one type: all are arms with a two-finger gripper on the same wheeled base, none has a dexterous hand or legs.
