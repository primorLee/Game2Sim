# Plants vs. Zombies: plant the lanes in the order of the threat

A wheeled robot with one arm defends the five lanes of a backyard lawn in one day level. One attacker walks down each lane toward the house. The robot presses the button of a sun collector on the potting bench to bank the sun that has fallen, picks a potted shooter plant off the bench, drives across the patio, and sets the pot into the raised planter at the house end of a lane. A planted shooter fires down its own lane and defeats that lane's attacker after ten hits. Each cycle takes about 45 s of physical work, and the seed leaves only 8 to 18 s to spare in each lane, so the order matters: a robot that plants the lane whose attacker is closest to the house first stops all five, and one that plants the lanes 1 to 5 in turn lets an attacker reach the house. A high score means the level is won: all five lanes planted and all five attackers defeated, a benchmark score of 100.

## Task

- Task ID: `plants-vs-zombies-lawn`
- Proposal: [#180](https://github.com/primorLee/Game2Sim/issues/180)
- Authors, three at most, and what each one did: Henry Shen, who asked for the task, set its limits, and is responsible for it. An AI assistant built the task, see the work record
- Others who helped: none
- Ability: Time pressure
- Length: in every trial of the winning plan, 10 scored sub-goals (five `planted`, five `defeated`) and 4 kinds of action: driving, pressing a button, grasping, and placing
- Decision being tested: whether the robot plants the lanes in the order of the threat, the lane of the attacker closest to the house first, or in the fixed order 1 to 5
- Changes to the rules of the game: times doubled, one attacker per lane, no lawn mowers, one plant kind, sun falls onto one collector and is banked by a button, the robot plants only in the house-end cell of each lane. See [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and numpy 2.6.0 on Python 3.12 (`env/requirements.txt`). Trials need only a CPU, about 16 s of wall time each on one core. Videos need OpenGL through EGL, and Pillow and imageio with ffmpeg
- Robot: wheeled base, gripper, 1 in total. A Franka Emika Panda arm with its two-finger hand (the model of [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie)) on a Clearpath Ridgeback, an omnidirectional base of 0.96 × 0.79 m, with the arm on a column of 0.30 m so that it works at the bench and the planters of 0.90 m
- What the policy sees: through `agent/tools.py`, the picture of the camera on a mast at the back of the base or of a fixed camera of the scene, and the screen of the game: the time, the sun in the bank and on the collector, the cost of a plant, the score, and for each lane how many cells its attacker still has to walk, whether it is planted, and whether its attacker is defeated. Our scripted plans read the same screen through `task.hud()` to choose a lane, and the true poses of the pots to grasp them
- What the policy controls: through `agent/tools.py`, tools that take time in the simulation while the attackers keep walking: `look`, `go` (to `sun`, `bench:pot0` to `bench:pot4`, `lane1` to `lane5`), `press_sun`, `pick` (a pot), `plant` (a lane), `release`, and `wait` (at most 30 s). They report only what a person would notice. `pick` aims with the true pose of the pot, in place of a grasp detector on the picture. This is privileged information for the controller, and a result has to say so. Underneath, the base follows velocity commands and the arm follows joint targets at 100 Hz, physics at 500 Hz
- Start and seeds: a seed draws the threat order (a shuffle of the five lanes that is never 1 to 5), the time at which each attacker comes onto the lawn, and shifts each pot on the bench by up to 1 cm. The generator in `env/layout.py` sets the entry times with a timing model of the robot, so that the winning plan has 8 to 18 s to spare in every lane and the plan in lane order misses one lane by more than 10 s. Seeds 0 to 15 are the seeds of the table and were also used while building. Nothing is trained
- Your own policy: add a function `def my_plan(task)` to `policies/plans.py`. It gets the running task (`env/trial.py`, class `Task`) and returns nothing. A policy for a model should only use `agent.tools.Tools(task)`. `task.skills`, `task.sim`, and `task.layout`, which holds the threat order and the entry times, are for scripted plans. `agent/play.py` connects a function that gets an observation (instruction, picture, screen) and returns a tool call. `run_trials.py tasks/plants-vs-zombies-lawn --try <its name>` plays a function of `policies/plans.py` and leaves the table alone
- What is simplified:
  - The attackers, the peas, and the sun on the collector are drawn bodies that the rules move. They touch nothing. The rules count the hits of the peas
  - The house-end cell of each lane is a raised planter of 0.90 m, and the robot plants only there
  - Each pot has a wire carrier with a bar on top, 16 mm thick, for the fingers
  - The base slides and turns without wheels, as the Skill allows, with speed and acceleration limits of our own below those of the Ridgeback. It cannot tip
  - The arm has gravity compensation, as the real Panda's controller does, within the torque limits of Menagerie. The gripper of Menagerie was stiffened to squeeze with up to 70 N, the continuous force of the real hand. The finger pads have friction 2.0 and stiffer contacts, as references/physics.md asks
  - The look is a backyard made by code: the brick back wall of a house with a door and windows, a paved patio, a striped lawn with hedges on both sides, a fence and trees at the far end, and textures drawn from fixed seeds. It is drawn only, so the trials of the table run without it

## Run it

```bash
cd tasks/plants-vs-zombies-lawn
pip install -r env/requirements.txt
python env/fetch_assets.py        # the Panda of MuJoCo Menagerie, at a fixed commit, checked by SHA-256
cd ../..
python skills/game2sim/scripts/run_trials.py tasks/plants-vs-zombies-lawn --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/plants-vs-zombies-lawn --replay
python skills/game2sim/scripts/check_task.py tasks/plants-vs-zombies-lawn
```

The fastest way to repeat one row: `python skills/game2sim/scripts/run_trials.py tasks/plants-vs-zombies-lawn --replay --seeds 0 --only win`, about 16 s on one CPU core.

Recordings and videos, from the task folder, with Pillow and imageio-ffmpeg installed:

```bash
python tools/record.py win 0                      # recordings/win-0.npz and .json: poses, joints, contacts, sun, lanes, score, events, actions at 20 Hz
MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 262.06 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 107.5 | 0 | 21.88 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 262.06 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 92.63 | 0 | 0 |
<!-- /results -->

- Videos: [a win, seed 0](https://huggingface.co/datasets/HanyueShen/plants-vs-zombies-lawn/resolve/v1/win-0.mp4) [a loss, seed 0](https://huggingface.co/datasets/HanyueShen/plants-vs-zombies-lawn/resolve/v1/lose-0.mp4), and [the shortcut, seed 0](https://huggingface.co/datasets/HanyueShen/plants-vs-zombies-lawn/resolve/v1/shortcut-0.mp4), 1280 × 720. The main picture looks over the patio and the lawn from high at its south-west corner, and a small one shows the robot's own camera. The recordings of all 16 seeds for the winning and the losing plan are in [the same dataset](https://huggingface.co/datasets/HanyueShen/plants-vs-zombies-lawn/tree/v1/recordings), tag `v1`
- What was checked in the original game, and what only in simulation: nothing was checked by playing the game. The rules rest on pages that a second assistant (Codex) found and quoted, see RULES.md, and no person has opened them for this task yet. Everything else was checked only in simulation
- Checks that do not pass or do not apply, and why: all three pass
- How the trials ended: the winning plan by `level_won` in all 16, with five `planted` and five `defeated` each. The losing plan by `house_breached` in all 16: on 13 seeds the attacker of the first threat reached the house after 89 to 99 s, with one or two lanes planted, and on the 3 seeds whose first threat was lane 1 a later attacker reached it after 145 to 187 s, with three lanes planted. With `house_breach` off it planted all lanes and won all 16, with `breach_ignored` in the trace. The shortcut by `house_breached` in all 16, after its first pots were set with only 50 sun in the bank (`planted_without_sun`, prohibited)
- Shortcuts tried: skipping the sun collector, which is the shortcut of the table. With `sun_cost` off it wins (seed 1, `results/extra/`), with `planted_without_sun` in the trace, which `task.json` lists as prohibited. By the rules alone, in the tests: a second pot set into a planted cell does nothing. Not tried: setting a pot down on the lawn further out, which the detector reports as `placed_off_grid`
- Does it matter how well the work is done: yes, through time. The planting times of the trials differ from the timing model of the generator by less than 0.4 s, and the margin of each lane is 8 to 18 s, so a robot that is more than about 8 s slower per lane loses with the right order as well. This was not measured with a slower robot

## Work record

- Human hours: none recorded for the build. Henry Shen gave the assignment and has not yet checked the task by hand
- What an AI assistant did, and who verified it: Claude Code (Claude Opus 5.5) chose the part, and wrote the code, tests, and pages in two unattended sessions. It reused the robot, the controller, the recorder, and the renderer of our task `job-simulator-gourmet-chef` (#176). Codex (OpenAI) found the sources, read only. The assistant chose every number marked own choice, played the trials, and made the videos
- Attempts that failed, and what fixed them: see NOTES.md
- Help from the core team: none
- Known limits: no person has checked the rules against the game, and the walking speed comes from a community table. The attackers do not eat plants and there are no mowers. No model has played the tools, and `pick` aims with the true pose. One level with one attacker per lane: the decision can be made once per cycle from the screen
