---
name: game2sim
description: Turns a part of a video game into a robot task in a physics simulator. The goals, rules, levels, and scoring of the game stay, and a robot does by hand what the player did with buttons. Covers choosing a part of a game, writing down its rules with sources, picking the robot, physical actions and events, an original scene, scoring, plans that should win and lose, tests, growing one level into many layouts and levels, and the pull request to the Game2Sim repository. Use it when someone wants to build a robot benchmark, task, or simulation environment from a game or a game idea, to bring a game level into Isaac Lab, MuJoCo, or another simulator, to find out whether a game suits a robot, or to test or review such a task. Written for any game, any robot, and any physics simulator.
license: Apache-2.0
---

# Game2Sim

The game sets the task, and a robot does the work. Keep the goals, the rules, the scoring, and the structure of the level: its areas, its obstacles, and how they connect. Make everything that is seen yourself. Replace the controls: what the player did with a button, the robot does with motion and contact.

```
in the game    a button     the game moves things            event   rule   score
in simulation  the robot    motion and contact move things   event   rule   score
```

The right half stays the same. Every step below protects it.

`SKILL` stands for the folder of this file.

## Before you start

Find out the following. Look in the request, the repository, and the computer first. Ask for the rest in one message, with your suggestion for each point.

1. The game, and the **one part** of it to build. A part has its own goal and its own outcome, such as "load parcels before the time is up". It is a complete level, or one whole round if the game has no levels.
2. A video of this part. It shows the level better than a person can describe it, so ask for one, and look for one yourself if nobody has it.
3. The simulator and its version. If nobody has a preference, we recommend Isaac Sim for its [pictures](references/scene.md#the-renderer). It needs an NVIDIA RTX graphics card. Without one, take what is installed.
4. The robots, if they are given. Otherwise step 2 finds them. The Game2Sim repository asks for three of different models, or for one with a dexterous hand.
5. Where long jobs may run, and what must not run on this computer.
6. Whether the task goes into the Game2Sim repository. If it does, post a proposal before you start step 3, so that others see what you build, see [CONTRIBUTING](https://github.com/primorLee/Game2Sim/blob/main/CONTRIBUTING.md).

Then make the folder. `<game>` is the ID of the game in `catalog.csv`, such as `untitled-goose-game`, or a short name of your own if the game is not in it. Every `TODO` in the folder is something to fill in on the way.

```bash
python SKILL/scripts/new_task.py <game>-<part> --into tasks
```

## How to work

**Stop three times and show the person what you have.** Go on when they agree.

| When | What to show |
|---|---|
| After step 2 | A one-page brief: the part, its rules with sources, what makes it hard, the robots, the winning plan, the losing plan, the shortcut, and what you leave out |
| After the first pass through step 7 | The task built from plain boxes, its results table, and a short video |
| Before you finish the look | One finished spot, seen through the robot's own camera |

**Boxes before looks.** Build the whole task from plain boxes, pass the checks, and make it look real afterward. A layout is cheap to change while it is made of boxes.

**One level before many.** Finish one from the rules to the README. Then grow it: seeds give new layouts, levels give new difficulties, and games give new rules.

**Every number has an origin.** Mark it as source, measured, or own choice. Do not fill a gap with a guess that looks like a fact.

**Nothing is staged.** Objects fall, slip, and break because physics makes them. Never script an accident or a success, and never glue an object to a hand. Set the position of an object during a trial only when a rule makes it appear or vanish.

**Measure, then change one thing.** When something fails, find the first moment at which it went wrong. Write down what you tried and what came out, so that nobody tries it again.

**Keep the state in files.** Keep `NOTES.md` in the task folder up to date: what is done, what is open, and what failed. Another person or assistant can go on from there without this conversation.

## The eight steps

### 1. Extract the rules and the goal

Read [references/rules.md](references/rules.md).

- Check that the part suits a robot: most of the work is done by hand, how well it is done changes the outcome, and it is still the same game without combat and impossible actions.
- [Study the level](references/rules.md#study-the-level) yourself, from a video if you can, and list what it has: areas, obstacles, things, characters, and goals. The scene follows this list, and the review counts how much of it is there.
- Write each rule as an event and what it changes, with its number, unit, and source, in `RULES.md`.
- Record scoring, start, end, other characters, and what the player cannot do.
- Name the ability it tests. This gives you the plan that should win and the plan that should lose.
- Write the rules as code in `env/rules.py`, without any simulator, with one test per rule.

**Done when** the tests pass and both plans, played by the rules alone, end as they do in the game.

### 2. Choose the robot

Read [references/robot.md](references/robot.md).

- Take the simplest base, hand, and number of robots that can do the work, and take a robot that exists.
- If the robot has a gripper, choose [two more robots](references/robot.md#three-robots) of other models for the same level, so that the scene fits all three. Build the level with the first one. A robot with a dexterous hand is enough alone.
- Measure what they can do before you design around them: reach, payload, grip width, speed, turning space.
- Decide what it sees and what it controls. It gets what a player could see, and it may know where the things are. It does not get the winning plan.

**Done when** the robot can reach, hold, and carry every kind of object of the task in an empty scene. **Now stop and show the brief.** If the task goes into the repository, the brief is the proposal. The [form](https://github.com/primorLee/Game2Sim/issues/new?template=propose-task.md) asks for these points and for the things in the scene, the seeds, the length of a round, the assets, the team with the OpenReview ID of each author, and a date for the first video. The person posts it. The proposal also needs a picture of one finished corner of the scene. Make this corner as soon as the boxes of step 4 stand, and add the picture as a comment.

### 3. Design the physical actions

Read [references/physics.md](references/physics.md).

- Replace every button press with a physical action, and name the event it should cause.
- Take or write a detector for each event, in `env/detect.py`. Detectors say what happened. Rules say what it costs.
- Fit sizes, times, and quantities to the robot. Scale all times by one factor. Keep the order of events and the intended difficulty.
- Test each action alone, many times, before you put them together.

**Done when** each action works in a small test scene, and each detector fires once when it should and never when it should not.

### 4. Build the scene

Read [references/scene.md](references/scene.md).

- Follow the list of the level from step 1, area by area, and compare each area with the video, so that a player of the game recognizes it.
- Lay the scene out in plain boxes from code, with every random choice driven by the seed.
- Check that everything can be reached, that every passage is wide enough, and that nothing moves at the start.
- [Model everything that can be seen](references/objects.md): with a weight, with contact, and as soft if it is soft in reality. Only the sky and the far view are left out.
- Make it look real only after step 7 has passed, apart from the one corner that the proposal shows. Keep what is seen apart from what is touched, so the look can change and the results stay. Then play the trials once more with `--again`, because the checker counts the look as code.
- Use one renderer for everything, and one that draws live. Do not render the scene again in Blender.
- Build your own assets, or use ones whose license allows sharing. Use no files from the game.

**Done when** the same seed gives the same start, and the robot can drive to every place it needs without touching a wall.

### 5. Set the score and the end

Read [references/testing.md](references/testing.md), first part.

- Keep the score of the game. Add a second score only if the first is too coarse, and report both.
- Report completion on its own. Set `timed_out` whenever a clock ends the trial, and let the last event say whether the game has this clock or you added it.
- If the game has a time limit, scale it by the factor from step 3. Set a limit of your own last, from measured times on seeds that you will not report: longer than the winning plan needs, shorter than the losing plan needs.

**Done when** `env/trial.py` plays one trial from a seed and returns completion, timeout, time, score, start, and events.

### 6. Write the plans

Read [references/testing.md](references/testing.md), second part.

- Write a winning plan, a losing plan, and a shortcut, in `policies/plans.py`.
- Let them share the same skills, such as drive, grip, and place. They differ in one decision.
- Let the losing plan lose because of that decision, and never because it handles things worse.
- For the shortcut, look for things the game does not allow but physics does: throwing, pushing along the floor, blocking a character, waiting forever.
- Play the shortcut once with the rule that should stop it switched off. It has to work there, or check 3 proves nothing.

**Done when** all three run to the end without help. Basic manipulation needs only a winning plan and a shortcut.

### 7. Test and report

Read [references/testing.md](references/testing.md), third part. Run `check_task.py` once before the trials, clear what it finds in `task.json`, `env/`, and `policies/`, and commit. A later change in `env/` or `policies/` makes all trials old, even a changed comment.

```bash
python SKILL/scripts/run_trials.py tasks/<task-id>
python SKILL/scripts/check_task.py tasks/<task-id> --write
```

After any change to the environment or to a plan, commit it and add `--again` to the first command. Without it, trials that are already in the table are kept. If a run is cut off, start it again with the same command, and it goes on where it was.

- **Check 1.** The winning plan completes every trial, and the losing plan none.
- **Check 2.** With the tested rule switched off and the same seeds, the losing plan completes the trials it lost.
- **Check 3.** The shortcut scores no more than the winning plan, and completes no trial by an event that `task.json` lists under `prohibited_events`. If it ties, read its trace.

When a check fails, read the trace of one failed trial before you change anything. Then go back to step 3 or 4. Report a check that still fails. **After the first pass, stop and show the results.**

**Done when** every result in the README of the task comes from the trial table.

### 8. Prepare the submission

Read [references/report.md](references/report.md).

- Once the look is finished, add [the other two robots](references/robot.md#three-robots), if the level needs them: for each of them, copy the task folder, exchange only the robot and its skills, and play all trials.
- Fill in `README.md`, `RULES.md`, and `ASSETS.md`. Say what is simplified and what was not tested.
- Make two videos. One shows the complete level, won from its start to its end, from the view the game has and with its interface on the screen. The other one shows a trial that loses. Basic manipulation has no losing plan, so its second video shows the shortcut. Each of the other robots needs only the video of a win.
- Run everything once more from a clean copy of the repository, with only the commands in the README.
- Say in `task.json`, under `on_github`, how to set the simulator up on a new computer. GitHub plays every trial again there when the pull request is ready. Write `null` if the simulator needs a graphics card.
- If no pull request is open yet, open a draft. It may open as soon as step 4 is done. Answer every line of its form.
- Go through the seven items of the [self-check](references/self-check.md), one after the other, and repair what does not pass. The last item needs the person. Write the results into the form.
- Run `check_task.py` until it reports no problem, and then mark the pull request as ready for review.

**Done when** someone who has never seen the task can reset it and repeat one row of the table.

## Check a task

Read [references/self-check.md](references/self-check.md) when somebody asks you to check a task. It has seven items, each with its steps, the faults that people have found so far, and when it passes. For their own task, repair what you find, and write the results into the form of the pull request. For the task of another person, repair nothing, and write the report of [references/review.md](references/review.md#the-report). A person decides.

## Then grow it

Read [references/scaling.md](references/scaling.md). Start when the first level has passed step 7.

- Scan a hundred layouts or more by program before you play any of them. Repair the generator when a layout has a problem, and do not drop the seed.
- Play the winning plan on seeds that nobody used while building, and report every result. Leave these seeds out of `task.json`, and they get a line of their own in the results table.
- Add levels that are each hard in a way no other level is.
- Keep the seeds for building, training, and testing apart.

```bash
python SKILL/scripts/scan_layouts.py tasks/<task-id> --seeds 0-159
```

**Done when** the scan finds no problem and the README gives the results on new seeds.

## Do not

- Take models, textures, sounds, map files, or code from the game, or rebuild its characters, its logos, or its artwork.
- Claim a result that nobody ran, or a match with the original game that nobody compared.
- Change a rule to make a plan win, or change the scene or the numbers without writing it down.
- Tell the policy the winning plan, a hint at it, or what no player could know, such as whether its grip holds. It may know where the things are.
- Put passwords, tokens, host names, or paths of your computer into the task folder.
- Download large files, spend money, or publish anything without asking the person first.

## Pages and files

| | |
|---|---|
| [references/rules.md](references/rules.md) | Finding a part, sources, the form of a rule, the seven abilities |
| [references/robot.md](references/robot.md) | Base, hand, number of robots, what to measure, what it sees, three robots for one level |
| [references/physics.md](references/physics.md) | Actions, events, gripping, tools, time steps, fitting the numbers |
| [references/scene.md](references/scene.md) | Layout, seeds, assets, light, what is seen and what is touched |
| [references/objects.md](references/objects.md) | What has to be modelled, and how |
| [references/testing.md](references/testing.md) | Scores, plans, the three checks, tests on GitHub, seeds, many trials |
| [references/report.md](references/report.md) | Videos, the README, the pull request |
| [references/scaling.md](references/scaling.md) | More layouts from seeds, more levels, how to scan and sample them |
| [references/problems.md](references/problems.md) | What goes wrong most often, by symptom |
| [references/self-check.md](references/self-check.md) | Checking a task before you hand it in: seven items |
| [references/review.md](references/review.md) | Comparing a task with its game: ten questions, and the report of a review |
| `assets/task/` | The template of a task folder, copied by `new_task.py` |
| `scripts/` | `new_task.py`, `run_trials.py`, `check_task.py`, `scan_layouts.py`, for Python 3.9 or later with nothing to install |
