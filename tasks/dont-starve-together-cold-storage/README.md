# Cold storage · Which two portions need salt?

## Task

A foraging trip ends four days after reset. Five raw portions have different lifetimes and freshness. Only two places remain in the Salt Box. Three places in the Ice Box slow spoilage less. Can a Franka Panda pack all five, operate the departure switch and keep every portion edible?

[Watch the winning allocation](results/media/win.mp4) · [Watch the percentage heuristic](results/media/lose.mp4) · [See a grip slip](results/media/slip.mp4) · [Seed 0 events](results/traces/win-0-0.jsonl) · [Rules and sources](RULES.md)

![A wooden packing bench with five portions, salt and ice trays and a spring switch](results/media/overview.jpg)

## Environment

- **Six scored sub-goals, four kinds of action.** Deliver five portions into stable, separate cells and commit the load with a press and release. The arm reaches and transports, grasps, places and presses. PhysX contacts determine the outcome of each attempt.
- **Robot.** Fixed Franka Emika Panda with seven arm joints and two driven fingers. Isaac Sim 4.5.0 runs CPU PhysX TGS at 500 Hz. The controller applies gravity compensation and force-limited drive targets. A 45 g container can slip while the fingers still command closure.
- **Model interface.** Replace `agent(observe, motion)` in [demo.py](demo.py). `observe("mast")` or `observe("wrist")` returns 640×360 RGB, the goal, ordered inventory panel, joint positions, fingertip centre, jaw opening, touch and elapsed seconds. Issue `motion.move_to(xyz, speed, stop_n)`, `grip(width, force, duration)` or `wait(seconds)`. Read proprioception with `motion.read()`. Return to stop. [Pick, place and press](env/skills.py) are optional compositions. The scripted plans read the public inventory and nominal cell centres. They have no access to the exact item offsets and do not use image recognition.

## Run it

Use the [Isaac Sim 4.5 standalone distribution](https://docs.isaacsim.omniverse.nvidia.com/4.5.0/installation/install_workstation.html) on Linux. We used Ubuntu 22.04 x86-64, the bundled Python 3.10, a GeForce RTX 4090 (24 GB) and driver 570.133.07. Complete NVIDIA's first-run setup under your own license. Start at the Game2Sim repository root and set `ISAAC_ROOT` to the directory containing `python.sh`. Use a writable data volume for the checkout and caches.

```bash
T=tasks/dont-starve-together-cold-storage
S=skills/game2sim/scripts
I="$ISAAC_ROOT/python.sh"
python "$S/check_task.py" "$T" --strict
(cd "$T" && python -S -m unittest discover -s tests -t .)
python "$T/audit.py"    # needs NumPy, no simulator
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay --only win --seeds 0
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay --seeds 0
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --try nothing --seeds 0
```

Each trial creates a fresh stage. The second replay covers all four conditions. Run `"$I" "$PWD/$T/demo.py" --out "$PWD/$T/rendered/live"` for an online RGB client. See [replay, controls and limitations](NOTES.md) for the full schedule, and [asset provenance](ASSETS.md) for dependencies.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 29.91 | 5 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 29.6 | 4 | 80 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 29.6 | 5 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 24.5 | 0 | 0 |
<!-- /results -->

[All 64 trials](results/trials.csv) · [One recording per seed and controls](results/states/) · [Audit](results/audit.json) · [Additional runs](results/robustness.csv) · [Grip tests](results/stress.json) · [512 layouts](results/layouts.csv)

For seed 0 the 31% meat has 1.86 days left and the 22% pumpkin has 2.20. Putting the pumpkin in salt leaves the meat in ice and loses one portion. Only the allocation changes between the two plans. Giving ice the salt rate recovers all 16 losses on identical physical trajectories. Omitting the longest-lived portion fails 16/16. Waiving the full-load rule alone recovers 16/16.

The reference plan also succeeded on 64/64 extra seeds and 16/16 changed panels with the same geometry but different correct allocations. All 64 primary state files repeated byte for byte on the same machine. The benchmark measures planning and contact execution in this fixture. Hardware transfer and original-game outcomes remain open.

## Can the percentage alone solve this version?

Yes. A rule that picks readings of 17% or less and 26–31% recovers the unique correct pair in 4,096 enumerated resets. The primary comparison shows that sorting by the lowest percentages fails. It cannot establish that a successful policy used food lifetimes.

The [matched-panel diagnostic](NOTES.md#matched-inventory-panels) holds all five numeric readings and rack coordinates fixed. It swaps the foods at two positions before constructing the alternate scene. On seed 0, readings remain 28, 31, 78, 22 and 53 percent. The required rack positions change from 1 + 2 to 2 + 4. A policy passes a pair if it preserves all five on both starts.

| Fixed policy | Original | Exchanged | Both |
|---|---:|---:|---:|
| Fewest days left | 32/32 | 32/32 | 32/32 |
| Percentage bands | 32/32 | 0/32 | 0/32 |
| Lowest percentages | 0/32 | 22/32 | 0/32 |

[192 separate trials](results/panels.csv) · [Replication script](panels.py) · [Illustrated comparison](https://github.com/primorLee/Game2Sim/issues/116#can-the-percentages-give-away-the-answer)

These controls leave the generator, four official conditions and their recordings at `d6715ee` unchanged. The alternate labels deliberately fall outside that generator's support. The two-panel test checks a specific shortcut and does not identify the algorithm inside a successful policy.

## Work record

@Diffire specified the manipulation task requirements, the boundary between primitives and composite skills, and the need for contact and failure tests. An AI coding assistant built the environment, original scene, controllers, test cases and analysis, ran the experiments and prepared the documentation. The contributor estimates about two hours of human work across the two companion prototypes combined. There is no separate time log per task. The AI assistant also implemented and audited the panel comparison. The follow-up has no separate human time estimate. No core-team assistance was used. See [development notes](NOTES.md) for failures and follow-up checks.
