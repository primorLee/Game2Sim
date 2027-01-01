# Mobile loading bay recordings, version 1

Game2Sim • Moving Out 2 • Two mobile movers sharing a timed truck loading bay

Produced by @ZZongzheng0918 from original MuJoCo simulations. Apache-2.0.
No game content, robot meshes, camera pixels or executables are included.

The task is `tasks/moving-out-2-dual-arm-loading`. Run the matching code at
[379d3af](https://github.com/ZZongzheng0918/Game2Sim/tree/379d3af67365fcd03e8a8bb9b803858c65e2b582/tasks/moving-out-2-dual-arm-loading).
The results were generated in MuJoCo 3.4.0 with a 2 ms timestep.
Place these files under `recordings/` in that task. Verify the files using
`sha256sum -c SHA256SUMS` in the extracted directory.

## Coverage

- All 16 declared seeds and all 8 extra layouts, one full trial per seed.
- For 6101 all four conditions are included. The serial loss is `lose-6101-on.npz`.
  In `lose-6101-deadline.npz` only the deadline is disabled.
- The development collision run `simultaneous-5400-on.npz` accompanies the video.
  It does not contribute a row to the trial table.

## File format

Use `numpy.load(path, allow_pickle=False)`. Each NPZ contains the initial state,
20 Hz samples and the exact final tick. `meta` is JSON stored as a Unicode scalar.
It includes the item, body and camera order, the owner of each collision geom,
the event stream, deadline, counters and final summary. Time equals `k * meta["dt"]`.
All numeric data use SI units. +Y points into the truck and +Z points up.

- `qpos`, `qvel`, `ctrl` are full MuJoCo position, velocity and actuator arrays.
  The first 24 position entries are two copies of x, y, yaw, seven joints and two
  finger slides. The remaining entries are five free rigid bodies (XYZ, WXYZ).
- `xyz`, `quat` give body transforms. `camera_pos`, `camera_mat` give the six
  camera transforms. Each matrix is flattened in row-major order.
- `action` contains two sets of seven arm servo references, a finger slide
  reference, the two base slide references and two linear velocity references.
  These are commands for the interval beginning at this sample. The final
  sample carries the last command with no subsequent scored interval.
- `contacts[offset[i]:offset[i+1]]` contains geom IDs A and B, world contact
  XYZ, signed clearance, force on B in contact coordinates, and a flattened
  3×3 contact frame. Contacts are float32, including the two integer-valued IDs.
- `touch` flags robot contact for each item. `fingers[frame,item,robot]`
  is a contact bitmask, 1 for the left finger, 2 for the right and 3 for both.
  This indicates contact, with no simulated attachment.
- `credit` is the delivered set. Sum this row and multiply by 20 for the
  percentage score. `event_count` indexes the event stream through this sample.

The task README documents how to render both filmed trials and how to run
and check all conditions. The recordings contain simulator state and are
privileged diagnostic evidence. They are never passed to camera policies.
