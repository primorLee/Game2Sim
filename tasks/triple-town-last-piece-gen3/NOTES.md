# Notes

For the next person or assistant who works on this folder.

## The brief

Written by the assistant on 1 January 2027 and posted as proposal #196. No person had answered when the task was built.

- Part: one short round of Triple Town. A board that already holds six pieces, five dealt pieces, a goal of one hut.
- Winning plan: the last grass goes onto the cell that touches the bushes and the trees. Losing plan: the last grass and an earlier one exchange their cells. Shortcut: finished trees from the supply shelf.
- Tested rule: the new piece appears where the last piece of the group was laid (`merge_at_last`).
- Left out: bears, crystals, the storehouse, treasures, coins, high kinds.

## Measurements

| Measure | Value | Compared with |
|---|---|---|
| Distance of a laid piece from the middle of its cell | at most 0.7 mm with the Panda, 0.4 mm with the UR5e, and 0.5 mm with the Gen3, in the winning trials of seeds 0 to 15 (80 pieces each) | 3.5 mm from the middle to the edge of the free room, 10 mm of the detector |
| How far the pieces that lie on the board from the start move | less than 0.01 mm in the same trials, with each robot | 14 mm end the round |
| Aim error that the winning plan bears, Panda, older code | 3 and 5 mm: 8 of 8. 7 mm: 5 of 8. 9 mm: 1 of 8. 12 mm: 0 of 8 | not played again with the present code |
| Gap between the pegs of two neighbours | 41 mm | the fingers open by 9 mm on each side of a peg to let go |
| Payload | Panda 3 kg, UR5e 5 kg, Gen3 2 to 4 kg (data sheets, without the gripper) | piece of 0.10 kg |
| One piece from the tray to the board | about 30 s, for each robot | the clock of 600 s |
| Orders of the five pieces on the same five cells that build a hut, by the rules | 2 to 12 of 120, seeds 0 to 15 | |
| Random cells for the five pieces, by the rules | 5 of 90,000 rounds build a hut | |

## Done

- Rules, detectors, and layouts with tests that need no simulator. The plans by the rules alone on 300 seeds. Tests with the simulator: the start, a piece held over the board, lifting a piece off the board, and a whole round by the tools.
- Trials of 16 seeds, the three checks, and new seeds 100 to 115 with the winning plan.
- Recordings of every seed for the winning and the losing plan, videos of a win, a loss, and the shortcut.
- The robot moved into `env/robot.py`. Two more folders, for the UR5e and the Gen3, each with a Robotiq 2F-85, with all trials and recordings, and a video of a win.

## Open

- Play the game and check the rules marked *source*, above all where the piece appears in a chain.
- Let a model play through `agent/tools.py`, and give `pick` a grasp from the picture in place of the true pose.
- Rounds where two groups compete for the last piece, or where the storehouse is needed.
- A deal that is not known from the start, as in the game.

## Failed, and why

- The first tables of the new robots: the UR5e won 15 of 16 and the Gen3 8 of 16. A piece came down 7 to 15 mm off its cell in the far rows, rested on its neighbour, and was not laid, so the next piece was out of turn. Two causes. The point 12 cm above a cell of the far row lies out of the reach of all three arms, the Panda's too, so the arm stopped hard there and the peg slipped in the fingers. And the Gen3 on the Panda's column had its elbow almost straight over the far rows. Now the hand comes from 9 cm above the cell and waits 5 cm above it until it stands over the middle. The column of the Gen3 stands 15 cm further forward and is 20 cm higher. The Panda's trials were played again with this
- The Gen3 then lifted pieces off the near row while it backed off. The position servos of Menagerie are damped so much that its joints trailed their targets, and the hand moved 9 mm sideways and tilted. Its damping is lower now (`env/robot.py` of its folder)
- A review found that a piece could count as laid up to 10 mm off the middle along both sides, 14 mm across the corner, where the detector of a moved piece begins. A model's plan could have lost a laid piece at once. A piece now counts as laid within 10 mm in any direction, a test says so, and all trials were played again. The scripted plans lay their pieces within 0.7 mm, so their tables did not change
- The first trees looked like bushes. The shape of the cone was set higher than meant, because MuJoCo already corrects for the centre of a mesh, and a peg of 20 mm hid it. The peg is now 14 mm wide.
- In the first layouts a stray tree could lie two cells from the waiting tree, so that the dealt tree alone could have connected three trees and built a hut without any grass. Stray bushes and trees now lie at least three steps from the waiting ones, and a test says so.
- The base would have touched the table on a way from the north end of the tray to the supply shelf, which no plan drives but a model might. The route now goes south around the table.
- A test moved the hand straight from the carrying pose to a cell and swept through the pieces on the board. The round ended by `laid_piece_moved`, as it should. The test now comes from above, as the plans do.
- The review by Codex found that a piece that was not dealt went unnoticed if it came to rest while a chain was still on its way to the hut. It ends the round now, with a test.
- The first video was hard to read: the board was small and the arm hid the merges. The camera is closer, the board is also drawn as letters, and merges run at half speed.
