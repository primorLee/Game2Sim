# Notes

## State

This task was conceived in proposal #102 and implemented in an expert digital-employee run, then recovered from its delivered patch because the platform's built-in Git credential was rejected and the automatic push/PR node could not finish. The patch was applied to a clean `upstream/main` worktree on branch `feat/moon-sweepers-dust-recovery`; no repository files outside this task folder were changed.

## Physical and engineering design

- One real Franka Panda on a fixed pedestal has a measured reach envelope covering the dock, five lanes and latch. The arm controller uses Mink differential IK and the same Panda joint kinematics as the official model.
- The brush is a free 0.18 kg body. Grasp friction, fingertip pads and the position-servo clamp hold it against gravity; no weld or weld-equivalent scripted attachment is used. The controller measures the body-to-TCP offset so the bristle pad meets the sample at the calibrated height.
- Five pucks are free bodies with seeded radius, height and mass; their contact behavior is rigid-body dynamics on a low-friction steel tray. They are swept into per-lane physical gates. `sample_intake` requires no robot/brush contact, low speed and dwell inside the gate volume, so holding a sample in the gripper cannot be mistaken for recovery.
- The shortcut does not use the brush. It grasps and delivers samples directly; `DirectContact` taints each sample and the tool policy refuses all credit. With only `tool_policy` disabled, the same physical shortcut earns 100, proving the rule has a causal effect rather than the script simply being weak.
- Substep contact sampling was fixed during calibration: checking only the last 2 ms substep could miss intermittent bristle contact. Contacts are aggregated across all five substeps in each 100 Hz control step while required dwell remains unchanged.
- The latch is a physical spring-damped slide; a 100 ms dwell above 60% stroke seals the batch only after all five samples are accepted. A single premature attempt is refused and recorded.
- The visual layer is original procedural geometry/material work. It uses MuJoCo's classic renderer, not a PBR path tracer. The local recovery pass produced real 1080p stills from the same scene and the wrist interface uses it. It remains visibly stylised; do not claim scan-photo realism.

## Failures encountered and fixed

1. Brush-dock walls overlapped the brush at reset; cavity widened to remove drift.
2. A wrist orientation drove joint 7 into its limit; switched to Panda zero-hand orientation.
3. Long handle collided with the palm; grip point moved to the handle top.
4. Nominal grasp allowed brush to hang low and scrape the tray; plan now measures the actual held-body-to-TCP offset.
5. Menagerie's default tendon setting allowed only about 1 N clamp; calibrated to the documented 25 N force-limited contract.
6. Shared soft `solref` made the handle creep in the grip; softness retained only on bristle pad.
7. Latch push overshot its 15 mm stroke; target stroke calibrated below the stop.
8. Samples bridged a 47 mm tray/chute gap; chute widened to 80 mm.
9. Intermittent stick-slip contact missed dwell on some seeds; contact height/softness tuned and substep contacts aggregated.
10. Opaque window glass and greebles obscured the lunar view; glass removed and view cleared.
11. Thin label boxes mirrored from side cameras; replaced by single-sided planes with explicit axes quaternions.
12. Delivery patch omitted generated textures/meshes and compact Panda collision meshes because the platform diff tracked only 27 text files. The local recovery pass regenerated every asset deterministically, restored the official collision meshes from the project's already-verified Menagerie copy, and made render mesh paths task-local.

## Local recovery verification and honest limits

- Recovered core physics was actually executed locally on Windows 11/Python 3.15 with pinned MuJoCo/Mink: `sweep_and_seal` seed 0 completed in **48.82 s**, benchmark **100**, recovered mass **325.755 g**, five accepted, sealed, untainted; seed 1 completed in **46.66 s**, mass 326.376 g.
- `direct_dust_shortcut` seed 0 was blocked: 0 accepted, five tainted, five rejected, seal refused, timed out at 180 s. With only `tool_policy` off the same plan completed at 47.29 s and 100 points.
- The regenerated preview images were inspected; the original wrist frame at 9.8 s was occluded, so the committed wrist preview was changed to the native 400×225 frame at 7.0 s where the tray and pucks are visible. `capture.py` was updated to regenerate that same frame.
- The AR scene still reads as a dense stylised engineering bay rather than a captured real room. The window terrain is visibly procedural. No claim is made that the visual-quality goal is fully met or that an independent reviewer has accepted it.
- The expert run originally claimed 122 tests, 240 layouts and 80 trials. Those files were not all included in its recoverable patch because untracked/git-ignored outputs were omitted from the delivery diff. This recovered PR therefore keeps only claims backed by committed artifacts and local reruns. Missing broad evidence is listed in QUALITY.md, not papered over.

## 2 January rule change

The maintainer tightened the rules after this work started. The single-robot cell and its local evidence are retained as a recoverable baseline, but it cannot be submitted for acceptance as-is: it needs two additional real robot models (separate task folders, every trial), at least two additional action kinds beyond grasp/place, real soft-body computation if the dust is to count as soft, the new PR form, on-screen game UI in the full-level video, and the trial/layout CSV plaintext problem fixed. The video HUD is drawn by the task renderer but is not yet the original game interface reconstructed with score/goal/time. Do not mark Ready until those are done.
