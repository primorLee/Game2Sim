# Hay Day · Leave room for corn

A fixed KUKA LBR iiwa 14 receives five crop lots for a feed mill. The two plans use the very same lots. With two wheat in stock, a second wheat lot strands the mill without room for corn. Waiting or moving faster cannot fix the stock balance. This tests intake order independently of recipe duration, item selection or a workday deadline.

[Proposal #106](https://github.com/primorLee/Game2Sim/issues/106) · `hay-day-silo-feed-iiwa14` · Thinking ahead requested, classification pending. Submitted for maintainer review.

![Robot at work, lifting the front middle corn tin](media/preview/closeup.jpg)

| Receiving station | Wrist camera |
| --- | --- |
| ![Angled view of all five tins](media/preview/overview.jpg) | ![Gripper view](media/preview/wrist.jpg) |

The work views show the same recorded sample during the first lift on seed 22. Opposing fingers touch the yellow corn tin. The front middle pad is empty and four tins remain on the bench.

[Bench detail](media/preview/detail.jpg) · [Front view](media/preview/front.jpg) · [Wrist at the same instant](media/preview/wrist.jpg) · [Policy station view](media/preview/station.jpg)

## Three arm models

[Franka Emika Panda](../hay-day-silo-feed/README.md) · [Panda with Allegro V3](../hay-day-silo-feed-allegro/README.md) · [KUKA LBR iiwa 14](media/win.mp4) · [Franka Research 3 (FR3)](../hay-day-silo-feed-fr3/README.md)

This folder runs the KUKA LBR iiwa 14 with a parallel gripper. The two Panda hands count as one arm model. Each configuration plays alone with identical seeds, scoring and decisions. See the [self-review](SELF_REVIEW.md).

The iiwa servo uses position gains of 4500, 4500, 3500, 3500, 2000, 2000 and 2000 N m/rad. Torque caps are 176, 176, 110, 110, 100, 40 and 40 N m. Damping and armature are simulation parameters. A 160 mm rear mounting offset keeps the near guard inside the elbow range. The parallel gripper comes from the Panda model. A fixed flange mount approximates the interface. Hardware integration has not been tested.

The optional Panda configuration replaces the stock parallel jaws with the 16-joint right Wonik Allegro Hand V3. The [Panda and Allegro combination](https://tml.stanford.edu/safe-pbds/) has been used on hardware. This simulation uses the Menagerie link geometry and joint limits. The 60 g adapter, position gains (14 N m/rad, 0.10 N m s/rad), 0.42 N m actuator bound, joint armature and pad friction are simulation choices. No hardware match is claimed. Independent joint targets bring the thumb against the index and middle fingers. Credit requires opposed contacts, and any digit or the palm touching prevents release. All configurations use the same rule code, seeds, object poses and reference decisions. Each runs alone.

## Reading the mill

The wheat and corn badges identify the drums. The sign below them gives the recipe for one chicken feed order. On the work panel, the **upper row** and needle show occupied silo space. The **lower row** lights one bag per queued order. The same indicators appear in the robot camera. The video adds a matching row of bags next to the score, worth 25 points each.

At the fourth intake both plans fill all four spaces with two orders already queued. Check the crops in the upper row. Only the mix with corn lets the next press spend ingredients. The batch enters the queue at that press. The bag symbol represents an order, while the gripper carries a sealed metal tin. Production and collection are outside this trial.

[A feed mill view](https://www.gutefrage.net/frage/wofuer-ist-der-fleischeimer-bei-hayday) informed the separate order slots. Run `python mill_art.py` to redraw the original recipe, bag and drum graphics.

## Task

- Five distinct crop admissions and four queue admissions give nine progress events. The three actions are pushing the scale cover, pulling the switch guard and pressing the order button. [Rules, assumptions and references](RULES.md) explain why queued batches and finished goods differ.
- A fixed arm reaches the entire station. Only the silo capacity changes in the control. The test changes one decision at the last pair of packets. The shortcut holds the key and tries to register the final packet without letting go.

## Environment

At the first take, the closed hand pushes the scale cover away and pulls the switch guard toward the base. Both have 144 mm of travel. The receiver and order key require at least 110 mm of clearance on their respective slides. The handle and its top trim transmit force through contact. The rails and guides are fixed.

- MuJoCo 3.13.0, Python 3.12, CPU. Development seeds 0–399, reserved training range 400–999, paired evaluation 1000–1015. The preload alternates, crop labels shuffle and the packets start up to 4 mm off centre on each axis.
- Add `def my_plan(tools):` in `policies/plans.py`. Read `tools.picture("station")` or `tools.picture("wrist")` for 640 × 360 RGB and `tools.display()` for wheat, corn and admitted orders. Call `take(slot)` for front row slots 0–2 or rear slots 3–4, left to right in the station view. Wheat tins have a red lid and a wheat stamp. Corn tins have a green lid and a corn stamp. Side marks read W or C. Call `place()`, `press()` or `wait(seconds)`. All methods are on tools. Return when finished. Only the three reference functions get the crop labels as a string. No controller uses the randomized packet coordinates to aim.
- Actions block while MuJoCo steps at 400 Hz. The watchdog is 120 simulated seconds. Each recording in `recordings/` holds 20 Hz state samples and the terminal state, controls, contacts, gripper flags, inventory and event times.

## Run it

From the repository root

```bash
python -m pip install -r tasks/hay-day-silo-feed-iiwa14/env/requirements.txt
python tasks/hay-day-silo-feed-iiwa14/fetch_panda.py
python skills/game2sim/scripts/run_trials.py tasks/hay-day-silo-feed-iiwa14 --try nothing
python skills/game2sim/scripts/run_trials.py tasks/hay-day-silo-feed-iiwa14 --try shortcut --off release --seeds 17
python skills/game2sim/scripts/run_trials.py tasks/hay-day-silo-feed-iiwa14 --replay
python skills/game2sim/scripts/check_task.py tasks/hay-day-silo-feed-iiwa14
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 51.51 | 4 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 39.28 | 2 | 50 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 51.44 | 4 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 51.35 | 3 | 75 |
<!-- /results -->

- Videos: [Complete win](media/win.mp4) and [Panda loss](../hay-day-silo-feed/media/lose.mp4) on seed 1000. Both use the recorded states at 20 Hz, with a 1.5 s hold on the last frame. The two rows on the panel show crop units by colour and orders queued in green. The dial shows total fill up to four.
- [Per-seed recordings](dataset/) include all 16 winning trajectories and the seed 1000 loss. [Event traces](results/traces/) cover all four conditions. Run `python audit.py` here to check the 17 packaged archives against their traces, stock balances, sensor windows and grasp flags. After a full replay run `python audit.py --source recordings --physics` to inspect all 64 local archives and recompute contacts from every saved pose. Exact contact comparisons were tested on the same Windows machine and MuJoCo build. The 400 Hz sensor rows record qualifying contact intervals with the columns in `sensor_columns`. Slot −1 denotes the switch.
- To reproduce the media from this directory, install `imageio-ffmpeg==0.8.2` and use `python film.py win`, `python film.py lose` and `python compare.py`. These commands use the packaged dataset even if another trial exists locally. Use `--source recordings` with the film script to render your own replay. For the development stills, run `python ../../skills/game2sim/scripts/run_trials.py . --try win --seeds 22` followed by `python preview.py 22 4`. The model and videos share the scene and lighting sampler. The overview and enlarged stills use review cameras or higher resolution.

### Why both full silos behave differently

![Fourth admission in each trial](media/preview/choice.jpg)

After three deliveries the silo contains two wheat and the machine has queued two orders. The next packet fills the remaining two spaces. Two wheat and two corn allow a press. Four wheat leave no way to queue another order. This result depends on the limited set of outlets described in the [rules](RULES.md).

The rule-only test enumerates every distinct crop order with immediate processing. Starting with wheat, 2 of 10 orders succeed. Starting with corn, 2 of 5 succeed. All 15 succeed without the capacity check. These are logical cases, separate from the physical trials.

The [work log](NOTES.md) distinguishes development runs from the comparison. No game client or trained agent was run. Source mechanics are documented from published references. The arm handles sealed rigid tins. Opening the lids, grain spillage and production after queue admission are outside the simulation.

## Reproducing the new checks

`tools.labels()` gives the five printed crop codes in slot order. The two model players used these labels and the silo display on seed 1000. Each model finished with all four arm and hand configurations. See [independent scripts and outcomes](../hay-day-silo-feed/results/self-check.md) for the methods, films and limits of this single-seed test.

## Work record

ymping666 selected the task, directed development and reviewed the preview and results. Estimated human effort was about one hour, separate from simulation and rendering. Codex assisted with research, physics, scripts, tests and documentation. The contributor reviewed the earlier gripper submission and agreed to Apache 2.0. The new two-hand evidence was checked programmatically. Maintainer review remains open.
