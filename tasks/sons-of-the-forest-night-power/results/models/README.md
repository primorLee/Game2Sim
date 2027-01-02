# Independent controller attempts

Each plan uses the public action calls. The two players saw only reset images, locations, rules and the robot API in separate folders. They received outcome and physical observations between rounds. They had no reference controller, test cases, source or previous traces. This measures scripted planning with metric layout information, not image-only control or fine-tuning.

Use a disposable checkout. Copy a script into the corresponding robot folder as `policies/plans.py`, then run `python skills/game2sim/scripts/run_trials.py tasks/<folder> --try attempt --seeds 0`. The experiment renamed only the entry point to identify the model and round in its NPZ. Do not use this temporary checkout to regenerate the reference results.

Model 1 was GPT-6.3 Astra. Model 2 was GPT-6.2 Sol. Every mark below is one raw point. The header gives the order of the **individual binary marks**, with spaces between digits. The last column names the stopping condition. If inverse kinematics failed, the runner scored zero and the partial trace is not counted as a valid trial.

Mark order: `lead battery seat1 seat2 seat3 seat4 seat5 lit rated night`.

| Model | Round | Robot | Marks | Raw | Outcome |
|---|---|---|---|---|---|
| 1 | [1](model_1_round_1.py) | Franka Emika Panda | `1 1 1 1 1 1 1 1 1 1` | 10 | five lamps stayed on after dusk |
| 1 | [1](model_1_round_1.py) | KUKA LBR iiwa 14 | `1 1 1 1 1 1 1 1 1 1` | 10 | five lamps stayed on after dusk |
| 1 | [1](model_1_round_1.py) | Kinova Gen3 | `1 1 1 1 1 1 1 1 1 1` | 10 | five lamps stayed on after dusk |
| 2 | [1](model_2_round_1.py) | Franka Emika Panda | `1 1 1 1 1 1 1 1 1 1` | 10 | five lamps stayed on after dusk |
| 2 | [1](model_2_round_1.py) | KUKA LBR iiwa 14 | `1 1 1 1 1 1 1 1 1 1` | 10 | five lamps stayed on after dusk |
| 2 | [1](model_2_round_1.py) | Kinova Gen3 | `1 1 1 1 1 1 1 1 1 1` | 10 | five lamps stayed on after dusk |

## Feedback between rounds

Both plans finished in their first attempt on all arms. Both solved the overload by disconnecting the auxiliary load before closing the switch.

[Model 1 video](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/night-power/players/model-1-panda-r1.mp4) · [NPZ](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/night-power/players/model-1-panda-r1.npz) · [Model 2 video](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/night-power/players/model-2-panda-r1.mp4) · [NPZ](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/night-power/players/model-2-panda-r1.npz)
