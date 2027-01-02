# Two starter ideas

Both use an original scene and one wheeled robot with a gripper, and both are small, for practice. To be merged, an idea has to grow into a complete level and meet [what a task needs](CONTRIBUTING.md#what-a-task-needs), such as three robots of different models. A level of washing is basic manipulation and earns half the points, and the parcels need at least five deliveries and three kinds of action. The tests below are our own. Before you write that a task matches its game, document what you observed there and which rules you added.

## Wash a panel

Catalog entry: PowerWash Simulator, basic manipulation

The gripper holds a nozzle, and the robot cleans the visible face of a panel. A solid barrier stands in front of a part of the panel in every trial, because one seed has to give every plan the same start. Track the fraction of the surface that an unobstructed spray has reached, and choose a completion threshold before you run the trials. The winning plan drives around the barrier and reaches the whole face. The shortcut stays in front of the barrier and sprays straight at it, to test whether a blocked spray still earns points. Give every area that is cleaned through the barrier an event of its own, and list this event in `task.json` under `prohibited_events`. The table then shows it even when the final score does not change.

Task ID: `powerwash-simulator-panel`. [Propose this task](https://github.com/primorLee/Game2Sim/issues/new?template=propose-task.md&title=%5BProposal%5D+PowerWash+Simulator%3A+wash+a+panel)

## Load parcels before a deadline

Catalog entry: Moving Out 2, time pressure

Build an original loading area with a marked destination and two parcels, which stand in for the furniture of the game. Keep the robot controller fixed. Compare a short route with a detour. Record a time limit before the evaluation, then repeat the same initial states without that limit. Check that a parcel does not count as delivered when it only passes through the destination. Record a timeout that you added separately from a loss under the rules of the game.

Task ID: `moving-out-2-parcels`. The [worked example](examples/parcels-toy) shows the same idea without physics. [Propose this task](https://github.com/primorLee/Game2Sim/issues/new?template=propose-task.md&title=%5BProposal%5D+Moving+Out+2%3A+load+parcels+before+a+deadline)
