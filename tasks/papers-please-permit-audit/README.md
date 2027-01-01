# Papers, Please: lift the passport and check the permit before you stamp

A fixed robot arm works one short shift at the window of a border booth. Five travellers lay a passport and an entry permit into a drawer, the passport on top. The robot reads the papers, pulls a green or a red stamp over the visa page, presses it down, and pushes the drawer back. At least two travellers have papers that are wrong only on the permit, and the passport hides the permit completely. Completing the shift shows that a policy looks for what it cannot see before it acts.

**This folder is a prototype.** It has run single rounds on a few seeds. The trials for a result table, the videos, and the check by a person are still to come.

## Task

- Task ID: `papers-please-permit-audit`
- Proposal: not posted yet
- Authors, three at most, and what each one did: @ChenYX24 is responsible for the task
- Others who helped: two AI assistants, see the work record
- Ability: understanding mechanisms, as the closest of the seven
- Decision being tested: whether the robot lifts the passport and compares the permit with it before it picks a stamp
- Changes to the rules of the game: see [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 and NumPy 2.4.6 on one CPU core. A round of the winning plan takes about 15 s and less than 70 MB of memory. Pictures also need `mujoco-studio` 4.2.0, Pillow, and Python 3.12
- Robot: fixed, gripper, 1 in total. Franka Emika Panda from MuJoCo Menagerie. It is bolted to the desk, because everything happens within its reach
- What the policy sees: a camera under the ceiling that looks straight down, and a camera at the wrist. Our own plans get the text of a paper from `World.read()`, and only while a camera sees all of it, sharp enough to read
- What the policy controls: targets for the seven joints in rad and for the gripper from 0 (closed) to 255 (open), 50 times a second
- Start and seeds: a seed changes the date, the travellers, their flaws and order, how the papers lie, and when the first drawer comes. Seeds 1 to 99 are for building, 100 to 299 for training, and 300 to 315 for testing
- Your own policy: a function in `policies/plans.py` takes the running desk, sets its motors, and yields once for each step of 20 ms. `run_trials.py tasks/papers-please-permit-audit --try <its name>` plays it
- What is simplified: papers are stiff boards. The motors of the arm do not feel its weight. Nobody is seen behind the glass. Our plans take the position of the papers, the drawer, and the stamps from the simulator, and do not read text from a picture. The props in the pictures, such as the lamp and the clock, have no contact shapes yet

## Run it

```bash
pip install -r tasks/papers-please-permit-audit/env/requirements.txt
python tasks/papers-please-permit-audit/env/get_robot.py
python skills/game2sim/scripts/run_trials.py tasks/papers-please-permit-audit --try win
```

## Results

<!-- results -->
<!-- /results -->

- Single rounds while building: see [NOTES.md](NOTES.md). They are not a result table
- Videos: not recorded yet
- What was checked in the original game, and what only in simulation: nothing was checked in the game
- Checks that do not pass or do not apply, and why: `check_task.py` cannot pass yet, because the table and the videos are missing

## Work record

- Human hours: not counted yet
- What an AI assistant did, and who verified it: Gemini wrote a first draft of the idea. Claude (Claude Opus 5.6, in Claude Code) read the sources, changed the plan, wrote the code, and ran the rounds. No person has verified it yet
- Attempts that failed, and what fixed them: see [NOTES.md](NOTES.md)
- Help from the core team: none so far
- Known limits: see "What is simplified"
