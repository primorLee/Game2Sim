*This is the text of the proposal [primorLee/Game2Sim#30](https://github.com/primorLee/Game2Sim/issues/30) as it was on 1 January 2027, before the task was finished. Its open problems 1, 2, and 4 are solved. [README.md](README.md) describes the finished task.*

<!-- Title: [Proposal] Stardew Valley: water and harvest one field before the day ends. The text of the issue on 1 January 2027 -->

## Task

- **Game, with its catalog ID:** Stardew Valley, `stardew-valley`. Task ID: `stardew-valley-field`
- **The one part:** one day on a farm that is already running. Three plots hold parsnips that were planted days ago and are ripe today. They are harvested and put into the shipping bin. The other six hold young plants that only need water today. Nothing is watered and harvested on the same day.
- **Main ability:** time pressure
- **The decision a level tells apart:** refill the can only when it is empty, or top it up before every plot.
- **What makes it hard:** the robot has to hold the can, tilt it, and set it down to fill it. The can holds water for 3 plots, the pump is outside the field, and every extra trip costs time that the harvest needs. Left out: money, buying seeds, growth over several days, energy, weather, and villagers.
- **Success, failure, timeout:** success when every dry plot is wet and every parsnip lies in the bin. The end of the day is a rule of the game and ends the level. There is no other clock.
- **Length and seeds:** about 6 minutes of simulated time. The seed chooses which 3 of 9 plots are ripe, how each parsnip stands, and where the pump and the bin are. 16 seeds for the table, others for building.
- **Sub-goals and kinds of action:** 9 scored sub-goals (6 plots watered, 3 parsnips shipped) and 5 kinds of action (driving, pressing the pump, watering with the held can, grasping, placing).

## Rules and robot

- **The first can holds 40 uses and is filled at any water or a well:** [Watering Cans](https://stardewvalleywiki.com/Watering_Cans), [Gamer Empire](https://gamerempire.net/stardew-valley-how-to-fill-watering-can/). Here 3, so that it runs out on a small field. An empty can waters nothing.
- **A day runs from 6 am to 2 am, about 14 real minutes:** [Day Cycle](https://stardewvalleywiki.com/Day_Cycle), [The Escapist](https://www.escapistmagazine.com/stardew-valley-day-length-real-time-explainedn/). Here 420 s for one small field, measured again with the can in the gripper: about halfway between the slowest win and the fastest loss.
- **Crops are sold through the shipping bin, and the gold comes the next morning:** [Shipping](https://stardewvalleywiki.com/Shipping), [Sprinkler guide](https://stardewvalleysprinkler.com/post/stardew-valley-how-to-sell-crops-a-farmers-complete-guide). The task scores the sale price as soon as the parsnip lies in the bin, because the level ends with the day.
- **Robot:** one Franka Panda arm with its two-finger gripper, from MuJoCo Menagerie, on a round mobile base of our own design, with one camera on a mast and one at the gripper. The arm keeps its force limits, and the finger tips are wider, 24 by 40 mm. The base moves on planar joints with limited force and speed and drives along straight lines. The wheels do not roll.
- **Water:** the gripper holds the watering can by friction alone. The robot sets it on a stone under the spout, presses the pump, and picks it up again. To water, it tilts the can and moves it over the plot. While harvesting, the can stands in a holder on the base. The water is a cone of rays from the can, and only the first surface a ray meets gets wet. No fluid is simulated.
- **Simulator:** MuJoCo 4.2.0 on a CPU. The computer is a Windows 11 laptop with an RTX 4080

## Test plan

- **Winning plan:** go to the pump only when the can is empty.
- **Losing plan:** the same work in the same order, but fill the can before every plot. The rule to switch off is the end of the day.
- **Shortcut:** never go to the pump and tilt the empty can over every plot. `sprayed_empty` will be in `prohibited_events`.
- **Assets:** a realistic farm. Ground, wood, stone, plants, trees, the can, and the sky are scans and photos from [Poly Haven](https://polyhaven.com/license) (CC0). The farmhouse, the shipping bin, the fence, the pond, and the pump are our own design, made by code, under Apache-2.0. The Franka Panda model is from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie), also Apache-2.0. Only the rough directions follow the standard farm of the game: house north of the field, shipping bin to the right of the house, pond in the southwest. Nothing is taken from the game, and its artwork is not copied. The light goes from morning to night with the clock. The look has no contact and no mass: 9 of 9 trials were identical with and without it.

**Already tried.** This is a pilot, not a trial table. Nothing is attached to the gripper, and the plans read the true state.

Whole days, 16 layouts (seeds 400 to 415) that were not used to choose the time limit:

| Plan | Completed | Time |
|---|---:|---:|
| Winning | 16/16 | 329 to 369 s |
| Losing | 0/16 | 420 s, day over |
| Losing, end of the day off | 16/16 | 486 to 534 s |
| Shortcut | 0/16 | all work done, no plot wet |

With the empty-can rule off, the shortcut completed 16/16 on seeds 100 to 115 and again on 200 to 215, so the rule is what stops it.

Grasping, 48 parsnips for each error of aim. Each one was lifted, driven around the field with four hard stops, and put into the bin:

| Error of aim, sideways and in reach | In the bin | Largest movement in the hand |
|---:|---:|---:|
| 0 mm | 48/48 | 13 mm |
| 5 mm | 48/48 | 16 mm |
| 10 mm | 35/48 | dropped |
| 15 mm | 33/48 | dropped |

**Open problems**

1. The camera pictures and tools for a model were built for the first pilot and have to be adapted to the can. No model has played yet.
2. The trials have not been repeated on Linux.
3. @LiankangZhou has played the original game, but there is no recorded comparison of the two plans in it yet.
4. The scarecrow and the hens are not drawn in the realistic look yet. They already have contact shapes, but the videos do not show them.

## Team

- **GitHub names, and who does what:** @LiankangZhou: chose the game and the scope, and will check the source rules and the evidence before the pull request. Claude, an AI assistant, drafted the design, wrote and ran the pilot code, and drafted this text.
- **Videos:** two pilot videos are below, one win and one loss, both on seed 100
- **Help we need:** please look at the pictures and tell us whether the look is close enough to a real farm, so that the rest can be done in the same way.

## Pilot videos

The speed changes during the film and is shown on the screen. Nothing is cut out.

**Win, seed 100**

https://github.com/user-attachments/assets/2b95e4a7-3b0e-449b-af99-2f1dbda56a3c

**Loss, seed 100**

https://github.com/user-attachments/assets/1765711f-8454-49a7-8edb-352a258f5c04

## Pictures

<img width="1600" height="900" alt="corner-4-shipping-bin" src="https://github.com/user-attachments/assets/85f5233c-42e4-4814-932d-4c4ddec3523f" />
<img width="1600" height="900" alt="corner-1-overview" src="https://github.com/user-attachments/assets/3c10e02f-3dae-4a69-a0df-09f80f55dd1c" />
<img width="1600" height="900" alt="corner-2-filling-the-can" src="https://github.com/user-attachments/assets/bd4f0984-3952-42f1-b509-3b67a048c4b7" />
<img width="1600" height="900" alt="corner-3-watering" src="https://github.com/user-attachments/assets/dad4077c-820a-4617-b936-90517a4bc9d5" />
