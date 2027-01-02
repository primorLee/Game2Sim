# Step 8: Videos, README, and submission

## Record while playing, render later

Write the full state to a file during every trial: all poses, all joints, camera angles, what is held, contacts, the score, each event, and the action in progress. 20 rows per second are enough, and 100 for slow motion. Write the file even when a trial crashes. Keep these files in `recordings/` in the task folder. Git ignores that name, so they stay on your computer.

You can then make videos and maps and find most faults from this file. You can choose the camera afterward, render on another machine, and repeat a picture without playing again. Use the [renderer](scene.md#the-renderer) that also draws what the model sees.

A task for the repository also hands in the recording of one trial for every seed and robot, won or lost. Upload them to the dataset with your large files, and link them in the README.

## The videos

A submission has two videos of the first robot, and one of [each other robot](robot.md#three-robots).

| | What it shows |
|---|---|
| A win | The complete level, from its start to its end, from the kind of view that a player of the game has |
| A loss | A trial that ends by the rule you test, with the moment at which it is decided. For basic manipulation, show the shortcut and what it scores |
| A win with each of the other robots | The same seed as in the first video, so that people can compare them |

- Make them 720p or larger, and at most five minutes long after you speed them up.
- Put a small picture from a camera of the robot into a corner of the main picture.
- Put the interface of the game on the screen: the score, the health, the goal, the time left, and whatever else its player sees. Draw it yourself, without files from the game.
- Take real trials from the table, and show the plan and the seed on the screen too.
- Show at least one accident if the task has any. A video without a mistake does not show that the rules work.
- Speed up the long drives. Go back to normal speed two seconds before anything that matters, and write the factor on the screen.
- Try the whole chain on five seconds first: play, render, cut, label. Then start the long render.
- Export 24 frames from the finished video and look at them side by side. Check every number on the screen against the table.
- Say what is simulated and what is only drawn, such as smoke or light beams.

Put files over 10 MB on a video site or into the dataset with your assets, and link them.

## The README

The template asks for everything a reviewer needs. Write it for someone who has never seen the game.

- Start with the task in three sentences: what the robot does, how it wins, and why it is hard.
- Let the script fill in the results table. Never type a number that a file already has.
- **Kept, changed, left out.** Link the table in `RULES.md` that you began in step 1.
- **What is simplified.** List what cannot slip, tip, break, or spill, and what is only drawn. Name every ideal part, such as a base that cannot tip.
- **What was not tested.** The usual ones are a comparison with the original game, a learned policy, and a real robot. One line each is enough.

Do not write that a plan wins in the original game unless you played it there. Do not call a difficulty the same as in the game unless you compared it.

## Before the pull request

1. Clone the repository into a new folder, and follow your own README word by word.
2. Run a replay of a few trials, then the checker:

```bash
python SKILL/scripts/run_trials.py tasks/<task-id> --replay --seeds 0-2
python SKILL/scripts/check_task.py tasks/<task-id>
```

3. Try the commands under `on_github` in `task.json` in a new environment, because GitHub plays all trials again with them, see [testing.md](testing.md#tests-on-github).
4. Search the folder for names of machines, paths, tokens, and mail addresses. The checker finds the common ones.
5. Look at every picture and video once more. Paths and names also show up in window titles.
6. Go through the seven items of the [self-check](self-check.md), and repair what does not pass.
7. Answer every line of the form in the pull request. Name the reviewer's fastest way to repeat one trial, with the time it takes and the hardware it needs.

If it is not open yet, open it as a draft. Mark it as ready for review when the checker reports no problem. The two reviewers work with [REVIEW.md](https://github.com/primorLee/Game2Sim/blob/main/REVIEW.md), so read it before they do.

## Done when

- [ ] A person who has never seen the task can reset it and repeat one row of the table.
- [ ] Every number in the README comes from a file in the folder.
- [ ] The simplified parts and the untested claims are listed.
- [ ] `check_task.py` reports no problem, and the README explains every failed check.
