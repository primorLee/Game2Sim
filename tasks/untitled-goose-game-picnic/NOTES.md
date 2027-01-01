# Notes

## The brief

Task 2 of 3 for Game2Sim Round 1: `untitled-goose-game-picnic`, covering **Awareness of others** with 1 wheeled gripper robot in MuJoCo 4.2.0 CPU. Chosen because `untitled-goose-game` was unclaimed across open issues and PRs.

## Measurements of the robot

Measured on seed `0` (`lure_and_steal`, `timestep=0.002`):

| Measure | Value | Compared with |
|---|---|---|
| Total gripper pad normal force (`close:`) | `41.26 N` | Heaviest item `thermos` (`0.22 kg`, weight `2.16 N`); conservative single-side safety factor `11.5x` using item `mu=1.2` |
| Blanket placement error (5 items) | `7.94 mm` mean, `10.26 mm` max | Blanket half-extents `0.30 x 0.52 m`, slot spacing `0.188-0.210 m` |
| Max hinged gate angle | `66.8 deg` | Open threshold `60.0 deg` |
| Max faucet plunger travel | `18.52 mm` | Press threshold `12.0 mm` |
| Timestep halving (`dt=0.002` vs `0.001`) | `91.620 s` vs `91.750 s` (`+0.13 s`) | Same `5/5`, `100.00`, `4` lures, `66.8 deg` gate, `18.52/18.53 mm` faucet |

## Dev seeds 16-23 calibration

40 trials in `17.4 s` (prior to locking `time_limit = 140.0 s`):

| Plan | Rules off | Completed | Timeouts | Time range (s) | Score | Bench | Prohibited | Lures | Last event |
|---|---|---|---|---|---|---|---|---|---|
| `lure_and_steal` | none | 8/8 | 0 | `91.37-91.70` | 5 | 100.0 | 0 | 4 | `completed` |
| `ignore_gardener` | none | 0/8 | 0 | `2.48-2.56` | 0 | 16.7 | 0 | 0 | `gardener_spotted` |
| `ignore_gardener` | `gardener_notice` | 8/8 | 0 | `70.83-70.93` | 5 | 100.0 | 0 | 0 | `completed` |
| `pass_over_hedge` | none | 0/8 | 0 | `41.66-41.79` | 0 | 0.0 | 5 | 0 | `picnic_invalid_over_hedge` |
| `pass_over_hedge` | `gate_only_delivery` | 8/8 | 0 | `41.66-41.79` | 5 | 83.3 | 0 | 0 | `completed` |

`time_limit` locked to `140.0 s` (`1.5x` slowest dev win `91.70 s`, rounded up).

## Done

- Procedural MuJoCo garden scene, physical hinged gate, spring faucet with `<contact><exclude>`, mass-bearing gardener with `mj_ray` line-of-sight cone.
- Pure-stdlib `rules.py`, `detect.py`, `layout.py`, `gardener.py`, `trial.py`, `plans.py`, and tests (Python 3.9 compatible).
- 160-seed layout scan: 160 unique, 0 problems (`min_item_gap_m` `0.167-0.193`, `min_blanket_gap_m` `0.188-0.210`).
- Frozen code committed at `82e8d8c`.
- Visual realism pass: added 6 procedural PNG textures (`env/textures/`), sunlit skybox, and visual-only garden props (foliage tufts, gabled shed, raised vegetable/tulip beds, stepping stones, hose line, gate brace/hinges with `mass="0"` so inertia is unchanged); re-ran `--again` and media captures.

## Open

- Live comparison against Untitled Goose Game, learned policy baselines, and real-robot evaluation.

## Failed, and why

- **Gate post clip on shortcut:** `pass_over_hedge` at `sx=0.68` grazed `gate_post_n` (`0.56 m` tall) into the yard and got spotted. Fixed by lowering `gate_post_s/n` to `0.44 m` and moving east stand to `sx=0.72`.
- **Global finger release revoked delivered items:** closing the gripper on item 2 fired `item_removed` on item 1. Fixed by gating release on `near_gripper` (`dist <= 0.12 m`).
- **2-column blanket knocked front items off:** back-row drops bumped front-row items on seeds 18, 20, 22. Fixed with a single front-accessible column (`x ≈ 1.18, y ∈ [0.56, 1.40]`).
- **Half-open gate stalled doorway crossings & blanket diagonal cut:** pushing only west at `y=0.16` left the gate angled near the doorway center (`~8 s` stall per crossing), and east-lawn diagonal slews knocked items off the blanket. Fixed by pushing west then sweeping south to `y=-0.18`, crossing the doorway at `y=0.12`, inserting an east-lawn waypoint at `(0.74, 0.20)`, and extending `wall_north` to `y=1.82` with `base_y` max `1.60`.
- **Shortcut lingered until timeout:** rejected over-hedge drops never ended the trial, hitting `time_limit_expired`. Fixed with `self.rejected` and `picnic_invalid_over_hedge` once all 5 items are resolved.
