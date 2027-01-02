# Steps 5 to 7: Scores, plans, and tests

## Step 5: The score and the end

- Keep the score of the game as `source_score`. If it is too coarse to compare policies, or if less is better in the game, add a `benchmark_score` from 0 to 100, where 100 is best, and report both.
- Report completion next to the average score. Points for parts of the goal can make a hard level look easy.
- Keep these apart: completed, lost by the rules, out of time by a rule of the game, out of time by a limit you added.
- If the game allows endless attempts, set a goal and a deadline, and use the same goal when you compare with the game.
- Compute the goal from what the level holds, so that it moves when the level changes.
- Check that the goal cannot be reached without the thing you test. Add up everything that can be had without it. The sum must stay below the goal.
- If the game has a time limit, scale it by the factor from step 3. Set a limit of your own last: run both plans without a limit on seeds that you will not report, and put the limit between the slowest win and the fastest loss. Play them with `run_trials.py tasks/<task-id> --try <plan> --off <rule> --seeds 20-35`, which writes nothing into the table. From then on, these seeds count as seeds for building, see [scaling.md](scaling.md#keep-the-seeds-apart).
- Give every loss a reason in words, in the trace.

`run(plan, seed, rules_off)` in `env/trial.py` plays one trial from the seed alone. The same plan, seed, and code must give the same trial. Use one random generator per purpose, so that a plan that draws a random number does not move the furniture. If the simulator does not repeat exactly, run several trials per seed with `--repeats` and say so. Return the start as plain numbers rounded to 1 mm, because a simulator on a GPU does not repeat the last digits.

Other people have to be able to connect a policy of their own, and a reviewer tries it with one that does nothing. So let `plan` be the name of a function in `policies/plans.py`, and hand it the running task. Say in the README which parts of it a policy may read, as you decided in step 2, and which parts only your own plans use. `run_trials.py --try <name>` plays any function of that file and leaves the table alone. Say in the README how to add one.

Before any plan exists, run two short tests:

1. **Nobody acts.** Let the level stand for a minute. Nothing may move, break, score, or lose points.
2. **The robot stands still in front of each danger**, once with something in between. Each danger must warn, act, and cost exactly what the rules say.

## Step 6: The plans

| Plan | What it is for | How to write it |
|---|---|---|
| Winning | The level can be won | The plan that wins the game |
| Losing | The level tests what it should | The same skills with one different decision |
| Shortcut | The level cannot be cheated | Things the game does not allow and physics does |

- All plans call the same skills for driving, gripping, and placing. If one plan has its own way to grip, the comparison tests the grip.
- Put a time limit on every wait, chase, and retry in a plan.
- For the shortcut, try to throw, push along the floor, drop from a height, block a character, wedge something under a door, stand where nothing can reach, wait forever, and leave out the helper that the level is built around. If a cart, a tool, or a partner is the heart of the level, a plan without it has to do clearly worse. In our first example, R.E.P.O., carrying everything by hand was faster than using the cart on 31 of 42 layouts.
- For careful handling, add careless versions of the winning plan. Give them errors in where they aim, how firmly they grip, and how fast they drive, and let physics decide what breaks. A perfect plan shows that a level can be won. Careless ones show whether it is hard.
- When you change friction, force, or mass, set the errors of the careless plans again.
- Show that the shortcut would pay off if nothing stopped it. Play it once with the rule that should stop it switched off: `run_trials.py tasks/<task-id> --try <shortcut> --off <rule>`. If a detector stops it, switch that off for the test. If the shortcut fails there too, its script is clumsy, and check 3 proves nothing.
- When the shortcut ends because the time is up, play it once with the deadline off. If it gets there then, only the clock stops it, and a faster robot gets through.
- If the task is meant for a robot-use agent that calls tools, let one plan use only those tools, and let it wait for as long as the agent will think. It finds most faults of the tools before an agent does.

The plans may know where everything is. They show that a level can be won, not that everything needed can be seen. Say so in the README.

## Step 7: The three checks

Run `check_task.py` once before the trials. It says that they are missing and which files are not committed, and it also finds open `TODO`s, private paths, and assets that nobody listed. Clear what it finds in `task.json`, `env/`, and `policies/`, and commit. The checker counts every file in `env/` and `policies/` as code, so a later change there makes all trials old, even a changed comment.

```bash
python SKILL/scripts/run_trials.py tasks/<task-id>
python SKILL/scripts/check_task.py tasks/<task-id> --write
```

Start both scripts with the Python that has your simulator. For Isaac Lab, write the path of its own script in place of `python`, such as `../IsaacLab/isaaclab.sh -p`. With another Python the runner cannot import the simulator, and the checker skips every test that needs it.

| Check | Passes when | If it fails |
|---|---|---|
| 1. Compare the plans | The winning plan completes every trial, and the losing plan none | The winning plan fails: look at grasps, times, and blocked paths. The losing plan completes: the level is too easy, or it does not test this decision |
| 2. Switch the tested rule off, same seeds | The losing plan completes the trials it lost | It lost for another reason. Read the trace of one trial |
| 3. Try the shortcut | It scores no more than the winning plan, and completes no trial by an event listed in `prohibited_events` | Close the way in the scene or in the detector, or write a rule that ends the level when it happens. Then run all plans again. An entry in `prohibited_events` finds the action and does not stop it |

- After any change to the environment or to a plan, commit it and play the trials again with `--again`. Without it, trials that are already in the table are kept. If a run is cut off, start it again with the same command, and it goes on where it was.
- Basic manipulation needs check 1 with the winning plan only, and check 3. In `task.json`, take `lose` out of `plans`, set `tested_rule` to `null`, and write the reason into `why_no_rule_off`.
- If two abilities cannot be separated, or the difficulty lies in the task itself, as with two robots that must act together, test the parts one by one: one robot alone, each action alone.
- With two robots, let the losing plan move both. If only one moves, the partner never arrives, and check 2 fails with the rule off as well. Let one robot try alone as an extra test.
- Switching one rule off can leave a second one that does the same. For example, a door that takes two robots to open also forces them to cooperate.
- A tie in check 3 can hide a forbidden action. List forbidden events in `prohibited_events`. The table then shows them, and the check fails if the shortcut completes a trial by one.
- `check_task.py` prints how the trials ended. The losing plan should end by the rule you test, and not by a dropped object or a blocked robot.
- Compare the trials of one plan with each other, also when all checks pass. `wc -l results/traces/lose-*.jsonl` counts the events of each. Read the trial that has far fewer or far more than the rest. In one task all three checks passed, while on one seed the object had fallen onto the arm of a character and stayed there until the end. The table showed a proper loss.

### Find the cause before you repair

1. Take one failed trial, and find the first moment at which it left the plan.
2. Name a time and a measured number. "It slid 1.5 cm at 41.2 s, when the base stopped" is a cause. "The grasp is unstable" is not.
3. Change one thing, and repeat this trial. Then run all of them.
4. Write a test that fails without the repair.

Record positions, joints, contacts, and events of every trial, so you can do this without playing it again.

### Tests on GitHub

GitHub does two things with a pull request.

**It checks the folder.** This job has the Python that `on_github` names, or 3.12, and no other package. A test that needs your simulator or another library does not run there. The job says which one is missing, and that is no fault. Files that `setup` downloads are missing too. A test that needs them, starts another program, or catches the `ImportError` has to skip itself. Keep the rest testable without them: the rules, the detectors, the plans played by the rules alone, and `describe()`. So import the simulator inside `run()`, or in a file that only `run()` imports, and not at the top of `env/trial.py`. To see what this job will see, run this in the task folder. `-S` hides every installed package, so `No module named 'numpy'` is no fault there, and every other error is:

```bash
python -S -m unittest discover -s tests -t .
```

**It plays the trials again,** once the pull request is ready for review. A new computer installs your simulator, plays one round in which nobody acts, and then plays every trial of the table. It has Ubuntu 24.04, 4 cores, 16 GB of memory, 14 GB of disk, and no graphics card. `on_github` in `task.json` says how to set it up:

```json
"on_github": {"python": "3.12", "setup": ["pip install -r env/requirements.txt"]}
```

- `setup` lists the commands, and each one starts in the task folder. They can also download your assets. A command that fails gets a second try, because a download can break off.
- Write `null` if your simulator needs a graphics card or more space, as Isaac Lab does. A reviewer then plays the trials again by hand.
- Every trial has to end as it did in the table. Other numbers are listed and are no fault, because physics may not repeat to the last digit on another processor. `run_trials.py tasks/<task-id> --replay --endings` compares in the same way on any computer.
- If GitHub's computer lacks something, such as a graphics card or memory, the page of the job says **Not checked here**. That is no fault, and a reviewer plays the trials. If a card is missing only to draw pictures, the job first tries to draw them on the processor.
- If a trial ends in another way, look for a random number without a seed, a file that is not committed, or a grasp that only just holds.
- The job plays 4 trials at a time. What is not done after 4 hours and 40 minutes counts as not checked.
- To try it before the review, open **Actions** in your fork, choose **Replay**, and start it with your branch and your task folder.

### Seeds

- Declare the seeds in `task.json` before the final run. 16 per plan are enough to see a clear difference and too few for a close one.
- Check that the seeds change the trial. Three wins of the same trial count as one.
- Do not drop a seed because it fails. If a layout cannot be won, repair the generator, and play all seeds again.

### More levels

Finish one level first. The page [scaling.md](scaling.md) covers many layouts, many levels, and how to choose among them.

### Many trials

- Plans that read the true state need no pictures, so run their trials without a renderer.
- One simulator process per share: `--part 1/8` to `--part 8/8`, then `--merge`. If the shares ran on several machines, first copy `results/trials.part-*.csv` and `results/traces/` from each of them into one folder.
- Run from a frozen copy of the code, and print its version at the start. Do not change a folder that running trials read from.
- Look at how many trials and tests really ran, not only at the exit code.
- After each change to shared code, play a few old trials again and compare every number. `run_trials.py --replay` does this.
- Set a stop rule. After the last change, freeze the code and play the final table once. The README uses only these trials.

## Done when

- [ ] The three checks pass, or the README says which one does not and why.
- [ ] The trials end for the reasons they should.
- [ ] `--replay` gives the same numbers, or the README says how much they differ.
- [ ] `on_github` in `task.json` says how to set the simulator up on a new computer, or holds `null`.
- [ ] You tried several shortcuts, and wrote down which ones.
- [ ] The results table and a short video are ready. **Show them and wait for a yes.**
