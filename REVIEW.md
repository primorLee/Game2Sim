# Review a task

Record two reviews against the same commit. Aim to give a first answer within three days after the pull request is marked as ready, and a decision within two weeks. A reviewer who writes both reviews of a task earns 2 [points](AUTHORSHIP.md#points), or 1 for a [first review](#who-can-review). A reviewer should be independent of the submitted implementation. If a maintainer wrote the task, assign an outside reviewer. Read untrusted code before you run it, and use an isolated test environment without credentials.

## Who can review

1. **Authors of an accepted task** can review at once.
2. **If you are still building your first task,** and we have confirmed your proposal or you have opened a pull request with it, start with a first review. A maintainer checks it against the pull request. If it holds, it earns 1 point. From then on you review on your own, and each review earns 2 points.
3. **Everybody else** starts with [a proposal](https://github.com/primorLee/Game2Sim/issues/new?template=propose-task.md).

Say in the [discussions](https://github.com/primorLee/Game2Sim/discussions) which simulators you can run and on which computer. A maintainer then assigns you a task.

**A review counts if you**

- replayed at least one trial that wins and one that loses on your own computer, and wrote down the commit, the machine, and the results,
- opened the source of every rule,
- counted the scored sub-goals and the kinds of action,
- watched the videos of all robots, opened one of the recordings, and said whether the scene looks as real as [a task needs](CONTRIBUTING.md#what-a-task-needs),
- came to a decision of your own, with reasons. An AI assistant may help, if you say what it did.

**Do not review** your own tasks, tasks of your team or lab, or tasks of the same game as yours. Two people do not review each other's tasks.

When you review on your own, we do not repeat your work. A maintainer reads your decision, watches the videos, and merges. A review that was written without this work earns nothing, and its author no longer reviews. If you have not given a first answer three days after you took a task, we pass it on.

## First, an AI looks

Before a person reviews a task, an AI goes through the seven items of the [self-check](skills/game2sim/references/self-check.md) with the form of the pull request, the pictures, the videos, and the code. The AI of the authors has done the same before, and its results stand in the form. A maintainer posts the new results in the pull request.

The AI decides nothing. Each item says when it passes. Check its answers, and come to your own decision. It finds little by itself, and much more once it knows what to look for. So when you find a fault that it missed, add it to the known faults of the item that should have found it, and it will look for it in every other task.

## Review A · Reproduction

**GitHub does most of this by itself.** Once a pull request is ready, the job **Replay** sets up the simulator on a new computer and plays every trial again. Only the pull request of somebody who is new to GitHub itself waits until a maintainer clicks **Approve workflows to run**. Read the changed files before you click. The page of the job has the results.

If `on_github` in `task.json` is `null`, or if the page of the job says **Not checked here**, a reviewer plays the trials:

- Record the commit, simulator build, machine, dependencies, access to assets, and commands.
- Start from a clean checkout and repeat the winning plan with only the documented commands. The command that downloads the assets has to work without an account and to name a fixed version.
- Replay the seeds declared in `task.json`. Check the traces, including those of failed trials, against the results table.
- Run one trial with a policy that does nothing, connected in the way the README describes for the policies of other people. `run_trials.py --try nothing` does this in a folder made from the template.
- Record the help you needed, your changes, and every number that differs. Confirm that the task needs no passwords or files that only its authors have.

## Review B · Measurement

- Look at the same level in the game, and check the AI's answers to the [ten questions](skills/game2sim/references/review.md#the-ten-questions). Say which ones you see differently, and why, and where the result in the form is too good.
- Read `results/self-check.md`. It gives a reason for everything that does not pass, and you decide whether each one is good enough.
- Check the source of each rule and the reason for each change. Verify scoring, units, handling of timeouts, and termination.
- Inspect the shortcut. Check that `prohibited_events` in `task.json` lists everything that `RULES.md` forbids, because the checker looks for nothing else. If the shortcut ties with the winning plan, read its trace for a forbidden action. Play it once with the rule that stops it switched off, because a clumsy script proves nothing.
- Confirm that the winning and losing plans use the same low-level skills and differ in one decision. Switch the tested rule off and replay the losing plan with the same seeds. When rules cannot be separated, test each part on its own.
- If the task offers many layouts, scan them again, and play a few seeds that the authors did not report.
- Count the scored sub-goals and the kinds of action of the winning plan in its traces. [A task needs](CONTRIBUTING.md#what-a-task-needs) at least five sub-goals and three kinds in every trial, and at least 16 seeds. Simple grasping and placing do not count as kinds.
- Check that [three robots of different models](CONTRIBUTING.md#what-a-task-needs), or one robot with a dexterous hand, play the level with all trials, that all of them exist, and that only the robot and its skills differ between their task folders.
- Watch the videos. One of them shows the complete level, won from its start to its end, with the interface of the game on the screen. Check that the scene looks as real as [a task needs](CONTRIBUTING.md#what-a-task-needs), and open one of the uploaded recordings. Check that a model can play the task in the way the README describes, and that [one renderer](skills/game2sim/references/scene.md#the-renderer) draws its pictures and the videos.
- For basic manipulation, require the winning plan and the shortcut check. Record why the other checks do not apply. Such a task may be shorter, and it earns half the points.

## Decision

Use **accept**, **revise**, **defer**, or **decline**, with reasons and open limitations. Defer means that the task has to wait for something its authors cannot fix now, such as a license that is still open. Decline a task that still fails a review after two rounds of changes. If several pull requests build the same part, review the one that was [finished first](CONTRIBUTING.md#1-claim-one-part-of-a-game).

Merge only after both reviews pass and the origin of every asset is documented. A review can pass although one of the three checks does not, if the reviewer accepts the reason that the README gives. Use a merge commit, so that the version named in the results stays in the history. Disagreements go to a maintainer with no conflict of interest. Test again whatever a change affects.

**What each label means.** A maintainer puts these labels on the pull request.

- **Simulation reproduced.** GitHub or an independent reviewer repeated the reported simulation results. Report which checks ran, including negative results. This label says nothing about the original game.
- **Same outcome in the game.** Both plans were also played in the original game, and each ended there as it did in simulation. In simulation, the winning plan completes every trial and the losing plan none. If evidence is missing or inconsistent, say what is missing.
- **Accepted.** Both reviews passed, and the task is merged. This gives its authors their points for the paper, so check before the merge that the README names them, three at most, and says what each one did. If the task earns [extra points](AUTHORSHIP.md#points), a maintainer says why and writes its points into a comment such as `Points: @name 8` before the merge, and the progress board counts them.

An automatic check looks first at every open pull request and proposal, except for drafts, claimed proposals, and proposals with an open pull request. It puts on one of two labels of its own. **Incomplete** means that parts are missing, and a comment names them. **Needs review** means that nothing on its list is missing, so begin with these. Look first at what the form says below the table of the self-check: an item without a yes has a reason there, and you decide whether it is good enough. If you ask for a change, say which one and put **revise** on, every time. The check takes it off when nothing is missing and the author has changed something since. If the check is wrong, add **checked by hand**, and the task counts as complete.

## Paste into the pull request

```
Reviewer and role
Commit and machine
Commands, seeds, and observed results
Differences from the results in the README
What the evidence supports, and limitations
Requested fixes
Decision
```
