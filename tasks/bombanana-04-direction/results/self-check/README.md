# Measurements and data · Field Relay 04

The current revision is the articulated workcell with segmented robot collision shells. [Seven-item self-check](../self-check.md) · [two model programs, their scores and revisions](../models/README.md) · [versioned release](https://github.com/2019wakeup/Game2Sim/releases/tag/field-relay-04-evidence-v2).

## What can be checked

| Question | Evidence |
|---|---|
| What is visible and what can collide? | [Geometry inventory](objects/geoms.csv), [convex pieces](objects/recipe.md), [exterior scans](objects/shape.md), [665 outlier tests](objects/contact-rays.csv). |
| Do the loose objects have weight, and can the soft ones deflect? | [Estimated and compiled masses](objects/evidence.md), [weight calculations](objects/mass.log), [opposed loads and drops](objects/soft.log). |
| Do the keys have enough travel, and do bodies move only through physics? | [Load and complete command-replay log](objects/check.log), [measurement program](objects/objects.py). |
| Can a routine receive points for a missed or duplicated input? | [Adverse strategies](score_plans.py), [100 Hz probes](tick_probe.py), [event evidence](tick.jsonl), [processed measurements](measurements.json). |
| Which inputs registered and what appeared on screen? | [Per-win counters](score-events.csv), [complete trial summaries](trial-summary.json), [video checks](media-checks.json). |
| How do I verify a file? | [Recording index](recordings.csv) · [SHA-256 checksums](SHA256SUMS). |

The official task tables are one directory per team, at [Panda](../trials.csv), [UR5e](../../../bombanana-04-direction-ur5e/results/trials.csv), [xArm7](../../../bombanana-04-direction-xarm7/results/trials.csv) and [mixed](../../../bombanana-04-direction-mixed/results/trials.csv). The wrapper for independent model play uses only a disposable copy of the policies. The model scores are deliberately separate.

## Replay a downloaded file

Use a compatible MuJoCo setup as described in the task README. From the repository root the following downloads one full trial. Use the model slug and seed shown in [the index](recordings.csv) for another one. Choose the matching renderer folder for each robot. The model films use the xArm7 renderer and a model label.

```sh
T=tasks/bombanana-04-direction-xarm7
D="$T/downloads"
R=tasks/bombanana-04-direction/results/self-check
U=https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v2
mkdir -p "$D"
curl -fL "$U/astra.npz" -o "$D/astra.npz"
curl -fL "$U/astra.mp4" -o "$D/astra.mp4"
python -B "$R/objects/verify_player.py" "$D/astra.npz" "$D/astra.mp4" --task "$T" --plan-label GPT-6.3-Astra
```

Use `numpy.load(path, allow_pickle=False)`. The 100 Hz `motor_commands` array excludes the six actuators that belong to the puzzle. `encoder_before` precedes each command. `tactile` contains the measurement after it. `t` samples 20 Hz body states and the terminal time. The `capture_*` arrays have their own camera exposure times. `events` is the full ordered JSON event list. The full files contain answers in evaluator metadata and must never be read by a competing policy.

## Recheck the reference

Run each task's `--replay` command and the permission control in a writable copy, with `RECORDINGS` unset. Once the full archive is rebuilt, these commands check the local trajectories. The released records alone cover winning seeds and best model trials. They do not include all failures and control recordings.

```sh
T=tasks/bombanana-04-direction-mixed
R=tasks/bombanana-04-direction/results/self-check
python -B "$R/recording_audit.py" "$T" --require-all --summary
python -B "$R/probe_audit.py" "$T"
python -B "$R/action_replay.py" "$T" --seeds 0 --out "$T/recordings/tape-check.csv"
python -B "$R/sensors.py" "$T" --seeds 0
```

Film verification decodes each frame using FFmpeg. It checks the chosen viewpoint label, timing, HUD, score, fault marks, plan, seed and the relay camera against the inset. The final status overlay covers the center. The optical comparison excludes those final 2.2 s. This automated check is separate from a human viewing.

## Prior studies

The [old review splits](prior/README.md) document how we discovered failure modes during development. In particular, the two-agent controller could memorize the fixed chart. On 16 fixed-page trials it cleared 16/16. With different printed charts it cleared 0/16. This remains a limitation of the task design. The original fixed reference remains the formal condition. The [memory policy](bypass.py) reads its training image from `observations/C.png`. The [interventions](interventions.py), [rekey](rekey.py), [contact comparisons](conditions.py), [single-input](one_input.py) and [viewpoint](viewpoint.py) scripts remain available for repeating the supplementary experiments. Recompute in a separate writable copy before using new figures. Do not combine the historical CSVs with the current trial table.
