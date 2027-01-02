# Rules and provenance

## Rules

Publisher describes spraying dirt away on objects in [PowerWash Simulator Q&A](https://www.square-enix-games.com/en_US/news/powerwash-simulator). Its [official Steam listing](https://store.steampowered.com/app/1290000/PowerWash_Simulator/) describes complete cleaning, no time pressure in career mode, and optional separate time/water challenges. Exact numerical game mechanics were not independently measured; the geometric implementation below is an explicit benchmark adaptation.

| Event | Original value | Simulation | Origin and reason |
|---|---|---|---|
| Washer enabled | Equipment can be operated by player | Spring-loaded switch cap: 9 mm or more physical travel and simultaneous contact by a robot body latches enable for the trial | Own adaptation of equipment operation; not a literal game object |
| Nozzle retrieved | Player uses washer | Tool free-body physically grasped and lifted off tray; bilateral pads touching and nozzle height >0.285 m | Own choice, required physical embodiment |
| Spray reaches dirt | Directional jet clears dirt | 10° half-cone, 0.08–0.65 m range; direct first ray intersection must be panel | Own choice for calibrated fixture, not measured game pressure |
| Dirt removed | Continual cleaning progress | 0.14 s integrated coverage per independently sampled center while held | Own choice, deterministic dwell |
| Region complete | Objects/components cleaned | 9 sample centers per region; 6 regions | Own choice, finite fixture with multiple subgoals |
| Job complete | Full cleanliness | 54/54 cells (100%) | Retained full-cleaning goal, adapted sampling |
| Obstructed spray | Cannot directly wet a surface through solid geometry | No credit unless target is first physical hit; disabling line_of_sight is counterfactual only | Geometry; tested rule |
| Tool unheld | Washer operated by player | No cleaning without bilateral grip and latched physical enable | Own choice, no free remote spray |

## Kept, changed, left out

- Kept: directional spraying.
- Kept: physical occlusion.
- Kept: incremental cleaning progress.
- Kept: complete-cleanliness goal.
- Changed: player-held washer becomes robot-held free nozzle.
- Changed: original level becomes an original industrial fixture with a baffle.
- Changed: continuous dirt becomes explicit sample-grid coverage.
- Changed: fixed nozzle geometry and physical spring-loaded enable selector instead of selectable equipment.
- Left out: original game assets.
- Left out: fluid dynamics, soap and hose simulation.
- Left out: economics and upgrades.
- Left out: other original levels and separate time/water challenge modes. No game-specific pressure/dwell or difficulty equivalence is claimed.

## Scoring, start, and end

The adapted source score is the percentage of sampled dirt cleared; the benchmark score is the count, 0–54. Each of six complete regions is separately logged as a subgoal. The scene begins settled with the nozzle on its tray, washer disabled, all dirt present and no credits. The reference plan ends after all its actions; no artificial career-mode time limit is imposed. A shortcut activates spray without gripping the nozzle and scores nothing. Normal trials never award through-geometry cleaning. The rule-off condition exists only to isolate occlusion as the cause of the loss. A monitored robot contact with the worktop, panel, flange or splash guard is flagged as a prohibited event.
