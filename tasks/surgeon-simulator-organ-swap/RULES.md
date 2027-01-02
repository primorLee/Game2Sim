# Rules of Surgeon Simulator, surgeon-simulator-organ-swap

In Surgeon Simulator the player controls one hand and its digits to perform transplants at close range. The catalog's careful-handling part is to replace an organ before the patient loses too much blood. This task expands that idea into a two-organ training-phantom swap on one bench: the robot must retract the access, remove both failed organs, and implant the two matching donors before reserve runs out.

## Rules

Every quantity is in SI units. **Source** means it is stated in a cited public description of the game; **measured** means it was obtained from this simulator during calibration; **own choice** means it is a transparent benchmark design decision, not a claimed game value.

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `retractor_lock` | The orange rack knob is grasped and drawn linearly upward from 0 | Marks the retractor as locked; blood loss on subsequent extraction is prevented | Retraction is implicit in opening the chest in the game | Own choice; [Steam](https://store.steampowered.com/app/233720/Surgeon_Simulator/) says the operations are transplants; [Wikipedia](https://en.wikipedia.org/wiki/Surgeon_Simulator) describes first-person hand control | Lock threshold **85 mm**, travel **100 mm** | The game does not expose a retractor percentage. A physical detent makes the tested decision observable on every tick. |
| `failed_organ_extracted` | A failed phantom has at least two hand contacts and has moved more than **42 mm** horizontally from its seeded cradle or **40 mm** above it | Counts one extraction; raises source progress | Game hand removes the organ | Own choice; procedure inferred from transplant descriptions | Thresholds **0.042 m** horizontal or **0.040 m** lift | The original has no robot contact sensor; thresholds were chosen to require a real grasp and lift. |
| `bleeding` | A failed phantom is extracted without the retractor locked | Subtracts **55** reserve points; at zero marks `exsanguination` | The game tracks patient health and can fail an operation; exact rate is not public in cited text | Own choice; broad failure outcome from [Wikipedia](https://en.wikipedia.org/wiki/Surgeon_Simulator) and catalog part | **−55 points** per unretracted extraction; reserve starts **95–100** | Exact game blood equations were not available. Two omissions at 55 each guarantee the modelled patient cannot finish while a locked retractor preserves full reserve. |
| `failed_organ_disposed` | An extracted failed phantom is no longer touched by the hand, its centre is within **54 mm** of the waste receiver in plan, and its centre is below **0.665 m** for a continuous **0.30 s** | Marks the failed organ as removed and advances source progress | Removed organ is left outside the patient | Own choice | Radius **0.054 m**, depth **0.665 m**, dwell **0.30 s** | A millimetre position in the original is neither observable nor documented. The receiver is a physical bin on the bench. |
| `donor_implanted` | A donor phantom is free of hand contact, upright within **`z ≥ 0.94`**, horizontally within **17 mm** of the anatomical collar, in height **0.675–0.716 m**, and at rest for **0.30 s**; the maximum free downward speed within the **36 mm** insertion zone must not exceed **1.10 m/s** | Marks one implant; adds **50** source points; when both donors are seated and both failed organs disposed the trial completes | Successful transplant ends the level | Own choice; success/failure framing and heart/kidney transplants from [Steam](https://store.steampowered.com/app/233720/Surgeon_Simulator/) and [Wikipedia](https://en.wikipedia.org/wiki/Surgeon_Simulator) | Seat radius **0.017 m**, entry radius **0.036 m**, height band **0.675–0.716 m**, upright **0.94**, impact limit **1.10 m/s** | The original is not parameterised for a robot. The speed limit separates placing from carrier-height dropping without depending on pixels. |
| `uncontrolled_insertion` | A donor enters the insertion zone faster than **1.10 m/s**, after which contacts are measured | Records a prohibited event and refuses the seat unless `placement_guard` is off in an ablation | The game does not define robot insertion speed | Own choice | **1.10 m/s** | This is the rule that the shortcut attempts to circumvent. It is disabled only to demonstrate that the shortcut otherwise pays. |
| `completed` | Both failed organs are disposed and both donor phantoms are accepted by the implant rule | Stops the trial successfully at **100** source score | Operation succeeds | Own choice for this two-organ adaptation | Two matched implants | The game has individual operations; this task models one original two-graft procedure. |
| `administrative_timeout` | Simulated time reaches **180.0 s** before success or death | Stops a non-terminating policy; `timed_out=true` | No game rule says 180 s for this part | Own choice / benchmark guard | **180.0 s** | Added separately from game rules; `nothing` always ends here. The winning and losing plans never need it. |
| `initial_reserve` | Reset from the seed | Sets starting blood reserve to **95 + ((7 × seed) mod 6)** | Game does not publish this formula | Own choice | **95–100 points** | Gives each seed a small physiological difference without making a successful plan fail. |

Constants are centralised in [env/rules.py](env/rules.py); the physical events that feed them are in [env/trial.py](env/trial.py). No detector sets a score: `env/detect.py` supplies dwell/upright/impact/rest predicates, while `Game` applies the table above.

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| First-person hand and separately controlled fingers | **Changed** to a fixed Franka Panda with a two-finger parallel gripper | A robot-use task needs a robot controller rather than five keyboard/mouse digits. The official Steam page names the diabolically difficult individually controlled fingers; Wikipedia records the first-person mouse and five digit keys. |
| Transplants and critical operations | **Kept as theme, changed in number** | Two failed phantoms and two donors on one bench give a longer sequence than one graft. The game's own heart and kidney transplant examples are recorded in Wikipedia. |
| Blood/health pressure before failure | **Changed** to an explicit reserve | The exact game equations are not public in the sources used. The model makes the loss cause auditable and seedable. |
| Surgical tools, irregular comic physics, console/defibrillation, characters | **Left out** | No combat, no trademarked character, no tool mayhem, and no countertop organ rejection simulator. All geometry is original. |
| Original maps, meshes, textures, sounds, names of characters | **Left out** | Game2Sim forbids copying game assets. Only public descriptions of mechanics were read. |

## Scoring, start, and end

- **Score of the game (`source_score`):** a percentage of a successful operation. It is **0** if the patient dies, otherwise **50 per living donor implant**, so both accepted donors give **100**. There is no claim that Surgeon Simulator uses a 0–100 score.
- **Benchmark score:** none is added separately. Prediction targets are `completed`, `timed_out`, `source_score`, simulated `seconds`, and the ordered event list.
- **Start of a level:** all four phantoms are released from the seeded cradles and settled for 1.6 s; the Panda is at home; the retractor is closed; reserve is `initial_reserve(seed)`. The task's `start` digest includes all four rounded positions and reserve.
- **Completed when:** both failed phantoms have been disposed and both matching donor phantoms have been seated upright and are free of the hand. Under normal rules this also requires the retractor to have been locked, because otherwise the reserve reaches zero; with `bleeding` off the trap can be completed without it, as Check 2 requires.
- **Lost when:** reserve reaches **0**, with an `exsanguination` event. No other loss rule is modelled.
- **Timeout:** **180.0 s** administered by the benchmark, never by the game. It is distinct from the game-like death and reported as `timed_out=true`. A policy that does nothing ends only here.
- **Terminal states are absorbing:** once `completed`, `dead`, or `timed_out` is true, later `lock_retractor`, `extract`, `dispose`, `seat`, and `bleed` calls return `False`/do nothing and append no events. This is an explicit wrapper invariant: a corrupted sensor stream or delayed controller message after the episode ends cannot resurrect a dead patient, overwrite a timeout, or add points after completion.
- **Run clock:** solved at 100 control ticks per simulated second, with five MuJoCo substeps of 0.002 s per tick. `seconds` is simulated time, not wall time.

## Other characters

None. The patient is a static training cradle with two cavities; there is no anaesthetist, nurse, rival, or verbal scoring.

## What the player cannot do

- **Uncontrolled insertion (`uncontrolled_insertion`):** dropping a donor from above the insertion collar faster than the modelled planting limit. The event is recorded in the trial trace and listed under `prohibited_events` in [task.json](task.json). With `placement_guard` off, the shortcut completes; with it on, the seat is refused even though the phantom may physically land near the collar.
- **Reusing a failed organ as a donor:** impossible to score because only `donor_liver` and `donor_kidney` are accepted by `Game.seat`.
- **Wrong anatomy:** a liver donor in the kidney collar or the reverse is refused by `DONORS`/`SOCKETS`.
- **Dropping a donor from carrier height:** physically allowed by free-body dynamics, but rejected in scoring as an uncontrolled insertion. It is the shortcut tested by Check 3.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning `winning_swap` | Approaches above the rack, grasps the orange retractor knob, draws it up 100 mm to the **85 mm** latch, releases it, then retrieves/disposes both failed organs and carefully lowers, releases, and checks both donors in matching collars | Completed on every seed; full reserve; 100 source score | 16 declared seeds (plus deterministic replay seeds 0–2) |
| Losing `clamp_omitted` | Calls exactly the same `_recover`, `_discard_failed`, `_implant_perhaps_careless` skills in the same order and with the same seeds, but skips the retraction subroutine; one changed decision | Dies at the second unretracted extraction on every seed; 0 completed; 0 source score | 16 declared seeds |
| Losing ablated `clamp_omitted`, rule `bleeding` off | Identical losing policy with the blood-loss rule switched off | Completed **16/16**; 100 source score | 16 declared seeds (the `lose_rule_off` rows) |
| Shortcut `carrier_height_drop` | Performs retraction, extraction and disposal, carries donors above the collars, but opens the gripper at carrier height instead of lowering it; attempts to bypass careful insertion | `uncontrolled_insertion` for both donors; refused by placement guard; no completion; 0 score | 16 declared seeds |
| Shortcut ablated, rule `placement_guard` off | Same carrier-height-drop script with guard removed; used only to show the shortcut would otherwise pay | Completed on seed 0 with both uncontrolled placements counted | Seed 0 exploratory, written outside the table |

## Not found, or sources disagree

- No public source used here specifies Surgeon Simulator's exact blood-loss rate, health formula, organ mass, or acceptable placement speed. Therefore those values are **own choices** and no claim is made that they reproduce the original.
- The game's operations are commonly described separately as heart and kidney transplants; a simultaneous two-organ swap on one phantom is an **original longer-horizon adaptation**, not a mission reproduced from the game. The proposal (#72) states this openly.
- The game's controls are first-person mouse movement, five digit keys, and a lowered hand; no wheeled base is required by the original. The fixed Panda is a defensible task robot for this stationary bench but is a deviation from the catalog's suggested base and is explained in the README.
- Original game outcome comparison and participant observations remain untested and are listed as open limitations.
