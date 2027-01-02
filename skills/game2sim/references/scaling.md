# From one level to many environments

Start this when one level has passed the three checks. Only the scan comes earlier: use it from step 4 on, each time the generator changes.

## Three ways to get more

| Add | What is new | What it shows about a policy | What it costs you |
|---|---|---|---|
| Seeds | The layout, the objects, the start | Whether it learned the task or one room | Little, once the generator works |
| Levels | One difficulty that no level had before. More rooms and more objects are not a new difficulty | Whether it copes with a new situation under the same rules | A new piece of scene, with its own tests |
| Games | Goals, rules, and plans | Whether it copes with other rules | The eight steps again. Detectors, robot skills, and tools carry over |

The same level can also run in a second simulator. Copy the task folder as for [the second robot](robot.md#the-second-robot). Keep the level, the rules, the seeds, and the plans, change only the code around the simulator, and play all trials again.

Go in this order. Keep the code of the robot, the detectors, and the scripts apart from the code of the level, so that the next level and the next game can use them.

A further level gets a task folder of its own, such as `<game>-<part>-2`, because `task.json` holds one set of plans and one tested rule. Copy the shared code into it, so that each folder runs alone.

## What a seed changes

- **It may change** which rooms or places there are and how they connect, which objects lie where, their weight and value, where the robot starts, when another character sets off, and the light and the surfaces.
- **It never changes** a rule or the decision that is tested. If a number has to follow from the layout, such as a quota or a time limit, compute it with one formula for all seeds.
- **Give the generator a version number.** Raise it when an old seed gives a different scene than before, and write it next to every result.

## Scan first, play later

A layout can be planned without physics and without pictures, so a program can look at hundreds of them in the time of one trial. Write `describe(seed)` next to `run` in `env/trial.py`. It returns a few numbers that say how large or how hard the layout is, and a list of problems:

```python
{"rooms": 12, "objects": 18, "way_m": 143.7, "problems": [], "layout": plan}
```

```bash
python SKILL/scripts/scan_layouts.py tasks/<task-id> --seeds 0-159
```

The script lists the problems with their seeds, shows how far each number spreads, finds seeds that give the same layout, and names the layouts closest to the median.

Look for problems that would make a trial worthless:

- An object that the hand cannot reach from any free place to stand
- A passage that is too narrow for the robot with its load, or a place without a way back
- Things that overlap at the start
- A goal that cannot be reached with what is there, or in the time that is left

**Show that the scan can find each of them.** Let `describe(seed)` hand the layout to a function of its own, such as `faults(layout)`. Then write one test for each problem on your list: take a good layout, break it on purpose, and expect the problem by name. Put an object in the air or too deep in a shelf, make a gate too narrow, start the robot inside a wall. A scan that finds nothing may only have failed to look. In one task, eight layouts were broken on purpose, and the scan named only seven. This is easy to miss in a printed list, and a test shows it every time.

**Repair the generator when a layout has a problem.** Do not drop the seed. Then scan all seeds again. A number that never changes shows a seed that does too little.

## Choose layouts by measurement

If the benchmark needs one layout per level, take the one closest to the median of a hundred or more. Do not play a few and keep the one that a plan wins. In our first example, R.E.P.O., we generated 160 houses for each of the first five levels, described each by six numbers, and took one near the median. The other five levels are built by hand.

## Play a sample

- Let the winning plan play seeds that nobody looked at while building, for example with `run_trials.py tasks/<task-id> --only win --seeds 100-159`. Do not add them to `task.json`. They get a line of their own in the results table, and the three checks leave them out. The scan may include them, because it plays nothing.
- Report every seed you played, and name those that failed.
- Know what a clean result means. After 16 wins in 16 trials, the plan may still fail one layout in six. After 60 wins in 60, one in twenty. Both hold with 95% confidence.
- Measure the time of one trial and multiply before you start. Run without pictures, with one process per share, see `--part` in `run_trials.py`.

In our first example a script played 38 further houses, once with a cart and once without one, and won all 76 trials.

## Keep the seeds apart

Write three ranges into the README: seeds for building, for training, and for the final test. They do not overlap, and nobody looks at the test seeds before the final run. New seeds test new layouts of a known level. To say anything about new situations, hold out a whole level.

## Done when

- [ ] A scan of at least a hundred layouts finds no problem.
- [ ] No two seeds give the same layout, or the README says how many different ones there are.
- [ ] The winning plan has played seeds that were not used while building, and the README gives every result.
- [ ] The ranges for building, training, and testing are written down and do not overlap.
- [ ] Each further level has one sentence that says what is new about it.
