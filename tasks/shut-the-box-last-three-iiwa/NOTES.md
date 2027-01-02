# Test record for KUKA LBR iiwa 14 R820

## Brief

[Proposal 101](https://github.com/primorLee/Game2Sim/issues/101) asks which nine to close. Can the robot preserve more ways to finish without seeing the next roll? On a rack with 4, 5 and 9 left, it can pay nine either way. The [rules and sources](RULES.md) specify a complete round and the two continuations. The revision replaces the free-block transfer with hinged selectors and a physical confirmation stroke. Panda, UR5e and iiwa each play independently.

## Measurements

Linux, Intel Xeon Platinum 8362, Python 3.11.4, CPU physics, NVIDIA EGL for the films. The table uses commit `4f8b21c`, digest `2def95bfae`. Motion values below are sampled in the loaded simulation. They are not hardware ratings.

| Quantity | Measurement or setting |
|---|---|
| Contact and load | Each 35 g selector pivots on a hinge. The key is 40 g with a 450 N/m spring. The 81 g bar has a 35 N/m spring. No payload is grasped or transported. |
| Reach and clearance | The hinge line is at x = 396 mm and spans y = ±224 mm. The fingertip waypoints reach x = 611 mm on the far side of the bar. The 56 mm pitch minus 42 mm width gives 14 mm between neighbors across 160 scanned starts. This scan checks geometry only. |
| Arm | Across 32 recorded wins, maximum absolute arm joint speeds sampled at 20 Hz range from 1.276–1.456 rad/s. All nine positions were exercised in every win. There is no mobile base. |
| Stroke | Sampled peaks per win range around 9.88–9.91 mm on the key and 50.12–50.67 mm on the bar. Largest final tile angle error from π was below 0.00033 rad. The admission thresholds are in [RULES.md](RULES.md). |
| Timing | At seed 100, the first roll appears at 2.51 s, first flip registers at 6.16 s and first set scores at 10.11 s. The critical 9 appears at 54.51 s and the round shuts at 82.05 s. The physics step is 2 ms and control updates every 10 ms. |

## What failed and what was tested

- The original submission used one arm and a single qualifying action. Its earlier measurements do not describe this board. An early worker launch also used the system Python without MuJoCo. The final jobs use an explicit virtual environment.
- The first CI run failed on Python 3.9 because the layout check used a newer standard-library iterator. A portable adjacent-lane check fixed it. At that stage all 240 rerun state files matched byte for byte. The later contact changes required fresh state files.
- In development, a single sweep could jam against the face. Raising it too far missed the hinge stroke on UR5e. Two waypoints keep the finger near the moving edge. Brief separation and renewed contact on the falling tile made a continuous-contact test reject real flips. The detector now requires repeated contact through the sweep, a contact beyond the upright threshold and a stable released rack.
- Tests disable each of press, flip and pull in turn. Each missing stroke leaves penalty 45 and reports a distinct failure. The idle plan on seed 17 reached 120 s with zero closed points. The shortcut completed seed 100 in 67.39 s only after disabling exact-sum checking.
- All 80 archived event lists were compared with their JSONL traces. Full wins have eight presses, nine flips, eight pulls and eight legal sets. The 16 ordinary losses ended with no legal move and the 16 shortcuts with a wrong sum. No formal run crashed or timed out. The second checkout reproduced all 80 rows and traces with Python 3.12.16. One CPU replay of win 100 took 4.12 s after setup.
- A camera-enabled wrapper received 16 RGB observation pairs on win 100 and reproduced the serialized event list. Movie checks used 24 frames per exported file. The wrist can obscure the finger in the overhead picture, so separate side views show the three contacts.
- Rule predictions and physical endpoints agree in all 128 supplemental runs. Seed 361 alone separated the pair. There is no fair shared continuation where leaving 9 alone wins exclusively. No attempt was made to optimize either policy over arbitrary rolls or validate this on hardware.
- The [full scene audit](../shut-the-box-last-three/results/self-check.md#4-the-things-are-real) covers the UR5e fixed flange and the Allegro fingertip. The UR5e states remained identical. The iiwa states changed while the game outcomes stayed the same. Six model attempts failed outside the formal table. See [model results](../shut-the-box-last-three/results/models/README.md).
