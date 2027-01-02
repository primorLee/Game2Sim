# Camera-conditioned policy generation

Two independent local models received [the player brief](brief.txt) and six JPEGs, in pairs called `player.jpg` and `wrist.jpg` under `panda`, `ur5e`, `iiwa` in the evidence archive. They saw the board after the first reveal on seed 100. Neither session received the reference scripts, tests, results, future dice, seed value or any discussion of the intended decision. Each model generated a Python policy. The scripts act on the exposed numbers at each decision. There is no live model call during a movement and no claim of visual-only control.

| Model | Weights | Outcome |
|---|---|---|
| [Qwen3-VL-4B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct/tree/ebb281ec70b05090aa6165b016eac8ec08e71b17) | `ebb281e` | First response completed 8 sets on both orientations on all arms. |
| [Qwen2.5-VL-3B-Instruct](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct/tree/66285546d2b821cf421d4f5eb2576359d3770cd3) | `6628554` | After feedback on a Python boundary error, response 5 completed all 8 sets on both orientations on all arms. |

Weights were verified against the named revisions. Generation used Transformers 4.57.6, PyTorch 2.7.1, BF16 and one A100 per session. The prompt used the model's chat template with six image placeholders followed by the text and up to 1,350 new tokens. Decoding was greedy except for response 4 of Qwen2.5, sampled with seed 88, temperature 0.6 and top-p 0.91. The authoring assistant reviewed code before running it. The published programs omit code fences and use standard formatting. Lint comments mark the unused observations in the original responses. Their Python syntax trees match the generated programs. Model comments describe the models' reasoning imperfectly. All legal sets have identical immediate value, and the final programs both effectively take the first matching combination in increasing size order.

## Attempts

[All physical trials](scores.csv) record the cumulative closed score after each confirmed set. Empty cells are unreached sets. The official runner assigns zero to a crash. See [the feedback](feedback.txt) for the separate rounds.

- `vl25_round1.py` skipped the subset containing every remaining tile. All three runs on 100 crashed at the last legal choice with 40 points already banked. Replies 2 and 3 repeated the same source byte for byte and were not counted as new trials.
- Response 4 started afresh with the failure observation and produced `vl25_round4.py`. It chose an extra roll while a turn was unresolved and stopped on 6 points on each arm.
- Response 5 started with the same brief and pictures, the first script and advice about inclusive enumeration. No preferred move was supplied. `vl25_round5.py` and `vl3_round1.py` each completed both seeds 100 and 105 for all three robots. These twelve successes are controlled test cases. They do not estimate performance on independent dice.

## Reproduce

From a configured task directory, the command below imports a saved policy without changing any tracked file. Pick the corresponding folder for each physical arm. The recorded runs used `run_trials.py . --try vl25 --seeds 100` or `--try vl3 --seeds 105` in temporary copies, plus the opposite seed for each final policy. Each temporary wrapper passed obs straight to player and was removed afterwards.

```bash
python - <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, str(Path('../shut-the-box-last-three/results/models').resolve()))
from env.trial import run
from vl3_round1 import player as vl3
from vl25_round5 import player as vl25
for name, player in [('vl3', vl3), ('vl25', vl25)]:
    for seed in [100, 105]:
        r = run(player, seed, archive=Path('recordings') / f'{name}-{seed}.npz')
        print(name, seed, r['benchmark_score'], r['notes'])
PY
```

Use `python render_trial.py vl3 --seed 105` in the iiwa folder or `python render_trial.py vl25 --seed 100` in the UR5e folder after this replay. Both chosen episodes tied for the highest score. The task README links their videos and full state files.
