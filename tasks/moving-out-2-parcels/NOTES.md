# Work record

- Codex assisted with the implementation, tests, documentation and local recordings. Human verification and independent reproduction are tracked separately. No human work hours were logged.
- The initial one-box pilot completed on CPU with real jaw contact. The first five-box attempt collected one box because the chassis swept through the uncollected row. Approaching from the west before changing lanes fixed that interaction.
- The first detour pilot occasionally brushed previously placed cartons during lateral travel inside the bay. Raising the carry height from 0.22 m to 0.30 m and allowing the lift to settle fixed the observed failures. The timed comparison was then calibrated using development seeds 0–7, before evaluating 200–215.
- In an earlier build on seed 212, the chassis nudged the second carton during the first crossing. The robot later pushed it to the bay, producing a 5/5 score without five proper lifts. We reduced the chassis width from 0.34 m to 0.28 m to clear the entire jitter range. The same 16 seeds were rerun, including 212. A recording test now looks for both fingers supporting each elevated carton in the crossing.
- The host had no MSVC compiler for PyPI's Windows source build. The Windows verification used the conda-forge PyBullet/Bullet 3.25 package (Python distribution metadata 3.2.5), extracted into an isolated workspace environment.
- PR review and original-game outcome comparison remain pending.

## Revision after the scene review

The first corner is [on PR #23](https://github.com/primorLee/Game2Sim/pull/23#issuecomment-8277042467). It has a scanned floor, a shutter dock with a marked flush loading area, a pallet, taped boxes, a complete custom lift with guide rails and camera, and two views. The physics uses a 0.28 m wide mobile chassis and an ideal translation constraint with a 1,250 N force ceiling, a 1.05 m/s reference speed and a 0.32 m/s lift. The 0.18 m load fits the 0.262 m open clearance. At the 24 N per-finger limit and even a conservative friction coefficient of 0.9 the static friction budget is 43.2 N, versus 2.45 N weight. The robot is a simplified fixture, without a manufacturer or validated drive model.

The pallet was moved away from the upper route and given a collision boundary along with the surrounding walls. The seed 200 clearance test covers both plans. All paired trials were regenerated. The two-jaw lift checks apply to all 80 deliveries. There has been no physical robot or game-level comparison.
