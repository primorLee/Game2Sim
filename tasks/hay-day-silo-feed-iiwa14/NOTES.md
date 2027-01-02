# Prototype log

[Brief and requested classification](https://github.com/primorLee/Game2Sim/issues/106). One fixed Panda admits crop packets and presses a spring key. A pair of orders differs in whether the next receipt leaves room for the complementary crop. See [RULES.md](RULES.md) for sources, exclusions and the shortcut.

- A single press after each receipt failed the uncapped control in the inventory model. All plans now press for each available recipe. The final uncapped receipt sometimes needs two presses.
- The initial 72 mm release target could touch the scale before opening. An 82 mm release separated ordinary placement from the 60 mm held-packet probe. The detailed scene uses 76 mm to reduce drop impact. No stock is awarded for contact alone.
- Development seeds 20–35 exercised the winning route and held-packet control. Layout scan 200–359 checks quantity, spacing and reach envelope, not dynamic success. The physical controller targets the nominal jig centres even when the packet starts off centre.
- Panda fingers open to 80 mm. The lot is 44 mm across and weighs 80 g. On development seed 12 the initial prototype peaked near 1.51 rad/s at the arm joints and 11.9 mm of switch travel. Arm force limits are retained.
- In a separate checkout of the block prototype (77395ee), all 64 trials reproduced on the same machine. Prototype contact arrays could precede the saved poses by 2.5 ms. The new version splits the physics step and records after refreshing contacts. It gives the switch 18 mm of clearance for its 15 mm travel.
- Sensor rows at 400 Hz are retained during bilateral lifts, qualifying scale contact and finger presses. The 20 Hz trajectory alone cannot prove a 20 ms threshold. Run `python audit.py --source recordings --physics` after replay to verify the trigger windows, stock balances, packet identities and paired decisions.
- The production scene needs maintainer feedback. The task tests order planning under limited storage, not autonomous farming or a long production chain.

## Reproduction checks on 1 January 2027

- With the original single-precision poses, recomputing contacts could change fingertip contact pairs near separation. Grasp labels were unchanged. Saving double-precision positions removed the discrepancy. A fresh replay on the same Windows host reproduced all 64 event traces and results. The full contact check covered 52,533 frames, including 14,761 in the 17 published archives.
- A held packet earns no intake. Releasing it on a second attempt allows recovery. With capacity disabled and two complete recipes in stock, holding the physical button for five seconds queued only one order. A second press queued the other.
- The previous audit skipped the packaged loss and could read the packaged wins in place of local replays. The two inputs are now explicit. Tests corrupt in-memory copies, leaving submitted data unchanged.
- Rendering previously assumed the existence of the recordings folder. The film script creates it and verifies the encoded frame count before replacing an existing film.
- Machine work is separate from the contributor's estimate. The 64 paired trials contain about 44 minutes of simulated time. The two seed 1000 videos contain 912 and 669 frames including the end holds. No core-team implementation help was used.

## Superseded grain sack and preview review

- The rectangular packets were hard to identify from the gripper. Each sack now carries a crop print on both faces and a letter on each side. The cloth and thread add no collision surfaces or mass. In all 17 packaged archives the poses, control samples, contacts and events matched the earlier run. Only camera metadata and geometry names changed.
- The earlier preview mixed a starting layout and a later lift. The preview script now selects one recorded lift with contact on both fingers, freezes the state and switches cameras. Seed 22 shows the first corn sack above the middle pad at tick 1100. The comparison panel and videos use a separate evaluation seed, 1000.
- A test with damaged camera metadata passed the earlier audit. The audit now checks the sensor column names, identifies which slots had a two-finger grasp and compares camera poses, parents and geometry names with the model under `--physics`. Only in-memory copies were damaged. The published trajectories did not need changes.

## Two hand configurations, 2 January 2027

- A cloth-looking rigid packet was a poor material match. Both hands now handle sealed steel sample tins with the same mass and grip width. Taking a lid off and dispensing grain are outside the task. Real-time MuJoCo draws every camera.
- The Allegro fingers can touch a tilted tin while it settles. Trying higher release targets of 84 and 96 mm increased rotation and at 96 mm lost a delivery on seed 1005. We retained 76 mm. The audit distinguishes a transient held contact followed by 32 free ticks from the shortcut's final tin, which never receives credit. The game rules are unchanged.
- The preview uses the first lift of seed 22 and the comparison uses seed 1000. Use the paired folder to compare hands. The times and files described above in the prototype history refer to earlier models.

## Three-model revision

At the first take, the closed hand pushes the scale cover away and pulls the switch guard toward the base. Both have 144 mm of travel. The receiver and order key require at least 110 mm of clearance on their respective slides. The handle and its top trim transmit force through contact. The rails and guides are fixed. The iiwa servo uses position gains of 4500, 4500, 3500, 3500, 2000, 2000 and 2000 N m/rad. Torque caps are 176, 176, 110, 110, 100, 40 and 40 N m. Damping and armature are simulation parameters. A 160 mm rear mounting offset keeps the near guard inside the elbow range. The parallel gripper comes from the Panda model. A fixed flange mount approximates the interface. Hardware integration has not been tested.

The first switch placement left only 123 mm between stations. Moving the switch 10 mm toward the arm restored the 125 mm minimum. The layout check covers 160 seeds. The archive audit checks contact on each handle or its raised trim during the corresponding stroke. No extra human time has been estimated for this automated pass.

## Seven-item review

The former camera-only fittings and workshop racks now have contact. Fixed reserve drums replace spool scenery. The shaft can enter its own socket without losing contact against the hand. The film names each plan. Ordered feed still ends at queue entry. See the first robot’s results/self-check.md for extra trials and open issues.
