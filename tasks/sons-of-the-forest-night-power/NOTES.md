# Reproduction notes

## The brief

Turn the solar lighting mechanic into a wiring choice with delayed feedback. The lamps are visible at both endpoints of a paired trial. The same Panda transfers a single battery and five bulbs, then presses one switch. If the lamp lead changes sides and the policy ignores it, a successful day test hides a night failure. The benchmark isolates this decision from shelter construction and wood gathering.

The contributor requested a MuJoCo task with a visually detailed scene, evidence for a standard task and a review before submission. The adaptation and parameter choices are documented in [RULES.md](RULES.md). The proposal is the public record of scope and any maintainer feedback.

## Measurements of the robot

These are simulator checks in the working scene, with the seed-0 winning controller for force measurements. They do not establish a hardware payload rating.

| Measure | Observation | Basis for the design |
|---|---|---|
| Grip | 100 g battery, 60 g per lamp. The battery weighs 0.981 N. Median weaker-finger normal force was 0.817 N and the two-pad friction bound was 2.195 N. | Friction coefficient 1.3. The ratio of median capacity to weight is 2.24 for the pack and about 3.7 for a lamp. |
| Press | Least peak travel across 64 runs was 8.32 mm | The detector needs 6 mm of a 10 mm stroke for 30 ms. The 320 N/m return spring needs 1.92 N at that point before damping and gravity. No mobile-base push is required. |
| Reach | The furthest centre in the layout scan is 590.1 mm from the base axis. The smallest separation between scanned stations is 94.4 mm. | Pre-grasp TCP height is 178 mm. Table grips are at 45 mm. There are no floor or overhead pickups. |
| Clearance | 80 mm maximum opening, 34 × 36 mm grip section, maximum load width 64 mm | Top-down grasps leave clearance for both fingers. The base never turns or passes through a doorway. |
| Speed and limits | Peak recorded arm speed was 1.5904 rad/s across all 64 trials. The seed-0 carry peak at 500 Hz was 1.327 rad/s. | The Menagerie actuator limits are 87 Nm on joints 1–4 and 12 Nm on joints 5–7. The arm controller uses smooth interpolation with gravity and velocity bias compensation. |
| Timing | 0.55 s to close, 1.00 s to lift, 0.60 s for final placement, 0.45 s to release and 0.45 s to depress the cap | Transport takes at least 1.90 s for the battery and 1.05 s for each bulb. The 180 s watchdog is separate from the tested rule. |

Run `python grip.py` to read normal forces from the solved contact constraints at every carry step. It sums the individual normal forces times their contact friction coefficients. This is a Coulomb upper bound. There are brief one-sided or reduced-force samples during motion, so the median is not a guaranteed minimum. The deepest sampled contact in the 64 recordings was 0.684 mm. The 20 Hz logs can miss faster motion.

## Done

The official runs in [trials.csv](results/trials.csv) use simulator commit `8f0536a`. Every condition for a given seed shares its start. Compare [win 0](results/traces/win-0-0.jsonl) with [loss 0](results/traces/lose-0-0.jsonl).

The pack connects at 6.96 s in the winning run. The fifth bulb settles at 44.58 s. All five lamps light at 48.71 s and remain on through sunset at 51.71 s and the end at 56.71 s. The other dock also gives five lit lamps at activation. They go out at its sunset.

- `python audit.py` checks completeness, trace times, terminal events, detector evidence and scores against full local state logs after a replay. It uses Python assertions, so run it without `-O`.
- `python diagnostics.py` regenerates [diagnostics.csv](results/diagnostics.csv). The extra seeds all succeed. The shortcut succeeds on every official seed only in the diagnostic with `terminals` disabled. An idle arm times out. These checks are separate from the official table.
- From the repository root, `python skills/game2sim/scripts/scan_layouts.py tasks/sons-of-the-forest-night-power --seeds 0-99` regenerates [layouts.csv](results/layouts.csv). There are 50 pairs of starting poses with complementary wired circuits.
- Optional RGB check from the repository root: `MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python skills/game2sim/scripts/run_trials.py tasks/sons-of-the-forest-night-power --try camera_choice --seeds 16-19`. A calibrated crop tests the red lead between the two outlets. Moving the camera would invalidate that crop.

To verify the published sample independently, run these commands from this task directory in the environment from the README. The download is optional. It uses a pinned Git revision and does not require an account.

```bash
ROOT=https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/1c193bf64ea517ec6c8049e3836d4f71fe6009f0/night-power
mkdir -p downloads/records
curl -fsSL "$ROOT/SHA256SUMS" -o downloads/SHA256SUMS
for file in win.mp4 lose.mp4 records/win-{0..15}.npz; do
  curl -fsSL "$ROOT/$file" -o "downloads/$file"
done
(cd downloads && sha256sum -c SHA256SUMS)
python audit.py --archive downloads/records
```

To render a published record locally, set `FFMPEG` to an FFmpeg executable with libx264 or put it on the path. This command needs a working EGL implementation. The score, inset and lighting are reconstructed from the logged state.

```bash
MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1 python render.py downloads/records/win-0.npz downloads/replay.mp4
```

## Failed, and why

The initial simplified Panda displayed holes at split mesh seams. Welding before decimation preserved the silhouette. A cached sky texture kept the forest bright at dusk, so the camera now refreshes it when the light state changes. The first 130 g pack completed trials but gave only a 1.73× nominal grip margin. Replacing its 95 g base with a 65 g base increased the margin, and the benchmark, extra seeds and renderings were repeated.

## Open

There are only two prewired circuit choices. A visual policy could learn a colour cue instead of reasoning about wiring. A useful transfer test would vary insulation colours, camera placement and topology. No training, original-game replay or physical-robot validation is claimed. The two independent review decisions belong to the project.
