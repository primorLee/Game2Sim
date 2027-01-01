# Job Simulator: cook one customer's order as the Gourmet Chef

A wheeled robot with one arm works a restaurant kitchen under the rules of the Gourmet Chef job of Job Simulator. The ticket of the customer names a bun, a patty, and two toppings. The robot switches the stove on, cooks the patty on the griddle, puts the items of the ticket on the tray of the pass, and rings the bell. The patty is cooked after 25 s on the hot griddle and burnt after 55 s, and fetching a single item from the pantry takes longer than that, so a robot that leaves the patty cooking while it gets the rest loses the order. A high score means the order served: 6 points of 6, a benchmark score of 100. The score of the game, `source_score`, counts orders served, 1 or 0

## Task

- Task ID: `job-simulator-gourmet-chef`
- Proposal: [#175](https://github.com/primorLee/Game2Sim/issues/175)
- Authors, three at most, and what each one did: Henry Shen, who chose the question and reviews, checks, and submits the task. See the work record for the AI assistant
- Others who helped: none
- Ability: Basic manipulation, as in the catalog. The task still has a losing plan and a tested rule, so all three checks apply
- Length: in every trial of the winning plan, 6 scored sub-goals (4 items of the ticket on the tray, the patty cooked, the order served) and 5 kinds of action: driving, grasping, placing, pressing a button, and waiting at the stove
- Decision being tested: whether the robot stays at the griddle until the patty is cooked, or leaves it cooking while it fetches the bun and the toppings
- Changes to the rules of the game: one order per round, a push button for the knobs of the stove, a flat griddle for the pans, the items side by side on a tray instead of stacked, a strict customer, and own times for cooking and burning. See [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and numpy 2.6.0 on Python 3.12 (`env/requirements.txt`). Trials need only a CPU, about 15 s of wall time each on one core. Videos need OpenGL through EGL, and Pillow and imageio with ffmpeg
- Robot: a Franka Emika Panda arm with its two-finger hand (the model of [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie)) on a Clearpath Ridgeback, an omnidirectional base of 0.96 × 0.79 m, with the arm on a column of 0.30 m so that it works at the counter height of 0.90 m. This is the catalog's wheeled base with a gripper, and the pair is sold as a mobile manipulator
- What the policy sees: through `agent/tools.py`, the picture of the head camera on a mast at the back of the base or of a fixed camera over the kitchen, and the numbers of the screen: the ticket, the waiting clock and the patience, the score, and whether the stove is on. How done the patty is, what lies on the tray, and what the hand holds, a model has to see in the pictures: the patty is pink, brown, or black. `Tools(task, privileged=True)` also lists the foods in a picture from the simulator's segmentation, a privileged track that a result has to name. Our scripted plans read the true state instead, see below
- What the policy controls: through `agent/tools.py`, tools that take time in the simulation: `look`, `go` (to one of 13 places in front of the counters), `pick` (reach, grip, and lift in front of the hand; it says only what the fingers feel, their gap, and it moves and takes time whether the food is there or not), `place_on_griddle`, `place_on_tray`, `press` (stove or bell), `release`, and `wait` (at most 30 s). No tool tells whether a grip holds or where a food lies: a model has to look. Underneath, the base follows velocity commands and the arm follows joint targets at 100 Hz, physics at 500 Hz
- Start and seeds: a seed chooses the two toppings of the ticket (6 pairs, one after another over the seeds) and mixes where the six foods lie on the six places of the pantry counter, each shifted by up to 1 cm and turned up to 0.5 rad. Seeds 0 to 15 are the seeds of the table, and they were also used while building, so they are no test of the plans. Seeds 100 to 115 were played once at the end with the winning plan, and nobody used them before. Nothing is trained, so there are no training seeds
- Your own policy: add a function `def my_plan(task)` to `policies/plans.py`. It gets the running task (`env/trial.py`, class `Task`). A policy for a model should only use `agent.tools.Tools(task)`, as `tests/test_tools.py` does. `task.skills` and the true state are for scripted plans. `agent/play.py` connects a function that gets an observation (instruction, picture, numbers) and returns a tool call. `run_trials.py tasks/job-simulator-gourmet-chef --try <its name>` plays a function of `policies/plans.py` and leaves the table alone
- What is simplified:
  - The base slides and turns without wheels, as the Skill allows, with speed and acceleration limits of our own below those of the Ridgeback. It cannot tip, and it floats 2 mm above the floor
  - The arm has gravity compensation, as the real Panda's controller does, within the torque limits of Menagerie. The gripper of Menagerie was stiffened to squeeze with up to 70 N, the continuous force of the real hand. The finger pads have friction 2.0 and stiffer contacts, as references/physics.md asks
  - Food is rigid: cylinders and boxes of 58 to 66 mm with the masses of slider-burger parts. Cooking is a counter of seconds on the hot griddle, not heat transfer. The colour of the patty in the videos follows the doneness of the rules
  - The knobs of the stove are a push button that toggles the griddle, and the bell is a push button. Both are spring-loaded caps that the closed fingers push down by 7 mm or more
  - The customer is not in the scene: it judges the tray when the bell rings
  - The look is a closed kitchen with tiled floor and walls, steel and wood counters, a fridge, a sink, shelves with jars, pots, a hood, a clock, and a dining room beyond the serving window, with textures made by code

## Run it

```bash
cd tasks/job-simulator-gourmet-chef
pip install -r env/requirements.txt
python env/fetch_assets.py        # the Panda of MuJoCo Menagerie, at a fixed commit, checked by SHA-256
cd ../..
python skills/game2sim/scripts/run_trials.py tasks/job-simulator-gourmet-chef --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/job-simulator-gourmet-chef --replay
python skills/game2sim/scripts/check_task.py tasks/job-simulator-gourmet-chef
```

The fastest way to repeat one row: `python skills/game2sim/scripts/run_trials.py tasks/job-simulator-gourmet-chef --replay --seeds 0 --only lose` takes about 8 s on one CPU core. A row of the winning plan takes about 15 s.

Recordings and videos, from the task folder, with Pillow and imageio-ffmpeg installed:

```bash
python tools/record.py win 0                      # recordings/win-0.npz and .json: poses, joints, food, buttons, contacts, score, events, actions at 20 Hz
MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 205.82 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 98.29 | 0 | 33.33 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 189.97 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 151.66 | 0 | 66.67 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 205.53 | 1 | 100 |
<!-- /results -->

- Videos: [a win, seed 0](https://huggingface.co/datasets/HanyueShen/job-simulator-gourmet-chef/resolve/v2/win-0.mp4), [a loss, seed 0](https://huggingface.co/datasets/HanyueShen/job-simulator-gourmet-chef/resolve/v2/lose-0.mp4), and [the shortcut, seed 0](https://huggingface.co/datasets/HanyueShen/job-simulator-gourmet-chef/resolve/v2/shortcut-0.mp4), 1280 × 720 with the robot's head camera in a corner and a close view of the griddle. The recordings of all 16 seeds for the winning and the losing plan are in [the same dataset](https://huggingface.co/datasets/HanyueShen/job-simulator-gourmet-chef/tree/v2/recordings), tag `v2`
- What was checked in the original game, and what only in simulation: nothing was checked by playing the game. The rules rest on a web search by a second assistant (Codex), with quotes from a walkthrough, reviews, and a talk of the developers, see RULES.md: tickets, the stove, food that burns, and serving by the bell are in the game; the times, the strict customer, and the failed order are own choices, because the game has no fail states. No person has yet opened the sources for this task. Everything else was checked only in simulation
- Checks that do not pass or do not apply, and why: all three pass
- How the trials ended: the winning plan by `order_accepted` in all 16, in 203.8 to 208.3 s of the 600 s of patience, and in all 16 new seeds. The losing plan by `patty_burnt` in all 16, at 96.5 to 100.6 s, while it was away fetching the toppings: it had put the bun on the tray in every trial, and the patty burnt exactly 30 s after it was cooked. With `food_burns` off it completed all 16, with `burn_skipped` in each trace. The shortcut by `order_rejected` ("the patty is raw") in all 16. No food was dropped or put down outside the griddle and the tray in any trial of the table
- Shortcuts tried: serving the patty raw without switching the stove on (the shortcut of the table, scores 4 of 6, rejected in all 16). With `raw_rejected` off it completes, with `served_raw` in the trace, which `task.json` lists as prohibited: trace in `results/extra/`. Not tried: pushing food over the counter instead of carrying it, pressing the bell with an empty tray, cooking the toppings

## Work record

- Human hours: none yet for the build. Henry Shen chose the part and reviews the task
- What an AI assistant did, and who verified it: Claude Code (Claude Opus 5.5) wrote the code, tests, and pages of this folder in one unattended session, reusing the robot, controller, skills, and recorder of our earlier, unsubmitted task for Left 4 Dead 2. A second Claude Code agent adapted the recorder, the renderer, and the tools for a model. Codex (OpenAI) reviewed the folder, read only. The assistant chose the numbers marked own choice, played the trials, and made the videos
- Attempts that failed, and what fixed them: see NOTES.md
- Help from the core team: none
- Known limits: no person has checked the rules against the game, and the customer is stricter than the game's, which has no fail states. No model has played the tools. The burger is not stacked. One level only
