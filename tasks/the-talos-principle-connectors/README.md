# TODO name of the game: TODO title

TODO: one paragraph. What the robot does, what makes it hard, and what a high score means.

## Task

- Task ID: `the-talos-principle-connectors`
- Proposal: TODO link to the issue
- Authors, three at most, and what each one did: TODO
- Others who helped: TODO
- Ability: TODO one of the seven abilities, or Basic manipulation
- Decision being tested: TODO one sentence
- Changes to the rules of the game: TODO, or see [RULES.md](RULES.md)

## Environment

- Simulator and version, hardware, dependencies: TODO
- Robot: TODO wheeled or humanoid base, TODO gripper or dexterous, 1 in total. TODO model, and the reason if it differs from the catalog
- What the policy sees: TODO
- What the policy controls: TODO, with units and rate
- Start and seeds: TODO what a seed changes, and which seeds are for building, training, and testing
- Your own policy: TODO how somebody connects another policy or an agent, what it gets in each step, and what it returns. `run_trials.py tasks/the-talos-principle-connectors --try <its name>` plays a function of `policies/plans.py` and leaves the table alone
- What is simplified: TODO everything the simulation leaves out or makes easier

## Run it

```bash
TODO install
python skills/game2sim/scripts/run_trials.py tasks/the-talos-principle-connectors --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/the-talos-principle-connectors --replay
python skills/game2sim/scripts/check_task.py tasks/the-talos-principle-connectors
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
