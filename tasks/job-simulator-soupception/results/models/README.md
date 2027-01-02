# Independent controller attempts

Each plan uses the public action calls. The two players saw only reset images, locations, rules and the robot API in separate folders. They received outcome and physical observations between rounds. They had no reference controller, test cases, source or previous traces. This measures scripted planning with metric layout information, not image-only control or fine-tuning.

Use a disposable checkout. Copy a script into the corresponding robot folder as `policies/plans.py`, then run `python skills/game2sim/scripts/run_trials.py tasks/<folder> --try attempt --seeds 0`. The experiment renamed only the entry point to identify the model and round in its NPZ. Do not use this temporary checkout to regenerate the reference results.

Model 1 was GPT-6.3 Astra. Model 2 was GPT-6.2 Sol. Every mark below is one raw point. The header gives the order of the **individual binary marks**, with spaces between digits. The last column names the stopping condition. If inverse kinematics failed, the runner scored zero and the partial trace is not counted as a valid trial.

Mark order: `initial_fill pot_tomato pot_mushroom soup_made can_removed can_staged refill pot_corn pot_soup nested_soup_made`.

| Model | Round | Robot | Marks | Raw | Outcome |
|---|---|---|---|---|---|
| 1 | [1](model_1_round_1.py) | Franka Emika Panda | `1 1 1 1 1 1 1 1 1 1` | 10 | soup made with the first can |
| 1 | [1](model_1_round_1.py) | KUKA LBR iiwa 14 | `1 1 1 1 1 1 1 1 1 1` | 10 | soup made with the first can |
| 1 | [1](model_1_round_1.py) | Kinova Gen3 | `1 1 1 1 1 1 1 1 1 1` | 10 | soup made with the first can |
| 2 | [1](model_2_round_1.py) | Franka Emika Panda | `1 0 1 1 1 1 0 1 0 0` | 6 | release blocked above target |
| 2 | [1](model_2_round_1.py) | KUKA LBR iiwa 14 | `1 1 1 1 1 1 0 1 1 0` | 8 | pot dry at handoff |
| 2 | [1](model_2_round_1.py) | Kinova Gen3 | `1 0 1 1 1 1 0 1 0 0` | 6 | release blocked above target |
| 2 | [2](model_2_round_2.py) | Franka Emika Panda | `1 0 1 0 0 0 0 0 0 0` | 2 | release blocked above target |
| 2 | [2](model_2_round_2.py) | KUKA LBR iiwa 14 | `1 1 1 1 1 1 1 1 1 1` | 10 | soup made with the first can |
| 2 | [2](model_2_round_2.py) | Kinova Gen3 | `1 0 1 0 0 0 0 0 0 0` | 2 | release blocked above target |

## Feedback between rounds

The second player saw blocked releases on Panda and Gen3 and a dry second batch on iiwa 14. Its second plan changed release heights and returned the pitcher. The iiwa 14 finished. Panda and Gen3 lost points in that revision. All reported rounds here were replayed after fixing the arrival and staging checks.

[Model 1 video](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/players/model-1-panda-r1.mp4) · [NPZ](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/players/model-1-panda-r1.npz) · [Model 2 video](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/players/model-2-iiwa14-r2.mp4) · [NPZ](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/players/model-2-iiwa14-r2.npz)
