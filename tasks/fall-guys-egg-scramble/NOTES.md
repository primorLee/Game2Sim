# Notes

For the next person or assistant who works on `fall-guys-egg-scramble`.

## The brief

- **Game & part**: *Fall Guys* — **Egg Scramble**: collect regular 1-pt White Eggs (`7`) and gleaming 5-pt Golden Eggs (`2`, total `17 pts`) from the central pit into the recessed West Blue Team Nest before the official 2-minute (`120 s`) timer expires while competing head-to-head against an autonomous physical Rival Red Raider wheeled robot (`East Red Nest`), then press the Blue Nest Score-Lock Buzzer once all 9 eggs are nested.
- **Ability**: `Awareness of others` (`catalog.csv` ID `fall-guys`).
- **Robot**: `{"base": "wheeled", "hand": "gripper", "robots": 1}` — real Apache-2.0 Franka Emika Panda 7-DOF arm & 2-finger parallel-jaw gripper mounted on a `0.48 m × 0.48 m` wheeled mobile rover base.
- **Plans sharing identical skills**:
  - `win` (`counter_rival_scramble`): Reads Rival's visible position, contests 5-pt Golden Eggs first while routing/yielding around Rival, then sweeps uncontested White Eggs and presses the Blue Nest buzzer (`>= 5` scored egg deposits per win, `4` distinct physical actions: driving, grasping, placing, pressing).
  - `lose` (`ignore_rival_scramble`): Identical skills, differs ONLY by ignoring Rival — picks nearest 1-pt White Eggs first without Rival avoidance while Rival sweeps both 5-pt Golden Eggs (`10 pts > 7 pts`, `0/16`); wins `16/16` (`17 pts`) with `rival_raider` off.
  - `shortcut` (`fling_eggs_into_nest`): Grasps eggs normally, then uses a running base surge + planar overhand Panda catapult whip from `x = -1.92 m` to fling eggs ballistically over the `0.135 m` Blue Nest rim -> blocked by `egg_thrown` (`0/16`), and succeeds cleanly (`14 pts`, `comp=True`) when `egg_thrown` is switched off.
- **Left out**: Egg stealing out of already-settled nests, 3-team 30-player crowd collisions, diving/jumping actuators.

## Measurements of the robot

| Measure | Value | Compared with |
|---|---|---|
| Panda arm horizontal reach `r_max` | `0.792 m` from `link0` (`0.62 m` over Blue Nest rim from `stand_x = -2.42 m` to `drop_x = -3.04 m`) | Franka Emika Panda nominal `0.855 m` spherical reach |
| Panda parallel-jaw grip span | `0.000..0.080 m` (`80 mm` open, closing cleanly onto `36 mm` flush egg pinch neck) | Official Panda Hand `80 mm` stroke (`220 N` clamp force) |
| Egg mass vs payload | `0.35 kg` White Egg, `0.50 kg` Golden Egg | Franka Panda `3.0 kg` rated payload (`6–8.5x` safety margin) |
| Blue mobile base speed | `1.48 m/s` unloaded, `1.22 m/s` carrying, `2.40 / 1.65 rad/s` yaw | Clearpath Ridgeback indoor class (`1.1–1.5 m/s`) |
| Blue chassis footprint & clearance | `0.48 m × 0.48 m` (`0.34 m` corner radius), A* static clearance `0.38 m`, loose-egg clearance `0.46 m` | Fits cleanly between `>= 0.58 m` pit eggs and along both nest rims |
| Rival Red Raider speed & cradle | `0.36 m/s` unloaded, `0.35 m/s` carrying; `0.155 m -> 0.070 m` twin padded hugging arms with `+98 mm` front hooks (`10 mm` clear of `76 mm` egg belly) and `0.38 m` telescoping reach / `0.215 m` vertical lift | Pure contact form-closure; clears `0.135 m` Red Nest rim cleanly |
| Control & physics timestep | `dt = 0.002 s` (`500 Hz` physics), `5` substeps = `100 Hz` control; `~3.2–4.0 s` CPU wall time per trial | Fast enough for 64–80 trials in `< 2 min` on 4 cores |

## Done

- Extracted sourced rules and numbers from *Fall Guys: Egg Scramble* wiki / IGN into `RULES.md` and pure-stdlib `env/rules.py`.
- Implemented pure-stdlib detectors (`env/detect.py`), procedural layout generator + A* planner + fault auditor (`env/layout.py`), MuJoCo 4.2.0 stadium scene (`env/scene.py`), pure-physics simulator & Rival Red Raider controller (`env/sim.py`), lazy-import trial runner (`env/trial.py`), player-visible VLM/HTTP interface (`env/agent.py`), and shared-skill plans (`policies/plans.py`).
- Wrote 28 unit tests across `tests/test_{rules,detect,layout,agent,reset}.py` — all 28 pass under MuJoCo (0 skipped), 25 pass + 3 cleanly skip MuJoCo under `python3 -S`.
- Verified `scan_layouts.py tasks/fall-guys-egg-scramble --seeds 0-215`: 216/216 layouts pass with 0 problems in `0.1 s`.
- Calibrated dev seeds `0..7` (34 trials in `34.6 s`): `win` 8/8 (`6–7` Blue eggs, `10–15 pts`, `0` throws, `0` shoves), `lose` 0/8 (`6–7 pts` vs Red `10–11 pts`), `lose_rule_off` 8/8 (`17 pts`), `shortcut` 0/8 (`0–1 pts`, blocked by `egg_thrown`), `shortcut --off egg_thrown` wins on seed 0 (`14.0 pts`, `6` eggs, `69.9 s`), `nothing` times out at `120.0 s` (`0.0 pts`).

## Open

- None — full 80-trial verification, strict checker, replay check, and 720p media capture complete.

## Failed, and why

1. **Blue Nest stand blocked in initial 216-seed layout scan (`blue_nest_stand_blocked`)**: `BLUE_STAND_X = -2.46 m` sat `2 cm` inside `BLUE_RIM_X + 0.04 + (ROBOT_CLEARANCE - 0.04) = -2.44 m`. Fixed by setting `BLUE_STAND_X = -2.42 m`, `RED_STAND_X = +2.42 m`, and `ROBOT_CLEARANCE = 0.38 m` (`216/216` passed with 0 problems).
2. **Initial preview renders overexposed**: Combined `headlight + studio_key + 2 fill lights` on near-white checkerboard clipped highlights. Fixed by tuning studio light intensities (`0.46 / 0.15 / 0.19`) and deepening floor pastel tiles to mid-tone teal/mint so the white Panda arm and eggs pop crisply.
3. **Egg crown overhang snagged descending Panda fingers**: Early `54 mm` `crown_c` geom above `36 mm` `neck_c` tripped descending fingertips and tipped eggs. Removed the overhang and kept a clean flush `36 mm` parallel pinch fin (`neck_c`).
4. **Rival Red Raider hooked on the Red Nest rim after scoring egg #1**: `extend_and_drop` lowered `rival_lift` simultaneously with retracting `rival_reach`, dropping the hugging arms below the `0.135 m` rim while still extended over it. Fixed by keeping `rival_lift = RIVAL_LIFT_CARRY` (`0.215 m`) throughout `reach` retraction and `back_out` until `x <= 1.88 m`.
5. **Base coasting during `grasp_egg` caused `4.3 cm` IK offset**: Exiting `drive_to` after only `0.06 s` of braking left residual wheel velocity so `robot_base` coasted `4.3 cm` during `move_arm_smooth(q_pre)`, causing the wrist to graze the top of `gold_0`. Fixed by braking to `< 0.015 m/s` before exiting `drive_to`, holding a wheeled parking brake during `move_arm_smooth`, and waiting for joint convergence (`settle_tol`) before descending.
6. **Rival front hook squeezed eggs sideways when placed at `+84 mm`**: At `pos="0.084"` (`rear face = +71 mm < 76 mm` egg belly radius), closing hooks pinched the front of the egg cylinder out of the cradle. Moved front hooks to `pos="0.098"` (`rear face = +86 mm`, `10 mm` clear ahead of the egg belly) and gave Rival A* egg avoidance (`0.52 m` while carrying), raising Rival solo delivery to 6 consecutive eggs with zero drops.
7. **Overhand fling initially released downward / off-center**: IK-interpolated whip drifted sideways in Y and released past apex (`vz = -1.64 m/s`). Replaced with a pure X-Z planar catapult swing (`joint1=joint3=joint5=0`, zero Y drift) aimed down the 3 m center corridor (`y in [-0.32, +0.32]`) from `launch_xy = (-1.92, target_y)`, releasing mid-swing at `x ~ -2.30 m` (well outside `deposit_zone_x_max = -2.62 m`) so flung eggs soar cleanly over the `-2.86 m` rim into Blue Nest — blocked (`0` pts) when `egg_thrown` is on and winning (`14.0 pts`, `6` eggs) when `egg_thrown` is off.
8. **False `egg_thrown` on Rival bump-drop fumble**: When a carrier bump-drop stunned Blue mid-motion, the dropped egg could momentarily exceed `0.90 m/s`. Added `_bump_grace_timer` suppression so Rival bump fumbles are recorded solely as `rival_bump_drop` and never misclassified as voluntary throws; also increased Blue loose-egg A* avoidance radius to `0.46 m`, eliminating accidental floor shoves (`0` shoves across all `win`, `lose`, and `lose_rule_off` trials).
