# Independent player trials

Each model started in a fresh session. Separate player directories contained only [this brief](brief.txt) and the initial overhead, wrist and bench views on each of the three robots. The supplied centres are for this single order. The players determined the colours from pictures. The human-readable brief and the public API were the only inputs. These are model-authored scripts for one known layout. They are not learned policies or estimates of success on unseen seeds.

Both scripts operate the selector before sliding the cover. [Alpha](alpha.py), written by GPT-6.3 Astra, fills slots 2, 4, 3, 1 and checks progress before retrying a missed transfer. [Beta](beta.py), written independently by GPT-6.2 Astra, uses a fixed 1, 2, 3, 4 schedule. Each row is an actual public-tool trial. Points are grouped by slot number, irrespective of insertion order.

| Model | Round | Robot | Seed | Slot 1 | Slot 2 | Slot 3 | Slot 4 | Batch | Total | Simulated seconds |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT-6.3 Astra | 1 | R5a | 400 | 20 | 20 | 20 | 20 | 20 | 100 | 74.82 |
| GPT-6.3 Astra | 1 | Panda | 400 | 20 | 20 | 20 | 20 | 20 | 100 | 63.17 |
| GPT-6.3 Astra | 1 | PiPER | 400 | 20 | 20 | 20 | 20 | 20 | 100 | 68.93 |
| GPT-6.2 Astra | 1 | R5a | 400 | 20 | 20 | 20 | 20 | 20 | 100 | 75.09 |
| GPT-6.2 Astra | 1 | Panda | 400 | 20 | 20 | 20 | 20 | 20 | 100 | 62.19 |
| GPT-6.2 Astra | 1 | PiPER | 400 | 20 | 20 | 20 | 20 | 20 | 100 | 69.52 |

The models received the results and left their scripts unchanged. The [two selected films and recordings](https://github.com/zijianzhang30/Game2Sim/tree/7dca95c1b54ced12f2f0cbc6593eed2d4e2e97c6/models) show different arms tied at the highest score. The [per-event summary](runs.txt) lists the row count, state size, number of controls, duration, source output, slot transitions, last event and number of samples with bilateral contact. Each of the six verification replays gave byte-identical uncompressed JSONL.

Use a disposable clone with assets installed and OpenGL available. From any of the three task directories, run the following in a shell. Work on a clean copy of `policies/plans.py`. The script restores that file on exit. These functions are never imported into the reference evaluation.

```sh
(
  set -e
  test -z "$(git status --porcelain -- policies/plans.py)"
  m=../rust-manual-tea-slots/results/models
  temp=$(mktemp -d)
  cp policies/plans.py "$temp/original"
  trap 'cp "$temp/original" policies/plans.py' EXIT
  for plan in alpha beta
  do
    printf '\n\n' >> policies/plans.py
    cat "$m/$plan.py" >> policies/plans.py
    R5_RECORDINGS="$temp" python ../../skills/game2sim/scripts/run_trials.py . --try "$plan" --seeds 400
    python -c 'from pathlib import Path; from replay_movie import run; import sys; run(Path(sys.argv[1]), sys.argv[2], 400)' "$temp" "$plan"
  done
  echo "$temp"
)
```

To recover the inputs, instantiate `Bench` with `layout(400)` and the corresponding `Game`, enter `env.agent.tools(bench)` and save `observe(camera)["rgb"]` for each camera before any action. No slide, joint or score data are changed by this read.
