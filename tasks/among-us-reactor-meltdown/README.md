# Among Us: stay together for the tasks, split up for the reactor

Two crew robots do four ship tasks by hand, while one of two other robots is the impostor. A crew robot that is alone with the impostor is switched off, so the two stay side by side. But when the reactor alarm starts, two hand scanners have to be held at the same time, so they have to split up. They cannot talk to each other, and each one works out its part from what it sees. The score counts the four tasks and the reactor.

**This is a draft.** The places marked TODO are still open.

## Task

- Task ID: `among-us-reactor-meltdown`
- Proposal: [#188](https://github.com/primorLee/Game2Sim/issues/188)
- Authors, three at most, and what each one did: TODO
- Others who helped: TODO
- Ability: Cooperation
- Decision being tested: whether the two robots do the tasks side by side, or share out the rooms to save time
- Changes to the rules of the game: TODO, or see [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: TODO
- Robot: wheeled base, gripper, 4 in total. Hello Robot Stretch 3
- What the policy sees: TODO
- What the policy controls: TODO, with units and rate
- Start and seeds: TODO what a seed changes, and which seeds are for building, training, and testing
- Your own policy: TODO how somebody connects another policy or an agent, what it gets in each step, and what it returns. `run_trials.py tasks/among-us-reactor-meltdown --try <its name>` plays a function of `policies/plans.py` and leaves the table alone
- What is simplified: TODO everything the simulation leaves out or makes easier

## Run it

```bash
cd tasks/among-us-reactor-meltdown
pip install -r env/requirements.txt  # Python 3.12
git clone --filter=blob:none --no-checkout https://github.com/google-deepmind/mujoco_menagerie downloads/mujoco_menagerie
git -C downloads/mujoco_menagerie sparse-checkout set hello_robot_stretch_3
git -C downloads/mujoco_menagerie checkout 75baad4273c9baa79bbafd158a96098831a96b3a
cd ../..
python skills/game2sim/scripts/run_trials.py tasks/among-us-reactor-meltdown --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/among-us-reactor-meltdown --replay
python skills/game2sim/scripts/check_task.py tasks/among-us-reactor-meltdown
```

## Results

<!-- results -->
<!-- /results -->

- Videos: TODO links to one trial that wins and one that loses
- What was checked in the original game, and what only in simulation: TODO
- Checks that do not pass or do not apply, and why: TODO

## Work record

- Human hours: TODO
- What an AI assistant did, and who verified it: TODO
- Attempts that failed, and what fixed them: TODO
- Help from the core team: TODO
- Known limits: TODO
