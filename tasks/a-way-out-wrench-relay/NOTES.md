# Workshop relay review notes

## The brief

Build the workshop portion of Wrench Relay from A Way Out. The source motivates a two-player exchange. This version tests route selection and the handover separately. Both the direct plan and the sequential control physically reach the receiver's tray. Compare the contact histories to tell whether the receiving arm took the load before the sender let go.

The [public brief](https://github.com/primorLee/Game2Sim/issues/167) records the scope, pilot images and planned checks.

## Measurements of the robot

These are measurements in the paired workcell. The force estimates use seed 0, with contacts read at the 500 Hz simulation rate. Recorded extrema across the four conditions use 20 Hz sampling and can miss faster changes.

| Measure | Observed in simulation | Design comparison |
|---|---|---|
| Grip | The 42 g free tool weighs 0.412 N. Median friction capacity is 3.41 N during presentation and 3.35 N during extraction. | `forces.py` sums normal forces times the sliding coefficient, 1.3 for the pads. This is a bound on sliding friction. The off-centre load also creates a turning moment, so the transfer is checked directly. |
| Push | 2.07 N median normal force at the bin during contact. Peak 9.46 N. Smallest peak travel across 64 trials was 231.57 mm. | A 360 g sliding body, 0.55 N friction loss and 3 N s/m damping. The vent-clear threshold is 190 mm. The base stays fixed. |
| Reach | The handoff centre for each gripper is 617.6 mm horizontally from its base. In 100 layouts the opposite station centre was at least 991 mm away. | The pickup TCP height is 35 mm, the handoff is at 149 mm and the release target is at 44 mm. No floor or shelf pickups. |
| Grip width | Each raised grip is 52 mm across the closing axis. The Panda opens to 80 mm. | The grip points are 240 mm apart. The tool spans about 400 mm end to end and travels lengthwise through the divider. No doorway or base turn. |
| Speed | Peak sampled arm speed was 0.932 rad/s. Deepest sampled contact was 0.530 mm. | Seven Menagerie drives per arm with 87 Nm limits on the first four joints and 12 Nm on the last three. Smooth joint interpolation and velocity/weight bias compensation. |
| Motion time | The sender closes for 0.55 s, lifts for 1 s and offers the tool over 1.4 s. Receiver closure is 0.6 s. | The winning exchange needs only 20.37 simulated seconds. The 120 s watchdog is separate from the alarm and overlap rules. |

## Done

The [seed-0 trace](results/traces/win-0-0.jsonl) records bin clearance at 2.44 s, lift at 7.37 s, vent presentation at 10.30 s and a shared grip at 13.29 s. The receiver clears the opening alone at 17.12 s. Tray delivery completes at 20.37 s. A [sequential pickup](results/traces/shortcut-0-0.jsonl) registers an unattended sill rest at 12.00 s and a failed handover at 22.56 s.

- Run `python audit.py` after the four-condition replay. It checks every local NPZ against its event log and table row and counts consecutive frames with all four tool contacts directly from geometry pairs. Each successful recording has 11 consecutive samples at 20 Hz. These sampled contacts support the separate 100 Hz detector check. The alarm and the sequential failures have no such overlap. Use normal Python with assertions enabled.
- Run `python forces.py` to repeat the force measurements without writing a trial. Use `python diagnostics.py` to regenerate [the additional tests](results/diagnostics.csv). It runs both single-arm controls with the inactive partner holding its starting command, relaxes the handoff for the sequential pickup, tries 16 extra seeds, and runs an idle episode. These single-arm controls test the baseline script. They do not exhaust all possible single-arm policies.
- From the repository root, `python skills/game2sim/scripts/scan_layouts.py tasks/a-way-out-wrench-relay --seeds 0-99` regenerates [the layout scan](results/layouts.csv). Reach at the fixed exchange point is intentionally the same across all layouts.

To verify the public evidence from this directory, the following optional download needs no account. Load NPZs with `allow_pickle=False`. The camera mounts are part of the model. Their transforms follow from the recorded positions, and the visual state restores indicator lights.

```bash
ROOT=https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/27f4dede62488251af94b2705b0b0e5d657ef28f/wrench-relay
mkdir -p downloads/records
curl -fsSL "$ROOT/SHA256SUMS" -o downloads/SHA256SUMS
for file in win.mp4 lose.mp4 shortcut.mp4 records/win-{0..15}.npz; do
  curl -fsSL "$ROOT/$file" -o "downloads/$file"
done
(cd downloads && sha256sum -c SHA256SUMS)
python audit.py --archive downloads/records
```

To render locally, use FFmpeg with libx264 on PATH or set `FFMPEG` to its executable. The inset switches from the sender overview to the receiver wrist during a direct exchange.

```bash
MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python render.py downloads/records/win-0.npz downloads/replay.mp4
```

## Failed, and why

The first receiver approach hit the upper frame. Increasing grip separation from 200 to 240 mm and changing the lintel clearance freed the palm. When the fork and ring acquired collision shapes, the fork caught the sill during pickup on seeds 2 and 3. Both affected the same physical layout. Moving the pickup outward and separating the bases to 1.432 m restored reach and clearance. An intermediate layout was too close to the sender base for the top-down solver. The final scan and additional transfers use the corrected spacing.

In the idle check, floating-point time ended just below 120 s. The reported duration rounded to 120 but the watchdog used the unrounded value. Commit `171f10e` uses the same six-decimal clock for both. The 64 benchmark trials and 65 additional runs were repeated. The three video source recordings matched the new seed-0 data in every array and metadata field.

## Open

The scripted coordinator uses known poses and both roles. The interface supplies per-arm visual and proprioceptive observations but no learned or decentralized policy was evaluated. A position-based alarm and the overlap requirement stand in for interactions in the game. The walkthroughs give no numerical threshold for either. Physical robot transfer and gameplay equivalence are unverified.
