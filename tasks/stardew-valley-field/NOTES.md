# Notes

For the next person or assistant who works on this folder.

## The brief

See [PROPOSAL.md](PROPOSAL.md), posted on 31 December 2026 as [primorLee/Game2Sim#30](https://github.com/primorLee/Game2Sim/issues/30).

## Measurements of the robot

From `python -m pilot.measure grasp`, `day`, and `clock` in this folder.

| Measure | Value | Compared with |
|---|---|---|
| Grip | 70 N per finger, friction 1.0 | A parsnip of 0.25 kg, which is 2.5 N, and the can of 0.93 kg, which is 9.1 N |
| Grip width | 74 mm with our finger tips | The stem is 30 mm wide, the grip of the can 22 mm |
| Aim | 96 of 96 delivered with up to 5 mm of error, 34 of 48 with 10 mm, 31 of 48 with 15 mm | The plans aim exactly. Through the tools for a model, see "Days through the tools" below |
| Movement in the hand | 13 mm at the bottom of the crop without an error of aim, 16 mm with 5 mm, over a tour with four stops at 4 m/s2 | The crop tilts by about 6 degrees between the fingers |
| Watering | A plot gets wet with up to 30 mm of error, measured with a fresh grip on the can | After some pours the can has moved a little in the hand, and 17 to 36 mm of error can then leave a row of the soil dry |
| Speed | 0.6 m/s, turns at 1.2 rad/s | |
| Pull | 29 N at most, and 2.5 N once the root is in the air | |
| Winning day | 344 to 369 s on seeds 100 to 115, 323 to 365 s on 200 to 215, 331 to 372 s on 400 to 415 | |
| Losing day, no clock | 502 to 548 s on seeds 100 to 115, 476 to 527 s on 200 to 215, 488 to 536 s on 400 to 415 | The day lasts 420 s |

## Done

- Rules with tests, a first scene of boxes, all skills, three plans, pilot numbers, pilot films

- The first look was a toy farm. The maintainers asked for a real one on 1 January 2027, so `env/real.py` draws it from scans and our own shapes. It is a second model beside the simulated one and has no contact. `python -m pilot.same` compares trials with and without it, 9 of 9 identical
- House, field, shipping bin, and pond lie in the same directions as on the standard farm of the game. That is a decision of the author. No map or artwork of the game is copied
- The gripper holds the watering can, as the maintainers asked. It replaced a tank with a nozzle on the robot. The day was measured again, and 345 s became 420 s
- The camera on the mast and the large shipping bin are decisions of the author
- On 1 January 2027 the author replaced our own sliding arm with a Franka Panda, as in `repo-arctic-station`. Everything was measured again
- `env/arm.py` has the joints for a place of the hand as a formula. The base turns to the work first, so four joints are enough
- Contact for the fence, which is closed now, the bucket, the barrel, the crate, the lid, and the whole pond
- `env/trial.py`, `describe()`, recordings of every trial, and the tools and the server for a model
- A first pass of the trial table, played before anything was committed
- The 64 trials of commit 589c5a5 on Linux, with the workflow Replay in the fork: every one ended as in the table, and 63 gave slightly other numbers
- On 1 January 2027 the maintainers said that the look is close to a real farm, and asked for two changes in #30: the ripe root sits in the soil and has to be pulled out, and a young plant has a body. `earth()`, `ground()`, and `young()` in `env/world.py` do this, and `python -m pilot.pull` measures the pull: 29 N at most, for a weight of 2.5 N
- Ripe plants are larger now and show the pale top of the root, so they can be told from the young ones

## Open

- Look through the camera at the hand: it does not show what the gripper holds
- One model has played one day through the tools. Play more days before the README says how well a model does
- Seeds 100 to 115, 200 to 215, and 400 to 415 are used for building. Keep 0 to 15 for the table

## Failed, and why

- **The roots crept out of the soil by themselves, 14 mm in 70 s.** The clods press on a cone, and a contact of the usual softness slips a little all the time. Stiffer contacts between earth and root, `STIFF` in `env/world.py`, hold it within 0.03 mm in a minute.
- **`drop` took the root in the gripper for the front wall of the bin.** The longer root hangs as high as the rim. The tool now leaves out what is below the gripper.
- **The crop was thrown away by the gripper, 0 of 48.** The wrist had an inertia of 0.0006 kg m2 and a damping of 3, so the explicit integrator made it swing between -15 and 15 Nm in every step. Armature on the small joints and `implicitfast` ended it.
- **The arm did not move at all.** The beam collided with the mast it slides on. This pair is excluded now.
- **Crops lost on the way to the bin.** The route crossed the plots when the bin stood level with a row. The route now uses the lane on the side of the bin.
- **Days through the tools, 0 of 16.** A point at the tip of a plant missed it by a pixel and hit the ground behind it, and the front wall of the bin hid the floor. The tools now say where to point, and the robot stands 0.1 m farther from the bin. 16 of 16 after that.
- **The Panda never filled the tank, and the crops hit its palm.** The press was 18 mm deep and the event needs 25 mm. The top of a stem was longer than the fingers, so the grip is 13 mm higher now.
- **Crops squeezed out of the original finger tips with 5 mm of error, 31 of 48.** They touch on a strip 17 mm wide, and more force made it worse. Flat tips of 24 mm ended it. MuJoCo's `noslip_iterations` changed nothing and is off.
- **The scarecrow and the hens could be touched and not be seen.** They came from the first look. They are no part of the work, so they are gone. The bucket, the barrel, and the crate could be seen and not be touched, and now they can.
- **Days through the tools with the can, 5 of 8.** The point was up to 36 mm off, and a row of the soil stayed dry. The tool `water` now measures the raised earth of the plot and aims at its middle. 16 of 16 after that.
- **`drop` found no bin that stood in front of the robot.** Claude Opus 5.6 played a day from the pictures alone, and the tool refused three times. It looked for the front wall along one line, and the arm hid that line. Our script had always pointed at the same side of the bin, so it never saw this. The tool now looks along several lines, and the script points at any visible place on the floor. In 64 days the tool found the bin every time.
- **`pick` missed plants, 59 of 64 days.** A plant is a few pixels wide, and a point 2 pixels beside it showed the ground behind it. Then the robot hid the plant in the picture `farm`. The tool now takes the nearest plant up to 4 pixels from the point. 64 of 64 after that.
- **A sold parsnip was told as `shipped_without_harvest`.** The next parsnip moved it in the bin, and the detector counted it again. The gold was right. A sold parsnip is not told a second time now.
- **The hand came down on a wall of the bin.** A point on the edge of a wall sent it there. The tool `drop` now measures the walls and stays between them.
