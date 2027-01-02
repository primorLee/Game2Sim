# Relay Panel · Franka Emika Panda

## Task

Resolve a 4 by 4 physical Minesweeper endgame. Five safe cells must be revealed with four presses. A chord exposes a clue that changes the next safe choice.

- Videos: [Win](https://raw.githubusercontent.com/AetherNoah/Game2Sim/13cbb3d5e037282ec75d9ea05dc71090be1ef426/media/relay-panel/win.mp4) · [Loss](https://raw.githubusercontent.com/AetherNoah/Game2Sim/13cbb3d5e037282ec75d9ea05dc71090be1ef426/media/relay-panel/loss.mp4) (Panda) · [Mine strike](https://raw.githubusercontent.com/AetherNoah/Game2Sim/13cbb3d5e037282ec75d9ea05dc71090be1ef426/media/relay-panel/trip.mp4) (Panda)
- [Proposal #104](https://github.com/primorLee/Game2Sim/issues/104) · [Rule mapping](RULES.md#kept-changed-left-out) · [Assets](ASSETS.md) · [Recorded states](https://github.com/AetherNoah/Game2Sim/tree/a2dc93cd6123c64e98d4fd69b7f0ea22b9ed65b3/evidence/relay-panel) · [Trial table](results/trials.csv)
- Scored sub-goals and three action kinds. Five safe-cell reveals. Push the sliding flag tray, swing the retaining arm clear and press the spring keys. Grasp and release earn no points. An uncovered clue opens its remaining neighbors when the adjacent flag count matches its number. A misplaced flag can cause a mine strike.

## Environment

One Franka Emika Panda arm with a parallel Panda gripper. MuJoCo 3.3.7, 2 ms integration, same rendering path for RGB and video. The actuator commands use IK targets and bias compensation. The reference scripts read public status and do not consume camera images. No learned or real-world policy has been evaluated.

Push the loaded tray into reach, swing the gate open, flag a certain mine and press the adjacent clue. Two cells open at once. The newly visible numbers resolve a pair of otherwise ambiguous cells. Single reveals need five presses and exhaust the cap. The control disables only the cap. A blind scan is the shortcut.

The panel is a physical late-game adaptation. The single marker is a free body. The tray has one sliding joint. A hinged guard physically obstructs pickup when closed. The flag can be retrieved and reused. The guard has no scoring role. No game client, hint service or full game board is embedded. The robot base is fixed. Surface decoration is visual only. No adhesive constraints or post-reset object teleportation. Instrument overlays are drawn on the rendered views. Camera, arm, control tuning and environment tolerances have not been validated on hardware.

## Run it

From this folder, in Python 3.10

```sh
python -m pip install -r env/requirements.txt
python -m unittest discover -s tests -t .
python ../../skills/game2sim/scripts/run_trials.py . --replay --only win --seeds 0
python ../../skills/game2sim/scripts/run_trials.py . --replay
python ../../skills/game2sim/scripts/check_task.py . --strict
python -c "import os; os.environ['PINE_RECORDINGS']='recordings'; from env.trial import run; run('update',0); run('singles',0)"
python -c "from env.trial import play; play('invert',0,record='recordings/trip-0.npz')"
python film.py
```

Use --only lose, lose_rule_off or shortcut instead of win for the other conditions. To collect NPZ files set PINE_RECORDINGS to a fresh directory and run the replay. The linked archive includes one full winning recording for every seed (50 Hz plus event instants). qpos, qvel, ctrl and contact pairs are accompanied by the start, events, event counts and a progress channel. The displayed game and benchmark scores are computed from the events. Replay rendering requires OpenGL. The checker and physics trials run headlessly.

A model can supply a generator to play. Use read('panel')['rgb'] and read('wrist')['rgb'] for 640 by 360 RGB. Call read() for public status. Actions are ("push", 0), ("turn", 0), ("mark", cell), ("unmark", cell), ("press", cell). Example with the reference generator

```python
from env.trial import play
from policies.plans import update
print(play(update, 0)['notes'])
```

Cells are numbered row-major from A1 (0) to D4 (15). The status field `armed` reports the open gate and `left` is the total mine count minus placed flags. The reference script enumerates the mine layouts compatible with the visible clues. It receives neither the seed nor the true layout. The offline archive includes privileged states for auditing.

On seed 0, both candidate boards contain a mine at C4. After flagging it, a press on D3 opens D2 and C3. The clues identify B4 as safe and A4 as mined. For an extra loss outside the trial table the Panda script deliberately inverts this inference. The final display reveals all four mines only after the strike. To regenerate that recording from the Panda folder use

```sh
python -c "from env.trial import play; play('invert',0,record='recordings/trip-0.npz')"
```

[Full recordings by seed](https://github.com/AetherNoah/Game2Sim/tree/a2dc93cd6123c64e98d4fd69b7f0ea22b9ed65b3/evidence/relay-panel) · [Development notes](NOTES.md)

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `update` | 16/16 | 0 | 24.43 | 1 | 5 |
| Losing plan | `singles` | 0/16 | 0 | 24.43 | 0 | 4 |
| Losing plan, tested rule off | `singles` | 16/16 | 0 | 26.68 | 1 | 5 |
| Shortcut | `sweep` | 0/16 | 0 | 2.25 | 0 | 0.31 |
<!-- /results -->

## Work record

AetherNoah supplied direction and game context. Codex assisted with implementation, simulation, measurements, graphics and documentation. The fork contains the trial table and event traces across all seeds. Review by upstream is separate. See [NOTES.md](NOTES.md) for changes and limitations.
