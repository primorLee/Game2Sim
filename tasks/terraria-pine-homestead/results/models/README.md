# Independent player attempts

For a blind run, copy **only** [inputs](inputs) into an empty directory. Give each model a separate copy. It sees the initial numbers, goals, costs, source locations, support graph and six MuJoCo views, two per arm. The stock file uses metres. The two players returned command arrays. No policy code, traces, results or solution were in the packet. Each model chose one open-loop plan for all three arms. We evaluated one round on seed 0. The test measures planning with a shared library of motor skills, without a training step or online visual feedback.

| Player | Commands | Panda | iiwa 14 | Gen3 | Selected replay |
|---|---|---|---|---|---|
| A, OpenAI Codex GPT-6 family | [playA](playA.json) | 24/24 | 24/24 | 24/24 | Panda, first in the tie |
| B, Claude Code Opus 4.8 | [playB](playB.json) | 21/24 | 22/24 | 20/24 | iiwa 14 |

[Per-part results](rounds.csv) count each required installation at inspection. Bench engagement and the light are separate conditions. The six JSONL files include all gains and losses of credit. Player A seats the chair before installing the back. Player B fits the door, chair and torch before the rear courses. Its best trial lights the torch at 118.41 s, loses the door at 133.37 s and loses the torch for the last time at 280.76 s. It has 22 parts and no working light at inspection.

We inspected the command arrays for valid public operations, added a temporary dispatch in a throwaway clone for `run_trials.py . --try playA` and `--try playB`, and recorded the resulting physics. Each command was passed to `Trial.tool`. The dispatch was never added to the normal policy. To replay a saved command array without editing policies, run the following in **any** of the three task folders after installing the requirements.

```sh
python ../terraria-pine-homestead/results/models/run_player.py playA --record recordings/playA-0.npz
python ../terraria-pine-homestead/results/models/render.py playA recordings/playA-0.npz recordings/film
python ../terraria-pine-homestead/results/models/run_player.py playB --record recordings/playB-0.npz
python ../terraria-pine-homestead/results/models/render.py playB recordings/playB-0.npz recordings/film
```

The renderer uses the task's `film.py` with the player label and an explicit inspection failure message. The files in [the archive](https://github.com/AetherNoah/Game2Sim/tree/e16429a75331f953776942c1738aaecf0c3da8a9/evidence/terraria-models) include the video clock in simulation seconds per frame and the complete NPZ for each selected attempt.
