# Hardspace: Shipbreaker: sort one cut-apart section, and keep the fuel tank out of the Furnace

A wheeled robot with one arm works one shift in a salvage bay. Six loose parts of a cut-apart ship section lie on a work table: a steel hull plate, a nanocarbon panel, an aluminium interior panel, a glass pane, a computer, and an aluminium fuel tank. Along the walls stand the three machines of the game: the Furnace melts aluminium panels and glass, the Processor shreds hull plates and nanocarbon, and the Barge takes intact components. The robot drives to each part, picks it up, carries it across the bay, and lowers it into the intake well of one machine. A part in the right machine earns its credits, a part in the wrong one earns nothing. The fuel tank is made of aluminium like the panels that go into the Furnace, but it is volatile: in the Furnace it explodes and ends the shift. A high score means every part in its right machine and the contract met: 1700 credits, a benchmark score of 100.

## Task

- Task ID: `hardspace-shipbreaker-salvage`
- Proposal: [#178](https://github.com/primorLee/Game2Sim/issues/178)
- Authors, three at most, and what each one did: Henry Shen, who asked for the task, set its limits, and is responsible for it. An AI assistant chose the game and built the task, see the work record
- Others who helped: none
- Ability: Understanding mechanisms
- Length: in every trial of the winning plan, 7 scored sub-goals (six parts salvaged into the right receptacle, and the contract met when the section is cleared) and 3 kinds of action: driving, grasping, and placing into a well, with lifting and carrying in between
- Decision being tested: whether the robot sends the volatile fuel tank intact to the Barge, or sorts it by its metal, aluminium, into the Furnace, where it explodes
- Changes to the rules of the game: the bay is on the ground with gravity, the section is already cut, the parts are small, and an explosion ends the shift. See [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and numpy 2.6.0 on Python 3.12 (`env/requirements.txt`). Trials need only a CPU, one or two minutes of wall time each on one core for about 205 s of simulated time. Videos need OpenGL through EGL, and Pillow and imageio with ffmpeg
- Robot: wheeled base, gripper, 1 in total. A Franka Emika Panda arm with its two-finger hand (the model of [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie)) on a Clearpath Ridgeback, an omnidirectional base of 0.96 × 0.79 m, with the arm on a column of 0.30 m so that it works at 0.90 m, the height of the table and the machines
- What the policy sees: through `agent/tools.py`, the picture of the robot's head camera or of a fixed camera (720 × 1280 RGB), and the screen of the game: the shift clock, the credits, the section's value, the quota, the score, and the scanner label of each part (its material, its value, and the receptacle it has gone into). Our scripted plans read where the parts lie instead, see below
- What the policy controls: through `agent/tools.py`, tools that take time in the simulation: `look`, `go` (to a place of the table or of a well), `pick`, `place_in_well`, `release`, and `wait` (at most 30 s). They report what a person would notice, such as the gap of the fingers. `pick` aims with the true pose of a part that lies within 8 cm of where the hand works, in place of a grasp detector on the picture. This is privileged information for the controller, and a result has to say so. Underneath, the base follows velocity commands and the arm follows joint targets at 100 Hz, physics at 500 Hz
- Start and seeds: a seed mixes which of six places on the work table each part lies on, shifts each by up to 1 cm, and turns it. The robot starts in the middle of the bay. Seeds 0 to 15 are the seeds of the table and were also used while building. Seeds 100 to 115 are for testing the winning plan and were not used while building. Nothing is trained
- Your own policy: add a function `def my_plan(task)` to `policies/plans.py`. It gets the running task (`env/trial.py`, class `Task`) and returns nothing. A policy for a model should only use `agent.tools.Tools(task)` and `task.hud()`. `task.skills`, `task.sim`, and `task.layout` are for scripted plans. `agent/play.py` connects a function that gets an observation (instruction, picture, screen) and returns a tool call. `run_trials.py tasks/hardspace-shipbreaker-salvage --try <its name>` plays a function of `policies/plans.py` and leaves the table alone
- What is simplified:
  - The game's bay is in orbit and without gravity; here it stands on the ground with gravity. There is no grapple, no cutter, no thrusters
  - The section is already cut into six loose parts, small models of 60 to 80 mm that fit the hand
  - A part is taken by a receptacle when it has lain in its intake well, let go of and at rest, for 0.3 s. The machines do not move
  - The explosion is a rule that ends the shift. Nothing flies, and the video draws only a flash
  - The base slides and turns without wheels, with speed and acceleration limits of our own below those of the Ridgeback. It cannot tip, and it floats 2 mm above the floor
  - The arm has gravity compensation, as the real Panda's controller does. The finger pads are stiffer and rougher than in Menagerie
  - The look of the bay (deck plate, wall panels, signs, lamps, a window of stars) is made by code. It is drawn only, so the trials of the table run without it

## Run it

```bash
cd tasks/hardspace-shipbreaker-salvage
pip install -r env/requirements.txt
python env/fetch_assets.py        # the Panda of MuJoCo Menagerie, at a fixed commit, checked by SHA-256
cd ../..
python skills/game2sim/scripts/run_trials.py tasks/hardspace-shipbreaker-salvage --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/hardspace-shipbreaker-salvage --replay
python skills/game2sim/scripts/check_task.py tasks/hardspace-shipbreaker-salvage
```

The fastest way to repeat one row: `python skills/game2sim/scripts/run_trials.py tasks/hardspace-shipbreaker-salvage --replay --seeds 0 --only lose`, under a minute on one CPU core.

Recordings and videos, from the task folder, with Pillow and imageio-ffmpeg installed:

```bash
python tools/record.py win 0                      # recordings/win-0.npz and .json: poses, joints, contacts, credits, score, events, actions at 20 Hz
MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 203.81 | 1700 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 102.35 | 450 | 28.57 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 204.71 | 1450 | 85.71 |
| Shortcut | `shortcut` | 0/16 | 0 | 225.52 | 700 | 28.57 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 203.8 | 1700 | 100 |
<!-- /results -->

- Videos: [a win, seed 0](https://huggingface.co/datasets/HanyueShen/hardspace-shipbreaker-salvage/resolve/v1/win-0.mp4), [a loss, seed 0](https://huggingface.co/datasets/HanyueShen/hardspace-shipbreaker-salvage/resolve/v1/lose-0.mp4), and [the shortcut, seed 0](https://huggingface.co/datasets/HanyueShen/hardspace-shipbreaker-salvage/resolve/v1/shortcut-0.mp4), 1280 × 720. The main picture follows the work from behind the robot, and a small one shows the robot's own head camera. The recordings of all 16 seeds for the winning plan are in [the same dataset](https://huggingface.co/datasets/HanyueShen/hardspace-shipbreaker-salvage/tree/v1/recordings), tag `v1`
- What was checked in the original game, and what only in simulation: nothing was checked by playing the game. The rules rest on guides, forum answers, press pages, and update notes that a second assistant (Codex) found and quoted, see RULES.md, and no person has opened them for this task yet. Everything else was checked only in simulation
- Checks that do not pass or do not apply, and why: all three pass
- How the trials ended: the winning plan by `shift_complete` in all 16, with 1700 credits, and on all 16 new seeds. The losing plan by `explosion` in all 16, when the fuel tank, the third part, came to rest in the Furnace, with 450 credits. With `volatile_explodes` off the tank only melts and earns nothing, and the losing plan completed all 16 with 1450 credits (85 % against a quota of 75 %); its trace has `wrong_receptacle` once, for the tank. The shortcut by `quota_missed` in all 16, with 700 credits. No part was dropped in the table. The plan `nothing` ended by `shift_over` after 900 s
- Shortcuts tried: dropping every part into one receptacle, the Processor, to clear the section without sorting. Four parts earn nothing and the quota is missed. With `wrong_receptacle_no_credit` off it completes, with `wrong_receptacle` in the trace, which `task.json` lists as prohibited. Not tried: throwing parts into a well from afar, or pushing them along the table

## Work record

- Human hours: none recorded for the build. Henry Shen gave the assignment and has not yet checked the task by hand
- What an AI assistant did, and who verified it: Claude Code (Claude Opus 5.5) chose the game and the part, and wrote the code, tests, and pages in unattended sessions. It reused the robot, the controller, the recorder, and the renderer of our task `job-simulator-gourmet-chef` (#176). Codex (OpenAI) found the sources by a web search. The assistant chose every number marked own choice, played the trials, and made the videos. No person has verified the work yet
- Attempts that failed, and what fixed them: see NOTES.md
- Help from the core team: none
- Known limits: no person has checked the rules against the game, and that the Furnace sets off a fuel tank is our reading of a source. No model has played the tools. The decision is the same on every seed: the fuel tank is always the one volatile part and always goes to the Barge, so a fixed habit wins. One level only
