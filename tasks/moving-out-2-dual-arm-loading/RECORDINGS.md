# Bay 04 state recordings v2 · Franka Panda

[Download the archive](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v2/recordings-panda.zip) for `tasks/moving-out-2-dual-arm-loading`. Both mobile robots use Franka Panda and a parallel Panda Hand.
Use the [recorded version 3799a5e](https://github.com/ZZongzheng0918/Game2Sim/tree/3799a5ebd9f9369dbacec65db3b2342bd4c117ab/tasks/moving-out-2-dual-arm-loading) with MuJoCo 3.4.0 and a 2 ms step. The [corrected control version 46c5b5e](https://github.com/ZZongzheng0918/Game2Sim/tree/46c5b5ef172cc67fe42cf65b18991d7a251128d5/tasks/moving-out-2-dual-arm-loading) also reproduces all NPZ files in this archive byte for byte. Its only simulator change affects an unscored development control. Run `python fetch_models.py` in the task before playback.

Produced by @ZZongzheng0918 from original simulations. Apache-2.0.
No game content, robot meshes, camera pixels or executables are included.
Extract into a separate folder and run `sha256sum -c SHA256SUMS` there.
Regenerating trials overwrites files of the same name in `recordings/`.

## Coverage

- Full wins on all 16 declared seeds (6101–6116) and all 8 additional seeds (6201–6208).
- All four conditions on 6101, including serial `lose-6101-on.npz`, serial without the deadline `lose-6101-deadline.npz` and `shortcut-6101-on.npz`.
- The development run `simultaneous-5400-on.npz` supplies the separate collision excerpt in the loss video. It contributes no trial row.

## Additional control evidence

[Download the separate no-push supplement](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v2/no-push-controls.zip). It contains four runs per model on seeds 5400–5403, generated with the corrected bilateral hold at `46c5b5e`. Use the `panda/` subdirectory for this variant. The last release of robot contact precedes the omitted action window in every case. See [verification](NOTES.md#verify-the-no-push-comparison).

## File format

Use `numpy.load(path, allow_pickle=False)`. Each NPZ contains the initial state,
20 Hz samples and the exact final tick. `meta` is JSON stored as a Unicode scalar.
It includes the arm model, item, body and camera order, the owner of each collision geom,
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

The task notes document how to render the trials and how to run
and check all conditions. The recordings contain simulator state and are
privileged diagnostic evidence. They are never passed to camera policies.
