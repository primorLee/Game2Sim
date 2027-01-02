# Keep Talking and Nobody Explodes: five Wires modules and a serial number

A wheeled robot with one arm defuses one bomb that lies face up on a workbench: a countdown of 300 s and five Wires modules, each with 3 to 6 coloured leads. In each module exactly one lead has to be pulled out, the one that the rules of the Wires module name. For four, five and six wires, the first of these rules holds only when the last digit of the serial number is odd, and the serial number is on a plate at the rear edge of the casing, which can only be read from the rear side of the bench. A robot that reads the plate pulls the right lead in every module. One that skips it and applies the rules as if the digit were even pulls a wrong lead in three or more modules, and the bomb explodes at the third strike. The leads are 22 mm apart, so the robot has to grip one plug tab among its neighbours without pulling them. A high score means all five modules disarmed: a benchmark score of 100.

## Task

- Task ID: `keep-talking-and-nobody-explodes-wires-gen3`
- Proposal: [#177](https://github.com/primorLee/Game2Sim/issues/177)
- Authors, three at most, and what each one did: Henry Shen, who asked for the task, set its limits, and is responsible for it. An AI assistant chose the game and built the task, see the work record
- Others who helped: none
- Ability: Understanding mechanisms
- Length: in every trial of the winning plan, 5 scored sub-goals (each module disarmed) and 2 kinds of action that clearly count: driving and pulling a lead out of its sockets. The robot also drives round to the rear side and looks at the serial plate for at least 1 s, which we count as a third kind, but a reviewer may see it as looking rather than acting. It grips the plug tab before every pull, a simple grasp, which the list of 2 January 2027 no longer counts
- Decision being tested: whether the robot drives round the bench to read the last digit of the serial number and applies the serial clause of the Wires rules, or applies the rules without it
- Changes to the rules of the game: a wire is cut by pulling its lead out of its sockets, the robot has the manual's rules as code, and the bomb has only Wires modules. See [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and numpy 2.6.0 on Python 3.12 (`env/requirements.txt`). Trials need only a CPU, a few seconds to a minute of wall time each on one core. Videos need OpenGL through EGL, and Pillow and imageio with ffmpeg
- Robot: wheeled base, gripper, 1 in total. A Kinova Gen3 arm (7 joints) with a Robotiq 2F-85 two-finger gripper on its flange (both the models of [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie)), on the same Clearpath Ridgeback as the Panda, on a column of 0.50 m, 0.37 m ahead of the middle of the base. A head camera on a mast at the side of the base. Everything that belongs to the arm and its hand stands in `env/robot.py`
- The other robots that play this level: a Franka Emika Panda with the Franka Hand, in [`keep-talking-and-nobody-explodes-wires`](../keep-talking-and-nobody-explodes-wires) and a Universal Robots UR5e with a Robotiq 2F-85 gripper, in [`keep-talking-and-nobody-explodes-wires-ur5e`](../keep-talking-and-nobody-explodes-wires-ur5e). All three stand on the same base, in the same scene, with the same rules, seeds, plans, and skills. Three models, one type: each is an arm with a two-finger gripper on a wheeled base. The three folders differ only in `env/robot.py`, `env/assets.json`, `task.json`, and the pages
- What the policy sees: through `agent/tools.py`, the picture of the head camera or of a fixed camera over the bench, and what the bomb shows: the time left, the strikes, the disarmed modules (their lights), the wires already cut, and the serial number once the robot has looked at the plate from the rear side. The colours of the wires it has to see in the picture. Our scripted plans read the colours from `task.hud()` instead, see below
- Renderer: the renderer of MuJoCo 4.2.0 (OpenGL through EGL) draws everything, live while a trial runs: the pictures of `look` for a model, the pictures in the proposal, and the videos. `tools/render.py` plays a recording back through the same renderer, with the textures of the scene. Nothing is rendered again in another program
- What the policy controls: through `agent/tools.py`, tools that take time in the simulation: `look` (1.5 s), `go` (start, serial, module1 to module5), `pull` (a module and a wire counted from its top), and `wait` (at most 30 s). `pull` aims with the true position of the named wire, in place of a detector on the picture. This is privileged information for the controller, and a result has to say so. Underneath, the base follows pose targets and the arm follows joint targets at 100 Hz, physics at 500 Hz
- Start and seeds: a seed draws the serial number and, for each module, the number of wires (3 to 6), their positions among six places, and their colours. Seeds below 100, the 16 of the table among them, are drawn until the last digit is odd, at least three modules have a right wire that the serial clause changes, and pulling from the top would collect at least three strikes (own choice, so that the decision matters in every trial). Seeds from 100 up are drawn once, with any serial number. Seeds 0 to 15 are the seeds of the table and were also used while building. Seeds 100 to 115 are for testing the winning plan. Nothing is trained
- Your own policy: add a function `def my_plan(task)` to `policies/plans.py`. It gets the running task (`env/trial.py`, class `Task`) and returns nothing. A policy for a model should only use `agent.tools.Tools(task)`. `task.skills`, `task.sim`, and `task.layout` are for scripted plans. `agent/play.py` connects a function that gets an observation (instruction, picture, what the bomb shows) and returns a tool call. `run_trials.py tasks/keep-talking-and-nobody-explodes-wires-gen3 --try <its name>` plays a function of `policies/plans.py` and leaves the table alone
- What is simplified:
  - The gripper is the Robotiq 2F-85 of Menagerie, a position servo on its tendon, unchanged. Its pads have friction 2.0 and stiffer contacts, as references/physics.md asks. The arm has gravity compensation within the torque limits of Menagerie, as for the Panda. Its mount, its column, its carrying pose, and how far the gripper opens are in `env/robot.py`
  - The position servos of the Gen3 have less damping than in Menagerie (kv 20 and 10 in place of 100 and 50), with the same stiffness and torque limits, so that the joints follow their targets as the real arm does
  - A wire is "cut" when its lead is lifted 25 mm out of its two sockets. Each lead has a plug tab of 20 × 8 × 40 mm for the fingers, and the tabs sit alternately to the west and east of the module centre, so that a finger passes beside the neighbouring tab
  - The leads slide on a vertical joint with friction and touch only the fingers of the robot, not the casing
  - The bomb lies fixed on the bench. In the game the player turns it in the hands; here the robot drives round the bench to the rear side
  - The scripted plans read the colours of the wires from the state of the game, as a player reads them from the bomb. They read the serial number only through `hud()`, which shows it once the robot has stood in front of the plate and looked for at least 1 s
  - The base slides and turns without wheels, as the Skill allows, with speed and acceleration limits of our own below those of the Ridgeback
  - The look is a workshop with a concrete floor, block walls, a window, a tool cabinet, a pegboard, a shelf, a desk, and lamps, made by code. It is drawn only, so the trials of the table run without it

## Run it

```bash
cd tasks/keep-talking-and-nobody-explodes-wires-gen3
pip install -r env/requirements.txt
python env/fetch_assets.py        # the robot of env/robot.py from MuJoCo Menagerie, at a fixed commit, checked by SHA-256
cd ../..
python skills/game2sim/scripts/run_trials.py tasks/keep-talking-and-nobody-explodes-wires-gen3 --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/keep-talking-and-nobody-explodes-wires-gen3 --replay
python skills/game2sim/scripts/check_task.py tasks/keep-talking-and-nobody-explodes-wires-gen3
```

The fastest way to repeat one row: `python skills/game2sim/scripts/run_trials.py tasks/keep-talking-and-nobody-explodes-wires-gen3 --replay --seeds 0 --only win`.

Recordings and videos, from the task folder, with Pillow and imageio-ffmpeg installed:

```bash
python tools/record.py win 0                      # recordings/win-0.npz and .json: poses, joints, leads, contacts, countdown, strikes, events, actions at 20 Hz
MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 81.13 | 5 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 71.4 | 1.25 | 25 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 77.93 | 5 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 47.56 | 0.69 | 13.75 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 81.33 | 5 | 100 |
<!-- /results -->

- Videos: [a win of the Gen3, seed 0](https://huggingface.co/datasets/HanyueShen/keep-talking-and-nobody-explodes-wires/resolve/v4/gen3/win-0.mp4), 1280 × 720, on the same seed as the win of the Panda. The losing plan and the shortcut are shown with the Panda in [its folder](../keep-talking-and-nobody-explodes-wires). The main picture is the view of a player beside the robot, with the robot's head camera in a corner and the countdown, strikes, disarmed modules, serial number, action, plan, seed, and speed factor on the screen. The recordings of all 16 seeds of the winning plan and of seed 0 of the losing plan are in [the same dataset](https://huggingface.co/datasets/HanyueShen/keep-talking-and-nobody-explodes-wires/tree/v4/gen3/recordings), tag `v4`
- What was checked in the original game, and what only in simulation: nothing was checked by playing the game. The rules rest on the free Bomb Defusal Manual, which a second assistant (Codex) found and quoted, see RULES.md, and Henry Shen has checked it and the task before submission. Everything else was checked only in simulation
- Checks that do not pass or do not apply, and why: all three pass. One requirement may not be met: the winning plan has three kinds of action only if looking at the serial plate counts as one, see Length; without it there are two, driving and pulling. `check_task.py` notes `wrong_wire_cut` in the losing plan and the shortcut, which is how they lose: each wrong pull is a strike
- How the trials ended: the winning plan by `bomb_defused` in all 16 and on all 16 new seeds (100 to 115, odd and even serial numbers), in about 81 s of the 300 s. The losing plan by `exploded` at the third strike in all 16, with 0 to 2 modules disarmed (1.25 on average). With `serial_clause` off it defused the bomb in all 16. The shortcut by `exploded` in all 16, with 0 to 2 modules disarmed. The plan `nothing` ends by `exploded_timer` after 300 s, a timeout
- Shortcuts tried: pulling the wires of each module from the top until its light shows it disarmed, without the rules. It collects three strikes on every seed of the table (by construction of the seeds) and the bomb explodes. Every wrong pull is `wrong_wire_cut`, which `task.json` lists as prohibited, so with `strike_limit` off it would only finish through a prohibited event. Not tried: pulling two leads at once, or pushing the bomb
- Does it matter how well the work is done: yes. The tabs of neighbouring leads are 22 mm apart and the fingers open to 32 mm; the tests check that one pull lifts exactly one lead. We did not measure how much aim error the plans bear

## Work record

- Human hours: not recorded for the build. Henry Shen reviewed the task and its verification results before submission
- What an AI assistant did, and who verified it: This is prepared with the assistance of Claude Code and Codex. Claude Code (Opus 5.5) implemented the task; Codex found rule sources. Claude Code (Opus 5.5) also moved the robot into `env/robot.py`, added the folders of the UR5e and the Gen3, and ran their trials, recordings, and videos. Henry Shen verified the task and the AI-assisted work before submission.
- Attempts that failed, and what fixed them: see NOTES.md
- Help from the core team: none
- Known limits: the rules were checked against their sources by Henry Shen before submission; they were not checked by playing the game. The serial number of every seed of the table is odd, so the winning habit "always apply the clause" is not tested against even serials there (seeds 100 up have both). No model has played the tools, and `pull` aims with the true position. Only one module type. One level only. Whether looking at the plate counts as a kind of action is for the reviewers to say; without it the winning plan has two kinds, driving and pulling. Three robot models of one type: all are arms with a two-finger gripper on the same wheeled base, none has a dexterous hand or legs.
