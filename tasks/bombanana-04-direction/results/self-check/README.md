# Supplementary measurements · Level 4

These files accompany the [seven-item draft self-check](../self-check.md). They describe the submitted simulator code. The registered tables in the four task folders are authoritative. Supplemental runs do not change the official seeds or conditions.

## Can two robots bypass the reader?

The original chart stays fixed across formal seeds. A two-role [diagnostic policy](bypass.py) memorizes it from [a previous reader frame](observations/C.png) and relays lamp colors over an agreed code. The two roles cleared all 16 fixed-page cases without C and none of the same cases on new pages. The intact team cleared all 16 on the new pages. The extra test uses physical seeds 1–16 and the matching page indices. It measures this particular shortcut. No communication receipt is a scoring prerequisite.

- [Paired memory results](interventions/memory_pair.csv) · [Reference with changed page](observations/fresh-handout.csv)
- [No digit report](interventions/no_point.csv) · [No cap color](interventions/no_color.csv) · [Occluded chart](interventions/no_card.csv) · [Masked gesture](interventions/no_gesture.csv). Each cleared 0/16. Blocking digit reports lets all 16 still complete four color settings.
- [Mirrored view without read-back](interventions/reversed_axes.csv) clears 1/16, the only seed without horizontal directions. [With read-back](interventions/mirrored_repair.csv) it clears 16/16. The baseline without mirroring or read-back clears [16/16](interventions/direct.csv). Confirmation costs time.
- A separate test changes one input before the simulator is constructed, then restores the generator before policy execution. The test selects valid inputs with distinct answers deliberately. All 48 alternatives result in the intended change to the first physical direction. [Numeral](observations/paired-A.csv) · [Lamp](observations/paired-B.csv) · [Chart](observations/paired-C.csv) · [Method](one_input.py). The policies never receive the branch label.

## What feedback changes

The motor replay reads the robot command channels only, excluding the six display servos. The lower-level actuators are active in every condition. Results on seeds 0–15 are 64/64 on the same mount, 2/64 after refitting A, and 64/64 after rerunning the reference controller on that refitted mount. A command sequence that ends early holds its last references until the usual terminal event. This compares the full feedback stack. It does not isolate a single sensor.

| Group | Repeated references on both mounts | Closed-loop after refitting | Pressure audit |
|---|---|---|---|
| Panda | [CSV](observations/panda-tapes.csv) | [CSV](observations/panda-refit.csv) | [CSV](observations/bombanana-04-direction-pressure.csv) |
| UR5e | [CSV](observations/ur5e-tapes.csv) | [CSV](observations/ur5e-refit.csv) | [CSV](observations/bombanana-04-direction-ur5e-pressure.csv) |
| xArm7 | [CSV](observations/xarm7-tapes.csv) | [CSV](observations/xarm7-refit.csv) | [CSV](observations/bombanana-04-direction-xarm7-pressure.csv) |
| Mixed | [CSV](observations/mixed-tapes.csv) | [CSV](observations/mixed-refit.csv) | [CSV](observations/bombanana-04-direction-mixed-pressure.csv) |

The mixed team's nominal stroke clears [3/16](observations/mixed-nominal_stroke.csv). Fixed deeper travel, progress feedback alone and force plus progress all clear 16/16. The means of the measured peak force per trial are [6.639 N](observations/mixed-deep_stroke.csv), [3.594 N](observations/mixed-score_only.csv) and [3.334 N](observations/mixed-win.csv). Pressure feedback reduces the mean peak and increases the mean force integral compared with progress alone. No inference about physical hardware or safety is intended.

Stretch changes viewing position. At the first signal, a [wheel-only policy](observations/wheels_only.csv) without head rotation and a [head-only policy](observations/head_only.csv) without further wheel travel each clear 0/16. In these trials the two disturbances expire naturally. With both motions the matched [no-repair policy](interventions/no_repair.csv) clears 16/16, averaging 121.41 s, faster than the full reference's 124.07 s. Batting a ball is optional. Neither reduced controller was reoptimized.

## Reproduction

Use a separate writable clone with the task environment installed. Commands below assume the repository root, a compatible headless graphics context for camera tests and unpacked state files in each task's `recordings/`. Unpack the four [versioned archives](https://github.com/2019wakeup/Game2Sim/releases/tag/field-relay-04-evidence-v1) in a temporary directory and copy only the `tasks/<id>/recordings/` directories to their matching task folders. Avoid overwriting local trials. The [index](recordings.csv) gives individual SHA-256 values. The archives include the same file-level checksums. [Asset checksums](SHA256SUMS) are separate.

```sh
T=tasks/bombanana-04-direction-mixed
R=tasks/bombanana-04-direction/results/self-check
python -B "$R/recording_audit.py" "$T" --summary
python -B "$R/probe_audit.py" "$T"
python -B "$R/sensors.py" "$T" --seeds 0
python -B "$R/action_replay.py" "$T" --seeds 0 --out /tmp/relay-replay.csv
python -B "$R/conditions.py" "$T" --again --modes refit nominal_stroke deep_stroke score_only no_registration no_touch
python -B "$R/interventions.py" --again
python -B "$R/rekey.py" "$T" --seeds 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 --output "$R/observations/fresh-handout.csv"
python -B "$R/bypass.py" --again
for role in A B C; do python -B "$R/one_input.py" --role "$role" --again; done
python -B "$R/viewpoint.py" head_only
python -B "$R/viewpoint.py" wheels_only
```

The saved integrity summaries include the initial, more extensive recording audit with 88 records per team, including the failure, rule-off and permission controls. Recreate the additional files with the README replay and positive-control commands before using `recording_audit.py --require-all`. The original calibration grid describes a nominal jig. It is not a hardware accuracy estimate.
