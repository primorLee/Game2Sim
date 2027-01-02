# Notes

## The brief

Task 2 of 3 for Game2Sim Round 1: `untitled-goose-game-picnic`, covering **Awareness of others** with 1 **Hello Robot Stretch 3** (`mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0) in MuJoCo 4.2.0 CPU. Chosen because `untitled-goose-game` picnic heist (`#48`) is distinct from `#61` (confirmed by `primorLee`).

## Measurements of the robot

Measured on seed `0` (`lure_and_steal`, `timestep=0.002`):

| Measure | Value | Compared with |
|---|---|---|
| Peak robot-item contact normal force (`rubber_tip_{left,right}`) | `65.14 N` | Heaviest item `thermos` (`0.22 kg`, weight `2.16 N`); conservative single-side safety factor `~15x` at `mu=1.0` |
| Blanket placement error (5 items) | `32.03 mm` mean, `57.60 mm` max | Blanket half-extents `290 x 520 mm`, slot spacing `188-210 mm` |
| Max hinged gate angle | `94.7 deg` | Open threshold `60.0 deg` (swings flat against `hedge_south`) |
| Max faucet plunger travel | `24.50 mm` | Press threshold `12.0 mm` |
| Timestep halving (`dt=0.002` vs `0.001`) | `207.120 s` vs `207.210 s` (`+0.09 s`) | Same `5/5`, `100.00`, `5` lures, `94.7 deg` gate, `24.50/24.48 mm` faucet |

## Dev seeds 16-23 calibration

40 trials (prior to locking `time_limit = 315.0 s`):

| Plan | Rules off | Completed | Timeouts | Time range (s) | Score | Bench | Prohibited | Lures | Last event |
|---|---|---|---|---|---|---|---|---|---|
| `lure_and_steal` | none | 8/8 | 0 | `206.77-207.30` | 5 | 100.0 | 0 | 5 | `completed` |
| `ignore_gardener` | none | 0/8 | 0 | `4.18-4.31` | 0 | 16.67 | 0 | 0 | `gardener_spotted` |
| `ignore_gardener` | `gardener_notice` | 8/8 | 0 | `91.12-91.34` | 5 | 100.0 | 0 | 0 | `completed` |
| `pass_over_hedge` | none | 0/8 | 0 | `50.68-50.80` | 0 | 0.0 | 5 | 0 | `picnic_invalid_over_hedge` |
| `pass_over_hedge` | `gate_only_delivery` | 8/8 | 0 | `50.68-50.80` | 5 | 83.33 | 0 | 0 | `completed` |

`time_limit` locked to `315.0 s` (`1.5x` slowest dev win `207.30 s`, rounded up).

## Done

- Integrated pinned Hello Robot Stretch 3 (`env/get_robot.py`, SHA-256 verified) with planar base joints, unit-gain lift/telescope PD keeping published `±70 N` / `±56 N` limits, `shadowsize="2048"`, single shadow-casting sun, and `offheight="1280"`.
- Added 7 Poly Haven CC0 textures (`env/textures/`) with exact author credits in [ASSETS.md](ASSETS.md), raised potting bench (`0.56 m`), raised timber picnic deck (`0.16 m`), multi-part ~1.48 m gardener, multi-part picnic items, grounded basket handle, and dual model cameras (`d435i_camera_rgb` rotated 90 deg CCW upright + `d405_rgb`).
- Pure-stdlib `rules.py`, `detect.py`, `layout.py`, `gardener.py`, `trial.py`, `plans.py`, and tests (Python 3.9 compatible).
- 160-seed layout scan: 160 unique, 0 problems (`min_item_gap_m` `0.162-0.188`, `min_blanket_gap_m` `0.188-0.210`).
- Frozen code committed at `84386a5`; 80/80 trials clean (`STALE=0`); 5 preview PNGs + `scene.png` + `win.mp4` (`2.6M`) + `lose.mp4` (`437K`) + 19 `results/games/*.jsonl.gz` verified.

## Open

- Live comparison against Untitled Goose Game, learned policy baselines, and real-robot evaluation.

## Failed, and why

- **Gate hinge corner pinch at 66 deg:** hinge pin centered at `(0.40, -0.42)` caused the `25 mm` half-thick leaf corner to collide with `gate_post_s` at `1.15 rad`. Fixed by moving the hinge pin to the inner post face (`0.375, -0.41`) and shortening leaf half-length to `0.365 m`, swinging cleanly to `94.7 deg`.
- **East-aisle retracted arm clipping `gate_post_n`:** rotating from `yaw=0` to `-pi/2` at `y=0.64` brushed `gate_post_n` during `pass_over_hedge`. Fixed by raising `CARRY_Z=0.800`, lowering gate posts to `0.68 m`, shifting bench slots north (`[0.70..1.44]`), and adding `yaw=0` east-aisle waypoints.
- **Blanket bottom-out stall:** lowering to `drop_z+0.006` pinned held items against `picnic_blanket` and stalled `_move_until` for `9 s`. Fixed with `drop_z = BLANKET_Z + max(0.042, hz + 0.022)`.
- **Carrot slip on high-speed turn:** `carrot` (`hz=0.014`, `MAX_VX=1.60`, `MAX_YAW=5.0`) slipped out during east-aisle braking. Fixed with `carrot hz=0.018`, `FINGER_CLOSE=-0.015`, `MAX_VX=1.15`, `MAX_YAW=3.0`.
- **Wall texture stretching and `closeup_cam` direction:** `texuniform="true"` stretched bricks/leaves vertically on X/Y faces, and `closeup_cam` pointed `-X` toward the shed. Removed `texuniform`, aimed `closeup_cam` along `+X` across all 5 bench items at `t=0`, lowered `wall_south` to `0.72 m`, raised `wall_east_cap` to eliminate z-fighting, shortened gardener vision ticks, and grounded the picnic basket handle.
- **Prior custom-robot fixes:** global finger release check gated by `near_gripper` (`<= 0.12 m`), single-column blanket slots to prevent knock-offs, and `picnic_invalid_over_hedge` termination on 5 rejected drops.
