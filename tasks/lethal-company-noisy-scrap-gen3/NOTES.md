# Notes for Kinova Gen3 (7 DoF)

## What was checked

[Issue 69](https://github.com/primorLee/Game2Sim/issues/69) covers one solo return. The three tasks share the same geometry, clock, detector logic, plans, gripper and seed pairs. Each runs alone. This folder's simulation snapshot is `973e9b3fba28` and the upstream digest is `2b04e9da43`. We cloned the result table revision `7f5167a82199` without sharing Git objects or copying recordings. In a fresh Python 3.12.16 environment with the task requirements, the upstream replay command matched all 64 rows. The idle control ran out of time at 134 s with zero value.

All 150,979 saved states were loaded into the model again. The contact pairs matched, including multiplicities, and each concatenated event stream reproduced its trace. A separate ledger reconstructed credit from item IDs at every sample. The clean clone repeated eight rows on seeds 1 and 9. The 72 [additional controls](results/controls.csv) were measured separately. The [release](https://github.com/MichaelCao0/Game2Sim/releases/tag/issue69-data-v3) includes all state streams, with [download and verification instructions](ASSETS.md#inspect-the-evidence). Saved states are 40 ms apart plus the exact terminal sample. The detector runs at 2 ms and preserves event times between samples.

The wrist controller finished 16/16 in 132.698–133.758 s, leaving a minimum of 0.242 s. The policy has five observations and incurs no inference delay. It knows the nominal stations. Always detouring at one particular yellow mechanism won only one seed in each pair. Detouring with both using the reference controller exceeded 134 s on all 16 seeds. On development seed 106 the same plan finished with the departure limit disabled.

## Deadline sensitivity

This section reports earlier calibration at `2dc1bc5`. See [v2](https://github.com/MichaelCao0/Game2Sim/releases/tag/issue69-data-v2) for the original stress tests. The current revision reruns the formal trials and the 72 controls. The wider deadline sweeps and extra layouts below remain historical.

The [paired times](results/deadline.csv) share the same initial state within a seed. For the last column we disabled only `departure`. Every double detour then reached departure in 143.178–143.518 s. In all 16 cases its events before 134 s matched those of the ordinary double detour. The ordinary runs all timed out. The earliest double detour finished 9.178 s past the cutoff.

For these fixed trajectories, count a completion only when the push finishes strictly before the cutoff. This table reuses measured times. It adds no independent layouts.

| Cutoff (s) | Sound, known positions | Sound, wrist alignment | Both detours, known positions |
|---|---:|---:|---:|
| 130 | 2/16 | 0/16 | 0/16 |
| 131 | 16/16 | 0/16 | 0/16 |
| 132 | 16/16 | 0/16 | 0/16 |
| 133 | 16/16 | 10/16 | 0/16 |
| 134 | 16/16 | 16/16 | 0/16 |
| 135 | 16/16 | 16/16 | 0/16 |
| 143 | 16/16 | 16/16 | 0/16 |
| 143.5 | 16/16 | 16/16 | 14/16 |
| 144 | 16/16 | 16/16 | 16/16 |

We also changed the clock in separate runs of seeds 8 and 9. The wrist policy timed out at 133 s on both. The double detour finished on both with a 144 s clock. The 134 s result is sensitive to extra motion, especially wrist adjustments. The controller pays no simulated cost for computing a decision. The table does not bound faster or adaptive policies.

To measure the last column from the repository root with the README environment, run `python skills/game2sim/scripts/run_trials.py tasks/lethal-company-noisy-scrap-gen3 --try both --off departure --seeds 0-15`.

Separate stress tests used seeds 202720–202727. All 48 outcomes matched the expected terminal event across the four reference conditions, wrist policy and double detour. The eight extra seeds are four matched pairs. For another 16 wrist runs we moved the five rack positions by ±25 mm, all in one direction or alternating either way, crossed with both patrol endpoints and both noisy loads. All 16 finished. The smallest pitch was 170 mm and the smallest margin was **0.182 s**. These cases are outside the formal table.

## Body and measurements

The IK solve failed at the initial 410 mm installation height. A rigid 630 mm mount reaches the stroke with the same Panda hand. The four proximal and three wrist servos use 39 and 9 Nm limits from the manufacturer URDF. We rejected an earlier mobile-arm candidate because permission to distribute the adapted assets was unclear.

The [arm data sheet](https://www.kinovarobotics.com/uploads/Kinova_Onepager_Gen3_2026_EN.pdf#page=2) lists 2 kg full-range continuous payload and 902 mm reach. The hand subtree is 0.76 kg and the heaviest piece 0.14 kg. The horizontal offset to the pinch point is 554.5 mm, with target heights from 801.5 to 931.5 mm. The task has no floor pickup or high shelf. The 80 mm opening closes around a 50 mm part. At the supplied carry speed the measured part centers in the winning runs were 0.9304–0.9316 m high. The minimum ratio of summed normal force times the tangential friction coefficient to weight over saved, two-finger carry samples was 50.9. This is a static friction estimate for the modeled pads. It does not measure real-world slip resistance.

The table uses every 2 ms physics step of a separate win on development seed 106 (64,999 steps). Compare with the [manufacturer joint data](https://github.com/Kinovarobotics/ros_kortex/blob/c3280d8a6a6b5d96590d51538e3f265710a6c77d/kortex_description/arms/gen3/7dof/urdf/GEN3-7DOF-VISION_ARM_URDF_V12.urdf). Speeds were checked after the run. Each arm joint routes gravity compensation through the actuator channel (`actuatorgravcomp`) and clamps the combined effort (`actuatorfrcrange`). The table reports peak absolute `qfrc_actuator` at the arm joints, including compensation. The servo output alone can understate the drive demand. This setup is for simulation only.

| Joint | Peak speed (rad/s) | Reference speed (rad/s) | Peak effort (Nm) | Configured cap (Nm) |
|---|---:|---:|---:|---:|
| 1 | 0.4885 | 1.3960 | 15.059 | 39 |
| 2 | 0.3965 | 1.3960 | 28.979 | 39 |
| 3 | 0.2290 | 1.3960 | 12.651 | 39 |
| 4 | 1.2178 | 1.3960 | 32.514 | 39 |
| 5 | 0.2982 | 1.2210 | 3.118 | 9 |
| 6 | 0.6532 | 1.2210 | 6.135 | 9 |
| 7 | 0.5211 | 1.2210 | 4.458 | 9 |

We also measured all 2,105,788 physics steps across the 16 reference wins and 16 wrist-guided wins. The peak absolute drive torques by joint were 15.059, 28.978, 12.651, 32.513, 3.118, 6.135, 4.458 N·m. Every joint stayed within its configured drive limit and speed reference. The [pickup regression](tests/test_robot.py) samples each physics step and counts gravity compensation even if it moves back to the passive channel.

In an earlier `2dc1bc5` seed 0 pickup we added the servo and gravity torques, applied each joint’s torque limits and compared the result with MuJoCo at all 1,150 steps. No joint hit the clamp in this pickup. All joint torques matched the calculation.

The base bumper is 0.56 × 0.46 m. No turn is required. On the 1.27 m bypass the union of robot and load collision bounds sampled near y = 0 spanned x = -4.881 to -3.982 m, inside the structural walls at −5.10 and −3.83 m. The bypass test also sweeps the loaded body past the protruding shutoff valves. A 160-seed layout scan found a minimum slot pitch of 0.1723 m, a rack-edge margin of 0.1302 m and a conservative crossing margin of 0.1742 m. This last check is geometric. Only the evaluated seeds have full trial evidence.

The mobile base uses slides with 0.8 m/s ramps and a force limit of 210 N per axis. Peaks were 0.8195 m/s empty and 0.8199 m/s loaded on seed 106. The chassis never has to push freight. Turning, tire friction and suspension dynamics are outside this model. A pickup takes 2.30 s, a placement 2.50 s and a button stroke 1.58 s. The reference win took 129.978–130.318 simulated seconds.

## Contacts and the door

The spring button has 30 mm nominal travel. Its maximum depression in each saved winning run was 24.871–24.875 mm. A 6 mm shallower approach avoids bottoming out. An eligible stroke needs 8 mm of travel with finger contact for 30 ms. Losing finger contact or dropping below 8 mm cancels a pending dwell and its load check. After either a valid or an early press, the button must return below 2 mm to rearm. Both shutter panels must move at least 2.145 m. A stop at either entrance physically prevented sealing in separate seed 106 tests.

The robot retracts its hand, descends behind the departure bar and pushes 87 mm forward. There is no lever actuator. Departure needs a finger against the back of the bar and a hinge angle of at least 0.425 rad for 30 ms. A missed stroke retracts and allows realignment. [Push and score tests](tests/test_return.py) cover false contacts from above, broken contact, repeated deposits, all 32 possible manifests, wipeout and the status display. [Door tests](tests/test_gate.py) cover the interlock and obstructions.

The model uses texture and detail geometry over simpler colliders. With 1,024 seeded rays per tested surface (seed 695), the visible skin extended up to 0.5 mm past each cargo grip face, 0.95 mm on the button, and 12 mm on raised shutter trim. The knob had no gap on the tested faces. The patrol has a cylindrical shell and contact-enabled fittings. Its lower ring matched within 1 mm. The wheel covers, service boxes, hand camera and open rails also have contact surfaces. In all 16 losses the patrol ring contacted a wheel cover. MuJoCo measured positive separation in the preceding saved sample and 0.063–3.756 mm of penetration at the terminal sample. See `audit/capture-clearance.csv` in the ZIP. These measurements apply only to the tested faces and contacts.

## Changes, failures and limits

- Counting only servo effort missed the gravity term. Before the joint clamp, a Panda pickup reached 14.281 N·m on joint 6 against a 12 N·m limit. The joint now saturates at 12 N·m.
- Early work found two scoring errors. An impulse could occur between control ticks, and the pre-integration contact list did not describe the saved pose. The simulator now detects at every physics step and recomputes after integration. Repeated deposits lose their credit on removal.
- A button press used to leave the bypass open. The two panels now move together, and blocking either one stops departure. Both the switch and the lever require physical contact. No command can set the sealed flag directly.
- An early lever path pressed the top of the bar on UR5e and a faster prototype exceeded the Gen3 joint 4 speed reference. With a rear approach and a longer sweep, the separate full-rate probes stayed within joint speed references. The Panda wrist can still reach its configured torque cap.
- A blind image check of an earlier scene identified transfers and the controls but could not name the game. The original enclosed yard became an outdoor gantry with a freighter, rails, a service plant and a dusk panorama. A tighter shadow cone and mast-mounted driver cameras improved close views. Remaining limits include hard shadow edges, faceted surfaces, a distant sky texture and some static instrument artwork. The value readout and cargo lights update from the task state. The bay overhead is a cutaway with the camera's near plane below the roof.
- In eight paired layouts, the first three public observations were identical within each pair. At the fourth observation only the audio differed. The paired visual controller is hand-written and knows nominal stations. Its result does not establish that every possible controller needs audio. No policy compute time is charged. The game sources describe the mechanics, with no validation of its original distances, timing or economic difficulty. Fixed part prices and the retained-value objective model one return. The sale and profit quota are excluded.
- Human review of the scene, scope and fixed-heading simplification is open. No external reviewer has verified these results. See [README.md](README.md) for authorship and commands and [RULES.md](RULES.md) for benchmark adaptations.
