# A desk placement task inspired by Unpacking

## Rules

[Witch Beam's official site](https://www.unpackinggame.com/) describes putting belongings in a home, checking invalid placements, playing without a timer or score, and an assistance option that relaxes placement constraints. [The developer's update](https://witchbeam.com.au/2022/02/18/new-update-five-new-languages/) discusses item validation. This task uses that distinction between ordinary and relaxed placement. We have not measured a commercial level or asserted identical outcomes.

| Event | Effect | Origin |
|---|---|---|
| The gripper pushes the cover along its guide by more than 0.38 m | Record opening once. Completion requires this event and five valid placements together | Added physical counterpart of opening a moving box. Opening gives no placement points. |
| The complete horizontal footprint of a released object rests within one vacant outline on the mat | Accept it after 30 consecutive physics ticks | The general validation mechanic comes from the game. The geometry, 0.25 s dwell and exclusivity are original choices. |
| The item moves out, another object shares its space, a finger touches it again or support is lost | Revoke credit, allow a new attempt | Adaptation of a correctable placement puzzle |
| The `fit` rule is disabled | Accept any stable unpacked item fully on the mat, regardless of outline | Inspired by the official placement-assistance setting. Unpacking and release are still required. |
| A held object hovers in a valid outline | Withhold credit. The diagnostic `release` ablation can award it, producing `credit_while_held` | Our shortcut test. Only the ablation waives the physical support, speed and release checks. |
| The player completes all five placements | Finish successfully | Adapted room-level completion |
| A policy explicitly submits an incomplete arrangement | End with partial progress, without a timeout | Evaluation convention. Players can rearrange objects before submitting. |
| An unfinished policy reaches 100 s | Record `administrative_timeout` | Simulator limit only. There is no scored speed objective. |

## Kept, changed, left out

The common task is placing unpacked items where they belong. The original workspace replaces semantic room judgments with visible rectangular spaces. The five stylized desktop objects, their dimensions in [layout.py](env/layout.py), a fixed pickup order for the paired plans, force limits and the 120 Hz time step are our own. The robot uses no yaw rotation. Narrative, room switching and game artwork are omitted.

The mat measures 1.92 by 0.41 m. A valid object has a horizontal bounding box completely on the mat, with one unshared space matching its footprint unless the fit test is off. It needs a positive table normal force, zero robot contacts and speeds below 0.025 m/s and 0.16 rad/s. These thresholds prevent a hovering or transiting item from earning credit.

## Scoring, start, and end

At reset the five items settle for half a simulated second inside a closed moving carton. The gantry starts open above the workspace. The sampled layout and all initial commands are deterministic for a seed. Completion is tested before the administrative cap. The game has no numeric points, so the required `source_score` field encodes completion as 0 or 1. The additional benchmark score is 20 per currently accepted item, from 0 to 100. Opening remains mandatory even when footprint validation is relaxed. All five must be valid together.
