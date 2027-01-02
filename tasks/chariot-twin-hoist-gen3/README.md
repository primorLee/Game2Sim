# Two unequal lines • Gen3 team

## Task

Can two mobile arms agree on how much to lift **each end** of a hanging cart? In [proposal 212](https://github.com/primorLee/Game2Sim/issues/212) the team shares a load. A level cart under an ore bin releases three loose stones. Stop at both bins and set all six down on the far supports. A cart centred at the right height can still leave both bins full.

![The team and the hanging cart](results/media/team.jpg)

- Videos: [Full run, seed 52000](results/media/win.mp4) · [End-effector swap](results/media/hand.mp4) · [Matched decisions on Panda](../chariot-twin-hoist/results/media/paired.mp4)
- Ability: cooperation. Two actors take up different lengths of slack, balance the load, brake together to suppress swing and catch a falling payload. One team controller coordinates both actors. Learned communication remains untested.
- Length: about 46 simulated seconds in this example. Six catches and one loaded landing give **7 scored sub-goals**. The **3 kinds of action** are pulling under tension, driving and catching a falling load in the suspended tray. Grasping, placing and opening the hand are excluded from the action count. Every counted stone has to enter the cart, touch it and stay there.
- Source: the two-player rope collectible in [Chariot](https://store.steampowered.com/app/319450/Chariot/). The mine, apparatus, route, timing and score here are original. [Rules and differences](RULES.md) · [Review](REVIEW.md) · [Provenance](ASSETS.md).

On 52000 the plate at A calls for 331 mm at both ends. The two lines read 218 and 270 mm. Add 58 mm from axle to eye and 32 mm from the bottom of a handle to its centre. The targets are **639 and 691 mm**. Sending both handles to **665 mm** keeps the sum unchanged. It leaves one axle end high and the other low. Swap the lines with seed 52001 and the required split reverses. The scoring code never sees which plan ran.

## Environment

Two Kinova Gen3 arms each ride a four-wheel Ridgeback approximation and operate a Unitree Dex3-1 right hand. Both mounts carry a right hand with seven commanded finger joints. A two-finger alternative on the same arm isolates the tool change in the [hand experiment](HAND.md). Each chassis is free to pitch, slip and fall. All four motors on a given base receive a common rolling command for a straight traverse. The arms have seven revolute joints each. Forces pass from the fingers through two loose handles and tension-only lines to the cart.

| Left wrist | Right wrist |
|---|---|
| ![Left pickup](results/media/held-left.jpg) | ![Right pickup](results/media/held-right.jpg) |

- Isaac Sim 4.5.0, CPU PhysX TGS at 500 Hz. The two 640 × 360 wrist feeds, 75° vertical, and the spectator video use the same scene and Isaac RTX renderer. Blender builds mine meshes. The paired stills are online observations on development seed 0. The spectator overlay is for audit.
- Agent interface in [live.py](live.py). Actions are per-actor tool positions with a downward wrist, wheel speeds, openings, seven independent finger targets per hand and durations. The position and drive helpers run joint and wheel controllers. Both actors share a physics clock. A camera request pauses that clock.
- The [reference controller](policies/plans.py) uses a transcript of the visible lengths, heights, direction and stops plus base feedback. It can run without pixels. No VLA was trained or evaluated. Agent code is trusted in this local interface. Full state is reserved for physics, scoring and post-run audit.
- The same scene, seeds, scoring and nominal tool path are used with [Panda](../chariot-twin-hoist/README.md), [iiwa 14](../chariot-twin-hoist-iiwa14/README.md) and [Gen3](../chariot-twin-hoist-gen3/README.md). The alternative hand counts as a tool change on Gen3.

The public callback `agent(observe, team)` calls `observe()` for the images, game readouts, signs and proprioception. It issues operations on `team` and may return without a value. To add a scripted baseline, define `def my_plan(team)` in [plans.py](policies/plans.py). Each run constructs a fresh world from the requested seed. Both paths leave scoring to the environment. See [online observations](results/readout.json).

## Run it

At the repository root, use Python 3 with NumPy for a local check. For physics replay, set ISAAC_ROOT to an installed, licensed Isaac Sim 4.5.0 directory. The assets are included. Use a working NVIDIA driver and the Python environment bundled with Isaac Sim. A replay keeps the original evidence intact.

~~~bash
T=tasks/chariot-twin-hoist-gen3
S=skills/game2sim/scripts
python3 -B "$S/check_task.py" "$T" --strict
(cd "$T" && python3 -B -m unittest discover -s tests && python3 -B audit.py)
"$ISAAC_ROOT/python.sh" "$PWD/$S/run_trials.py" "$PWD/$T" --replay --seeds 52000
~~~

The stationary baseline is available with `--try nothing --seeds 52000` in place of the replay flags. It timed out after 90.0 simulated seconds with zero goals. See [reproduction and failure log](NOTES.md) for all seeds, the observation probe, extra interventions and video generation.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 46.21 | 6 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 46.22 | 0 | 0 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 46.2 | 6 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 46.05 | 0 | 0 |
<!-- /results -->

Each start appears under four decisions. Equal-height arms use equal shares of the total lift. With equal lines, that same command is sufficient. The shortcut crosses both targets without dwelling. The [extra layouts](results/holdout.csv), [failure probes](results/stress.csv), [mount survey](results/mount.json) and [recording audit](results/audit.csv) are separate from the table.

Eight mirrored pairs constitute the test set. A second run from an independent copy matched all 64 archived files by SHA-256 on the same host and build. These are scripted trials with shared randomness within a pair. On an AMD EPYC 9354 the [second-host audit](results/cross_host.csv) matched outcomes, points and opened bins on **64/64**. 19 event traces matched exactly. The largest change in end time was 14 ms. No full numeric file matched across CPUs.

## Review limits

All three strict folder checks pass. See the shared [seven-item self-check](../chariot-twin-hoist/results/self-check.md) for the evidence and the checks that remain open.

- **4. Physical objects.** The loaded lines transmit tension. Each visible span lacks its own mass, contact and bending. Rigid tyres and pads approximate compliant material. Some of the mine set and machine trim is visual only.
- **5. Independent play.** The trusted callback and measured scripted controls are available. The project was limited to one development model. Two independent blind model trials have yet to be run.
- **6. Source scope.** The full task video covers the new mine from pickup to landing. Only the cooperative collectible interaction was compared with the source game. The path, two stations and scoring are specific to this benchmark.

## Work record

@Diffire selected the multi-embodiment and tool comparison and requested human review before submission. The OpenAI Codex assistant (client setting GPT-6.3 Astra) built the simulation and original set, implemented the controls and scoring, ran the tests and renders and prepared the report. Physics code for this folder was measured at revision 7133100. Human time was about two hours. @Diffire reviewed the full footage, images, implementation, evidence and attribution and approved release under Apache-2.0 on 2 January 2027. Third-party assets retain their stated notices.
