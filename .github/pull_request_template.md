<!-- For a small fix, describe it in a sentence or two and delete the rest. -->
<!-- For a task, answer every line. An AI reads this form first, together with your pictures, videos, and code. Then a person decides. "None" and "not yet" are answers too. -->

## Task

- Proposal: #
- Task folders, one for each robot, the commit to review, and the version that `results/trials.csv` names:
- AI assistant and model, with the version:
- OpenReview ID of each author, such as `~First_Last1` ([create one](https://openreview.net/signup) now, because a new one can take two weeks):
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
- Links to the videos, a win of the complete level from its start to its end, a loss (for basic manipulation, the shortcut), and a win with each of the other robots:
- What looks least real so far:

## Simulation

- Simulator, and the robots with their model names, at least three, or one with a dexterous hand:
- Types of robots, if they differ, such as gripper and dexterous hand:

## Things in the scene

Everything that can be seen has a weight and can be touched, and what is soft in reality is computed as soft, see [what has to be modelled](https://github.com/primorLee/Game2Sim/blob/main/skills/game2sim/references/objects.md).

- Soft things in the scene, such as cloth, leaves, rope, paper, and oranges, and what computes each of them:
- Liquids, plants, clothes, and things in the background that are fixed, and how you model each of them:

## Self-check

Your AI goes through [the seven items](https://github.com/primorLee/Game2Sim/blob/main/skills/game2sim/references/self-check.md) one by one, repairs what does not pass, and fills in this table with yes, no, or not checked. Any assistant can do it.

| | Item | Passed | Result |
|---|---|---|---|
| 1 | Everything is there | | |
| 2 | The trials repeat | | |
| 3 | No points without the work | | |
| 4 | The things are real | | |
| 5 | A model can play it | | |
| 6 | It is like the game | | |
| 7 | A person has looked at it | | |

- The evidence, a file `results/self-check.md` in the folder of the first robot:
- What has no yes, with the number of the item, and why it stays like this:
- Links to a video and the recording of the best trial of each model in item 5:

## Run it

- The fastest way to repeat one trial, such as `run_trials.py tasks/<task-id> --replay --only win --seeds 0`, with the time it takes and the hardware it needs:
- Commands for the winning plan, the losing plan, the losing plan with the tested rule off, and the shortcut, as they apply:
- Link to the recordings, one trial for every seed and robot:
- What was checked in the original game, and what is not verified yet:

## Checks

- [ ] `python skills/game2sim/scripts/check_task.py tasks/<task-id>` reports no problem, and the README explains every check that does not pass.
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
