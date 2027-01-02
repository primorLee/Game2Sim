# Work notes

This revision addresses the January 2 PR #100 review. The FANUC, UR5e and UR10e use the same physical workcell, original game-inspired adaptation, target grid, four trial conditions and 16 seeded layouts. Each real arm uses its native geometry, joints and actuators, with the pinned Robotiq 2F-85 gripper. The only robot-specific changes are flange mounting, initial configuration and IK start guesses.

Earlier FANUC development: direct cross-fixture transfer caused a dropped nozzle; retracting to x=0.29 m before lateral relocation resolved it. The deliberate losing reference does not relocate to the far side. The tested geometric ablation changes only the line-of-sight gate. The added switch is a contact-actuated mechanism, not a direct toggle or grasping/placing operation.

No original-game data or assets were extracted; no original-game execution or real hardware test was conducted. No claim of exact original-level recreation, fluid simulation, pressure equivalence, or learned-policy evaluation is made. The reporter must verify the contribution record and authorize publication before checking the relevant boxes.

All 64 official trials for this robot returned the required outcome (16 wins, 16 losses, 16 rule-off wins, 16 shortcut failures); no reported fixture contacts or timeouts. Each 20 Hz recording for the 48 enabled conditions contains one physical-contact washer-enable event. The full 49-file public evidence archive is [here](https://github.com/AnasBedr/Game2Sim/tree/59b85673321fdc809d163d06144f3d97d8ff3263).
