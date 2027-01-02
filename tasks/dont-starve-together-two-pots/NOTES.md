# Development log

## Scope

The independent rule tests enumerate all 70 assignments of four labelled portions to the first pot. Both plans use the same controller. Seed 11 was used for scene development and the stills. The official comparisons and extra layouts use separate seeds.

## Empty-bench calibration

The hand opens to 80 mm for 44 mm wide, 44 mm tall rigid cups. The original arm limits and the gripper coupling were retained. A higher gain and 55 N total tendon limit gave a stable two-finger grip. No attachments. Bench tests covered 0.326–0.530 m forward, −0.337 to +0.278 m lateral. Travel is entirely within a fixed workstation. Peak sample speed across these maneuvers was 0.537 m/s.

|Mass in grams|Total seconds|Lowest carry clearance in mm|Bilateral steps / carry steps|Final planar error in mm|
|---:|---:|---:|---:|---:|
|75|8.430|152.9|1118/1118|1.266|
|82|7.824|152.5|825/825|0.591|
|65|7.824|152.7|825/825|0.557|

## What failed

On the first counter the camera policy correctly read the pantry on all six development trials but failed on seeds 1 and 9. In the former the palm touched cup 6 in the last well at 65.75 s just after cooking began. In the latter a palm contact at 65.37 s removed the portion in well 5 (zero-based) just before pressing. The start was refused and the trial timed out. A separate reference run on 26 grazed the second cooker while picking up an adjacent cup.

Layout v2 shifted the source board 15 mm away, moved the switches 12 mm outward and used the two yellow caps to register the cookers from one RGB frame. Seven of 16 camera-policy trials still failed (2, 3, 5, 9, 10, 11 and 12). The palm could reach a cup despite the small horizontal error. Raising each switch by 42 mm to 114 mm above the counter and recalibrating the projection gave layout v3. The placement and commitment detectors stayed unchanged. The camera policy then completed all 16 development layouts using their reset images. All 48 extra reference runs on 16–39 ended as expected with no palm contacts in the 20 Hz samples.

This tests how a commitment changes the second batch, conditional on knowing how to load a cooker. The first dish already rules out success in the grouped case. There is no uncertainty in cook times, and the arm never has to discover the appliances. The simple colour reader assumes the camera and pantry stay calibrated.

## Handoff

Use `env/rules.py` for the game model and `env/detect.py` for sensor thresholds. Recorded body transforms drive the render meshes. Collision shapes are defined separately. The tabletop is a fixed-base simplification. The calibrated camera example is optional. It has no learned weights or access to reset state. The public tools limit the intended interface for cooperative policies and do not isolate untrusted Python.

Human contribution record: about 120 minutes on this task, plus a shared 30-minute discussion recorded once across the two tasks. The contributor reviewed the two videos and the reported results. A direct comparison in the original game and hardware transfer remain open. Detecting an accidental contact between samples would require a higher logging rate. The color and font rasterization can change on a different graphics stack. The reference policy never reads RGB.

An empty-bench probe can be repeated with `python probe.py`. The measured output is in [results/probe.txt](results/probe.txt). Use [EVIDENCE.md](EVIDENCE.md) for the other commands and checks.

## Shared implementation

The same contributor developed the Panda controller, contact sensors, renderer, recording format and analysis utilities for this and the [fair-selection task](https://github.com/primorLee/Game2Sim/pull/89). Each task carries its own copy to run on a clean checkout without the other PR. They have separate game rules, decisions, layouts, visuals, ablations and outcome traces.


## 2027-01-02 rework
The winning plan now performs a physical lid-lift path and a circular stir path at each Crock Pot before pressing the start switches. These are logged as `open_lid` and `stir` events. Results must be replayed after this environment and policy change.
