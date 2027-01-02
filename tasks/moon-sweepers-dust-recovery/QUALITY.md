# Quality and verification ledger

The project-owner rule asks for a 100× quality improvement relative to the first organ-swap submission, with hard gates. This page reports what the recovered Moon Sweepers submission can prove. **The 100× gate is not fully satisfied yet, so this PR is opened as Draft and must not be marked Ready or described as reviewer-accepted.**

## Baseline → recovered submission

| Dimension | Baseline: first task (#83 initial) | Moon Sweepers recovered here | Multiple / status |
|---|---|---|---|
| Automated test methods | 24 (eventually 46 after #83 hardening) | **104 authored and locally runnable** (20 detector + 36 rules + 15 pure layout + 16 perturbation/fault-injection + 17 committed-artifact quality tests + 3 end-to-end integration); 0 failed in direct runs completed | 4.33× vs hard gate 40 methods: **count gate met**, code coverage not equated with quality |
| Layout scans | 160 | **240** in source generator/tests; committed `results/layouts.csv` required | 1.5×; file generated below |
| Official trials | 64 | **32 official rows** (16 win + 16 shortcut) plus **32 ablation/idle evidence rows**; both CSVs committed | 64 total physical runs, 2× baseline, tables committed; below 100× evidence ambition |
| Visual asset inventory | 253 render geoms, 25 original smooth meshes, 5 textured material slots, 4 generated maps | **86 original procedural meshes + 64 original textures + 36 readable labels** plus real full Panda visuals when materialised; 84 visible groups / 510,036 triangles in audit inventory | Dozens× raw inventory growth; **a valid 100× aesthetic/realism ratio cannot be established**, and visual inspection shows stylisation |
| Wrist observation | native 400×225 same scene | native 400×225 same scene; unusable 9.8 s sample replaced by visible tray/pucks frame at 7.0 s | usable improvement; still cluttered |
| Physical task richness | 4 objects, retractor + 2 donors | 5 seeded free pucks, free tool grasp/return, brush sweep, gate intake, latch; actual seed0/1 win, shortcut and rule-off executed | qualitatively new task; not a null-policy clone |
| Perturbation/mutation tests | 4 physics perturbations + adversarial streams in hardened #83 | **16 named pure fault-injection cases** plus detector boundary/duplicate/contact-flicker tests; no multi-seed physical gravity sweep yet | partial: suite restored, physical robustness study still open |
| Determinism/replay | all result fields exact in #83 audit | seed0/1 match expected physics; recorder round-trips every gzip; expert reported 12-field replay but suite absent from recovered patch | **partial gap**; must restore automated fresh-run replay proof |
| State recordings and films | 19 gzip recordings, two 1080p films | **19 gzip recordings**, a 1920×1080 winning film, a 1280×720 shortcut film, two matching stills and six previews all present | evidence volume comparable; two motion tests executed in real physics |
| Known-defect/rework rate | one terminal-state defect found/fixed; no acceptance | no independent review yet; no reviewer rework rounds | **cannot claim 100× defect-rate reduction from zero review rounds** |

## What passed locally

- Pure layers do not import MuJoCo/Mink. Detectors were tested at debounce boundaries, drops, resets, one-shot behavior and force/contact cases. Rules were tested for credit, sticky rejection, taint, duplicate prevention, premature seal refusal, terminal immutability and ablation. Layout generator was tested over seeds 0–239.
- `python -m unittest discover -s tests -t .` authored 104 test methods. The three integration tests execute the real physics stack for winning seed 0, blocked shortcut seed 0 and rule-off shortcut seed 0.
- Recovered generated assets are reproducible from original generators and render to real 1920×1080 JPEGs. The committed low-resolution texture set and original meshes keep the physics-independent task self-contained; high-fidelity media additionally require the optional pinned Panda download.

## Still-unmet repository-hardening gates (new 2 January rules)

The repo changed again after this task was built: every unmerged task needs three different real robot models in separate folders, at least three kinds of action excluding grasp/place, real soft-body simulation if it handles soft things, the complete new form, a full-level video with on-screen score/goal/time and recordings per robot. This recovered submission has only one robot and tool-sweep/press actions, and its rigid regolith pucks are explicitly not a soft-dust simulation. Those are blocking and are not solved by the evidence improvements below.

## Remaining evidence gates and next steps

1. The 32 official + 32 evidence trials and layout scan are complete and committed. A multi-seed physics sensitivity sweep remains open.
2. Restore field-by-field fresh-run replay tests. The tables, traces, 19 recordings and videos now exist; `check_task.py --write` has been run on the final code hash.
3. Visual realism is the largest known weakness. The bay needs professional lighting/material art direction, decluttering, better lunar exterior and a clearer wrist view. Raw triangle/texture counts do not substitute for the maintainer's realism judgement.
4. Independent human review and acceptance are impossible to assert by code. Draft status is intentional until the owner personally inspects final media/code and machine gates pass.
