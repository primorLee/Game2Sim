# Notes

For the next person or assistant who works on this folder.

## The brief

- **Game and part:** *Potion Craft: Alchemist Simulator* (v2.0.2), one complete customer-order brewing round on the Alchemist's Workbench and Water-base Alchemy Map.
- **What makes it hard:** Skull-and-bone hazard circles on the parchment Alchemy Map drain `0.40` bottle health per map unit (`2.50` units is lethal). Because vector addition commutes (`v_1 + v_2 = v_2 + v_1`) while obstacles on the 2D plane do not, stirring the secondary herb first traps the second leg across `> 2.65` units of skull bones, whereas grinding and stirring the primary herb first skirts around the outside of the bones to an overshoot point from which pouring water pulls radially back onto dead-center Tier III.
- **Ability and decision tested:** *Thinking ahead* — which ingredient vector to prepare and stir first before committing the brew trajectory past the Skull Bone Hazard.
- **Three published robots across two body types:**
  1. `tasks/potion-craft-alchemist-brew`: **Franka Emika Panda** (`fixed` base, 2-finger `gripper`, 1 robot).
  2. `tasks/potion-craft-alchemist-brew-stretch3`: **Hello Robot Stretch 3** (`wheeled` mobile base, 2-finger SG3 `gripper`, 1 robot).
  3. `tasks/potion-craft-alchemist-brew-xarm7`: **UFactory xArm7** (`fixed` base, 4-bar parallel linkage xArm `gripper`, 1 robot).
- **Plans:**
  - Winning (`grind_overshoot_dilute`): grind primary herb (`2.0x`), stir primary leg around the clear corridor, add and stir secondary herb to overshoot, pour brass water ewer radially back onto Tier III, pump hearth bellows twice.
  - Losing (`reverse_order_into_bones`): identical skills and ingredients, differing only in adding and stirring the secondary herb first so the second leg crosses the Skull Bone Hazard (`tested_rule: "bone_hazard_damage"`).
  - Shortcut (`raw_tier1_rush`): skip mortar and water ewer, toss both unground herbs straight into the cauldron, stir partially to graze the outer Tier I ring, and pump bellows early (earns Tier I gold and fails the Tier III customer order; succeeds when `--off strict_tier3_order` is tested).

## Measurements of the robot

Measured in MuJoCo 4.2.0 (`timestep = 0.002 s`, `cone = elliptic`, `impratio = 10`, `noslip_iterations = 3`) before finalizing object dimensions and masses.

| Measure | Value | Compared with |
|---|---|---|
| Grip force and friction | Franka Panda fingertip pads: `40–48 N` per finger, `condim = 6`, `mu = 2.4` (`> 180 N` vertical hold). Stretch 3 SG3 rubber tips: `condim = 6`, `mu = 2.4` (`> 90 N` hold) | Herbs weigh `0.085 kg` (`0.83 N`) and the brass water ewer weighs `0.135 kg` (`1.32 N`), giving a safety factor above `60x` during turns and pours |
| Push / press force | Downward wrist press force `> 35 N` on both robots | Hearth bellows spring (`180 N/m`, `24 mm` stroke = `4.3 N`) and vertical stamping pestle spring (`120 N/m`, `24 mm` stroke = `2.9 N`) |
| Reach | UFactory xArm7 (`0.70 m` rated reach from `(0.04, -0.20, 0.56)` pedestal, shoulder `z = 0.947 m`); Franka Panda (`0.855 m` reach); Stretch 3 (`0.52 m` arm + `1.10 m` lift along `y = -0.085 m`) | Every workbench station lies within `0.34–0.62 m` of xArm7's shoulder (`50–86%` of reach), `0.44–0.74 m` of Panda's shoulder, and `y in [-0.65, -0.41] m` for Stretch 3 |
| Grip width | xArm7 opens to `88.9 mm` at `ctrl = 0` (`5.7 mm` at `ctrl = 255`); Panda opens to `80.0 mm`; Stretch 3 opens to `62.4 mm` inner gap at `ctrl = 0.015` | Every graspable collar (4 herbs, pestle handle, stirring spoon crank-pin, brass water ewer neck) has two `32.0 mm`-wide parallel sides (`>= 15 mm` clearance per side when open, fits inside `124 mm` mortar) |
| Robot width and aisle | Stretch 3 base footprint is `0.34 m` wide; retracted arm clears `y > -0.28 m` | Front workbench aisle is `1.15 m` clear across `x in [-1.20, +1.20] m` |
| Speed | Panda hand speed capped at `0.50 m/s` free and `0.34 m/s` loaded; Stretch 3 drives along the workbench aisle at up to `0.42 m/s` | Total end-effector travel of the winning 7-subgoal plan is `3.16–3.91 m` (median `3.52 m`), finishing well inside the `150 s` round clock |
| Action times | One herb pick-and-place: `4–7 s`; two pestle grind plunges: `4–5 s`; one cauldron stir: `4–6 s`; water ewer pour and return: `7–9 s`; two bellows pumps: `4 s` | Full winning round completes in roughly `35–65 s` on Panda and `50–85 s` on Stretch 3, vs `150 s` added safety clock |

## Done

- Pure-Python rules (`env/rules.py`), physical detectors (`env/detect.py`), and 160-seed procedural layout generator + verifier (`env/layout.py`)
- Procedural multi-tone textured medieval apothecary workshop and live wall Alchemy Map plotter in MuJoCo 4.2.0 (`env/textures.py`, `env/scene_builder.py`)
- Genuine frictional grasping, mortar grinding, cauldron stirring, tilted ewer pouring, and spring bellows pumping for both **Franka Emika Panda** and **Hello Robot Stretch 3**
- 20 Hz full-state `.npz` trial recorder, live MuJoCo 720p PiP+HUD video/PNG renderer (`env/render.py`), and camera+tool model interface (`env/agent_interface.py`)
- Unit tests (`tests/test_*.py`) verified both under bare Python (`python -S`) and with MuJoCo 4.2.0

## Open

- Live human timing comparison inside a Steam copy of *Potion Craft: Alchemist Simulator* v2.0.2 (all rule numbers currently come from published wiki tables and open-source plotter constants)
- Evaluation of vision-language and RL policies through `env/agent_interface.py`
- Additional levels with Oil-base maps, whirlpools, and tilted bottle-angle alignment

## Failed, and why

- **Default MuJoCo visual geom density (`1000 kg/m^3`) compressed the bellows at `t = 0`:** Before setting `mass = 0.0` on visual-only geoms (`group = 2`), decorative leather and oak visual geoms added `0.46 kg` to `bellows_top`, compressing the return spring past `24 mm` at rest and triggering `bellows_pumped_empty` before the robot moved. Setting `mass = 0.0` on visual geoms so only collision geoms carry mass fixed resting sag to `7.8 mm`.
- **Menagerie Panda default `actuator8` gain (`biasprm = -100`) exerted only `0.9 N` per finger at `32 mm` width:** On hinged handles (`spoon`, `pestle`), one finger stopped on contact without clamping the second finger. Setting realistic `40–48 N` finger stiffness (`gainprm = 2200`, `forcerange = [-80, 80]`) gave rock-solid two-finger grasps.
- **Rocker pestle handle behind mortar blocked vertical hand descent:** Placing the pestle grip only `6 cm` behind the mortar bowl caused Panda's `10 cm`-deep palm housing to rest on the pestle handle while lowering an herb into the mortar. Moving to an overhanging vertical stamping pestle with its grip handle `9.5 cm` behind the mortar cleared the entire vertical drop/pick column.
- **Opposite left/right wheel joint axes and tall-mast pitch tip-over in `hello_robot_stretch_3/stretch.xml`:** Step wheel torques pitched Stretch 3's `1.36 m` free-joint mast onto the floor. Replacing the base freejoint with capped-force (`150 N`), speed-limited (`0.42 m/s`) planar mobile-base joints (`base_x`, `base_y`, `base_yaw`) while spinning the wheel joints proportionally kept mobile driving realistic without tip-over.
- **Outer pure-integrator IK limit cycle and 40 mm flat SG3 jaws locking hinged spoon pitch:** Accumulating `q_target += 0.65 * dq` on top of second-order joint PD actuators caused a `2.5 Hz` limit-cycle oscillation after `15 s`, and Stretch 3's `40 mm`-tall flat rubber pads prevented a square spoon handle from tilting around its X hinge. Switching to proportional resolved-rate IK with bounded settling-only trim (`±18–24 mm`) and giving the spoon handle a `32 mm` horizontal cylindrical crank-pin (`condim = 3`, `priority = 2`, `mu = 2.4`) eliminated both issues.
- **xArm7 4-bar parallel linkage `13.4 mm` downward closing arc wedged `pad_2` on the `+10 mm` herb foot ledge (`lose_rule_off` seed 2 on Ubuntu x86_64):** Unlike prismatic grippers, xArm7's 4-bar linkage arcs its stacked `37 mm` finger pads (`pad_1` + `pad_2`) `13.4 mm` downward while closing and sweeps upward/outward while opening. At `grasp_z = pos[2] + 0.028`, `pad_2`'s bottom edge dropped to `z_local = +7.0 mm` (below `herb_foot_col`'s `+10.0 mm` ledge) and cantilevered `firebell` on the left finger during `drop_in_cauldron` on `lose_rule_off` seed 2 under Ubuntu x86_64 floating-point arithmetic until `t = 25.4 s`. Raising xArm7's herb grasp height to `pos[2] + 0.038` (`tol = 0.006`) and extending release opening dwell to `0.36 s` keeps `pad_2` `+7.5 mm` clear above `herb_foot_col` with zero foot-finger contacts.
