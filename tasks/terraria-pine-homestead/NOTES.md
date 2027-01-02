# Development and limitations

The first moving-base prototype drifted sideways enough to miss the door. The controller now compensates the base's lateral position at each arm target. A missing loaded return in the iiwa script caused an early bench failure. The current script drives back on all three arms. The Panda bench could catch in a floor seam, and the optional table could slip at pickup. We slowed the inner bench approach and moved the interfering table slot for all three arms. The trial table reports the final configuration. These earlier observations are outside that table.

The test for saved transport checks wheel travel separately from the 20 cargo trajectories. Download win-0.npz as described in ASSETS.md before running the tests to enable the trajectory test. The reference plan uses the public stock manifest and measured base pose. No perception model, general-purpose planner, or real-world validation is claimed.

## Replay follow-up

Previously any unrecognized name fell through to the 27-command construction sequence. Now `nothing` emits no commands and the simulator runs its ordinary hold controller until timeout. A mistyped plan fails explicitly. The tests exercise a shortened physical timeout and the upstream CLI was also run at the full 490 s limit.

The expanded matrix exposed a bench placement failure on seed 12. The arm now slows its inner-rack transfer when the tall door is next to the bench. The predicate uses the initial item positions. The scoring and settlement conditions are unchanged.
