# Potion Craft: Alchemist Simulator — brew a Tier III order around skull bone hazards

In *Potion Craft: Alchemist Simulator*, an alchemist grinds herbs in a mortar, stirs them in a cauldron to steer a potion bottle across an illustrated parchment Alchemy Map, dilutes with water from a ladle to pull back toward the origin, and pumps hearth bellows to infuse the target effect without losing the bottle's health inside skull-and-bone hazards. Here a fixed Franka Emika Panda arm (alongside a wheeled Hello Robot Stretch 3 in [`potion-craft-alchemist-brew-stretch3`](../potion-craft-alchemist-brew-stretch3) and a fixed UFactory xArm7 in [`potion-craft-alchemist-brew-xarm7`](../potion-craft-alchemist-brew-xarm7)) performs the entire brew by rigid-body frictional contact on an oak apothecary workbench. In every winning trial, the robot completes **7 scored sub-goals** using **3 kinds of physical action without grasping and placing** (`pressing`, `pushing`, and `pouring`; `5` kinds in total including `grasping` and `placing`, while Stretch 3 uses `4` kinds without grasping and placing by adding `driving`), earning a benchmark score of 100 and the full Tier III gold price (`2.5x` base effect gold).

## Task

- Task ID: `potion-craft-alchemist-brew`
- Proposal: [#225](https://github.com/primorLee/Game2Sim/issues/225)
- Authors, three at most, and what each one did: Junwei He (University of Chinese Academy of Sciences, `@jweihe`) — chose the game part and tested decision, verified the rules and public sources, checked all physical grasps, detector traces, pictures, and videos
- Others who helped: AI coding assistant drafted the procedural MuJoCo workshop, controllers, tests, and documentation under author verification
- Ability: Thinking ahead
- Decision being tested: Which ingredient vector to prepare and stir first on the 2D Alchemy Map — grinding and stirring the primary herb first skirts around the outside of the Skull Bone Hazard, whereas stirring the secondary herb first traps the second leg directly through `> 2.65` lethal map units of skull bones
- Scored sub-goals and kinds of action in every winning trial (without grasping and placing): **7 scored sub-goals** (`herb_ground`, `primary_herb_cauldron`, `first_leg_stirred`, `secondary_herb_cauldron`, `second_leg_stirred`, `water_diluted_tier3`, `bellows_infused`) and **3 kinds of action without grasping and placing** (`pressing` mortar pestle and hearth bellows, `pushing` the hinged cauldron stirring spoon, and `pouring` water from the tilted brass ewer; `5` kinds in total when `grasping` and `placing` are included)
- Changes to the rules of the game: see [RULES.md](RULES.md) (`12` lines kept, `3` changed, `3` left out — `75%` closeness)

## Environment

- Simulator and version, hardware, dependencies: MuJoCo 4.2.0 (`timestep = 0.002 s`, `cone = elliptic`, `impratio = 10`), Python 3.12, CPU-only physics + OpenGL offscreen rendering (`env/requirements.txt`: `mujoco==4.2.0`, `numpy`, `robot_descriptions`, `Pillow`)
- Robot: `fixed` base, 2-finger parallel `gripper`, `1` robot in total — **Franka Emika Panda** (`franka_emika_panda` from MuJoCo Menagerie via `robot_descriptions.panda_mj_description`, Apache-2.0), mounted on a front-center pedestal so all 8 workbench stations sit within `0.44–0.74 m` of the shoulder
- The other robots that play this level: **Hello Robot Stretch 3** (`wheeled` mobile base, 2-finger SG3 `gripper`, `robot_descriptions.stretch_3_mj_description`) in [`tasks/potion-craft-alchemist-brew-stretch3`](../potion-craft-alchemist-brew-stretch3) and **UFactory xArm7** (`fixed` base, 4-bar parallel linkage xArm `gripper`, `robot_descriptions.xarm7_mj_description`) in [`tasks/potion-craft-alchemist-brew-xarm7`](../potion-craft-alchemist-brew-xarm7), playing the exact same workbench, rules, tested rule, and seeds
- What the policy sees: Scripted plans in `policies/plans.py` read object poses and recipe vectors from `env` to prove solvability and rule separation. An external model connecting through [`env/agent_interface.py`](env/agent_interface.py) (`ApothecaryAgentSession`) receives only two live RGB camera images (`player_cam` and onboard `robot_wrist_cam`), its own joint positions, and the visible HUD numbers (`order_effect`, `potion_map_xy`, `bottle_health`, `coal_heat`, `current_tier`, `source_score_gold`, `seconds`)
- Renderer: One live MuJoCo renderer (`mujoco.Renderer`, `1280x720`, `shadowsize = 4096`, `offsamples = 4`) draws what the model sees, the four proposal inspection PNGs, and the videos
- What the policy controls: Low-level controller steps at `100 Hz` (`0.01 s`, `5` physics substeps of `2 ms`), commanding 7 Panda joint position actuators (`rad`) and 1 coupled gripper finger actuator (`-0.010 m` closed preload to `+0.040 m` open, `40–48 N` pinch force). External models act through `move_hand`, `set_gripper`, `sweep_hand_x`, and `wait` tools in `ApothecaryAgentSession`
- Start and seeds: Every seed (`GENERATOR_VERSION = 1` in `env/layout.py`) deterministically selects one of the four canonical Water-Map orders (`Frost`, `Fire`, `Poisoning`, `Healing`), rotates the cardinal herb vectors by `±0.045 rad`, chooses the radial water-dilution ratio `alpha in [0.60, 0.645]` and Skull Bone Hazard placement, jitters all workbench station coordinates by `±10–16 mm`, and permutes the four herbs across the four saucers. Seeds `0–15` are reported in `task.json`, seeds `16–79` are reserved for building/tuning, seeds `80–119` for training, and seeds `120–159` for held-out testing (160 layouts scanned with 0 faults)
- Your own policy: Add a generator function `my_policy(env)` to [`policies/plans.py`](policies/plans.py) that yields once per `0.01 s` control step (like `nothing`), and run `python skills/game2sim/scripts/run_trials.py tasks/potion-craft-alchemist-brew --try my_policy --seeds 0-15`. For a camera-and-tool VLM agent, instantiate `ApothecaryAgentSession(seed=0, robot_kind="panda")` from `env.agent_interface`, call `session.observe()`, and act via `session.call_tool(name, **kwargs)`
- What is simplified: All grasps and presses use rigid-body contact without welds, but liquid water is not simulated with SPH particles — tilting the grasped brass water ewer past `47°` with its spout over the cauldron opening triggers radial dilution in `env/rules.py` while showing a translucent cyan water stream. Grinding uses a counterbalanced vertical stamping pestle (`2` gripped plunges) rather than freehand circular crushing, and the potion bottle on the wall Alchemy Map is an actuated 2-DOF sliding visual gauge driven by `game.potion_xy`

## Run it

From the root of the repository:

```bash
pip install -r tasks/potion-craft-alchemist-brew/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/potion-craft-alchemist-brew --try nothing
python skills/game2sim/scripts/run_trials.py tasks/potion-craft-alchemist-brew --replay --only win --seeds 0
python skills/game2sim/scripts/check_task.py tasks/potion-craft-alchemist-brew --strict
python skills/game2sim/scripts/scan_layouts.py tasks/potion-craft-alchemist-brew --seeds 0-159
```

To verify that the shortcut (`raw_tier1_rush`) is a genuine physical brew stopped by the customer's Tier III quality rule rather than a clumsy script, switch `strict_tier3_order` off:

```bash
python skills/game2sim/scripts/run_trials.py tasks/potion-craft-alchemist-brew --try raw_tier1_rush --off strict_tier3_order --seeds 0-3
```

To render the four `1280x720` inspection PNGs and `1280x720` PiP+HUD videos from any trial recording in `recordings/`:

```bash
python -m env.render recordings/grind_overshoot_dilute-seed0.npz --png-dir recordings/pictures --mp4 recordings/win.mp4 --plan-label grind_overshoot_dilute --speed 2
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `grind_overshoot_dilute` | 16/16 | 0 | 30.4 | 38.83 | 100 |
| Losing plan | `reverse_order_into_bones` | 0/16 | 0 | 19.02 | 0 | 45 |
| Losing plan, tested rule off | `reverse_order_into_bones` | 16/16 | 0 | 30.38 | 38.83 | 100 |
| Shortcut | `raw_tier1_rush` | 0/16 | 0 | 15.79 | 15.53 | 36 |
| Winning plan, new seeds | `grind_overshoot_dilute` | 8/8 | 0 | 30.59 | 36.41 | 100 |
<!-- /results -->

- Videos: [winning plan (`win.mp4`, seed 0)](https://github.com/jweihe/game2sim-potion-craft-assets/releases/download/v2/panda_win.mp4) and [losing plan (`lose.mp4`, seed 0)](https://github.com/jweihe/game2sim-potion-craft-assets/releases/download/v2/panda_lose.mp4); 20 Hz full-state `.npz` recordings for seeds `0–15`: [dataset archive (`v2`)](https://github.com/jweihe/game2sim-potion-craft-assets/tree/v2/panda/recordings)
- What was checked in the original game, and what only in simulation: Base potion prices, tier multipliers (`1.0x`, `1.75x`, `2.5x`), bottle collision radius (`0.74`), cardinal herb directions, mortar `2x` extension, radial water-ladle pull-back, and bone health drain (`-0.40`/unit, `2.50` lethal distance) were verified from the official Steam page, Potion Craft Wiki, and open-source plotter constants ([RULES.md](RULES.md)). All trials in the table were run in MuJoCo 4.2.0 simulation; no live Steam playthroughs were timed
- Checks that do not pass or do not apply, and why: None — all three checks pass (`16/16` wins, `0/16` losses, `16/16` wins with `bone_hazard_damage` off, and `0/16` shortcut completions scoring `36 < 100`)

## Work record

- Human hours: 4.5 hours (task design, rule verification, physical grasp QA, visual inspection)
- AI assistant and model, what it did, and who verified it: AI assistant built the procedural MuJoCo apothecary workshop, robot controllers, layout scanner, unit tests, and video renderer; Junwei He (`@jweihe`) verified every rule source, contact grasp, trial trace, and rendered video frame
- Attempts that failed, and what fixed them: Documented in [NOTES.md](NOTES.md#failed-and-why) (visual geom mass compressing the bellows spring at `t = 0`, low default finger stiffness in Menagerie `panda.xml`, pestle handle clearance behind the mortar, outer pure-integrator IK limit cycle, and flat gripper pads locking hinged spoon pitch)
- Help from the core team: None yet
- Known limits: Piecewise-linearized herb path vectors on the Water-base map only; liquid pouring is detected geometrically from ewer tilt and spout position rather than fluid particles; no VLM or RL policy baseline has been benchmarked yet
