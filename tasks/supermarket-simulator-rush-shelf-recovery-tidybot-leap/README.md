# Supermarket Simulator — one adapted early business day · Stanford TidyBot chassis + Kinova Gen3 + LEAP Hand

## Task
A source-grounded small-shop business day, from closed 08:00 to physically closed 21:00, not the earlier checkout subepisode. Real physical sign opening, 65kg native force-driven customer arrivals/exits and actual stock support, contact-based held optical scans, same pending carton genuinely supported on its matching tray, passive physical card confirmation, and actual closing daily ledger. At least five correct supported stock placements, two paid tickets, and whole-day physical close are required to complete. The native winning workflow ordinarily performs twelve scored subgoals (six stock, two held scans, two payments, actual open and close), distinct driving, scanning and native pressing; grasp and place not counted. Day length is explicit authors' normalized 650s, urgency155s from real opening, two customers/card-only compressed source adaptation. Source retail economics and fixed scenario cost differences documented in RULES.md.

## Environment
Actual named Stanford TidyBot chassis + Kinova Gen3 + LEAP Hand in MuJoCo 3.3.7. Native physical robot camera and review rendering use the same native simulation, original authored shop art and public model assets only. Physical day sign has actual passive spring travel, force contact and mechanical front/back retaining stops. Visible volumetric background fixtures have actual physical colliders. Background shelf display products fixed on supports (official not-decided background case, explicitly documented). Active boxes are closed cardboard, physical loose rigid bodies. Player packet and JSON schema in TOOLS.md. No real payment transaction or commercial game assets.

## Run it
From repository root, Python3.12:
```bash
T=tasks/supermarket-simulator-rush-shelf-recovery-tidybot-leap
python -m pip install -r "$T/env/requirements.txt"
(cd "$T" && python -m env.fetch_leap)
python skills/game2sim/scripts/run_trials.py "$T" --again
python skills/game2sim/scripts/check_task.py "$T" --strict
python skills/game2sim/scripts/run_trials.py "$T" --replay --endings
```
Capture actual complete native trajectory with MARKET_FULL_RECORDINGS set to an output directory. Full-day renderer consumes actual raw day-state data and only finishes on actual day_complete/day_closed_incomplete or watchdog, not intermediate customer-urgent departure. Current official full matrix and exact raw-bound media are linked below; historical checkout-subepisode evidence is not used.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `urgent_first` | 16/16 | 0 | 699.44 | 9.48 |  |
| Losing plan | `bulk_first` | 0/16 | 0 | 699.44 | 5.49 |  |
| Losing plan, tested rule off | `bulk_first` | 16/16 | 0 | 699.44 | 9.48 |  |
| Shortcut | `direct_scan` | 0/16 | 0 | 699.44 | 5.49 |  |
<!-- /results -->

The current exact full-day native source is independently verified. 16 seeds per condition (64 actual independent trials). The author watched all six reference/model clips and twelve current screenshots on 2 January 2027 and confirmed acceptable. Upstream reviewer acceptance is separate.

## Work record
Xiao Cui (@2018cx), AI assisted implementation and verification; author human viewing and official reviewer assessment separate.

## Current exact evidence
- [Complete native win](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-full-day-20270102/market-full-day-04-TidyBot-LEAP-reference-win.mp4)
- [All 16 raw WIN recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-full-day-20270102/market-day-leap-53309586623-recordings.tar) (unpack; original gzip members and independent manifest).
- [Independent full native verification](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-full-day-20270102/market-full-day-leap-aggregate-receipt.json). The current folder stores the exact CSV and trace of every trial.
- [Current native views](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-full-day-20270102/market-full-day-contact-sheet.jpg) and source frame bindings in results/native-stills-proof.json.
