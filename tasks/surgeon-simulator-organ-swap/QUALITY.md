# Quality and verification report — organ swap

This page records what was actually changed after the first submitted revision (`2422bc0`) and how it was checked. It separates measured counts from engineering judgement. **It does not assert a universal “100× quality” score.** A scalar multiplier is not scientifically defined for surgery-task realism or reviewer acceptance; the honest baseline → current table below is the evidence gate the project owner asked for.

## Baseline and hardened revision

| Dimension | First submitted revision (`2422bc0`) | Hardened revision | Ratio / disposition |
|---|---|---|---|
| Known rule-layer defect found in this pass | Post-terminal mutators (`lock_retractor`, `extract`, `dispose`, `seat`, `bleed`) could still mutate state after completion/timeout; a forced timeout + completion could report both flags | All three terminal states are absorbing; late calls are no-ops and append no events | 1 known defect class → 0; **not** a statistical 100× defect-rate claim because one task cannot support a percentage to that precision |
| Automated test methods collected by `unittest` | 24 | 46 (24 original + 14 adversarial rule + 8 layout-contract) | 1.92× method count; 46/46 pass, 0 failure, 0 skip with simulator dependencies installed |
| Layout scan | 160 seeds, 0 problems | 160 seeds re-audited independently, plus boundary, uniqueness and cradle checks | 160/160 clean in both; per-seed invariants are now executable tests |
| Seeded adversarial command streams | 0 | 64 streams × 60 commands = 3,840 commands with invariants checked after every command | new evidence family |
| Official trials replayed after the code change | 64 original rows | 64 fresh rows from `run_trials.py --again` | 16 win + 16 lose + 16 rule-off + 16 shortcut |
| Held-out winning seeds | 0 new seeds | seeds 200–215 | 16/16 completed, score 100, mean 71.67 simulated s |
| Determinism audit | one ad-hoc replay of seed 0 winning row, same numeric fields/trace | all 4 conditions × 2 fresh runs × all 7 result fields; canonical SHA-256 per field | every field of every condition identical |
| Physical perturbation audit | 0 published cases | 4 winning-plan cases: gravity −2%/+2%, reset offsets +0.5/−0.5 mm | 4/4 completed at 71.67 simulated s and 100 score |
| Visual presentation | 253 render geoms, 25 original rounded meshes, 5 textured material slots in `render/scene.xml` plus full official Panda visuals, 4 texture maps | unchanged in this pass | **1×**; this pass hardened evidence and rules, it did not enlarge the art set by 100× |
| Review/merge outcome | open PR, no independent review yet | open PR at the evidence-hardening commit; no acceptance claimed | human review cannot be manufactured by code or tests |
| Visual-density 100× scalar | simplified first prototype (not versioned as a clean commit) | 253 render geoms, 25 original rounded meshes, 5 textured material slots, full official Panda visuals | **not falsifiably calculable from retained history; no 100× scalar is claimed** |

## Defect found and fix

`Game` now treats `completed`, `dead`, and `timed_out` as absorbing states. The public action/event methods return `False` (or return without changing reserve/events for `bleed`) once the episode is over. This closes a robustness hole that was invisible to the published scripts because they stop stepping at the first terminal flag. The regression suite exercises each terminal state and late completion, death, timeout, scoring, and event immutability.

The physical model, controller, policies, detector thresholds, renders, videos and recorded trajectories were intentionally not retuned. The winning plan still completes 16/16 with score 100, the losing plan dies 16/16 at the second unretracted extraction, it completes 16/16 with `bleeding` off, and the shortcut records `uncontrolled_insertion` and completes 0/16. This isolates the rule hardening from the earlier calibration.

## Reproduce

From the repository root with the pinned requirements installed:

```bash
python -m unittest discover -s tasks/surgeon-simulator-organ-swap/tests -t tasks/surgeon-simulator-organ-swap -v
python skills/game2sim/scripts/scan_layouts.py tasks/surgeon-simulator-organ-swap --seeds 0-159
python skills/game2sim/scripts/run_trials.py tasks/surgeon-simulator-organ-swap --replay --only win --seeds 0
python tasks/surgeon-simulator-organ-swap/tools/quality_audit.py
python skills/game2sim/scripts/check_task.py tasks/surgeon-simulator-organ-swap
```

`results/quality/audit.json` was produced by the fourth command on the pinned dependencies. It records Python/platform/simulator versions, both raw canonical digests for each field, each condition outcome, and each perturbation's full event list. Wall times are machine-dependent and are not pass criteria. The determinism criterion is exact equality of each field's canonical JSON; the perturbation criterion is that the winning plan still completes.

## What remains open

- Independent maintainer review, reviewer replay, and acceptance are external events; none is claimed here.
- The task uses rigid phantoms and an original theatre, not deformable tissue or a photorealistic medical scan room. The presentation set was not multiplied in this pass.
- The perturbation audit is a local sensitivity study at seed 0, not a guarantee over all seeds, controllers, machines, or numerical builds. Broader perturbations belong in a separate study once the base task is reviewed.
