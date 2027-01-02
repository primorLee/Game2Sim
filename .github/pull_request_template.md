<!-- For a small fix, describe it in a sentence or two and delete the rest. -->
<!-- For a task, answer every line. An AI reads this form first, together with your pictures, videos, and code. Then a person decides. "None" and "not yet" are answers too. -->

## Task

- Proposal: #
- Task folders, one for each robot, the commit to review, and the version that `results/trials.csv` names:
- AI assistant and model, with the version:
- What changed since the last review, if there was one:

## Level

- Game and level, with a link to a video or a page that shows this level:
- What a player of the game would recognize:
- Lines of "Kept, changed, left out" in `RULES.md`: how many are kept, changed, and left out, such as 10, 5, and 5:
- How points are won and lost, and where the screen shows it:
- Scored sub-goals and kinds of action of the winning plan in one trial, without grasping and placing:

## Pictures

- What draws the pictures for the model, and what draws the videos:
- One picture each of the whole scene, a close-up of what the robot handles, the robot at work, and what the model sees:
- Links to the videos, a win and a loss (for basic manipulation, a win and the shortcut), and a win with each of the other robots:
- What looks least real so far:

## Simulation

- Simulator, and the robots with their model names, at least three:
- Types of robots, if they differ, such as gripper and dexterous hand:
- What the robot touches or moves that has no weight or no contact:
- Soft things that the robot handles, and what computes them:

## Run it

- The fastest way to repeat one trial, such as `run_trials.py tasks/<task-id> --replay --only win --seeds 0`, with the time it takes and the hardware it needs:
- Commands for the winning plan, the losing plan, the losing plan with the tested rule off, and the shortcut, as they apply:
- Link to the recordings, one trial for every seed and robot:
- What was checked in the original game, and what is not verified yet:

## Checks

- [ ] `python skills/game2sim/scripts/check_task.py tasks/<task-id>` reports no problem, and the README explains every check that does not pass.
- [ ] I answered [the ten questions](https://github.com/primorLee/Game2Sim/blob/main/skills/game2sim/references/review.md#the-ten-questions) about my own task first, or let my AI assistant do it.
- [ ] I documented the robot, what it sees and controls, and every rule I changed or added.
- [ ] I listed where each asset comes from and what its license allows.
- [ ] The README names the authors of the task, three at most, and says what each one did. I verified any work done with AI.
- [ ] Everybody named there agrees to publish this work under the [Apache License 2.0](https://github.com/primorLee/Game2Sim/blob/main/LICENSE).
- [ ] I included failures and runs that did not repeat.
- [ ] I left out passwords, private contact details, and files of the original game.

## For reviewers

- Review A, reproduction:
- Review B, measurement:
- Decision, reasons, and open limitations:
