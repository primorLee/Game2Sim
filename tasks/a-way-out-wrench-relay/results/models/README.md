# Independent controller attempts

Each plan uses the public action calls. The two players saw only reset images, locations, rules and the robot API in separate folders. They received outcome and physical observations between rounds. They had no reference controller, test cases, source or previous traces. This measures scripted planning with metric layout information, not image-only control or fine-tuning.

Use a disposable checkout. Copy a script into the corresponding robot folder as `policies/plans.py`, then run `python skills/game2sim/scripts/run_trials.py tasks/<folder> --try attempt --seeds 0`. The experiment renamed only the entry point to identify the model and round in its NPZ. Do not use this temporary checkout to regenerate the reference results.

Model 1 was GPT-6.3 Astra. Model 2 was GPT-6.2 Sol. Every mark below is one raw point. The header gives the order of the **individual binary marks**, with spaces between digits. The last column names the stopping condition. If inverse kinematics failed, the runner scored zero and the partial trace is not counted as a valid trial.

Mark order: `bin_clear sender_lift presented shared_grip receiver_carry first_clear bars_grip return_carry second_clear cell_grip cell_carry delivered`.

| Model | Round | Robot | Marks | Raw | Outcome |
|---|---|---|---|---|---|
| 1 | [1](model_1_round_1.py) | Franka Emika Panda | `1 1 0 0 0 0 0 0 0 0 0 0` | 2 | vent obstructed |
| 1 | [1](model_1_round_1.py) | KUKA LBR iiwa 14 | `1 1 0 0 0 0 0 0 0 0 0 0` | 2 | vent obstructed |
| 1 | [1](model_1_round_1.py) | Kinova Gen3 | `1 1 0 0 0 0 0 0 0 0 0 0` | 2 | vent obstructed |
| 1 | [2](model_1_round_2.py) | Franka Emika Panda | `1 1 1 1 1 0 0 0 0 0 0 0` | 5 | plan ended without delivery |
| 1 | [2](model_1_round_2.py) | KUKA LBR iiwa 14 | `1 1 1 1 1 0 0 0 0 0 0 0` | 5 | plan ended without delivery |
| 1 | [2](model_1_round_2.py) | Kinova Gen3 | `1 1 1 1 1 0 0 0 0 0 0 0` | 5 | plan ended without delivery |
| 1 | [3](model_1_round_3.py) | Franka Emika Panda | `1 1 1 1 1 1 1 1 1 1 1 1` | 12 | wrench hidden behind the cistern |
| 1 | [3](model_1_round_3.py) | KUKA LBR iiwa 14 | `1 1 1 1 1 1 1 1 1 1 1 1` | 12 | wrench hidden behind the cistern |
| 1 | [3](model_1_round_3.py) | Kinova Gen3 | `1 1 1 1 1 1 1 1 1 1 1 1` | 12 | wrench hidden behind the cistern |
| 2 | [1](model_2_round_1.py) | Franka Emika Panda | `1 1 0 0 0 0 0 0 0 0 0 0` | 2 | plan ended without delivery |
| 2 | [1](model_2_round_1.py) | KUKA LBR iiwa 14 | `0 0 0 0 0 0 0 0 0 0 0 0` | 0 | Pose outside workspace (runner error) |
| 2 | [1](model_2_round_1.py) | Kinova Gen3 | `1 1 0 0 0 0 0 0 0 0 0 0` | 2 | plan ended without delivery |
| 2 | [2](model_2_round_2.py) | Franka Emika Panda | `1 1 0 0 0 0 0 0 0 0 0 0` | 2 | plan ended without delivery |
| 2 | [2](model_2_round_2.py) | KUKA LBR iiwa 14 | `1 1 0 0 0 0 0 0 0 0 0 0` | 2 | plan ended without delivery |
| 2 | [2](model_2_round_2.py) | Kinova Gen3 | `1 1 0 0 0 0 0 0 0 0 0 0` | 2 | plan ended without delivery |
| 2 | [3](model_2_round_3.py) | Franka Emika Panda | `0 0 0 0 0 0 0 0 0 0 0 0` | 0 | Pose outside workspace (runner error) |
| 2 | [3](model_2_round_3.py) | KUKA LBR iiwa 14 | `1 1 0 0 0 0 0 0 0 0 0 0` | 2 | vent obstructed |
| 2 | [3](model_2_round_3.py) | Kinova Gen3 | `1 1 1 1 1 0 0 0 0 0 0 0` | 5 | plan ended without delivery |
| 2 | [4](model_2_round_4.py) | Franka Emika Panda | `1 1 1 1 1 0 0 0 0 0 0 0` | 5 | wrench fell off bench |
| 2 | [4](model_2_round_4.py) | KUKA LBR iiwa 14 | `1 1 0 0 0 0 0 0 0 0 0 0` | 2 | vent obstructed |
| 2 | [4](model_2_round_4.py) | Kinova Gen3 | `1 1 1 1 1 0 0 0 0 0 0 0` | 5 | wrench fell off bench |

## Feedback between rounds

Model 1 encountered the blocked grille in round 1. After correcting its handle motion it lost the wrench beside the cart in round 2. It fixed its transit path in round 3. Model 2 initially hit the bars. Round 3 reached the first handoff with Gen3, then lost the wrench on the rail. The last revision still lost it during transfer. Two inverse-kinematics errors are included above.

[Model 1 video](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/wrench-relay/players/model-1-panda-r3.mp4) · [NPZ](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/wrench-relay/players/model-1-panda-r3.npz) · [Model 2 video](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/wrench-relay/players/model-2-gen3-r3.mp4) · [NPZ](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/wrench-relay/players/model-2-gen3-r3.npz)
