# Reproduction notes

## The brief

Turn the Gourmet Chef achievement into a test of when to replenish a shared resource. A single Panda performs two tap presses and five physical transfers. One fill before each cook succeeds. A second press into an already full pot is wasted. The task isolates water use and ingredient identity from other kitchen activities.

The contributor requested a MuJoCo task with a visually detailed scene, evidence for a standard task and a review before submission. The adaptation and parameter choices are documented in [RULES.md](RULES.md). The proposal is the public record of scope and any maintainer feedback.

## Measurements of the robot

These are simulator checks in the working scene, with the seed-0 winning controller for force measurements. They do not establish a hardware payload rating.

| Measure | Observation | Basis for the design |
|---|---|---|
| Grip | 60 g for each food and can, weighing 0.589 N. Median weaker-finger normal forces ranged from 0.827 to 0.840 N. Median two-pad friction bounds were 2.19–2.20 N. | Friction coefficient 1.3. The ratio of median capacity to weight is about 3.7. |
| Press | Least peak travel across 64 runs was 8.35 mm | The detector needs 6 mm of a 10 mm stroke for 30 ms. The 320 N/m return spring needs 1.92 N at that point before damping and gravity. No mobile-base push is required. |
| Reach | The furthest centre in the layout scan is 572.6 mm from the base axis. The smallest separation between scanned stations is 142.7 mm. | Pre-grasp TCP height is 178 mm. Table grips are at 45 mm, and the pot pickup is at 75 mm. There are no floor or overhead pickups. |
| Clearance | 80 mm maximum opening, 34 × 36 mm grip section, maximum load width 40 mm | Top-down grasps leave clearance for both fingers. The base never turns or passes through a doorway. |
| Speed and limits | Peak recorded arm speed was 1.5906 rad/s across all 64 trials. The seed-0 carry peak at 500 Hz was 0.848 rad/s. | The Menagerie actuator limits are 87 Nm on joints 1–4 and 12 Nm on joints 5–7. The arm controller uses smooth interpolation with gravity and velocity bias compensation. |
| Timing | 0.55 s to close, 1.00 s to lift, 0.60 s for final placement, 0.45 s to release and 0.45 s to depress the cap | Transport takes at least 1.05 s, or 1.35 s from the pot to the plate. The 180 s watchdog is separate from the tested rule. |

Run `python grip.py` to read normal forces from the solved contact constraints at every carry step. It sums the individual normal forces times their contact friction coefficients. This is a Coulomb upper bound. There are brief one-sided or reduced-force samples during motion, so the median is not a guaranteed minimum. The deepest sampled contact in the 64 recordings was 0.960 mm. The 20 Hz logs can miss faster motion.

## Done

The official runs in [trials.csv](results/trials.csv) use simulator commit `c3ba195`. Every condition for a given seed shares its start. Compare [win 0](results/traces/win-0-0.jsonl) with [loss 0](results/traces/lose-0-0.jsonl).

Batch one finishes at 19.49 s. The can clears the pot at 25.00 s and rests on the plate at 27.40 s. The tap supplies a fresh dose at 31.66 s. At 47.44 s, corn and the same can are both inside the pot. The second cook completes at 48.64 s. The other plan ends with both items in a dry pot at 50.804 s.

- `python audit.py` checks completeness, trace times, terminal events, detector evidence and scores against full local state logs after a replay. It uses Python assertions, so run it without `-O`.
- `python diagnostics.py` regenerates [diagnostics.csv](results/diagnostics.csv). The extra seeds all succeed. The shortcut succeeds on every official seed only in the diagnostic with `containment` disabled. An idle arm times out. These checks are separate from the official table.
- From the repository root, `python skills/game2sim/scripts/scan_layouts.py tasks/job-simulator-soupception --seeds 0-99` regenerates [layouts.csv](results/layouts.csv). The generator varies the order and locations of food and the staging point.

To verify the published sample independently, run these commands from this task directory in the environment from the README. The download is optional. It uses a pinned Git revision and does not require an account.

```bash
ROOT=https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/1c193bf64ea517ec6c8049e3836d4f71fe6009f0/soupception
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

The early pipe geometry intruded into a carry path. Lowering the pipe by 46 mm and including matching rigid capsules removed that interference. Failure handoffs initially copied the last 100 Hz detector timestamp, leaving a 2–8 ms gap to the final physics frame. The handoff now uses the 500 Hz physics clock. All 64 trials and the additional checks were rerun.

## Open

A binary water state cannot test pouring accuracy. The guides also disagree about the extra food for the second batch. This benchmark uses the two-item variant. A different recipe or flow model would need its own comparison. No training, original-game replay or physical-robot validation is claimed. The two independent review decisions belong to the project.
