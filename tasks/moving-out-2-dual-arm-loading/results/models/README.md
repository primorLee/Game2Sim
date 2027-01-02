# Independent players

The [input archive](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v3/player-inputs.zip) reproduces the four files given to each player. [PLAYER.md](PLAYER.md) and the three reset image grids have identical hashes across both folders. Each PNG contains the four 480 × 320 views in a two-by-two grid, before a command. Both sessions were started without the parent transcript, restricted by instructions to their own folder. The sessions shared a host and used instruction-based folder isolation. A historical read-only task description was visible to both agents. After clarifying that the user had separately authorised this test, each supplied a first attempt. No solution, reference timing, source files, other agent's reply or outcomes were supplied before play.

One role used GPT-6.3 Astra and the other used GPT-6.2 Sol. Each wrote one function for all three pairs. We inspected the bodies for action-only calls, then appended one function at a time with a unique alias to a disposable copy of `policies/plans.py`. The six official `--try` runs all passed on 6101 in the first round. There were no further rounds. See [sub-goal scores](scores.csv), with 20 points per column for a delivered item. The archive uses the highest score, then the shortest simulated time, then folder order to break a tie between iiwa and Gen3.

| Player and script | Panda | iiwa 14 | Gen3 | Best trial |
|---|---:|---:|---:|---|
| [GPT-6.3 Astra](astra1.py) | 78.616 s | 78.614 s | 78.614 s | [Video](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v3/astra1.mp4) · [NPZ](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v3/astra1.npz) |
| [GPT-6.2 Sol](sol1.py) | 76.336 s | 76.334 s | 76.334 s | [Video](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v3/sol1.mp4) · [NPZ](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v3/sol1.npz) |

To repeat, start with a **disposable checkout** and install the packages and model assets for the chosen robot as in its README. In the repository root set `T` to that task path and run the block below. Repeat on each of the three folders. The files returned by the players are unchanged. Assigning an alias only names the command in the log and recording.

```sh
P=tasks/moving-out-2-dual-arm-loading
S=skills/game2sim/scripts
for name in astra1 sol1
do
    printf '\n\n' >> "$T/policies/plans.py"
    cat "$P/results/models/$name.py" >> "$T/policies/plans.py"
    printf '\n%s = play\n' "$name" >> "$T/policies/plans.py"
    python "$S/run_trials.py" "$T" --try "$name" --seeds 6101
done
```

The evaluation copy retains the unmodified plans. The two players got the same public object coordinates and used the motion tools, which solve IK and control the drives. Their scripts do not infer world state from pixels alone. These are six interface checks on a shared start. They cannot establish model ranking, generalization or performance of a trained visual policy.
