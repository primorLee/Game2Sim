# Shut the Box · the last three · KUKA LBR iiwa 14 R820

## Task

Press the red key, flip open numbers that sum to the two dice and pull the bar to confirm. Close all nine for zero penalty. At **54.51 s** in the video, closing 9 or closing 4 and 5 earns the same points but leaves different chances on the next roll.

[Full win](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/iiwa/win-100.mp4) · [Panda loss](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/panda/lose-100.mp4) · [All three robots](https://github.com/Undefinedx-Zhang/Game2Sim/tree/03d384a38d93af362a3582e7709fa12a54feb653) · [State recordings](https://github.com/Undefinedx-Zhang/Game2Sim/tree/03d384a38d93af362a3582e7709fa12a54feb653/iiwa/recordings) · [Kept, changed, left out](RULES.md#kept-changed-left-out)

[![First flip in the scored round](preview.jpg)](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/iiwa/win-100.mp4)

Every controlled win has **eight scored sets** and **three kinds of physical action**. There are eight downward [key presses](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/iiwa/press.jpg), nine [hinge flips](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/iiwa/flip.jpg) and eight horizontal [bar pulls](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/iiwa/pull.jpg). Missing any one prevents the set from scoring. No grasp or placement is counted.

## Environment

MuJoCo 3.4.0, one fixed KUKA LBR iiwa 14 R820 with a Wonik Allegro right dexterous hand. The base moves back 135 mm and a rigid mount places the palm 140 mm along link 7. The pointing middle finger works the board. All 16 finger joints track one posture with gains 25 and 0.24 and a 0.65 Nm actuator limit. Arm limits of 200, 200, 100, 100, 60, 30, 30 Nm are simulation choices. This tests contact with a different hand shape. It does not demonstrate learned finger coordination. The three folders share geometry, rules, seed schedule, plans and scoring. Each contains a complete runnable task. See [measurements and failures](NOTES.md) and [sources and licenses](ASSETS.md).

- **Observations.** Pass a named function to `env.trial.run(policy, 100, images=True)`. At each decision the dictionary contains the [player RGB](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/iiwa/player.jpg) (640×360), [wrist RGB](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/iiwa/wrist.jpg) (320×240), `open`, `rack` in lane order, `total` (None to roll), `dice` (last faces), `penalty`, `score` and `seconds`. Closed score is 45 minus penalty. The scripted policies use the numbers alone. They receive no seed or future dice.
- **Actions.** Return `("press",)`, `("bank", 4, 5)` for a selection and confirmation, or `("wait",)` for one second. The arm tracks smooth IK targets via bounded actuators at 100 Hz. All selector and slider motion after reset comes from physics. Each call to `run` resets the state.
- **Rendering.** MuJoCo draws the cameras, stills and [whole scene](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/iiwa/scene.jpg). The movie uses the same scene at 1280×720 plus the wrist view and a separate score overlay. The dice are a flat electronic readout. The fixed base cannot tip. The key, bar, nine tiles, table and board have contact. The rails, button collar, table, room, fixed medallion and rules plaque have contact geometry. Inlaid marks, pips and lettering share the underlying solid. The deck is lacquered hardwood. There are no soft objects or liquids.

## Run it

Use a fresh Python 3.12 environment with Git. Run from `tasks/shut-the-box-last-three-iiwa/`. Physics works on a CPU without a display. With dependencies installed, win 100 took about 4.1 wall seconds on a Xeon Platinum 8362.

```bash
python -m pip install -r env/requirements.txt
python fetch_models.py
runner=../../skills/game2sim/scripts/run_trials.py
python "$runner" . --replay --only win --seeds 100
python "$runner" . --replay --only lose --seeds 100
python "$runner" . --replay --only lose_rule_off --seeds 100
python "$runner" . --replay --only shortcut --seeds 100
python "$runner" . --replay
python ../../skills/game2sim/scripts/check_task.py . --strict
```

To render after replay on a headless NVIDIA machine with EGL, use `MUJOCO_GL=egl python render_trial.py win --seed 100`. Output goes to `recordings/`. To let a model act, replace the body of this example and run it with an OpenGL context.

```python
from env.trial import run
from policies.plans import win

def policy(obs):
    print(obs["player"].shape, obs["wrist"].shape, obs["penalty"])
    return win(obs)

print(run(policy, 100, images=True)["notes"])
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 81.67 | 0 | 45 |
| Losing plan | `lose` | 0/16 | 0 | 67 | 9 | 36 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 79.52 | 0 | 45 |
| Shortcut | `shortcut` | 0/16 | 0 | 67.3 | 18 | 27 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 81.75 | 0 | 45 |
<!-- /results -->

The main 16 seeds control the dice totals. The 16 extra seeds vary the same family of opening orders, faces and two orientations. Only the intentional `wrong_sum` shortcut uses a prohibited action. The tested rule stops play when there is no legal move. Disabling that rule lets the losing plan skip two misses and close 9.

**Fair-dice check.** Run `python fair_rolls.py` for exact probabilities or `python fair_rolls.py --physics --workers 4` for the [64 paired continuations](results/fair-physics.csv). Keeping 4 and 5 wins 10/64 versus 9/64 for keeping 9. The opening is still controlled. With fair dice from the start this decision occurs in just 0.02985% of rounds under these policies. See the [calculation](RULES.md#independent-dice).

## Two model trials

Two local vision-language models each wrote a policy after receiving six camera pictures and the player brief. At run time the scripts use the observed numbers. Each final script closed 8/8 sets on all arms for seeds 100 and 105. Qwen2.5 needed debugging. Six earlier failed trials are included in [all scores](../shut-the-box-last-three/results/models/scores.csv). See the [scripts and feedback](../shut-the-box-last-three/results/models/README.md) and [seven checks](../shut-the-box-last-three/results/self-check.md).

[Qwen3-VL on iiwa](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/models/vl3-105.mp4) · [state](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/models/vl3-105.npz) · [Qwen2.5-VL on UR5e](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/models/vl25-100.mp4) · [state](https://raw.githubusercontent.com/Undefinedx-Zhang/Game2Sim/03d384a38d93af362a3582e7709fa12a54feb653/models/vl25-100.npz)

## Work record

[@Undefinedx-Zhang](https://github.com/Undefinedx-Zhang) selected the comparison and requested the fair-dice test. Dongjie Zhang (`~Dongjie_Zhang5`) reviewed the six videos and thirty pictures, including the revised iiwa material, and reported no issues. Human hours were not supplied. OpenAI Codex assisted with design, code, experiments, analysis, videos and documentation. The maintainer identified the missing robots, action types, video and form. No core-team implementation help is recorded.

The [test log](NOTES.md) covers the rejected prototype, controller failures and independent Python 3.12 replay. The comparison uses published rules. There are no original-game trials, live learned control, human difficulty measurements or hardware tests.
