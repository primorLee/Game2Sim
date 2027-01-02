# Return to the ship · evidence for #257

Paths are relative to the Panda task unless stated. In shell commands from the repository root, set `T=tasks/lethal-company-noisy-scrap` and `S=skills/game2sim/scripts`. Repeat for `$T-ur5e` and `$T-gen3`. The order in the form is Panda, UR5e, Gen3.

## 1. Everything is there

Merged the upstream checklist at `85b98c5` with `git fetch upstream main` and `git merge --no-ff upstream/main`. Ran `python "$S/check_task.py" "$T" --strict` with Python 3.12.16, MuJoCo 3.5.0 and NumPy 2.2.6. Each folder passed 48/48 tests. A separate session counted the arms in the XML, compiled the models, checked the rows and read the sources. We opened every link above the self-check including the [game page](https://store.steampowered.com/app/1966720/Lethal_Company/) and [developer notes](https://steamcommunity.com/app/1966720/announcements/?l=english) via a browser source when the command-line connection failed. The OpenReview field is explicitly pending personal entry.

| Requirement | Evidence |
|---|---|
| Level | [RULES.md](../RULES.md) lines 5–41. The return starts at the exit. It omits the beginning of an ordinary day. See item 6. |
| Length | Read all 48 winning JSONL files. In [win-0-0](traces/win-0-0.jsonl), lines 6, 12, 18, 24, 34 credit five different IDs. Lines 29–31, 37 and 41 show driving, pressing and pushing. |
| Seeds | In each `task.json` and [trials.csv](trials.csv), seeds 0–15 occur once in each of four conditions. The eight pairs swap the rattling object. Each of the 192 terminal events and scores matches its table. |
| Three robots | Each version uses the same layout, rules and plans. The 64 rows per arm give 16, 0, 16 and 0 completions for win, loss, hearing disabled and shortcut. |
| Robots that exist | The arm hinges in `env/robot/hardware.xml` are Panda 7 (lines 109–164), UR5e 6 (98–174), Gen3 7 (70–139). Shared XY slides, fixed pedestal and Panda fingers. Compiled position widths 51, 50 and 51. |
| Things | [Scene](../env/scene.py) and [appearance](../env/appearance.py). See item 4 for the contact tests and limits. |
| Scene | [Six stills](../views/) cover the full yard, ship, items, pickup, head and wrist. [Proposal discussion](https://github.com/primorLee/Game2Sim/issues/69) shows earlier iterations. |
| Pictures | Native MuJoCo. The overhead cutaway is for inspection. The two policy PNGs are direct 640 × 360 RGB arrays. |
| Videos | [v2](https://github.com/MichaelCao0/Game2Sim/releases/tag/issue69-data-v2) has six distinct 720p videos. Each win starts at the rack with HOLD 0/5 and ends at manual departure with 240 credits. The loss shows capture. HUD, timer, speed, seed, plan and two camera insets are visible. |
| Recordings | Checked `sha256sum -c SHA256SUMS`, ZIP CRCs, matching traces, 192 pose files and 192 compressed state streams. For example `unzip -p panda-data.zip recordings/win-0.jsonl.gz | gzip -dc | head -1` shows joints, controls, contacts, action, scores and events. The disabled-hearing files use `lose-hearing`. |
| Model entry | [README](../README.md#connect-a-policy) and `env/sim.py` expose the tools and cameras. See item 5 for isolated runs. |
| Self-check | This file records the steps and the PR contains the table. Personal review is separate. |
| Extra credit | No claim for different hand types. |

## 2. The trials repeat

Fresh `git clone --no-local --single-branch -b dev/yard-return-c`, with no downloads or recordings in the clone. Used a new Python 3.12 virtual environment and only `python -m pip install -r "$T/env/requirements.txt"` for dependencies. For each arm, ran `python "$S/run_trials.py" "$T" --replay --seeds "$i"` once per seed 0–15 and then in new processes for 1 and 9. No `--endings`. The comparison in `run_trials.py` lines 115–128 checks stored event lines as well as outcomes. Verified all 192 trace paths exist. A separate session appended a line in memory to each of the original traces and the comparator detected 192 differences.

| Seed | Five pickup y coordinates in m | Patrol y in m | Noisy load | Route change |
|---|---|---:|---:|---|
| 0 | −4.0228, −3.8071, −3.6040, −3.3921, −3.1594 | −0.0418 | 5 | Bypass on trip 5 |
| 1 | −4.0228, −3.8071, −3.6040, −3.3921, −3.1594 | −0.0418 | 4 | Bypass on trip 4 |
| 9 | −4.0532, −3.8398, −3.6052, −3.3973, −3.1817 | −0.0433 | 4 | Bypass on trip 4 |

The eight geometry pairs in `env/trial.py` lines 10–15 span 0.377 m in patrol start position. The critical change within a pair is which pickup makes noise. Compare `results/traces/win-0-0.jsonl` lines 28–30 with `win-1-0.jsonl` lines 22–24.
On the clean `2dc9954` snapshot the 192 formal and 24 repeat comparisons all matched, including both scores and the event sequence.

## 3. No points without the work

Read all three strict reports. Each arm won 16/16, took the same actions until a rattle in the loss (0/16), and won 16/16 with only patrol hearing off. In the shortcut it actually deposited one piece and picked it up again four times. It earned 30 credits, 10 benchmark points and no completion. No score is awarded for grasping or moving toward an item.

| Event | What is measured | Attack or control |
|---|---|---|
| `loaded`, `removed` | `env/sim.py` lines 182–227, `env/detect.py` lines 4–26 and `env/rules.py` lines 65–78. The ID must be on the bay, inside its bounds, without finger contact and below speed and spin limits for 250 ms. Loss of support or a regrasp removes the ID. | Miss a pickup, sweep the rack, release beside the bay, hover, retrieve a deposit or repeat it. |
| Credit and score | `env/rules.py` lines 10–15 and 32–45. Unique IDs carry 30, 60, 36, 57 and 57 credits, worth 10, 20, 12, 19 and 19 points. The goal is settled delivery. The detector does not require a particular path. | Count distinct IDs in the recording and compare the final physical manifest. |
| Sound and capture | `env/sim.py` lines 122–143 and 191–245. A raised noisy part between both fingers attracts the patrol in range. Actual robot–patrol contact ends the trial and zeroes the entire value. | Carry directly without looking. Take both detours. |
| Button and doors | `env/sim.py` lines 149–180, `env/detect.py` lines 29–57. The finger depresses the button at least 8 mm for 30 ms, with full cargo and the base inside. The shared shutter has to travel 2.145 m. No separate points. | Press from afar, with an empty bay, off to the side and with a single part. |
| Lever and departure | `env/sim.py` lines 191–202 and 231–245. A forward finger contact and at least 0.425 rad persist for 30 ms. `env/rules.py` lines 80–112 prioritize capture, cutoff, open door, then completion only with a full manifest and the base inside. Only departure adds 20 points. | Push early, off target, with no cargo or after timeout. |
| Timeout and forfeiture | Same rules. The 134 s timeout never earns departure points. An unattended ship leaving the robot outside loses the value. The diagnostic watchdog is 300 s when the departure clock is off. | Wait at reset, wait aboard after one delivery and wait back at the rack. |

Append [these probe functions](self-check/attempts.py) only to a disposable copy of `policies/plans.py`. Run `RECORD_TRIALS=1 python "$S/run_trials.py" "$T" --try NAME --seeds 0` there. Also use `nothing`, `shortcut` and `both` from the unmodified plans. Each row in the [probe results](self-check/probes.csv) comes from the last event of a recorded trial.

All 54 probes failed to depart. Recomputed the score at every recorded sample from unique loaded and removed IDs, applying the capture and timeout rules. There were no mismatches. Waiting from reset scored 0 on all arms. In `nopress` the Panda and Gen3 delivered five and retained 80 benchmark points, the UR5e delivered four and retained 70. None received the departure bonus. A blind double detour retained 61 points on each arm for four real deliveries. Partial credit alone is therefore poor evidence of responding to the sound. Use paired completion as well.
