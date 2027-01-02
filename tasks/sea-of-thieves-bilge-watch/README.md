# Bilge watch · Unitree G1

## Task

Water is rising in a sloop. You can reach the near breach immediately. The far one is beyond the bucket. Is the near repair worth the time?

[![Three work areas below deck](results/media/deck.jpg)](results/media/win.mp4)

[Watch the rescue](results/media/win.mp4) · [Watch the reversed choice](results/media/lose.mp4) · [See a hip strike](results/media/contact.mp4) · [Onboard view](results/media/online.jpg) · [Rules](RULES.md) · [Evidence](NOTES.md) · [Self-review](REVIEW.md)

This is an original one-player damage-control exercise based on the flooding and repair loop in *Sea of Thieves*. The two open holes admit 0.540 units/s together. A boat starting at 30 sinks at 36. It takes 11.112 s to sink if the player does nothing. Survive by sealing both holes and getting the level down to 8 or less by 64 s. Let go and stay clear so the equipment can reset.

The two gauges read **0.040 near and 0.500 far** on seed 40000. Start at the bucket, seal the far leak, return for three loads and finish the near repair. On 40001 the readings trade places on the same deck. Seal the near leak first, empty four loads and finish at the far end. Each trip costs real time. Other orders can also work. The [alternative plans](results/alternatives.csv) test that claim.

The original proposal asked whether the first move was forced. The measured result is narrower. The swap separates the two reference orders on every scored pair, while some other routes still save the ship. One route even changes outcome across robots. See [the route comparison](REVIEW.md).

The [mechanic inventory](RULES.md#kept-changed-left-out) covers one solo flooding incident. In all 16 reference wins there are **six scored sub-goals**. The robot seals two breaches and discharges four loads of nine balls. The judge credits each ball separately and accepts other ways of meeting the water target. The **three kinds of action** are walking between stations, pressing a spring-loaded plank until it seals and tipping a bucket to pour a load. After either contact operation, the robot must withdraw so the fixture resets.

[Play the complete runs and comparisons in a browser](https://rawcdn.githack.com/Diffire/Game2Sim/83a3c35620f50a52eb612c14aa9268f2a9d153c3/index.html) · [Seven-item check and fresh replay ledger](results/self-check.md)

**Scope.** The ropes are static meshes and parts of the scenery lack contact. The water balance and 36 rigid payloads approximate bailing. The two blind model trials are outstanding. The exercise is a single emergency within a voyage. Items 4–6 of the joint check describe these limits.

## Environment

Unitree G1 (29 body joints and two 7-joint Dex3-1 hands). The free base stays upright through floor contact and torque control. A frozen Unitree locomotion network tracks velocity requests. Fourteen arm position and velocity channels are neutral in its observation so arm commands can vary independently. The torso and legs still react to contact. The script chooses stations. The network never sees the chart, gauges or score.

![Measured work on the fixture](results/media/work.jpg)

The robot must walk to a work area, load a spring-backed plank with its hand, or turn a loaded rocker, and withdraw. A dropped ball counts only after the discharge checks and a sustained catch. Four loads of nine balls can give 36 units of relief. The first load is already in the rocker and three shutters feed the others. A fixed-point water balance updates every physics step. The moving column shows that balance. The sea, mist and splashes are scenery. There is no fluid solver or moving deck.

**Agent interface.** Call `capture.play_agent(agent, seed=16000, record=path)` under Isaac. The callback receives `agent(observe, robot)`. Each `observe()` returns a 640 × 360 RGB image from the head, the task text, a chart rounded to 5 cm and the values from `robot.read()`. Those values include base pose and velocity, joints, time, water, inlet rates, seal indicators, rocker angle, delivered count and score. No observation contains a recommended route. The supplied camera client [samples RGB](demo.py) while driving by instruments. The scored scripts use exact surveyed locations. Neither demonstrates image understanding.

| Command | Meaning | Simulated time |
|---|---|---|
| `arm(left, right, weight, pitch)` | Two seven-angle targets in radians, blend in [0,1], trunk pitch within ±0.35 rad | Latched |
| `command(forward, lateral, turn, seconds, curl)` | Forward −0.8 to 1 m/s, lateral ±0.30 m/s, yaw ±0.2 rad/s, shared curl in [0,1] | 0.02–22 s rounded to the closest 20 ms |
| `wait(seconds)` | Command zero velocity while balancing | Same limits |

The simulator advances only during commands. A [visit](policies/plans.py) is an optional sequence of commands. Contact, travel and the physical receivers decide what it accomplished. See [the controller](env/walk.py) for argument and joint limits. No movement command accepts a game object ID.

## Run it

Install [Isaac Sim 4.5.0 standalone](https://docs.isaacsim.omniverse.nvidia.com/4.5.0/installation/install_workstation.html) for Linux x86-64 with the appropriate NVIDIA license and driver. Set `ISAAC_ROOT` to the distribution containing `python.sh`. Run from the repository root in a writable checkout. Plain `python` needs NumPy for the audit. The unit tests use only the standard library. The camera example needs RTX and Pillow.

```bash
T=tasks/sea-of-thieves-bilge-watch
S=skills/game2sim/scripts
I="$ISAAC_ROOT/python.sh"
python "$S/check_task.py" "$T" --strict
(cd "$T" && python -BS -m unittest discover -s tests -t .)
python "$T/audit.py"
python "$T/audit.py" --challenge
python "$T/prepare.py"
"$I" -m pip install --no-deps --target "$PWD/$T/downloads/runtime" onnxruntime==1.22.0
export PYTHONPATH="$PWD/$T/downloads/runtime${PYTHONPATH:+:$PYTHONPATH}"
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay --only win --seeds 40000
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay --seeds 40000-40001
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay
"$I" "$PWD/$T/demo.py" --seed 16000 --every 50 --out "$PWD/$T/recordings/rgb"
```

[prepare.py](prepare.py) checks the pinned policy before use. For an offline test, stage the file in `downloads/` and add `--offline`. The ONNX package is local to this task.

The first replay checks one rescue. The pair runs all four conditions on the two inlet assignments of one layout. The full replay checks all 64 rows. [NOTES.md](NOTES.md) covers recording, audit, timing sensitivity and hardware. [ASSETS.md](ASSETS.md) lists sources and optional conversions. No VLA or training is needed. The separate Isaac installation is why `on_github` is null.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 52.03 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 20.36 | 0 | 25 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 52.03 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 64 | 0 | 60 |
<!-- /results -->

On seed 40000, Unitree G1 finished in **58.098 s** with 5.84772 units left. Reversing the choice sank the ship in 11.792 s. With ingress off, that same order succeeded. Omitting the slower repair left a hole. The binary source outcome records rescue. The local progress scale rewards each repair and each receipt and reaches 100 only on rescue.

Across the 16 reference wins the median path was 13.99 m. The robot spent a median 27.90 s on one supporting foot. It lost two of 120 additional trials to body contact. These are results for a fixed controller on paired layouts. They give no estimate of success on arbitrary damage, perception or real hardware.

**Matched layouts.** The [trial archive](results/states/) has one recorded win for every seed, plus the failed order and the same order with inflow disabled on 40000. The two assignments of every breach pair differ only in the leak rates. See [four-condition traces](results/traces/), [the independent audit](results/audit.csv) and [additional routes](results/routes.csv). Trial version `0a757d1` and all 64 table rows identify the measured controller. The [plan comparison](REVIEW.md) keeps the additional routes separate. The [deck probe](NOTES.md#deck-contact-in-playback) checks support heights at every recorded pose.

## Work record

@Diffire selected the bilge task, requested physical interaction across bodies and hands and approved the first station design. An OpenAI Codex assistant built the fixtures, original scene, controller adapters, plans, tests, render pipeline and documentation and ran the experiments. The requested client setting was 6.3 Astra. The simulator does not log a backend build ID. No project-team implementation help was used. @Diffire estimates two hours of human work for the three-robot task together and confirmed reviewing all films, pictures, the implementation and attribution on 2 January 2027.
