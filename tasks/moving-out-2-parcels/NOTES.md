# Work record

- Codex assisted with the implementation, tests, documentation and local recordings. Human verification and independent reproduction are tracked separately. No human work hours were logged.
- The initial one-box pilot completed on CPU with real jaw contact. The first five-box attempt collected one box because the chassis swept through the uncollected row. Approaching from the west before changing lanes fixed that interaction.
- The first detour pilot occasionally brushed previously placed cartons during lateral travel inside the bay. Raising the carry height from 0.22 m to 0.30 m and allowing the lift to settle fixed the observed failures. The timed comparison was then calibrated using development seeds 0–7, before evaluating 200–215.
- In an earlier build on seed 212, the chassis nudged the second carton during the first crossing. The robot later pushed it to the bay, producing a 5/5 score without five proper lifts. We reduced the chassis width from 0.34 m to 0.28 m to clear the entire jitter range. The same 16 seeds were rerun, including 212. A recording test now looks for both fingers supporting each elevated carton in the crossing.
- The host had no MSVC compiler for PyPI's Windows source build. The Windows verification used the conda-forge PyBullet/Bullet 3.25 package (Python distribution metadata 3.2.5), extracted into an isolated workspace environment.
- PR review and original-game outcome comparison remain pending.
