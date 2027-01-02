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
