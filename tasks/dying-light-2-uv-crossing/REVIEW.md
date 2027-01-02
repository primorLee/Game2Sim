# What changes the route decision?

The exposed walkway makes a shorter trip dangerous. In the formal comparison a single waypoint changes and the dwell is fixed. A separate challenge allows a no-wait sprint. Prefer staying alive, then arriving earlier. The difference between these two comparisons matters. Waiting outside UV is a useful control and a poor speed strategy.

## Same roof, different travel time

Each entry is successful sprints out of 16. The UV plan completed all 16 at every setting on every robot. No task rule was switched off in these runs.

| Starting immunity and ceiling | G1 | Ridgeback + Panda | Ridgeback + Gen3 |
|---|---:|---:|---:|
| 13.4 s | 0 | 0 | 0 |
| 16 s, exploratory new layouts | 0 | 16 | 16 |
| 18 s | 15 | 16 | 16 |
| 26 s | 16 | 16 | 16 |
| Mean time on successful 26 s sprints | 18.625 s | 15.518 s | 15.488 s |
| Mean via UV on the same layouts | 24.076 s | 21.213 s | 21.186 s |

[Humanoid records](results/choice.csv) · [Panda records](../dying-light-2-uv-crossing-ridgeback/results/choice.csv) · [Gen3 records](../dying-light-2-uv-crossing-gen3/results/choice.csv) · [Repeat](NOTES.md#repeat-the-measurements)

Seed 12013 illustrates the risk. At 18 s the G1 got both gates and both plates, then died at 19.00 s before a valid stop. A larger reserve lets the sprint win. The 16 s probe was chosen after observing the travel times and run on 13060–13075. All other rows use 12000–12015. Interpret the middle row as a follow-up, not a preregistered threshold. A successful route on wheels can fail on feet. The measured gap includes controller choices, gearing and inertia. It cannot be assigned to morphology alone.

## What a hand push costs

Median of the 32 per-gate differences at each wall thickness. Each difference averages five forward-velocity samples in [40,140) ms relative to loaded contact with the same requested motion in both worlds. Units are m/s, contact minus free. The last row is the median displacement difference at the first sample at or after 200 ms.

| Measurement | G1 | Ridgeback + Panda | Ridgeback + Gen3 |
|---|---:|---:|---:|
| 0.8 mm | −0.04448 | −0.00374 | −0.00511 |
| 1.2 mm | −0.05008 | −0.00502 | −0.00709 |
| 1.8 mm | −0.06630 | −0.00811 | −0.00905 |
| 1.2 mm, position lag | −9.08 mm | −1.34 mm | −1.19 mm |

[Humanoid](results/response.csv) · [Panda](../dying-light-2-uv-crossing-ridgeback/results/response.csv) · [Gen3](../dying-light-2-uv-crossing-gen3/results/response.csv) · [Matched commands, contacts and limits](NOTES.md#what-does-the-barrier-change)

One heavy G1 pair (12002, second gate) crossed the pre-load speed tolerance by 0.0000076 m/s, 4 ms before positive load. The contact manifold had formed 66 ms before the load. Earlier samples matched. We kept it flagged in the table. Excluding that pair gives −0.05721 m/s over 31 gates. Across the three robots, 286 of the 288 differences were negative. A smaller forward speed need not produce a visible backward step.

Two light first gates on the Panda show why the time window matters. Before load their speeds matched the controls. Both slowed at first and briefly moved faster than the matched control. Their five-sample means are +0.000697 m/s on seed 12005 and +0.001680 m/s on 12006. At 212 and 218 ms respectively they still lag by 0.520 and 0.340 mm. All 288 pairs lag in position at the first samples at or after 200 and 500 ms. [Raw time series](../dying-light-2-uv-crossing-ridgeback/results/response_samples.csv)

## What the mounting plate and hand change

The [Panda flange](../dying-light-2-uv-crossing-ridgeback/NOTES.md#arm-attachment) now covers the rear of the foot. The [Gen3 mount](../dying-light-2-uv-crossing-gen3/NOTES.md#arm-attachment) reaches the arm base. Both ride on the dynamic chassis. Compared with 49db4ea the Panda has five 0.02 s timing changes and four 0.02 s differences in remaining immunity. All 64 endings, pass flags and benchmark points agree. All tables use the new runs.

In a separate [hand comparison](../dying-light-2-uv-crossing-gen3/HAND.md), the same Gen3 pushes the same two gates with a Franka Hand and with a seven-joint Dex3-1. [Paired footage](../dying-light-2-uv-crossing-gen3/results/media/hand.mp4) and [contact records](../dying-light-2-uv-crossing-gen3/results/dexterity.csv) cover the change in load sharing. The primary scores above use the Franka Hand.

## Ten-question self-review

This is an author-side check, with no independent recognition test. References to seconds use the [G1 win](results/media/win.mp4) unless specified. The reference pages are [immunity and UV](https://www.gamepressure.com/dying-light-2/immunity-how-does-it-work/z9f487) and [health after depletion](https://progameguides.com/dying-light-2/how-to-increase-and-manage-immunity-in-dying-light-2/). They document the mechanic, without establishing a mission match.

| Question | Answer | Observation or remaining gap |
|---|---|---|
| 1. Recognizable without a title? | Not shown | At 11 s a violet refuge is visible. No blind player identified the game from it. |
| 2. Complete source level? | No | [Layout](env/rules.py#L16) is an original course. A named route and full mission comparison are missing. |
| 3. Important elements retained? | Yes | For the chosen night-exposure decision, [eight of sixteen elements](RULES.md#kept-changed-left-out) remain. UV recharges during 10.12–13.12 s. The [loss](results/media/lose.mp4) reaches zero health at 14.40 s. |
| 4. Physical work? | Yes | Loaded steps at 1.816 and 14.690 s, hand contacts at 3.822 and 18.660 s, stop at 24.14 s. See [events](results/traces/win-12000-0.jsonl) and [hand detail](results/media/push.mp4). |
| 5. Same scoring as the game? | No | At 24.14 s the surviving 2.36 s is a game resource. The 100 fixture points and enforced stop have no source-game equivalent. Matching a mission would require its own victory conditions. |
| 6. Materials? | Yes | [Overview](results/media/overview.jpg) and [panel](results/media/detail.jpg) show worn tread, seams, painted steel, reflected lamps and hazard striping. Distant windows repeat. |
| 7. Light? | Yes | [UV bay](results/media/bay.jpg) shows rim light, light pools and shadows. The deck edges at 0–2 s are dim. |
| 8. Shapes? | Yes | [Hand and sprung face](results/media/detail.jpg) show individual fingers, rigid backing and edge trim. The wheels use idealized rollers. |
| 9. Finished place? | Yes | [Roof](results/media/overview.jpg) includes rails, service lights, skyline and exit. The window grid lacks interiors. |
| 10. Same model view? | Yes | The [onboard view](results/media/onboard.jpg) and the head inset at 3.8 s show fingers approaching the push face. Both use Isaac RTX. |

Level 2/5. Pictures 5/5 by this self-assessment. The two wheels-and-arm films show the first load at [3.456 s](../dying-light-2-uv-crossing-ridgeback/results/media/win.mp4) and [3.524 s](../dying-light-2-uv-crossing-gen3/results/media/win.mp4). Different controllers face identical score thresholds. The official scripts use no language model.
