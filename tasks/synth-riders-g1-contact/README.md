# G1 contact station

Balance on both feet, press the lit pads, and duck under a light curtain. Keep the hand that started the special sequence for its last pad. The final pad can be reached just as easily with the wrong hand.

## Task

- [Proposal 22](https://github.com/primorLee/Game2Sim/issues/22) covers this original apparatus inspired by a one-handed section of Synth Riders.
- Author [liu-ming-hua](https://github.com/liu-ming-hua) chose a humanoid embodiment and directed the contribution. See work record for AI assistance.
- Understanding mechanisms. [Rules and adaptations](RULES.md) include sources and the streak objective.

## Environment

A floating Unitree G1 uses 29 torque-limited motors, rubber hands and a 1 kHz PD servo. Feet and hands interact through MuJoCo contacts. There are no root commands, grasps or welded hands. Switches slide along one axis. The head gate measures a virtual plane. The level uses standing reaches and knee flexion. Walking and finger articulation are outside scope.

## Run it

Use Python 3.12 on a Linux CPU. From the repository root run

```bash
T=tasks/synth-riders-g1-contact
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
python "$T/env/fetch.py"
python "$S/run_trials.py" "$T" --try nothing --seeds 0
python "$S/run_trials.py" "$T" --replay --only win --seeds 0
python "$S/run_trials.py" "$T" --replay
python "$S/check_task.py" "$T" --strict
```

## Results

<!-- results -->
<!-- /results -->

## Work record

Human hours were not logged. Codex assisted with design, code, tests and documentation. [Notes](NOTES.md) list the measurements and failures. No core team implementation help. No claims about success in the original game, real robot tests or learned policies.
