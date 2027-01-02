# Order 5 · Rare Metal Delivery

## Rules

[Samurai Gamers](https://samurai-gamers.com/death-stranding/order-no-5-rare-metal-delivery-mission-walkthrough/) describes the six-container objective and the order of encounters along the river. [Neoseeker](https://www.neoseeker.com/death-stranding/walkthrough/Order_No._5) identifies the six 5 kg loads and terminal, and describes a route along the bank. [GameFAQs](https://gamefaqs.gamespot.com/ps4/184428-death-stranding/faqs/78057/episode-2-section-2-mules-to-the-left-of-me-bts-to-the-right) describes collecting the order at the waystation. [Kojima Productions](https://www.kojimaproductions.jp/en/DSTips) explains that cargo condition affects the delivery rating. We used published descriptions. The retail executable and the exact grading formula were not tested.

This is an original robot course for the delivery portion of this order. Coordinates, artwork, contact thresholds, timing, visual signals and the numerical rewards other than the requested quantity are benchmark choices.

The [developer tips](https://www.kojimaproductions.jp/en/DSTips) describe detection, flight, deterioration of packaging and the effect of condition on ratings. [Order 5 gameplay reference](https://www.youtube.com/watch?v=NdrjWt5UmqU) identifies six containers and an S result in its description. We used text evidence only. We did not verify individual frames or extract a Likes formula.

## Kept, changed, left out

| In the order | In the simulation | Status |
|---|---|---|
| Depart the waystation with the order | Begin with an accepted order, finish loading and exit the dispatch gate | Kept |
| Carry six rare-metal cases to one destination | Six separate bodies, each required at one receiver | Kept |
| Thirty kilograms | Six 1.8 kg cases, 10.8 kg total | Changed |
| Approach along the rocky river | Seeded slopes, stones and rough patches beside water | Kept |
| Cargo scan, pursuit and escape | A moving scanner pursues the carrier. Escape is playable. A lock gives 1.5 s to dodge before loss. No theft or retrieval | Changed |
| Timefall compromises packaging | Exposure wears the shell and raises vulnerability to vibration | Changed |
| Avoid BTs quietly | Slow down around a sound-sensitive moving proxy, with no breath or crouch input | Changed |
| Deploy a ladder to cross | Tip a field ladder on a pin at one bank and cross on the rungs. No free ladder transport | Changed |
| Reach the distribution center | One physical receiving building | Kept |
| Use the terminal for hand-in | Physical press, powered transfers and six individual receipts | Kept |
| Cargo condition influences evaluation | Per-case condition and scaled Likes, with our own formula | Changed |
| Watchtower or player construction | Scenery only. No optional construction or online equipment | Left out |
| Connect the center after receipt | Release and press the terminal again. No Q-Pid or cutscene | Changed |

Five kept, seven changed, one omitted. The chosen list yields 8.5/13 (65.4%) under the skill's half-credit convention. This measures an adaptation and is sensitive to the items on the list.

## Scoring, start, and end

The source objective is six containers. `source_score` counts cases that settle at the terminal with damage below 100%. The complete order requires all six. A completely destroyed case earns no credit. The HUD also reports how many cases were physically unloaded. `benchmark_score` sums the remaining health percentages of unloaded contents and divides by six. Missing cargo contributes zero. A separate on-screen indicator gives 100 minus rounded damage per unloaded item, in normalized Likes. The loss display sums rounded damage across all six. These units and the 100% cutoff are our choices.

The start has five strapped cases and a sixth on the pedestal. The robot must open the dispatch barrier with the hand, travel through five sections with all six, dock once, authorize the receiver and transfer the batch. The first four section boundaries carry no score. The physical lift and releases are excluded from the three action types.

An intact batch unlocks the network prompt. After switch release below 5 mm with no hand contact, a second physical press in the bay completes the order. Credit and completion are separate. Omitting this action can leave a full quantity score and an offline center. Missing a load, missing the receiver, failing to deploy and use the ladder, bypassing the gate, a fall, leaving the trail or abandoning the order also fails the trial. The 165 s watchdog is an extra limit for stalled policies.

### Pursuit, sound and weather

All values below are benchmark choices. At 50 Hz two original markers move with bounded forces on horizontal slide joints. Their center positions determine distances in the ground plane. They collide and also use range-based detection. Each can lock once during the trip.

- The patrol scans within 1.58 m. Its pursuit speed command is capped at 0.57 m/s. Both policies accelerate to 1.2 m/s on detection. Only the losing plan ignores the warning in sector two, selecting the gentler central route.
- The second tracker responds within 1.52 m at filtered speeds above 0.62 m/s (8% new sample each 20 ms). It pursues at up to 0.74 m/s. Below 0.52 m/s with more than 0.86 m clearance, it loses the signal.
- Both pursuits end beyond 2.15 m. The cargo patrol also stops 3.6 m past its home. Inside 0.43 m the BT catches immediately. The patrol locks the cargo for 1.5 s. To break the lock the robot must shift laterally more than 0.48 m and separate beyond 0.43 m before capture. Switching off `interception` keeps the tracking and range events and removes the terminal loss. The shortcut skips the initial press. Disabling `terminal` authorizes transfer on docking. The subsequent network press is still required.
- Between 21.8 and 28.7 m the packaging loses 2.4 percentage points per simulated second, down to zero. Rain alone does not destroy contents. The wear multiplier on travel damage is 2 minus the remaining fraction of packaging.
- The route survey indicates which bank has the ladder. The left hand pushes the unpowered hinge before 0.16 rad. Gravity lowers the 2.72 m ladder across a 2.62 m gap. Require more than 1.58 rad rotation and actual sole or tire contact with the ladder. Twenty rungs support the crossing.
- A compliant rack can rock under its load. Two motors respond to its up vector and hinge speed with gains 85 and 3 and saturation at 6 Nm. The controller operates while driving. `no_trim` disables that feedback from the first route choice, after the common gate approach.

## Damage model

These coefficients are simulation choices without physical packaging calibration.

| Source | Measured quantity | Loss in percentage points |
|---|---|---|
| Strike | Integrate normal force per case and obstacle through each continuous contact in N s. Static terrain impacts during the fall observation window. | 120 times the impulse. This retains V2 sensitivity to direct strikes. |
| Travel | At 50 Hz take the difference of case velocities divided by 0.02 s. Smooth the vector with 35% new and 65% previous value. Let a be its norm in m/s². | Add the wear multiplier times 0.032 × max(0, a − 4)² × 0.02 while attached during travel after stowing. Ignore the struck case during impact and for 160 ms afterward. Stop charging vibration at the dock. |
| Landing | Measure downward speed v on first contact and total normal impulse J until the parcel stops descending, separates or reaches 80 ms. Let m be case mass. | Set u = max(v, J/m − 0.13 m/s). Add 12 × max(0, u − 0.075 m/s)² once. Using the larger estimate avoids billing the same landing twice. |

## Physical parameters

| Component | Own values and reasons |
|---|---|
| Dispatch | The sixth case starts at 0.872 m on a 92 mm wide table. The reference controller starts curling the fingers after 1.34 s and starts lifting at 2.40 s. The acceptance test measures contact and alignment independently of the commands. At least four distinct pads must carry more than 0.05 N each. Each hand must exert over 0.5 N normal force for 200 ms continuously while the center is above 0.957 m. Require a latch error below 9 mm and squared orientation quaternion dot product above 0.995. Only then can the rack restraint engage. Stop after 4.9 s without capture. The table slides clear during stow. |
| Load | Six free bodies of 1.8 kg each at 144 mm spacing. After loading, each is held on a carriage by a releasable weld. Before arrival, filtered acceleration times mass over 72 N continuously for 60 ms breaks a restraint and triggers a fall. The 1.8 kg choice puts the payload above one third of the stated weight and keeps dispatch within this controller’s grip capacity. A 0.28 kg frame and twelve 16 g slider bodies form the rack. Two harness hinges have ±0.11 rad limits, 310 N m/rad stiffness and 12 N m s/rad damping. |
| Terrain | Five 10 m sectors. Lanes are 1.16 m apart with seeded center shifts up to 0.14 m. Ramp runs are 1.55 m except for the final ascent and descent of 1.32 and 1.78 m. The banks and 9–19 mm slabs change the ground reaction. The ladder spans 0.722 m across its two outer rails. |
| Barrier | The left end effector must make contact during the active push. The measured hinge angle must then reach 0.35 rad. A torso bump alone earns no clearance. |
| Route | Reject marked lanes, then minimize squared grade in units of 6 percentage points plus squared roughness in units of 20 mm and a 2.32 side detour cost. The losing plan omits the rejection step only in the patrol sector. |
| Speed | 0.91 m/s cruise. Near the BT and river crests the caps are 0.46 and 0.55 m/s. Near other crests, max(0.77, 0.87 − 0.05 × risk) m/s. Risk adds absolute bank degrees divided by 3, roughness mm divided by 20, carried kg divided by 2 and one for the river span. |
| Switch | Dock within 0.35 m longitudinally and 0.24 m laterally. Move the switch at least 10 mm for 40 ms. Allow gaps in hand contact up to 24 ms while displaced and require contact at the trigger. |
| Transfer | Raise each case 39 mm, slide 0.795 m right, descend to the receiver and release at first contact. Servo gain 3600 N/m with ±90 N force limits. |
| Receipt | The center must be inside the intake rectangle at x 49.64 ± 0.42 m and y −0.8 ± 0.343 m. Require 200 ms of contact below 0.08 m/s and 0.4 rad/s. A powered 2.48 × 0.686 m bed shifts 0.32 m between cases. |
| Safety | Base reference lower than 0.51 m or vertical projection below 0.55 triggers a fall with 0.8 s observation. A lateral offset over 1.87 m leaves the trail. |
