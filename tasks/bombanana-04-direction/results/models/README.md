# Independent model trials · Level 4

Two models played all four robot configurations through Python code they wrote. Each program receives current measurements and chooses messages, physical actions and timing. Only the model generates the decision program. A human or the benchmark author did not supply its winning instructions. Inference was at program generation time. A separate model call did not run at each camera exposure.

| Model | Program | Best complete trial | Full state |
|---|---|---|---|
| GPT-6.3-Astra | [Revision 1](scripts/astra-r1.py) | [xArm7 · seed 0 · 106.26 s](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v2/astra.mp4) | [NPZ](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v2/astra.npz) |
| GPT-5.6-Luna | [Revision 7](scripts/luna-r7.py) | [xArm7 · seed 0 · 94.92 s](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v2/luna.mp4) | [NPZ](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v2/luna.npz) |

Both final programs achieved 8/8 on all eight runs with zero strikes. The selection rule for each final program was completion, then number of scored goals, fewest strikes, then elapsed time. Each selected file contains 100 Hz robot references, 20 Hz states with a terminal sample, exact camera exposure states, pressure samples, contacts and scored events.

## Final paired runs

For each configuration, seeds 0 and 2 place the control bank on different inserts and change the slot colors and the numeric and lamp clues. These are two known physical tests, not a generalization claim. The original page remains fixed. [Trial table with eight separate goal columns](trials.csv) · [per-action evidence](outcomes) · [submission hashes](provenance.json).

| Team | Seed | Astra points | Seconds | Luna points | Seconds |
|---|---:|---:|---:|---:|---:|
| panda | 0 | [8/8](outcomes/astra-r1-panda-0.json) | 111.07 | [8/8](outcomes/luna-r7-panda-0.json) | 104.06 |
| panda | 2 | [8/8](outcomes/astra-r1-panda-2.json) | 112.10 | [8/8](outcomes/luna-r7-panda-2.json) | 103.89 |
| ur5e | 0 | [8/8](outcomes/astra-r1-ur5e-0.json) | 110.52 | [8/8](outcomes/luna-r7-ur5e-0.json) | 103.25 |
| ur5e | 2 | [8/8](outcomes/astra-r1-ur5e-2.json) | 111.11 | [8/8](outcomes/luna-r7-ur5e-2.json) | 103.27 |
| xarm7 | 0 | [8/8](outcomes/astra-r1-xarm7-0.json) | 106.26 | [8/8](outcomes/luna-r7-xarm7-0.json) | 94.92 |
| xarm7 | 2 | [8/8](outcomes/astra-r1-xarm7-2.json) | 106.72 | [8/8](outcomes/luna-r7-xarm7-2.json) | 95.08 |
| mixed | 0 | [8/8](outcomes/astra-r1-mixed-0.json) | 116.04 | [8/8](outcomes/luna-r7-mixed-0.json) | 122.47 |
| mixed | 2 | [8/8](outcomes/astra-r1-mixed-2.json) | 116.34 | [8/8](outcomes/luna-r7-mixed-2.json) | 122.30 |

## What the players received

Each model invocation ran in a new empty directory containing only the [player card](brief/PLAYER.md), three commissioning exposures ([A](brief/A.png), [B](brief/B.png), [C](brief/C.png)) and, for revisions, its own earlier source and feedback. The examples came from a separate calibration setup, physical key 73 and handout key 71, before the last hull refinement. The player images are unrelated to the live trial answers. The models had no shell or web tools and did not receive the repository, evaluation table, demonstration trajectories, test files or other model's solution. The only substitution in the player card was the function name. The CLI used the account's ChatGPT subscription. Logs containing system identifiers are excluded.

The [Pad implementation](../../env/player.py) provides bounded physical skills and calibrated perception tools. It contains no planner. An operator call can register the closed lid, probe the six pins, slide one selector, press one button or queue one service motion. The observer reads colors and tracks C using the actual RGB frames. The chart tool returns the whole pixel-decoded page to C. The script must combine the two messages itself. C can signal only by motion. B forwards the value its camera recognized. Sensor tools share the underlying motor and image routines with the reference plans, but do not call the reference scheduler or decide what response to send.

This is a single policy program scheduling three roles. Information boundaries were checked by inspection and event order. The implementation is not a process-isolated sandbox or a trial of three separate language models. Each credited input was matched to an actual B sign reading, a B-to-A message and A's physical event. A's digit reports matched the recorded contact reading. Unrestricted state is for the evaluator only.

## Sensor verification

I reconstructed the [actual exposures](validation.json) at their recorded times, including intermediate renders between film frames. The [separate verifier](model_sensor_check.py) decoded 3,619 exposures and 204 wrist signals, recomputed the six-bit codes from 1,920 force samples and checked the page cell, light, message and physical event behind all 128 scoring advances. Unreadable attempts do not substitute for a successful scan. Image decoding is independent of the stored signal labels but shares the simulator's vision algorithms.

From the repository root, after downloading the two selected state files to a separate directory, run the following command with the actual paths to those two files.

```sh
python -B tasks/bombanana-04-direction/results/models/model_sensor_check.py tasks/bombanana-04-direction-xarm7 astra.npz luna.npz
```

## Iteration record

Astra's first program reads the chart once, echoes each perceived direction, and waits for the reader's acknowledgement. The initial combined-team attempts were interrupted by a loss of panel registration. The same script was retested after improving camera reacquisition. The other three teams did not require a change of strategy. The [development table](development/pilot.csv) preserves the earlier scripted measurements, with a different physical version than the final paired runs. Its traces are summarized separately in [development outcomes](development/outcomes).

Luna's first proposal was rejected during role inspection. Revision 2 was admitted to a preliminary Panda trial and failed at 10.33 s with zero advances after sending an invalid value obtained through the closed lid. Revision 3 completed the round in the mixed and xArm7 teams, but ran out of service travel at 7/8 on Panda and UR5e. Revision 4 did not use the receiving endpoint's actual values. Revision 5 cleared all three fixed configurations and failed in the mixed team at 4/8. Revision 6 attempted an invalid acknowledgement and unobserved filler commands. Rejected programs were never installed. The [feedback and inactive submissions](development/) document those decisions. Revision 7 checks the warning state again after a repair and changes when A checks the handle. It sends the observed command directly without a separate echo. This saves time in the tested trials but cannot be assumed robust to mirrored observations.

The players were given equivalent interfaces. They were allowed different numbers of revisions. These results do not compare their first-try ability, costs or general capability.

## Replay an inspected script

Check the [program](scripts/) before running. Run from the repository root with the task environment active. The command below copies only the task, inserts the submitted function into the temporary plan module and runs the original `--try` path on seeds 0 and 2. It does not touch the original policies, traces or scores. Repeat for the other program and task folders.

```sh
T=tasks/bombanana-04-direction-xarm7
R=tasks/bombanana-04-direction/results/models
P=astra-r1
OUT=$(mktemp -d)
D="$OUT/$(basename "$T")"
mkdir -p "$D/results"
cp -R "$T/env" "$T/policies" "$T/task.json" "$D/"
printf '\n' >> "$D/policies/plans.py"
cat "$R/scripts/$P.py" >> "$D/policies/plans.py"
RECORDINGS="$OUT/output" python -B skills/game2sim/scripts/run_trials.py "$D" --try "play_${P%%-*}" --seeds 0,2
```

Use `P=luna-r7` for Luna. Camera frames can vary slightly with the local graphics backend. The actor must not read truth metadata, evaluator traces or future observations.
