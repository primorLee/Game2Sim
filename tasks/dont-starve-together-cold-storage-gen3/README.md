# Two Salt Box slots · Ridgeback + Kinova Gen3

[Franka Panda](../dont-starve-together-cold-storage/README.md) · [KUKA LBR iiwa 14](../dont-starve-together-cold-storage-iiwa14/README.md) · **Ridgeback + Kinova Gen3**

## Task

[Compare both hands](results/media/hand.mp4) · [Dex3-1 setup, controls and limits](HAND.md) · [64 paired results](results/dexterity.csv)

Five portions must remain edible for four days in *Don’t Starve Together*. The robot must open the Salt Box, distribute the cases between two stores, shut the lid and press the departure switch. With only two salt slots, should a 23% pumpkin get priority over 27% meat?

[Win](results/media/win.mp4) · [Panda loss](../dont-starve-together-cold-storage/results/media/lose.mp4) · [Grip failure](../dont-starve-together-cold-storage/results/media/slip.mp4) · [Why the allocation changes](RULES.md#which-two-portions-need-salt)

![Packing in a sunlit cabin](results/media/overview.jpg)

## Environment

**Eight scored sub-goals and four kinds of action.** Opening, five stable deliveries, resealing and released departure are eight events that advance the round. Drive to the bench, pull the lid, push the cover back with closed fingers and press the sprung switch. Ordinary pick-and-place does not enter the action count. The first seven events enable the final spoilage check. Only surviving portions earn points.

A seven-axis Kinova Gen3 and Franka Hand ride a Clearpath Ridgeback. Four driven wheels carry the arm 820 mm along the workbench before manipulation. The task uses Isaac Sim 4.5.0 with CPU PhysX TGS at 500 Hz, gravity, joint limits, force-limited fingers and contact reports. All three arms play separately on identical inventories with their own kinematics.

Replace `agent(observe, motion)` in [demo.py](demo.py). `observe("mast")` and `observe("wrist")` give 640×360 live RTX images with the goal, inventory, elapsed time, tool centre, joints, grip width and finger loads. Use `move_to`, `grip`, `wait` and `drive_to` on `motion`. The [skill library](env/skills.py) composes these commands. An action name alone earns nothing. [Batch plans](policies/plans.py) take `motion, panel` and use the displayed inventory and nominal cell centres. No policy gets exact case poses or the correct slots. Run a custom plan with `--try my_plan --seeds 0`.

## Run it

Install [Isaac Sim 4.5.0 standalone](https://docs.isaacsim.omniverse.nvidia.com/4.5.0/installation/install_workstation.html) on Linux x86-64 and complete NVIDIA’s setup under your own license. Set `ISAAC_ROOT` to the directory with `python.sh`. From the repository root on a writable volume, use its Python 3.10 for simulation. The separate `python` below is CPython with NumPy for audits. A warm Intel Xeon Platinum 8358P ran the headless CPU PhysX trials. RGB used a GeForce RTX 4090 with driver 570.133.07. This separate Isaac installation is why `on_github` is null.

```bash
T=tasks/dont-starve-together-cold-storage-gen3
S=skills/game2sim/scripts
I="$ISAAC_ROOT/python.sh"
python "$S/check_task.py" "$T" --strict
(cd "$T" && python -S -m unittest discover -s tests -t .)
python "$T/audit.py"
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay --only win --seeds 12000
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay --seeds 12000
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay
"$I" "$PWD/$T/demo.py" --seed 12000 --out "$PWD/$T/rendered/live"
```

The first replay runs the win. The second also runs the loss, the same loss with the tested rule off, and the shortcut. The third covers all 16 seeds. The last command needs RTX and Pillow. See [recording and negative controls](NOTES.md) and [assets and licenses](ASSETS.md).

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 49.41 | 5 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 49.1 | 4 | 80 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 49.1 | 5 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 44.45 | 0 | 0 |
<!-- /results -->

[Trials](results/trials.csv) · [Full recording for each seed](results/states/) · [Event logs](results/traces/) · [Audit](results/audit.json) · [Controls](results/robustness.csv) · [Rule comparison](RULES.md#kept-changed-left-out) · [Self-review](../dont-starve-together-cold-storage/REVIEW.md) · [Slip and unsealed departures](results/stress.json)

The 16 inventories form eight pairs. The five percentages and positions are identical within a pair, while the two correct salt cells both change. Sorting by remaining days preserves five portions, sorting by percentage preserves four. Giving ice the salt rate rescues the same losing motion. The four-item shortcut physically seals the box and presses the switch, but cannot depart with a valid load.

**Limits.** The handled objects are rigid cases with food illustrations and relief. They can slip, fall, tip and collide. Their contents cannot deform, split or spill. The rails are ideal joints. The cover detector resolves the rigid assembly. The room, decorative hardware and view outside are scenery. The straight docking lane uses cylindrical drive contacts, with no lateral Mecanum manoeuvres. No original-game playthrough, blind recognition study, learned policy, real robot or independent hardware reproduction is claimed.

[Seven-item self-check for all three robots](../dont-starve-together-cold-storage/results/self-check.md). The towel, plants, food relief and shelf props are visual details. They have no soft-body model. Two independent models have yet to play this task. The experiment isolates one game decision in a custom round. See items 4, 5 and 6 for the remaining gaps.

## Work record

@Diffire selected the allocation question and asked for physical slip, switch travel and a comparison across embodiments. An OpenAI Codex assistant implemented the simulator, controls, original visuals, tests and write-up, and ran the trials. The project owner requested 6.3 Astra. The client setting is self-reported, without an independently recorded build ID. The owner estimated about two human hours for the initial two tasks combined. Later revision time was not tracked. No project-team implementation assistance was used.
