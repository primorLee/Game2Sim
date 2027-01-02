# Papers, Please: one shift at the inspection booth

A wheeled robot with one arm works one shift as a border inspector. Six entrants in a row slide a passport into the inbound tray of the booth window. First the robot pulls out the stamp bar, on which both stamps stand, from under its hood. For each entrant, it takes the passport, lays it on the inspection pad, reads it, fetches the approve or the deny rubber stamp from the bar, presses it on the passport, puts the stamp back, and hands the passport back through the return tray. The bulletin of the day bans one nationality, and a passport that expired before the date on the booth calendar has to be denied. A wrong decision is a citation; the third one costs credits and ends the shift. What makes it hard: a thin passport and two stamps handled on a flat desk, six times within the shift clock, and a decision that needs two dates compared. A robot that checks only the nationality approves three expired passports and fails. A high score means every entrant processed correctly: 30 credits, a benchmark score of 100.

## Task

- Task ID: `papers-please-checkpoint`
- Proposal: [#179](https://github.com/primorLee/Game2Sim/issues/179)
- Authors, three at most, and what each one did: Henry Shen, who asked for the task, set its limits, and is responsible for it. An AI assistant chose the game and built the task, see the work record
- Others who helped: none
- Ability: Understanding mechanisms
- Length: in every trial of the winning plan, 6 scored sub-goals (each entrant processed correctly, which the game pays with 5 credits) and 3 kinds of action: driving along the desk, pulling open the stamp bar (once, at the start of the shift), and pressing a stamp on the passport. The robot also hands each passport back through the return tray, which we count as handing over, but it is done by laying the passport into the tray, so a reviewer may see it as placing. The three do not rest on it. Taking the passport, laying it on the pad, fetching the stamp, and putting it back are simple grasping and placing and do not count
- Decision being tested: whether the robot compares the expiry date of each passport with the calendar date, or checks only the banned nationality of the bulletin
- Changes to the rules of the game: one document (the passport), one rule of the day (a banned nationality) besides expiry, two rubber stamps that stand on a bar, which the robot pulls out once and then takes the stamps from, in place of the two stamps that are built into the bar of the game, the shift ends at the first citation that costs credits, and the wages of the shift have to cover the day's costs of 30 credits (rent, food, heat), or the shift fails. See [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and numpy 2.6.0 on Python 3.12 (`env/requirements.txt`). Trials need only a CPU, one to two minutes of wall time each on one core. Videos need OpenGL through EGL, and Pillow and imageio with ffmpeg
- Robot: wheeled base, gripper, 1 in total. A Franka Emika Panda arm with its two-finger hand (the model of [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie)) on a Clearpath Ridgeback, an omnidirectional base of 0.96 × 0.79 m, on a column of 0.30 m, 0.15 m ahead of the middle of the base. Everything that belongs to the arm and its hand stands in `env/robot.py`
- The other robots that play this level: a Universal Robots UR5e with a Robotiq 2F-85 gripper, in [`papers-please-checkpoint-ur5e`](../papers-please-checkpoint-ur5e) and a Kinova Gen3 with 7 joints and a Robotiq 2F-85, in [`papers-please-checkpoint-gen3`](../papers-please-checkpoint-gen3). All three stand on the same base, in the same scene, with the same rules, seeds, plans, and skills. Three models, one type: each is an arm with a two-finger gripper on a wheeled base. The three folders differ only in `env/robot.py`, `env/assets.json`, `task.json`, and the pages
- What the policy sees: through `agent/tools.py`, the picture of the robot's own camera on a mast at the back of its base (`robot_head`), of the player's camera over the left shoulder of the robot, inside the booth, or of a camera over the desk (720 x 1280), and the numbers of the booth: the calendar date, the bulletin (the banned nationality, expired passports denied), the shift clock, credits, citations, and how many entrants were processed. `read_passport()` gives the data page of the passport on the pad, as a player reads it. Our scripted plans read the true poses instead, see below
- Renderer: the renderer of MuJoCo 4.2.0 (OpenGL through EGL) draws everything, live while a trial runs: the pictures of `look` for a model, the pictures in the proposal, and the videos. `tools/render.py` plays a recording back through the same renderer, with the textures of the scene. Nothing is rendered again in another program
- What the policy controls: through `agent/tools.py`, tools that take time in the simulation: `look`, `read_passport`, `go` (inbound, pad, approve_stamp, stamp_bar, deny_stamp, return), `pull_bar`, `pick`, `place`, `press_stamp`, `release`, and `wait` (at most 30 s). They report only the gap of the fingers. `pick` and `pull_bar` aim with the true pose of the thing at that place, in place of a grasp detector on the picture. This is privileged information for the controller, and a result has to say so. Underneath, the base follows velocity commands and the arm follows joint targets at 100 Hz, physics at 500 Hz
- Start and seeds: a seed draws the calendar date (a day of 1988), the banned nationality (one of four invented countries), and six entrants with invented names: three with expired passports, one or two of the banned country, the rest valid, in a mixed order. Expiry dates lie from 1 to 400 days before or 1 to 1500 days after the date, some only days away. Each passport lands in the inbound tray shifted by up to 15 mm and turned by up to 0.15 rad, and each stamp stands shifted by up to 8 mm. Seeds 0 to 15 are the seeds of the table and were also used while building. Seeds 100 to 115 are for testing the winning plan; they were first played with three robots, after the building. Nothing is trained
- Your own policy: add a function `def my_plan(task)` to `policies/plans.py`. It gets the running task (`env/trial.py`, class `Task`) and returns nothing. A policy for a model should only use `agent.tools.Tools(task)`. `task.skills`, `task.sim`, and `task.layout`, which holds the true data of every entrant, are for scripted plans. `agent/play.py` connects a function that gets an observation and returns a tool call. `run_trials.py tasks/papers-please-checkpoint --try <its name>` plays a function of `policies/plans.py` and leaves the table alone
- What is simplified:
  - The passport is a booklet of 100 x 70 x 10 mm that bends: five strips with sprung hinges between them. A real one is 125 x 88 mm and 3 to 5 mm thick. It is smaller because the hand opens 80 mm, and thicker so that two fingers can take it off a flat desk. It lies folded open at its data page, and the pages do not turn. The page is read through `read_passport()` or seen on its texture in the videos
  - A passport appears in the inbound tray when its entrant comes, and leaves the scene once it lies still in the return tray. The entrants stand in a queue outside the window and walk on when their passport comes back. They are stiff bodies of 75 kg on two slides, moved by motors of limited force. They do not hold the passport, and their clothes are stiff
  - A stamp counts when the hand holds it upright and presses its face with 5 N or more on the passport, which lies on the pad. Then a mark appears on the page, for every camera. No ink is computed
  - The base slides without wheels, with speed and acceleration limits of our own below those of the Ridgeback. It cannot tip
  - The arm has gravity compensation, as the real Panda's controller does, within the torque limits of Menagerie. The gripper of Menagerie was stiffened to squeeze with up to 70 N, the continuous force of the real hand. The finger pads have friction 2.0 and stiffer contacts
  - The booth with its window, desk, trays, hood, calendar, lamp, shelf, and filing cabinet, and the road outside, have contact everywhere. The rulebook is loose. The binders on the shelf are fixed. The trials of the table run with plain colors, and the pictures for a model and the videos with textures made by code. The shapes are the same

## Run it

```bash
cd tasks/papers-please-checkpoint
pip install -r env/requirements.txt
python env/fetch_assets.py        # the robot of env/robot.py from MuJoCo Menagerie, at a fixed commit, checked by SHA-256
cd ../..
python skills/game2sim/scripts/run_trials.py tasks/papers-please-checkpoint --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/papers-please-checkpoint --replay
python skills/game2sim/scripts/check_task.py tasks/papers-please-checkpoint
```

The fastest way to repeat one row: `python skills/game2sim/scripts/run_trials.py tasks/papers-please-checkpoint --replay --seeds 0 --only win`.

Recordings and videos, from the task folder, with Pillow and imageio-ffmpeg installed:

```bash
python tools/record.py win 0                      # recordings/win-0.npz and .json: poses, joints, contacts, stamps, credits, citations, events, actions at 20 Hz
MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 335.96 | 30 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 288.54 | 6.25 | 37.5 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 329.48 | 30 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 230.88 | -5 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 335.79 | 30 | 100 |
<!-- /results -->

- Videos: [a win, seed 0](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/win-0.mp4), [a loss, seed 0](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/lose-0.mp4), and [the shortcut, seed 0](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/shortcut-0.mp4), 1280 × 720. The main picture follows the work from behind the robot, a small one shows the robot's own camera, and another the pad from above while a passport lies on it. The recordings of all 16 seeds for the winning plan, and of seed 0 of the losing plan and the shortcut, are in [the same dataset](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/tree/v4/recordings), tag `v4`. The other robots: [a win of the UR5e](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/ur5e/win-0.mp4) and [a win of the Gen3](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/gen3/win-0.mp4), same seed, and their recordings of every seed under `ur5e/recordings` and `gen3/recordings`
- What was checked in the original game, and what only in simulation: nothing was checked by playing the game. The rules rest on pages that a second assistant (Codex) found and quoted, see RULES.md, and Henry Shen has checked them before submission. Everything else was checked only in simulation
- Checks that do not pass or do not apply, and why: the three checks of `check_task.py` pass. Item 4 of the self-check has one reservation, the size of the passport, see [results/self-check.md](../papers-please-checkpoint/results/self-check.md)
- How the trials ended: the winning plan by `shift_complete` in all 16, with six entrants processed correctly and no citation. The losing plan by `shift_failed` in all 16, at the third citation, after approving expired passports. With `expired_denied` off it completed all 16. The shortcut by `shift_failed` in all 16: every passport with both stamps is a citation
- Shortcuts tried: denying every entrant, and denying only expired passports while ignoring the bulletin. Each seed has only one or two valid entrants (or banned ones), so either plan collects only one or two citations, which are warnings. Before 2 January 2027 both completed the shift; an independent review found this. Since then the wages have to cover the day's costs of 30 credits (`day_costs`), as rent, food, and heat do at the end of a day in the game, and both end by `costs_not_covered` on all 16 seeds of `tests/test_rules.py`, played by the rules alone; with `day_costs` off both complete. Also pressing both stamps on every passport, so that one is always right. With `one_stamp` on it is a citation; with it off the trace reports `stamped_both`, which `task.json` lists as prohibited. We played it with `one_stamp` off on seed 0 (`run_trials.py --try shortcut --off one_stamp`, not in the table): before 3 January 2027 it completed the shift with 30 credits in 446 s, with `stamped_both` six times in the trace, so only that rule stops it. Handing a passport back without a stamp is a citation too, and `unstamped_accepted` with `needs_stamp` off; this one is tested in `tests/test_rules.py` only. On 3 January 2027 twelve more ways were played in the simulator with the Panda on seed 0, such as a stamp that hovers, falls, or only touches, a passport that is pushed or carried against a stamp, and a stamp in the wrong place. None got a point without the work, see item 3 of [results/self-check.md](../papers-please-checkpoint/results/self-check.md)

## Work record

- Human hours: not recorded for the build. Henry Shen reviewed the version of 2 January 2027. The changes of 3 January wait for their look
- What an AI assistant did, and who verified it: This is prepared with the assistance of Claude Code and Codex. Claude Code (Opus 5.5) implemented the task; Codex found rule sources. Claude Code (Opus 5.5) also moved the robot into `env/robot.py`, added the folders of the UR5e and the Gen3, and ran their trials, recordings, and videos. On 3 January 2027 Claude Code (Opus 5.6, `claude-opus-5-6`) went through the self-check, rebuilt the passports, the stamp bar, the entrants, the contact shapes, and the cameras, and played everything again. Henry Shen verified the version of 2 January 2027. The changes, videos, and pictures of 3 January wait for their look.
- Attempts that failed, and what fixed them: see NOTES.md
- Help from the core team: none
- Known limits: the rules were checked against their sources by Henry Shen before submission; they were not checked by playing the game. One document and two rules of the day; the game has many more. Two models have played it, see [results/models](../papers-please-checkpoint/results/models/README.md): both completed the shift with each robot. The decision has the same shape on every seed: three expired passports, whose dates a plan has to compare. One level only. Three robot models of one type: all are arms with a two-finger gripper on the same wheeled base, none has a dexterous hand or legs.
