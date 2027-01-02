# Rules of Moon Sweepers, moon-sweepers-dust-recovery

Moon Sweepers is a game about collecting lunar dust with a tiny brush, storing it and shipping it through depots. The official Steam description supplies the theme and the toothbrush-as-first-tool premise. This task isolates one compact manipulation part in a pressurised processing cell.

## Rules

All quantities are SI. **Source** means stated in public game material; **measured** means calibrated in this simulator; **own choice** is an explicit benchmark decision, not an invented game value. Machine-readable numbers live in `env/rules.NUMBERS`.

| Rule/event | Trigger | Effect | Number and source |
|---|---|---|---|
| `brush_picked` | Fingers contact the brush and it lifts >20 mm off its dock for ≥80 ms | Logs tool acquisition; required for a clean procedure | Measured; own choice 0.08 s contact dwell |
| `brush_sweep` | Brush contacts a sample, no robot finger contacts it, brush pushes it ≥20 mm toward its gate for ≥80 ms | Marks that sample swept; one event per sample | Measured; own choice thresholds |
| `direct_dust_handling` (prohibited) | A robot hand/finger contacts a dust sample for ≥30 ms, or lifts it >8 mm, or moves it >15 mm without the brush | Taints sample; repeated touches log once | Own choice. Listed in `task.json.prohibited_events` |
| `sample_intake` / `sample_accepted` | Sample rests free of robot and brush contact at ≤0.5 m/s inside its 45 mm-half-width recovery gate for ≥0.10 s | Normally requires sample swept and untainted; adds its seeded mass to source score and +18 benchmark points | Measured gate/rest; own choice dwell. Source score is adapted from the dust-collection objective |
| `sample_rejected` | Unswept or tainted sample is taken in while `tool_policy` is on | No credit; rejection is sticky; sample cannot be accepted later | Own choice anti-cheat rule |
| `latch_pressed` | Latch travels ≥60% of its 15 mm stroke for ≥0.10 s | One attempt per round. If 5/5 samples accepted, seals batch, +10 benchmark points and completes; otherwise `seal_refused` | Measured spring-damped slide; own choice threshold/dwell |
| `sample_left_cell` | A sample stays outside declared cell bounds ≥50 ms | Logged for diagnostics; not itself a score | Own choice administrative audit |
| `timed_out` | Clock reaches 180 s | Administrative stop only, `timed_out=true` | Own choice benchmark limit |

## Kept, changed, left out

- **Kept:** collecting lunar dust, cleaning/processing it with a small brush, storing the batch and making it ready for later shipment. Score is mass-aware and tool-dependent.
- **Adapted:** the game's larger base/depot progression is represented by one stationary pressurised cell and one sealed batch. Five compacted regolith pucks are a rigid-body abstraction of loose dust; this is disclosed and not a granular-material simulation.
- **Own choice:** exact sample count, masses 55–75 g, height 26–34 mm, radius 18 mm, brush 180 g, force/velocity bounds, contact dwells, latch stroke and all benchmark points. Public sources give no robot-ready numeric values.
- **Left out:** combat, visitors, money, multi-room base building, depot shipping traversal, soft dust particles and game assets.
- **Rule switch:** `tool_policy` may be disabled only for the Check-3 ablation. It is ON for every official table row. Basic manipulation has no losing plan, hence `tested_rule` is `null` and `why_no_rule_off` in `task.json` explains N/A for Check 2.

## Scoring, start, and end

- **Source score:** sum of recovered sample masses in grams. This is an explicit task score, not a claim that the original exposes the same formula.
- **Benchmark score:** 18 points per accepted sample (maximum 90) + 10 for sealing all five = 100. Direct shortcut with `tool_policy` off earns 100; with policy on it earns 0.
- **Start:** robot at home with gripper open, brush on dock, five seeded pucks resting on the tray, latch at zero. `start` records exact seeded positions, heights, masses, brush and latch coordinates.
- **Win:** all five samples accepted under normal policy and latch sealed; `completed=true`.
- **Timeout:** 180.0 simulated seconds; used only as an administrative stop for the blocked shortcut and idle plan. The physics uses 0.002 s substeps and 100 Hz control.
- **Terminal behaviour:** `Game.happen` and `Game.tick` are no-ops after `over`; the trial stops when the round ends.
