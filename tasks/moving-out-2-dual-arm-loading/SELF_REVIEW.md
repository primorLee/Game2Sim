# Level and picture review · 2 January 2027

**Level 4 of 5. Pictures 4 of 5. Estimated similarity 62.5%.** Eight elements kept, four changed and four missing out of sixteen. Full [comparison and sources](RULES.md#kept-changed-left-out). The reference is the main timed move of Billie's Bungalor. We used the [playthrough description](https://www.youtube.com/watch?v=b_hqkFfntlY), [route guide](https://familygamesquad.com/moving-out-2-achievements-packmore/) and [optional objectives](https://www.powerpyx.com/moving-out-2-all-optional-objectives/), with the single-controller option. No direct game telemetry or frame-by-frame source verification.

Franka Panda, KUKA LBR iiwa 14 and Kinova Gen3 each ran all 72 trials using a pair of planar mobile bases and parallel Panda Hands. The film shows a joint carry through the room exit, a supported push and four small loads that must fit around each other. The first improvements to consider are more varied fastening hardware and softer light transitions. The scene compresses multiple rooms and alternative routes into one mandatory passage. Whether that preserves enough of the reference level is a reviewer judgment.

| Self-check | Result | Evidence |
|---|---|---|
| 1–4 | yes | [Files, replays, challenges and compiled shapes](results/self-check.md) |
| 5 | yes | [Both independent players](results/models/README.md) |
| 6 | yes, contributor assessment | Q2 and the 16-line list below |
| 7 | yes | @ZZongzheng0918 reported no problems with the v3 media. No additional change was requested. |

| Question | Finding | What we saw |
|---|---|---|
| 1 Recognition | no | A fresh viewer saw only a six-image contact sheet. It recognized a cooperative house-to-truck move and guessed the Moving Out series. It could not name the exact title or level. The dock number and DROP label gave no such information. |
| 2 Complete | yes, main timed job | [Start](media/scene.jpg), [transfer](media/carry.jpg), [finish](media/finish.jpg) and Panda timeout at 79 s. The named job runs from pickup in a furnished home through the exit to the truck, including return trips, packing and the timed outcome. The manifest is reduced to five. No mandatory completion step is delegated. Optional objectives and route choices are missing. |
| 3 Essential parts | yes | [RULES](RULES.md#kept-changed-left-out) retains the mandatory clear-and-load objective and the clock. The different truck layout, missing rooms, throwing and extra stars limit the comparison. |
| 4 Physical work | yes | [Panda film](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v3/win-panda.mp4) at 1.70, 15, 27.35, 29.70, 48.90 and 50.45 s. The arms grasp, lift, drive, push and reload. [Contact log](results/traces/win-6101-0.jsonl). |
| 5 Points | yes for ordinary pass | The win holds 5/5 and one pass star at 59.4 s. The [loss](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v3/lose-panda.mp4) holds 4/5 and zero stars at 79 s. The 20-point scale and stillness test are benchmark choices. |
| 6 Materials | yes | [Grip](media/close.jpg) shows wood grain, printed cartons and metal tabs. The larger floor and wall surfaces in [the room](media/scene.jpg) have texture, trim or joints. |
| 7 Light | no | Shadows from the mast at the start and near the threshold are hard-edged. The open cutaway admits even fill. [Carry](media/carry.jpg). |
| 8 Forms | yes with limits | [Push](media/push.jpg) shows working jaws, cleats and a separate lip. The independent viewer singled out the repeated black and yellow lifting tabs as the least natural detail. |
| 9 Place | yes with limits | Room walls, shelving, boards, fixtures, lane, dock guards and receiving truck are visible in [the overview](media/scene.jpg). Glazing is opaque and the observer side is cut away. |
| 10 Same view | yes | [Mast and wrist](media/onboard.jpg) and the inset in the films use the same textured MuJoCo scene. Cropping, camera pose and resolution differ. |

All 16 rows used for the score are in the rules. Missing elements include additional rooms, alternate routes through windows, optional chores, bonus rewards and assist settings. A factory grip on every load simplifies handling. No hardware test or exact comparison against a specific executable build was made.
