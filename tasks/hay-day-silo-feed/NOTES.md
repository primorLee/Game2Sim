# Prototype log

[Brief and requested classification](https://github.com/primorLee/Game2Sim/issues/106). One fixed Panda admits crop packets and presses a spring key. A pair of orders differs in whether the next receipt leaves room for the complementary crop. See [RULES.md](RULES.md) for sources, exclusions and the shortcut.

- A single press after each receipt failed the uncapped control in the inventory model. All plans now press for each available recipe. The final uncapped receipt sometimes needs two presses.
- The initial 72 mm release target could touch the scale before opening. An 82 mm release separated ordinary placement from the 60 mm held-packet probe. The detailed scene uses 76 mm to reduce drop impact. No stock is awarded for contact alone.
- Development seeds 20–35 exercised the winning route and held-packet control. Layout scan 200–359 checks quantity, spacing and reach envelope, not dynamic success. The physical controller targets the nominal jig centres even when the packet starts off centre.
- Panda fingers open to 80 mm. The lot is 44 mm across and weighs 80 g. On development seed 12 the initial prototype peaked near 1.51 rad/s at the arm joints and 11.9 mm of switch travel. Arm force limits are retained.
- In a separate checkout of the block prototype (77395ee), all 64 trials reproduced on the same machine. Prototype contact arrays could precede the saved poses by 2.5 ms. The new version splits the physics step and records after refreshing contacts. It gives the switch 18 mm of clearance for its 15 mm travel.
- Sensor rows at 400 Hz are retained during bilateral lifts, qualifying scale contact and finger presses. The 20 Hz trajectory alone cannot prove a 20 ms threshold. Run `python audit.py` after replay to verify the trigger windows, stock balances, packet identities and paired decisions.
- The production scene needs maintainer feedback. The task tests order planning under limited storage, not autonomous farming or a long production chain.
