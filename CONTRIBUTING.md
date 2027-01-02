# Contribute a task

A contribution is one complete level of a video game, or one whole round if the game has no levels, rebuilt as a robot task that others can run and check. The [Game2Sim Skill](skills/game2sim/SKILL.md) leads you and your AI assistant through all of it. The [questions and answers](https://game2sim.com/qa/), in English and Chinese, say what people ask most often and what we most often ask them to change.

| Step | What you do | What we do |
|---|---|---|
| [1. Claim](#1-claim-one-part-of-a-game) | Open a proposal, so that others see what you build | Say whether the part fits. We aim to answer within a week |
| [2. Build](#2-build-the-task) | Build the task folder with the Skill | Answer questions in the issue |
| [3. Check](#3-check-it) | Run the three checks | The same script runs on GitHub for every pull request |
| [4. Pull request](#4-open-a-pull-request) | Open a draft early, let your AI go through the [self-check](skills/game2sim/references/self-check.md), and mark the pull request ready when nothing is missing | GitHub plays your trials again, an AI goes through the same self-check, and a reviewer checks what the task measures. We aim to give a first answer within three days and to decide within two weeks |
| [5. Merge](#5-after-the-merge) | Agree to the final version | Merge, credit you by name, and count your [points](AUTHORSHIP.md#points) for the paper |

## Before you start

- **Computer.** A laptop is enough for MuJoCo and other simulators that run on the CPU. Isaac Lab needs an NVIDIA RTX graphics card to take pictures, and trials without pictures can run on the CPU, as those of [`repo-arctic-station`](tasks/repo-arctic-station) do. If you have such a card, we recommend Isaac Sim. You can also use the simulator you know, as long as a reviewer can install it for free.
- **Training.** You do not have to train a policy. Scripted plans play the trials, and two large models of your choice [play the level too](skills/game2sim/references/self-check.md#5-a-model-can-play-it), with your own key or your own subscription.
- **The game.** You have to know how it plays, from your own copy or from recordings.
- **An assistant.** The Skill is written for Claude Code, Codex, and similar tools. Let it work by itself, and give it a video of the level to rebuild, above all if you use Codex. This works better than a long prompt. In Claude Code, we recommend [ultracode mode](README.md#use-the-game2sim-skill). You can also follow the pages by hand.
- **Questions.** Look at the [questions and answers](https://game2sim.com/qa/) first, and ask the rest in the [discussions](https://github.com/primorLee/Game2Sim/discussions). For private matters, write to [lwz2077950009@outlook.com](mailto:lwz2077950009@outlook.com).

## 1. Claim one part of a game

Check the [catalog](CATALOG.md), the [progress board](https://game2sim.com/progress/), and the folders in [`tasks/`](tasks). Then fork the repository on GitHub, and create a branch and the task folder. The ID is the catalog ID and the part you build:

```bash
git clone https://github.com/<your-name>/Game2Sim.git
cd Game2Sim
git switch -c powerwash-simulator-panel
python skills/game2sim/scripts/new_task.py powerwash-simulator-panel
```

The script creates `tasks/powerwash-simulator-panel/` from a template. Every `TODO` in it is something to fill in.

Do steps 1 and 2 of the Skill in this folder. They end with a one-page brief: the part, its rules with sources, the robots, and the plans that should win and lose. Post the brief with [**Propose a task**](https://github.com/primorLee/Game2Sim/issues/new?template=propose-task.md).

An automatic check first says what the proposal still needs: the models of three robots, or of one with a dexterous hand, a renderer that draws live, and a picture of your scene. For this picture, finish one corner of the scene, with real materials and light. You can add it later, as a comment. Once nothing is missing, we tell you whether the part fits, and label the issue `claimed`. You can go on with step 3 of the Skill in the meantime.

- **A claim does not reserve the part. The first team to finish it gets it.** A claim shows others that you are at work, and several teams may build the same part.
- Finished means that your pull request is [ready for review](#4-open-a-pull-request) and that nothing is missing: `check_task.py` reports no problem, and the form is filled in, with the self-check and the video of the complete level.
- If another team is faster, turn yours into another part of the game or into a level that is hard in a new way. It then counts as a task of your own.
- If you stop, say so in the issue.
- Anybody may build a [starter idea](STARTER_IDEAS.md) for practice, without a proposal. To get it merged, propose it like any other part.

## 2. Build the task

Go on in the same folder with step 3 of the Skill. The folder [`repo-arctic-station`](tasks/repo-arctic-station) shows where this leads. It is older than the newest rules, so it has only one robot and no `self-check.md`.

| File or folder | Contents |
|---|---|
| `README.md` | The task on one page, with the commands to install, reset, and evaluate, and links to two videos, a win and a loss. For basic manipulation, a win and the shortcut. For each of the other robots, a win is enough |
| `RULES.md` | Every rule with its original number, its source, your number, and the reason for any change |
| `ASSETS.md` | Origin, license, changes, and download instructions for every asset |
| `NOTES.md` | What is done, what is open, and what failed, for the next person or assistant |
| `task.json` | The plans, the seeds, the rule you test, the forbidden events, and how GitHub sets up your simulator, read by the scripts |
| `env/` | Environment code, configuration, and pinned dependencies |
| `policies/` | The winning plan, the losing plan, the shortcut, which tries to get the score without the work, and `nothing`, which stands still. Other people add their own policy here as a function, so the README says what it gets and what it returns |
| `tests/` | Tests for the rules, the detectors, and the reset. GitHub checks the folder without your simulator, and a test that needs it or another library is left out there. You can [see this on your computer](skills/game2sim/references/testing.md#tests-on-github) before you push |
| `results/` | `trials.csv` and the trace of every trial. In the folder of the first robot also `self-check.md`, which says what came out of the [self-check](skills/game2sim/references/self-check.md) |

State the units, and keep the score of the game apart from any score you add. Leave out passwords, private data, and the files of the game, such as its models, pictures, sounds, and code. Numbers of its rules are welcome when `RULES.md` says where they come from.

### What a task needs

The newest version of this list applies to every task that is not merged yet. We look at three things first: how close the level is to the game, how real the pictures look, and whether the things in the scene are really there. A task that stays close to its game is rarely a bad one, because the games themselves are good.

- **Level.** Somebody who knows the game recognizes the level without reading the title. Keep its areas, its obstacles, its goals, and the way it gives and takes points, and show the score on the screen. Build a complete level, from its start to its end, or one whole round if the game has no levels. At least 40% of what matters in it [is as in the game](skills/game2sim/references/review.md#list-the-level). Follow its structure, and [make everything that is seen yourself](skills/game2sim/references/scene.md#assets), without files from the game.
- **Length.** In every trial, the winning plan completes at least five scored sub-goals and uses at least three kinds of action. A scored sub-goal is an event that the rules of the game score or that brings the level closer to its end, such as a delivered item, a served dish, or an opened door. Each time it happens counts. Kinds of action are, for example, driving, pushing, pulling, opening, pressing, pouring, cutting, wiping, climbing, and handing over. Simple grasping and placing do not count. The README names both numbers. A task of basic manipulation may be shorter, and it earns half the [points](AUTHORSHIP.md#points).
- **Seeds.** At least 16, declared in `task.json`.
- **Three robots.** At least three robots of different models play the level, such as a Franka Panda, a TianJi Marvin, and a UR5e. Each of them plays every trial without the others, with the same rules and the same seeds. The same arm on another base or with another hand is still one model. Every robot gets [a task folder of its own](skills/game2sim/references/robot.md#three-robots). If the robot has a dexterous hand, this one robot is enough.
- **Robots that exist.** Each one exists and has a model name: a robot arm, a wheeled robot, or a humanoid, with a gripper or a dexterous hand. Franka Panda, Stretch 3, TIAGo, and Unitree G1 are examples. We do not accept a robot of your own design, or a gantry, which is a gripper on rails without an arm. A named arm on a simple base is fine if the README says so. [Step 2 of the Skill](skills/game2sim/references/robot.md#use-a-robot-that-exists) says where to find models.
- **Things.** Everything that can be seen [is modelled](skills/game2sim/references/objects.md#the-rule): it has a weight, and it can be touched. Only the sky and the far view are left out. What is soft in reality, such as cloth, rope, or an orange, is [computed as a soft thing](skills/game2sim/references/physics.md#soft-things), also when the robot never touches it. A few things are [not decided yet](skills/game2sim/references/objects.md#the-rule), such as water that no points depend on, or grass outdoors. Say in the form how you model them.
- **Scene.** The finished task shows a place that looks as real as possible, with its surroundings, light, and materials. You build only the scene of your part, not the whole game. Plain colored blocks on an empty floor are fine while you build. Finish one corner first and post a picture of it in your issue, so that we can tell you whether it is enough before you do the rest. [The look](skills/game2sim/references/scene.md#the-look) shows how.
- **Pictures.** One renderer draws everything: what the model sees, the pictures in your proposal, and the videos. It has to draw live, like Isaac Sim, which we recommend, or MuJoCo. If a MuJoCo scene still looks artificial after one round of changes, move it to Isaac Sim. We do not accept scenes that were rendered again in Blender. [The renderer](skills/game2sim/references/scene.md#the-renderer) says why.
- **Videos.** A pull request that is ready for review has a video of the complete level, won from its start to its end. The interface of the game is on the screen: the score, the health, the goal, the time left, and whatever else its player sees. Draw it yourself, without files from the game. Add a video of a loss, or of the shortcut for basic manipulation, and a win with each of the other robots. The videos are 720p or larger, and at most five minutes long after you speed them up. The main picture has the view of a player of the game, and a small picture in a corner shows a camera of the robot. The plan, the seed, and the speed factor are on the screen too.
- **Recordings.** For each robot, upload the full recording of one trial for every seed to your dataset, whether it was won or lost. It is the file that [step 8 of the Skill](skills/game2sim/references/report.md#record-while-playing-render-later) writes, with the poses, the joints, the contacts, the score, the events, and the actions.
- **A way in for a model.** A model has to be able to play the task. It gets at least one camera picture and the numbers that the game shows. It may also know where the things are, but not the winning plan. It acts through tools, or through a script that it writes. The README says how. Two models of your choice [play the level with every robot](skills/game2sim/references/self-check.md#5-a-model-can-play-it) before you hand it in, and at least one of them completes it with at least one robot. Link a video and the full recording of the best trial of each model.
- **Self-check.** Your AI goes through [seven items](skills/game2sim/references/self-check.md) on your computer, one after the other, and repairs what does not pass. You watch the videos yourself, and the results go into the form of the pull request.
- **More than this.** If the robots are also of different types, such as one with a gripper and one with a dexterous hand, the task can earn [extra points](AUTHORSHIP.md#points). So can a task that goes well beyond this list.

### Large files

Files below 10 MB go into the task folder, up to 50 MB in all. Larger ones, such as models, textures, scenes, and videos, go into a public dataset on [Hugging Face](https://huggingface.co/join) under your own account. Put them into `downloads/` in the task folder, which git ignores here, and upload this folder:

```bash
pip install -U huggingface_hub
hf auth login
hf repos create powerwash-simulator-panel --repo-type dataset
hf upload <your-name>/powerwash-simulator-panel tasks/powerwash-simulator-panel/downloads . --repo-type dataset
hf repos tag create <your-name>/powerwash-simulator-panel v1 --repo-type dataset
```

The last command names this version `v1`. Write the download command with this name into `ASSETS.md`:

```bash
hf download <your-name>/powerwash-simulator-panel --repo-type dataset --revision v1 --local-dir tasks/powerwash-simulator-panel/downloads
```

Your README can link a single video, such as `https://huggingface.co/datasets/<your-name>/powerwash-simulator-panel/resolve/v1/win.mp4`. If you change the files later, upload them again and name them `v2`, so that `v1` stays as it was. List `downloads/` in the table of `ASSETS.md` with its sources and licenses, and name the license on the page of the dataset too. Another archive is fine as well, if everybody can download a fixed version from it without an account.

An AI assistant can help with the code, the tests, and the documentation. You choose the question, give the reason for every change to the rules, and check the evidence. Record the hours people worked, what the assistant did, the attempts that failed, and any help from the core team.

## 3. Check it

Check the files before you play the trials, and clear what the checker finds in `task.json`, `env/`, and `policies/`. It also says that the trials are missing and that files are not committed, which is right at this point.

```bash
python skills/game2sim/scripts/check_task.py tasks/powerwash-simulator-panel
```

Commit your work, and then play the trials. Every row of the trial table names the version of the code that played it, and a later change in `env/` or `policies/` makes all rows old, even a changed comment.

```bash
python skills/game2sim/scripts/run_trials.py tasks/powerwash-simulator-panel
python skills/game2sim/scripts/check_task.py tasks/powerwash-simulator-panel --write
```

The checker looks at the files, the trial table, and the three checks of the Skill. All plans use one robot controller and the same seeds.

1. The winning plan completes every trial, and the losing plan none. The two differ in one decision.
2. With the tested rule switched off, the losing plan completes the trials it lost. The tested rule is the one that makes it lose, such as a deadline.
3. The shortcut scores no more than the winning plan, and it completes no trial by an action that the game forbids. The checker knows these actions from `prohibited_events` in `task.json`.

Basic manipulation has no losing plan, so say in `task.json`, under `why_no_rule_off`, why check 2 does not apply. Set `timed_out` whenever a clock ends the trial, and let the last event say which clock it was. After a change to the environment or to a plan, commit it and play the trials again with `--again`.

## 4. Open a pull request

Open a draft pull request from your fork to `main` as soon as your environment can be reset on another computer, and link the proposal. The automatic check stays red until the folder is complete, and that is fine for a draft.

The folders of all robots go into the same pull request. Answer every line of its form. Once the pull request is no longer a draft, an automatic check says what is still missing, such as a robot, a video, or a line of the form. We look at it once nothing is missing. If an item of the self-check has to stay without a yes, write its number and the reason into the form, and a person decides. Only item 7 has no way around it: somebody has to watch the videos. Before a person looks at a task, an AI goes through the [self-check](skills/game2sim/references/self-check.md) with this form and your pictures, videos, and code.

Your own AI does this first, on your computer. Get the newest rules and the newest Skill into your branch:

```bash
git pull --no-rebase --no-edit https://github.com/primorLee/Game2Sim.git main
```

Make a copy of the form:

```bash
cp .github/pull_request_template.md pull.md
```

If your pull request already has a text with answers, copy this text into `pull.md` instead, and add the lines of the form that are new.

Then open a new session of your AI assistant in this folder, and give it this sentence. Any assistant can do it, and no special program belongs to it:

> Use the Game2Sim Skill, and go through references/self-check.md for tasks/<first-robot>, tasks/<second-robot>, and tasks/<third-robot>, one item after the other. Repair what does not pass, and write the results into pull.md.

It asks you to watch the videos, because the last item needs a person. When every item has a yes or a reason, commit and push the folders of all robots, and paste the text of `pull.md` into the pull request.

When `check_task.py` reports no problem and the form is filled in, with the self-check and the [video of the complete level](#what-a-task-needs), mark the pull request as ready for review. This is the moment that counts if another team builds the same part. If a check does not pass, you can still ask for a review, as long as the README names the check and gives the reason. Files over 10 MB go into [a dataset](#large-files), not into the pull request.

The repository uses the [Apache License 2.0](LICENSE). By opening a pull request, you agree to publish your work under it. You keep your copyright. Assets of other people keep their own license, and `ASSETS.md` names it.

Two reviews follow, and the [review criteria](REVIEW.md) say what they look at. We aim to give a first answer within three days and to decide within two weeks.

- **Do the trials repeat?** GitHub sets up your simulator on a new computer, plays every trial again, and compares how each one ends with your table. `on_github` in `task.json` [says how](skills/game2sim/references/testing.md#tests-on-github). If your simulator needs a graphics card, write `null` there, and a reviewer plays the trials. If that computer lacks something else, the job says so. This is no fault of yours, and a reviewer plays them too.
- **Does the task measure what it should?** A reviewer checks the rules, their sources, and the shortcut.

The answer is **accept**, **revise**, **defer**, or **decline**, with reasons.

## 5. After the merge

Your task has its own folder in [`tasks/`](tasks) with your names on it, and people cite it with its authors, title, repository path, and release commit. You stay the contact for it. If something breaks later, we open an issue and ask you first.

With the merge, up to three people per task get its points. A task gives 6, which is enough to be a co-author of the paper, basic manipulation gives 3, and an excellent task gives more. Send the name, affiliation, and email address of each of them to [lwz2077950009@outlook.com](mailto:lwz2077950009@outlook.com). Before the next version goes out, we send the text to these addresses, and every author confirms it. The [authorship policy](AUTHORSHIP.md) has the points, the rounds, and the details.

## Then grow it

One accepted level is enough for a merge. We want many long environments, so go on from there:

- **New layouts.** Let a random seed lay out the scene. Scan a hundred layouts, and play the winning plan on seeds that nobody used while building.
- **New levels.** Add levels that are each hard in a new way. Each one gets its own task folder. For a new level of your own task, a note in its issue is enough. It needs no new proposal, and it counts as part of the same task.
- **Longer rounds.** Let early decisions change what can be reached later.
- **A second simulator.** Play the same level in another simulator, with the same rules and seeds.

The page on [scaling](skills/game2sim/references/scaling.md) shows how.
