# Self-review for Gen3

**Level 2/5 · Pictures 4/5 · Fidelity 64%** for the named interaction (7 kept, 4 changed, 3 absent). See [the inventory](RULES.md). This is an internal review. A blind recognition check remains open.

Two Kinova Gen3 arms, each on a Ridgeback-style wheeled base with a Unitree Dex3-1 right hand, played all 64 official episodes. The other two folders have their own records. The [full run](results/media/win.mp4) shows the grip from both sides of the task, two falling payloads and a final hand-off. The corresponding [events](results/traces/win-52000-0.jsonl) are independent of the camera.

**First improvements**

1. The game interaction is represented inside a custom mine route. For a full-level claim, first document and compare all mandatory areas and the original end condition.
2. The cart tyres are locked and the cable is a distance limit. Rolling and line contact with obstacles would require separate contact tests.
3. Ask a person who has not seen the title to identify the interaction from [the frame](results/media/team.jpg). The author knew the source while reviewing.

| Question | Answer | Evidence |
|---|---|---|
| 1. Recognizable without title? | Not shown | The [wide shot](results/media/station.jpg) shows the mine and paired lift. No blinded observer tested recognition. |
| 2. Entire game level? | No | The [source sequence](https://gigazine.net/gsc_news/en/20150704-chariot-review/) is a side collectible. The movie ends with the custom docking test around 46 s. |
| 3. Essentials of the chosen interaction? | Yes | At 13–16 s the suspended cart must hold the release position and catch loose cargo. The inventory retains more than half. |
| 4. Accomplished physically? | Yes | At 3–6 s two hands press separate handles. [Recordings](results/states) include finger loads. The open-right-hand check on 52000 in [stress.csv](results/stress.csv) loses support. |
| 5. Same scoring? | No | The last [event](results/traces/win-52000-0.jsonl) gives a seventh goal for docking. It is specific to the benchmark. |
| 6. Real materials? | Yes | Timber, stone, metal, glazing and grip pads have distinct surfaces in the [station](results/media/station.jpg) and [pickup](results/media/close.jpg). |
| 7. Readable lighting? | Yes | The two line labels are legible in the [left](results/media/held-left.jpg) and [right](results/media/held-right.jpg) wrist views. Shadows anchor both bases in the wide shot. |
| 8. Realistic shapes throughout? | No | The [cargo detail](results/media/cargo.jpg) uses repeated stones with round contact proxies. The lines omit wrapping and the base uses a wheel approximation. |
| 9. Finished surroundings? | Yes | The [team view](results/media/team.jpg) shows the gallery, rock walls, supports, service lights and deck edges. |
| 10. Same scene for observation? | Yes | [capture.py](capture.py) calls the same camera builder for live images and recorded poses. The two online wrist views show the correct pickups. |

**Faults and scope.** No robot-to-object weld or root path setting was found. The [mount survey](results/mount.json) gives more than 86.98 mm in-plane support margin. The score has no invisible inventory bonus. The line model, geometry approximations and synthetic score are listed in the rules. No additional source mechanic was identified in the scoped comparison. No blind recognition test, hardware trial or generalization to deformable ropes has been done.
