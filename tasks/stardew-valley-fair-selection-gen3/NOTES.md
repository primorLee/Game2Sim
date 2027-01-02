# Development log

## Scope

The independent rule tests enumerate all 220 nine-place selections. Both plans use the same controller. Seed 11 was used for scene development and the stills. The official comparisons and extra layouts use separate seeds.

## Initial calibration on an empty table

A single square sample with a 44 mm grip and 64 mm height was set on a clear worktop. The Allegro hand is calibrated to the published aperture range. The published actuator torque bounds are retained. The split tendon has a 55 N force limit and a stiffer close servo. No attachment. Dimensions are design choices in metres and masses are in kilograms. Trials used the same controller as the proposed task. The table has no narrow passages or mobile base. The widest range of target centres tried in this pilot was 0.326–0.530 m forward, −0.340 to +0.278 m lateral. Peak carried speed including the lift and placement was at most 0.537 m/s.

| Sample mass in grams | Total seconds | Lowest clearance during carry in mm | Bilateral steps / carry steps | Final planar error in mm |
|---:|---:|---:|---:|---:|
|110|8.430|142.2|1118/1118|1.214|
|85|7.824|141.8|825/825|0.511|
|90|7.824|142.0|825/825|0.679|
|120|7.826|142.2|825/825|0.728|

## What failed

An early trial on development seed 1 made contact between the palm and a neighbouring exhibit at about 47.5 simulated seconds. The score was unaffected, but the approach had too little clearance. Moving the source centres 16 mm in negative y and the stand 16 mm in positive y gave layout v2. After the change all four conditions on 0–15 had no palm contacts in the sampled records. The open-loop RGB baseline also completed 16 of 16 on these layouts.

The visual policy reads nominal lid patches. Milk and pickle lids are light, and the method depends on both the colour balance and the legal stock. Jars with different flavours have the same quality and score in this limited inventory. The experiment isolates the incentive to keep distinct categories. It does not measure general ability to play a whole festival.

## Handoff

Use `env/rules.py` for the game model and `env/detect.py` for sensor thresholds. Recorded body transforms drive the render meshes. Collision shapes are defined separately. The tabletop is a fixed-base simplification. The calibrated camera example is optional. It has no learned weights or access to reset state. The public tools limit the intended interface for cooperative policies and do not isolate untrusted Python.

Human contribution record: about 120 minutes on this task, plus a shared 30-minute discussion recorded once across the two tasks. The contributor reviewed the two videos and the reported results. A direct comparison in the original game and hardware transfer remain open. Detecting an accidental contact between samples would require a higher logging rate. The color and font rasterization can change on a different graphics stack. The reference policy never reads RGB.

An empty-bench probe can be repeated with `python probe.py`. The measured output is in [results/probe.txt](results/probe.txt). Use [EVIDENCE.md](EVIDENCE.md) for the other commands and checks.

## Shared implementation

The same contributor developed the Gen3 controller, contact sensors, renderer, recording format and analysis utilities for this and the [two-cooker task](https://github.com/primorLee/Game2Sim/pull/90). Each task carries its own copy to run on a clean checkout without the other PR. They have separate game rules, decisions, layouts, visuals, ablations and outcome traces.


## 2027-01-02 rework
This folder uses the published Kinova Gen3 model and keeps the same seed, scene and rules as the Panda folder. The controller and full trial replay still need a final pass before the PR can be marked ready.

## 2027-01-02 controller update

The task skills express the hand aperture in metres, while the Allegro controller accepts a 0–255 command. The adapter now performs that conversion and accepts two or more contacting finger bodies for a multi-finger pinch. The model reaches the fair work area and can lift individual exhibits on isolated seeds. Full 16-seed and 60-seed replay is still pending because neighbouring exhibits can be touched during the current Allegro approach. This folder is not marked ready.
