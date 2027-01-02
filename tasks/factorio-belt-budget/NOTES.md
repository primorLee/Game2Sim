# Work record

## Maintainer-requested native articulated revision

Proposal #45 asked for an actual named robot and four native views. The Cartesian prototype remains only in history; this revision uses the unmodified Franka Panda model, seven revolute arm motors, native 9/10 finger contacts, a real hard-limited 14 mm selector and same contact-gated game rules. Motion resets only an independent non-scoring IK scratch world, never the live robot; live motors physically execute joint-angle targets and the actual part remains friction-held. During debugging the initial press path could lift an unbounded button. A URDF mechanical travel stop and two-stage descent removed that failure without changing the 9 mm acceptance threshold. The complete individual pilot initially delivered all four belts. The expanded pilot revealed release sticking on a late plate and an ore transfer. A narrower rectangle and internal robot gear coupling did not fully remove the problems. The final round carrier, no constraints, ordinary contact friction (lateral coefficient 1.0, friction-anchor mode off), and finite 16 N closing motors resolved the observed release failures. The reference physically reattempts unsuccessful contact transfers at most three times, checking immutable item identity because Bullet can recycle a body ID on recipe replacement. Actual successful targeted win45 and expected loss44 were then replayed before the complete official rerun. No altered score, ingredient count, or success predicate used in these physical-debug attempts. Additional original rough mineral meshes, texture palette and workshop walls address visual realism; actual recipe output bodies are generated only by real recipe-completion events. No game-play equivalence, trained model, human or hardware result claimed.

## Realism follow-up

The fixed-view and wrist panes now use the same 512×320 JPEGs as the observation API, the same lighting, and undistorted aspect ratios; no labels cover the workpieces. Physical contact dimensions, masses, actuation, and scoring are unchanged. New yellow rails and transverse slats distinguish the belt; stepped layers distinguish the metal plates, and radially separated teeth distinguish the gear. Original pendants, hatch seams, fasteners, and brushed tray material contextualize the experimental factory cell. The input/output lifecycle remains a physical handling benchmark around a discrete recipe scheduler, not a model of smelting or machining internals.

## Panda motor and geometry checks

The fixed-base controller uses the earlier [Franka Emika Robot / Panda](https://frankarobotics.github.io/docs/robot_specifications.html#limits-for-franka-emika-robot-fer), not the newer FR3. Its 87 Nm / 12 Nm peak motor caps match the manufacturer's first-four / last-three joint groups; its 1.90 rad/s joint-command cap is below the official respective 2.175 / 2.610 rad/s limits. A 2.10-rad/s native articulated ceiling also limits coupled transients with no state reset. [The official arm datasheet](https://download.franka.de/Datasheet-EN.pdf) specifies a 3 kg payload and 855 mm maximum reach. This task moves only 60 g and bounds nominal radial pickup sites to 0.645 m plus jitter. It does not model hardware jerk or position-dependent limits.

[The original Hand manual, p. 164](https://download.franka.de/Product-Manual-Franka-Emika-Robot_EN_10_2021.pdf#page=164) specifies 80 mm travel, 50 mm/s per finger and 70 N continuous grip. Our simulated 78 mm open span clears the 46 mm carrier; the prismatic finger motors are each limited to 47 mm/s and 16 N. A native synchronization constraint connects only the finger sliders to damp opposing contact oscillation. Each command reserves 0.90 simulated seconds for the full 38 mm stroke and settling. At modeled friction coefficient 1.0 the nominal upper friction capacity is `2 × 16 N = 32 N`, compared with `2 × 0.06 kg × 9.81 m/s² ≈ 1.18 N` required for a twofold static margin. This is a design capacity, not force available on every frame; the traces measure actual contacts. No real hardware outcome is claimed.

The Panda uses its pinned URDF inertia data directly. The pinned URDF's link indices 6 and 8 are tied by two fixed joints and have invariant overlapping collision shells. The sole additional pair-level filter suppresses those two fixed shells. Default direct-parent filtering remains in effect; independently changing nonadjacent links retain self-contact. A folded positive pose activates the native engine, while the same exact pose loaded without self-collision has no active self contacts.

The isolated no-machinery carrier pilot used the same Panda, colliders and two plain pads for each material. Identical values are expected because all five parts have the same standardized contact carrier; the recipe compartment and displayed top differ.

| Empty-cell measure | Observed result (all five kinds) |
|---|---|
| Grip, ordinary friction | 15.43 and 16.57 N settled finger normals; visible 46 mm carrier, 78 mm free opening |
| Rest / placement | <0.001 mm pre-grasp drift; stationary after release on the destination tray |
| Reach and carried motion | 0.173 m lift; 0.400 m translation; physical 0.500 rad turn with bilateral grip |
| Action time | 0.90 s grip; 0.858 s raised transport; 1.25 s release and settle |
| Platform push / doorway / shelf | Not applicable: fixed arm in an open, single-height cell; swept-clearance audit checks surrounding fixtures |

Across the complete exact seed-41 win, read-only instrumentation additionally measured all 32,760 physics steps including initialization settle. Maximum realized arm-joint speed was 2.10 rad/s, and finger peaks were 0.047553 and 0.048328 m/s; none exceeded the data-sheet limits. These measurements are simulator-only, not hardware validation.

Simulation time advances only with action execution; external policy thinking time is paused. The mechanical comparison uses the same skills under all conditions and does not extrapolate to real-world completion times.

## Historical Cartesian prototype

- Own choice: one static Cartesian gantry rather than a wheeled platform. The footprint fits a work-cell rather than a game map and holds the tested planning decision constant. Three Cartesian joints and two independently force-limited parallel jaws are simulated; no fixed attachment constraint or pose snapping is used.
- Dependency feasibility: tried Python 3.12 with PyBullet, but a compatible binary wheel was not available in the build environment and native build lacked clang++. Pin Python 3.11 for clean CI reproduction.
- Skill checks: compare same-seed allocation policies, remove exactly the direct plate ingredient, then try a raw-ore shipping shortcut with and without the typed delivery guard. Record actual camera views and full 20 Hz replay traces separately from the lightweight official event traces.
- Initial build, implementation, test automation and documentation used GPT-6.2 Sol assistance. No learned-policy, physical-hardware, or original-game playthrough trial was performed.
- No maintainer feedback had been received during the initial prototype; this revision responds to issue #45. Independent acceptance remains pending.

- Finished scene: original industrial floor, rails, gantry, sheet-metal machine housings, station faceplates and embedded stencil labels. The scene uses one directional TinyRenderer light with shadows. Standardized material carrier sides are the fixed grip fixture; ore, plate stacks, gears and belts are visibly distinct. No game art or commercial texture. Non-interactive surrounding hardware is outside the motion range.

- Scope remained one production-cell recipe slice. Added original seeded concrete/steel maps, visible shop-lamp geometry and directional shadows. Separate selector actuation was added to avoid counting pickup phases or travel as the only distinct third task action.
