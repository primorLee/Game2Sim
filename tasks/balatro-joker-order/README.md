# Balatro: three Jokers in the right order for the last hand of a blind

A wheeled robot with one arm plays the last hand of a blind in the back room of a card house. Eight cards, three Jokers, and one discarded card lie on a side table. Two of the Jokers add to the mult, and one multiplies it. The robot carries the Jokers to their slots and three cards of one rank to the places for playing, and pushes the play button. The score is chips times mult, and the Jokers act from left to right. With the multiplying Joker on the right, the hand beats the blind. With the same Jokers from left to right as they lay on their tray, the same hand misses it. Nothing on the table says so: the robot has to understand how the Jokers work together. A high score means the blind is beaten, a benchmark score of 100.

## Task

- Task ID: `balatro-joker-order`
- Proposal: [#195](https://github.com/primorLee/Game2Sim/issues/195)
- Authors, three at most, and what each one did: Henry Shen, who asked for the task, set its limits, and is responsible for it. AI assistants chose the game and built the task, see the work record
- Others who helped: none
- Ability: Understanding mechanisms
- Length: in every trial of the winning plan, 7 scored sub-goals (three cards score their chips, three Jokers act on the mult, and the blind is beaten) and 2 kinds of action that count: driving and pressing a button. The robot also grasps and places the three Jokers and the three cards, which the list of 2 January 2027 no longer counts
- Decision being tested: into which slots the three Jokers go, with the multiplying one to the right of the two that add, or in the order of the tray
- Changes to the rules of the game: one hand is left and cards cannot be exchanged, the round has a clock, and a card that was discarded can be reached but may not be played. See [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0, numpy 2.6.0, and Pillow 13.0.0 on Python 3.12 (`env/requirements.txt`). Trials need only a CPU, about 25 s of wall time each on one core. Videos need OpenGL through EGL, and imageio with ffmpeg
- Robot: wheeled base, gripper, 1 in total. A Franka Emika Panda arm with its two-finger hand (the model of [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie)) on a Clearpath Ridgeback, an omnidirectional base of 0.96 × 0.79 m, with the arm on a column of 0.30 m so that it works at a table of 0.90 m. Everything that belongs to the arm and its hand stands in `env/robot.py`. Three robots of different models play this level, each in a folder of its own, on the same seeds and with the same rules: [`balatro-joker-order`](../balatro-joker-order) with the Panda, [`balatro-joker-order-ur5e`](../balatro-joker-order-ur5e) with the UR5e, and [`balatro-joker-order-gen3`](../balatro-joker-order-gen3) with the Gen3. All three are arms with a gripper on the same wheeled base. What had to change for each is in its `RULES.md`
- What the policy sees: through `agent/tools.py`, the picture of a camera on a mast of the robot, of a fixed camera over the card table, or of one over the side table, and the screen of the game: the hand, the Jokers and what the text of each one says, the discarded card, what lies on the places, the blind, the clock, and the score. The screen does not say that the order matters. Our scripted plans read the true state instead, see below
- What the policy controls: through `agent/tools.py`, tools that take time in the simulation: `look`, `pick` (from `hand:1` to `hand:8`, `tray:1` to `tray:3`, `discard:1`, or a place of the card table), `place` (on `play:1` to `play:5` or `joker:1` to `joker:5`, from the left), `press_play`, `release`, and `wait` (at most 30 s). They report only the gap of the fingers. `pick` aims with the true pose of the card at that place, in place of a grasp detector on the picture. This is privileged information for the controller, and a result has to say so. Underneath, the base follows velocity commands and the arm follows joint targets at 100 Hz, physics at 500 Hz
- Start and seeds: a seed draws which Jokers there are and their order on the tray, the rank of the three equal cards, their suits, five other cards, the order of the hand, and the blind, and it shifts each card by up to 5 mm and turns it by up to 0.08 rad. It keeps only draws where the right order beats the blind and where no one to five cards of the hand beat it with the Jokers in a wrong order. Seeds 0 to 15 are the seeds of the table. Seeds 0 and 1 were also used while building. Seeds 100 to 115 are for testing the winning plan, and were first played with the final code. Nothing is trained
- Your own policy: add a function `def my_plan(task)` to `policies/plans.py`. It gets the running task (`env/trial.py`, class `Task`) and returns nothing. A policy for a model should only use `agent.tools.Tools(task)`, as `tests/test_reset.py` does. `task.skills`, `task.sim`, and `task.layout` are for scripted plans. `agent/play.py` connects a function that gets an observation (instruction, picture, screen) and returns a tool call. `run_trials.py tasks/balatro-joker-order --try <its name>` plays a function of `policies/plans.py` and leaves the table alone
- What is simplified:
  - Each card lies in a flat case of 60 × 90 × 14 mm on a small stand, so that the fingers can take it by its sides. It is a free body that only friction holds
  - The screen names the cards and the effects of the Jokers, so a model does not have to read them from the picture
  - The base slides and turns without wheels, as the Skill allows, with speed and acceleration limits of our own below those of the Ridgeback. It cannot tip, and it floats 2 mm above the floor
  - The arm has gravity compensation, as the real Panda's controller does, within the torque limits of Menagerie. The gripper of Menagerie was stiffened to squeeze with up to 70 N, the continuous force of the real hand. The finger pads have friction 2.0 and stiffer contacts, as references/physics.md asks
  - The look is a card room with a bar, bookshelves, pictures, and lamps, made by code. It is drawn only, so the trials of the table run without it

## Run it

```bash
cd tasks/balatro-joker-order
pip install -r env/requirements.txt
python env/fetch_assets.py        # the Panda of MuJoCo Menagerie, at a fixed commit, checked by SHA-256
cd ../..
python skills/game2sim/scripts/run_trials.py tasks/balatro-joker-order --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/balatro-joker-order --replay
python skills/game2sim/scripts/check_task.py tasks/balatro-joker-order
```

The fastest way to repeat one row: `python skills/game2sim/scripts/run_trials.py tasks/balatro-joker-order --replay --seeds 0 --only win`, about 25 s on one CPU core.

Recordings and videos, from the task folder, with imageio-ffmpeg installed:

```bash
python tools/record.py win 0                      # recordings/win-0.npz and .json: poses, joints, contacts, places, score, events, actions at 20 Hz
MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 179.91 | 2503.88 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 179.88 | 1501.88 | 67.38 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 179.88 | 2503.88 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 204.75 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 179.87 | 2443.88 | 100 |
<!-- /results -->

- Videos: [a win, seed 0](https://huggingface.co/datasets/HanyueShen/balatro-joker-order/resolve/v2/win-0.mp4), [a loss, seed 0](https://huggingface.co/datasets/HanyueShen/balatro-joker-order/resolve/v2/lose-0.mp4), and [the shortcut, seed 0](https://huggingface.co/datasets/HanyueShen/balatro-joker-order/resolve/v2/shortcut-0.mp4), 1280 × 720, with the Panda. The other two robots: [a win of the UR5e, seed 0](https://huggingface.co/datasets/HanyueShen/balatro-joker-order/resolve/v2/ur5e/win-0.mp4) and [a win of the Gen3, seed 0](https://huggingface.co/datasets/HanyueShen/balatro-joker-order/resolve/v2/gen3/win-0.mp4). The main picture follows the work from behind the robot, and two small ones show the player's view of the card table and the robot's own camera. The recordings of all 16 seeds for the winning and the losing plan, and of the shortcut, are in [the same dataset](https://huggingface.co/datasets/HanyueShen/balatro-joker-order/tree/v2/recordings), tag `v2`, those of the other two robots in `ur5e/recordings` and `gen3/recordings`
- What was checked in the original game, and what only in simulation: nothing was checked by playing the game. The rules rest on pages that an AI assistant (Codex) found and quoted by a web search, see RULES.md. Everything else was checked only in simulation
- Checks that do not pass or do not apply, and why: the three checks of `check_task.py` pass. The rule of CONTRIBUTING.md on length does not: the winning plan uses 2 kinds of action that count, driving and pressing a button, and not three, because grasping and placing, which make up most of the work, no longer count since 2 January 2027. Arranging the Jokers by sliding them along their rail, or turning a card face up, would add a third kind; this is not built yet
- How the trials ended: the winning plan by `blind_beaten` in 16 of 16, and on the new seeds by `blind_beaten` in 16 of 16. The losing plan by `blind_missed` in 16 of 16, with the same cards and the same three Jokers acting. With `left_to_right` off it completed 16 of 16, with the score of the winning plan. The shortcut by `played_discarded_card` in 16 of 16. No card was dropped or refused in the table
- Shortcuts tried: leaving the order of the tray and playing four of a kind with the discarded card. It ends the round. With `hand_only` off it beats the blind on all 16 seeds, with `played_discarded_card` in the trace (the traces of all 16 are in `results/extra/`, played with `extra.py` of the assistant and not with `run_trials.py`), which `task.json` lists as prohibited. By the rules alone, in the tests: a card in a Joker slot, a Joker on a place for playing, and pushing the button with nothing laid down. They are refused. Not tried: pushing cards along the table, or two cards on one place
- Does it matter how well the work is done: we played the winning plan on seeds 0 to 7 with an error in where it lays each card, in a random direction. With 6 and 10 mm it completed 8 of 8, and with 14 and 18 mm none. A card counts only within 12 mm of its place along each side of the table, and this plan does not correct a card that missed. These trials are not in the table

## Work record

- Human hours: not recorded
- What an AI assistant did, and who verified it: This is prepared with the assistance of Claude Code and Codex. Claude Code (Opus 5.6) implemented the task; Codex found rule sources and reviewed the code. The folders for the UR5e and the Gen3 were made and played by Claude Code (Opus 5.5).5).5). Henry Shen verified the task and the AI-assisted work before submission.
- Attempts that failed, and what fixed them: see NOTES.md
- Help from the core team: none
- Known limits: the rules were checked against their sources by Henry Shen before submission; they were not checked by playing the game. The multiplying Joker belongs on the right on every seed, so a policy with this fixed habit wins. Three equal cards are always in the hand and always the cards to play. The losing plan is close to the blind on some seeds and far from it on others. No model has played the tools. One level only
