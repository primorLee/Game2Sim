# Manual tea station · 2 January 2027

## Scope and measurement

The [proposal](https://github.com/primorLee/Game2Sim/issues/99) asks whether a solver can distinguish the same ingredients in different slot arrangements. One complete manual order at a stocked station is evaluated. Each arm operates alone. Each win includes a real slide, rotation, four transfers and a press. The cover and pointer are physical interpretations of player controls. The plate, reservoir, cups, room and HUD are original designs. Recognition, fidelity of the manual scope and the action classification remain open to review.

The primary comparison changes only destinations 2 and 3. On all 16 seeds the loss and rule-off control had identical physical event fields through the press. The progress values differ because disabling order changes the scoring of the same positions. Unit tests enumerate distinct four-cup assignments for both requests and accept every arrival order for valid assignments.

### AgileX PiPER

With a flat mounting plate, the first high target required about 1.39 rad on joint 5 against its 1.22 rad limit. A fixed 156 mm riser and 8 mm forward mount put the vertical trajectory in range. A six-dimensional Jacobian solve includes the wrist offset. Joint 8 uses a sign change in both axis and range so positive commands open either finger. Motion stays within the original 70 mm opening. The 18/6 Nm proximal/distal servo caps are simulation choices. The 45 g load is below the [published 1.5 kg rating](https://global.agilex.ai/products/piper). The controller has no hardware validation.

| Check | Measurement or design bound |
| --- | --- |
| Reach | 0.196–0.415 m horizontal radii relative to the mount across 1,938 successful IK queries. We checked six sources in 160 layouts at pickup and transit heights, plus four seats, the switch, cover approach, two dial approaches and park at two heights. Actual loaded movements were then checked in the full scene. |
| Load and opening | 45 g, about 0.44 N. Ideal friction bound 2 × 4 N × 1.2 = 9.6 N. A commanded 69 mm gap surrounds a 38 mm body. The seat is 52 mm inside. |
| Sliding and pressing | A 155 g lid uses 0.8 N friction loss and 14 N s/m damping. Nominal spring force at 4 mm is 0.96 N. Coverage is measured by contacts and travel in the fixture. The fixed base never navigates or carries through doors. |
| Command rates | Same loaded and empty rate bounds of 0.49 rad/s per rotary joint and 29 mm/s per jaw. Gravity compensation, ideal servos and symmetric jaw commands are assumptions. These are reference speeds. Actual contacts can perturb velocities. |
| Timing | Seed 400 clears the lid at 4.68 s and selects the order at 10.69 s. Across 256 transfers, mean elapsed time from logged lift to stable seating was 3.83 s. A win averages 71.29 simulated seconds. |
| Contact and release | 256 of 256 transfers registered a bilateral grasp and passed the shared Bench release diagnostic. Minimum measured lift 99.4 mm, maximum reported release offset 2.39 mm. Independent live support and stability determine slot credit. |

## Problems found while building

- Early pilots used appearance changes only at replay. The final implementation constructs one model for all observers. The arm originally hid two cups on reset. Parking it to the left clears the rack. The optional renderer test compares two live wrist poses and their logged reconstructions exactly, allowing small OpenGL colour differences between contexts (mean below 0.01 per channel, no more than 64 channels above 3 levels, maximum 5 out of 255).
- An earlier 64-run development table on 200–215 preceded the reservoir and a clock fix. A new RGB trial stalled during its processing wait. For example, a 59.02 s press plus five seconds could fall just beyond the rounded simulation clock. Rounding the deadline to the same precision and bounding the wait fixed it. Tests cover 501 adjacent press times and the episode boundary. The final evaluation used a fresh declared range with no dropped seeds.
- An existing Bench installation lacked a matching notice file. The independent public checkout with its manifest is the supported path. No private runtime or dataset is needed.
- R5a originally dragged the open cover back when retracting. Raising the hand before withdrawing fixed the obstruction. A previous R5a-only submission used seeds 300–315. Those seeds became development cases after adding the interlocks. The current versions all use the same 400–415 regression range.
- The first lighting setup left a dark section of wall and poor finger visibility. A directional fill improved the backsplash, pads and work area. Hard shadow boundaries remain. Sealed, colour-coded ingredient tins replaced exposed rigid berry clusters to avoid modelling soft fruit as a hard object. One PiPER wrist replay exceeded the original 3-level maximum by one level on an 8-bit channel. The test now limits the number of outliers as well as the maximum and mean. Pose equality is still exact.
- The pilot proposal mentioned Isaac Sim. The released task uses a single MuJoCo model for contact physics and all views. The public RGB baseline uses calibrated colour segmentation. It is separate from the state-based evaluation plans.

### Revision for the seven-item check

- A bright yellow lid clipped in the overhead image. The original hue mask shifted a source estimate by over 20 mm and failed the RGB test. The new mask fits the lid footprint. The maximum centre error in the 36 selected targets from seeds 0, 1 and 400 across the three arms was 0.61 mm, rounded. The original camera tests are unchanged.
- In the first full run after the geometry change, four winning trials ended successfully but failed the separate lift audit. On Panda seeds 410 and 413 and PiPER seeds 403 and 415, the instantaneous contact check failed although the portion was raised about 110 mm and supported immediately around the reading. The scripted baseline now holds its target for up to another 0.20 s at the same command, checking both measured finger contacts and the original Bench stability window. Each flagged win required one extra 10 ms sample in the spot check. The thresholds, game score and public player tools are unchanged.
- We repeated the complete table, including controls, on the same seeds. The two independent player scripts ran on each arm and their decompressed seed-400 logs matched the earlier round. The six reference film logs also matched sample for sample.

## Verification

- All 160 scanned [layouts](results/layouts.csv) passed. Two prepared starts agree and a 60 s idle test checks drift. The idle plan times out at 180 s with zero output. With OpenGL, 18 tests passed, including RGB-only selection on development seeds 0 and 1. Without simulation dependencies five optional tests skip.
- On seed 0, `--try shortcut --off live_occupancy` reaches one batch with the deliberately faulty history counter, whereas `--try wrong_color --off slot_order` still fails. Tests also cover missing contacts, a closed lid, wrong dial direction and insufficient travel.
- The [64 trials](results/trials.csv) identify commit `2a89147` and code hash `8a343731f3`. Each winning example used four different portions. All normal losses were wrong-order decisions. All shortcuts left two empty seats. We checked 88,076 samples against their event traces. The [public archive](https://github.com/zijianzhang30/Game2Sim/tree/7dca95c1b54ced12f2f0cbc6593eed2d4e2e97c6/piper/recordings) includes 27,008 samples for 19 trials.
- The two 1280×720, 20 fps films use seed 400 with a synchronized wrist inset and native 1× sections around controls, lifts, seating and completion. Longer moves run at 5×. The trial clock pauses between tool calls. A short hold shows the last frame.
- Contributor-side checks used a separate local clone of the committed simulation code, freshly fetched assets and the upstream replay script on Apple silicon. All 64 outcomes and numbers matched the table. Independent review is pending.

## Work record

@zijianzhang30 selected the task, Bench reuse and additional arm families. OpenAI Codex (GPT-6) assisted with research, implementation, checks, documentation and media. Human time was not separately recorded. Real hardware, liquid dynamics, live-client equivalence and learned-policy performance have not been verified.
