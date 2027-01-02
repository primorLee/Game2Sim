# Notes

For the next person or assistant who works on this folder.

## The brief

Shown after step 2 on 1 January 2027. It is also the text of the proposal.

**The part.** Job Simulator, Gourmet Chef job, first order: the Classic Breakfast. Pull the order ticket, turn on the grill, open the cold drawer, fry one strip of bacon and one egg (cracked by dropping it onto the grill), put both on the plate, and ring the bell that comes up. Catalog entry `job-simulator`, ability: basic manipulation.

**Rules, with sources** (all in RULES.md). Nobody on the team owns the game. The rules come from pages and from one recording of the order (JD Quad, Quest 2, 2021), read frame by frame.
- The order starts when the ticket is pulled (PC Gamer; recording 0:35.5).
- The dial turns the grill on (recording 0:41.0).
- Food cooks with time on the hot grill, added up: bacon about 2 s, egg about 2.5 s; bacon burns at about 3.5 s (recording, plus or minus 1 s). Burnt food is still served (wiki snippet; recording, the black bacon was served).
- The egg breaks when it is dropped onto the grill (recording 1:24.5). How hard is our choice: 1.0 m/s.
- The bell comes up once all food on the plate is cooked. Raw food keeps it down (Steam discussion, 2017). Taking food off hides it again (developer reply, 2019). Pressing it serves the order (recording 1:36.5).
- No clock, no way to lose. All times are multiplied by a time factor for the slower robot, 5 for now. Measured in step 3: 1, see below.

**What makes it hard.** The work of the hands: a ticket, a dial, a drawer, a thin strip, an egg that has to break over the grill and not beside it, food that has to stay on the grill long enough, and two transfers onto a plate. Seven scored steps (ticket, grill, bacon cooked, egg cooked, bacon plated, egg plated, served) and six kinds of action (pull, turn, open, grasp and place, drop, press).

**The robot.** One Franka Emika Panda with the Franka Hand, fixed to the counter, model from MuJoCo Menagerie (Apache-2.0). The catalog suggests a wheeled base. A fixed arm is simpler and enough: in the game the player mostly stands at one place, and we put every station within reach of the arm (all ten tested, see below). Simulator: MuJoCo 4.2.0, runs on the CPU, so GitHub can replay the trials.

**Winning plan.** Pull, turn, open, bacon onto the grill, drop the egg onto the grill, wait until both are cooked, both onto the plate, press the bell.

**Shortcut.** Put the raw bacon and the whole egg straight onto the plate and press where the bell comes up. The rule `cooked_first` should stop it. With that rule switched off, it is served (tested by the rules alone).

**Losing plan.** None: basic manipulation, working slowly is enough.

**Left out.** Customers and JobBot, the other orders and stations, flames and the fire extinguisher, walking around the kitchen. Changed: a cold drawer instead of a door, a ticket slot instead of the ticket wheel over the window, a dial on top of the counter instead of on the front of the grill, a thick-cut strip, and a fried egg that is touched as a flat block.

**Seeds and length.** 16 seeds for the table. A seed moves the food in the drawer, the plate, and the ticket slot by a few centimetres. One round of the winning plan should take about 2 to 3 minutes of simulated time (eight transfers at about 9 s each, plus cooking).

The person agreed, with two changes: the first video on 3 January 2027, and the team line "pentium3. I am responsible for design, implementation, experiments and verification, with AI assistance for research, code and testing." Posted as [#169](https://github.com/primorLee/Game2Sim/issues/169) on 1 January 2027. The same evening another team proposed a different part of the same game, Soupception (#162, pull request #164).

## Measurements of the robot

Measured with `python -m env.robot_check` in an empty scene (counter, grill plate, plate), MuJoCo 4.2.0, Menagerie commit 75baad42.

| Measure | Value | Compared with |
|---|---|---|
| Grip | 70 N squeeze (source: Franka Hand data sheet, continuous), pad friction 2.0 (as ManiSkill and robosuite set it), elliptic cone, impratio 10, pad solref 0.004 | The heaviest object, the whole egg, weighs 0.57 N. Safety factor above 200 with the food's friction 1.0. The Menagerie servo alone squeezed about 1 N on a 3 cm object |
| Push | Not needed | The drawer and the ticket are pulled, the dial turned. Measured in step 3 |
| Reach | All 10 stations reached with the fingers down, at the point and 12 cm above it, at yaw 0, ±45°, 90° (the drawer not at -90°). Farthest: the ticket tab, 0.65 m from the base | Panda reach 0.855 m (data sheet) |
| Grip width | 0 to 80 mm | Narrowest sides gripped: bacon 30 mm, egg 44 mm, fried egg 60 mm. Planned: dial knob 40 mm, drawer handle 20 mm, ticket tab 10 mm |
| Width and turning space | Not relevant, the base stands still | |
| Speed | 0.25 m/s when carrying, 0.1 m/s when going down or up the last centimetres (own choice) | Far below the limits of the arm |
| Time for one transfer | 8.1 to 9.6 s of simulated time: from above, down, close, lift 15 cm, carry, down, open, up | The player needs about 2 s. Step 3 fixes the time factor from this |
| Holding while carrying | The object moves 0.3 to 0.5 mm in the hand over a carry of about 0.5 m | Lifted 127 to 135 mm each time, set down 3 to 4 mm from the target |
| Dropped egg | Hits the grill at 1.22 m/s after a fall of 8 cm | Crack speed 1.0 m/s (own choice) |
| Sag | The tcp stands about 1.5 mm below its target under the position servos | Grasp heights keep 3 mm to spare, see below |

## Step 3 to 7, first pass (1 January 2027)

- `env/kitchen.py`: the boxes that touch, built from code with the seed, and the skills (pull the ticket, turn the dial, open the drawer, pick, put, drop, press the bell, step back). Layout: grill at (0.50, -0.04), dial at (0.28, -0.12), cabinet x 0.16 to 0.40 and y 0.36 to 0.60 with the drawer pulled along -y, printer at x 0.70, plate near (0.40, -0.36), bell at (0.22, -0.46).
- `python -m env.action_check 0-29`: every action alone on 30 seeds, 30 of 30 each (ticket pulled 4.8 cm, dial 72°, drawer open 15.4 cm, bacon onto the grill, egg dropped and hits at 1.25 m/s, fried egg and bacon onto the plate, bell pressed 9.8 mm).
- `env/trial.py`: the detectors (ticket ≥ 4 cm, dial ≥ 60°, on the grill, on the plate after 0.5 s at rest and let go, egg hit from the change of speed within 20 ms while it touches something other than the fingers, reported from 0.6 m/s, bell ≥ 5 mm while up), the recording (set `RECORDINGS`), and `run()`.
- Time factor 1, measured with `python -m env.time_factor`: the robot needs 52.0 s from the ticket to the bell, the player 54.5 s once 6.5 s of looking around are left out. Time limit 180 s, about 3 times the slowest win on the build seeds 20 to 35.
- `tests/test_actions.py`, `tests/test_reset.py`: each detector once when it should and never when it should not (carried over the plate, set down gently, bell hidden), the same start from the same seed, a minute without a policy in which nothing moves or scores. 35 tests pass.
- Trials on seeds 0 to 15: win 16 of 16 served, mean 55.6 s, score 4. Shortcut 0 of 16, score 1, timed out at 180 s. With `cooked_first` off the shortcut is served after 37 s (seed 20).
- `env/get_assets.py` downloads the 69 files of the Panda at Menagerie commit 75baad42 with SHA-256 sums, tested into an empty folder. `task.json` runs it under `on_github`.
- `env/film.py`: videos from recordings, the view of a player, the wrist camera in a corner, the board, the score, the plan, the seed, the speed.

## The look (1 January 2027)

- `env/look.py` draws the kitchen: the room (floor, tiles, plaster, window, lamp), the counter and its cupboards, the griddle in a steel frame, the dial with its marks, the plate, the bell in a brass ring, the cold drawer in steel with a white liner and a ceramic egg cup, the ticket printer with a slot and a light, the ticket with its print and a red clip, wavy bacon, an egg, a fried egg with a yolk, and a crock, a herb pot, salt and pepper out of reach. Four colour maps are Poly Haven scans (CC0, in ASSETS.md); every other shape and texture is made in code with a fixed seed.
- Drawn shapes: group 2, no contact, no mass. Boxes that touch: group 3, hidden. Within 3 mm of the boxes where fingers hold (ticket clip, drawer handle, food), within 1 cm elsewhere that moves. No ambient light and no headlight; three lights with something to see: the window, the lamp, the ceiling light.
- First spot (the grill corner) shown through the player and wrist cameras and agreed on 1 January 2027, then the drawer and the printer in the same style.
- `--replay` on seeds 0 to 3 gives the same numbers, and `--again` played all 32 trials again with the same table. `tests/test_look.py`: nothing drawn touches, and the same moves give the same motion to the bit with and without the look. 37 tests pass.

## Recordings (2 January 2027)

- Each row now also has `ctrl` and every contact (two shapes by name, normal force in N), and the first line names the joints, the actuators, and the cameras, as step 8 of the skill asks. All 32 trials were recorded again with `--again`: the same table, and every recording has the outcome, time, and score of its row in `results/trials.csv`.

## Videos and recordings online (2 January 2027)

- Release [job-simulator-breakfast-v1](https://github.com/pentium3/Game2Sim/releases/tag/job-simulator-breakfast-v1) of the fork, tagged at commit a3bc136: `win-0.mp4`, `shortcut-0.mp4`, `recordings.zip` (all 32 recordings), and `SHA256SUMS`. Downloaded again without logging in, all three sums match. A GitHub release, like most other task pull requests and the core team's own tasks; the fork has to stay up for the links to work.

## Done

- Step 1: RULES.md, env/rules.py, tests/test_rules.py (17 tests pass). Played by the rules alone, the winning plan is served, the shortcut is not, and with `cooked_first` off the shortcut is served.
- Step 2: env/arm.py (Panda, IK, straight moves, real grip), env/robot_check.py, the table above.
- Steps 3 to 7, first pass, see above. The look of step 4, see above.

## Open

- The answer of the maintainers to the proposal, [#169](https://github.com/primorLee/Game2Sim/issues/169).
- The videos and the first look on #169 by 3 January 2027. Draft pull request [#182](https://github.com/primorLee/Game2Sim/pull/182) is open.
- Mark pull request #182 ready for review.

## Failed, and why

- The raw egg that the shortcut cracks on the plate looked fried: a thick white blob, nearly opaque, on a white plate. A raw egg out of its shell now has shapes of its own, a thin clear puddle and a round yolk, and the fried shapes show only once the rules say cooked or burnt. The videos also say it in words: "Egg cracked, raw" and a line with how done the bacon and the egg are.

- The faces on two sides of every rounded box of the look pointed inward, so the camera saw through them at some angles (the printer looked hollow). The builder now orders the axes so that every face points out, which a check of all faces confirmed.

- The drawer did not open: the dial stood in its way, and the handle was 2.6 cm in front of the drawer, too close for a finger. The dial moved beside the grill, the grill got smaller, the cabinet moved to y 0.36, and the handle stands 5 cm off.
- The bacon and the egg were pushed out of the fingers by the wall of the drawer. The fingers open only 5.5 cm for the bacon and 6 cm for the egg there, and the food lies farther from the walls.
- The egg was set 10 mm into the floor of the drawer at the start and tilted. It now stands on the floor.
- No straight line existed from the ticket to the drawer handle. `go` falls back to moving all joints together, by the ready pose if the hand would dip.
- The fingers closing on the egg jolt it by 0.4 m/s, which the hit detector took for two small hits. Hits are reported from 0.6 m/s, far below the 1 m/s that cracks it.
- With time factor 5 the winning plan waited for the grill most of the time. The measured factor is 1.
- The whole egg put onto the plate by the shortcut rolled off and fell to the floor. The shortcut now drops it onto the plate, where it cracks raw.
- IK did nothing at first: `mj_jacSite` needs `mj_comPos` after `mj_kinematics`, otherwise the Jacobian is zero.
- A round fried egg (a cylinder) was lifted but swung out of the fingers on the way: two point contacts. A flat block with two parallel sides holds.
- A whole egg standing on its tip fell over and rolled off the counter. It now stands in a cup of eight blocks, 12 mm high.
- The fingers closed only to 52 mm on a 30 mm strip: the lower end of the finger mesh dragged on the counter and friction held it. The tcp now stays 13 mm above the support (8.5 mm of finger below the tcp, 1.5 mm of sag, 3 mm to spare).
