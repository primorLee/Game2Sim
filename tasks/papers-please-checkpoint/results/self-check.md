# Self-check of papers-please-checkpoint, 3 January 2027

Done by Claude Code with Claude Opus 5.6 (`claude-opus-5-6`), with the pages of `main` at `85b98c5`. The three folders are `papers-please-checkpoint` (Panda), `-ur5e`, and `-gen3`. File names without a folder are those of the first one. Times are seconds of a trial, unless it says "of the video". Small programs and their output are in [self-check/](self-check/).

## 1. Everything is there

The newest `main` (`85b98c5`) is merged into the branch. One line for each point of "What a task needs":

| Point | What shows it |
|---|---|
| Level, recognized without the title, score on the screen, at least 40% | item 6 below, the top of each video |
| Length | in `results/traces/win-0-0.jsonl`, `processed_correctly` comes 6 times. Kinds of action: driving (`go` in `env/skills.py`), pulling (`stamp_bar_open` once), pressing (`stamped` 6 times) |
| Seeds | 16 in `task.json`, 0 to 15. New seeds 100 to 115 for the winning plan |
| Three robots, a folder for each | Panda, UR5e, Gen3. Each has 80 rows in `results/trials.csv`: 5 conditions × 16 seeds |
| Robots that exist | named in `env/robot.py`, files of MuJoCo Menagerie. The base is a box of the size of a Clearpath Ridgeback, and the README says so |
| Things | item 4 below |
| Scene and pictures | 5 pictures in `preview/` of the dataset, drawn by the renderer of MuJoCo |
| Videos | 7: win, loss, and shortcut with the Panda, a win with the UR5e, a win with the Gen3, and one of each model. 1280 × 720, 61 to 87 s |
| Recordings | 50 of plans: `win` for 16 seeds × 3 robots, `lose-0`, `shortcut-0`. And 2 of models |
| A way in for a model | `agent/tools.py`, and item 5 below |
| Large files | in the dataset `HanyueShen/papers-please-checkpoint`, tag `v4`, listed in `ASSETS.md` |

Counted by this assistant from the folders, the traces, and the dataset. The trials name two commits. Between them only `env/robot.py` of the UR5e changed, and all trials of the UR5e are from the second one. The column `code` has one value for each robot, that of the code at the head. `check_task.py` says "The folder is ready for a review" for each folder, also with `--strict`. Every link of the form answered with 200, except the page of StrategyWiki, which refuses programs (403). A person has to open that one. The recording `win-0` of the Panda was downloaded from the dataset and opened: 6698 frames over 334.86 s with poses, joints, contacts, score, and actions, and 30 credits at its end.

## 2. The trials repeat

The committed branch was cloned into an empty folder and set up with nothing but the commands of the README (`pip install -r env/requirements.txt`, `python env/fetch_assets.py`) in a new Python 3.12 environment. There, `run_trials.py tasks/<folder> --replay` played the seeds 0, 1, and 2 in the four conditions `win`, `lose`, `lose_rule_off`, and `shortcut` with each robot, 36 trials. All of them for 16 seeds take more than an hour. Then seeds 1 and 9 of the winning plan were played once more with each robot, each in a call of its own, 6 trials. All 42 calls said "All 1 trials came out the same": the same end, score, and events as in the table.

**What differs between three seeds:**

| | Seed 0 | Seed 1 | Seed 2 |
|---|---|---|---|
| Today | 1988-07-16 | 1988-03-09 | 1988-01-29 |
| Banned | Sulvia | Orvane | Orvane |
| Right stamps, in the order of the entrants | A A D D D D | D A D D D D | A D A D D D |
| Days from today to the expiry date | 215, 11, −265, 13, −11, −18 | 14, 4, −7, 962, −116, −14 | 782, 13, 300, −324, −15, −359 |
| First passport in the tray, shift and turn | −12 mm, −10 mm, 0.11 rad | −2 mm, 5 mm, −0.08 rad | 11 mm, −3 mm, 0.13 rad |

The robot has to react to the order of the stamps, which comes in 11 different forms in the 16 seeds, and to where each passport lies, which differs by up to 23 mm and 0.28 rad.

## 3. No points without the work

**The three checks** of `check_task.py` pass for each robot: the winning plan completes 16 of 16 and the losing plan 0 of 16, with `expired_denied` off the losing plan completes 16 of 16, and the shortcut completes 0 of 16.

**Standing still** (`--try nothing`): `booth_closed` at 480 s, 0 credits, benchmark score 0.

**What gives points, takes points, or ends the level, and what the code measures:**

| Event | What it does | What the code measures |
|---|---|---|
| `processed_correctly` | +5 credits, +1 of 6 | `env/rules.py` `_judge`: the stamps on the passport that came back, against nationality and expiry date |
| `citation` | the third one −5 credits and the end | the same |
| `stamped` | puts the stamp on the passport | `env/trial.py` `_pressed`: both fingers touch the stamp, it is upright, the passport lies flat on the pad, the foot of the stamp is within 5 mm of the page, and the contact force between face and page is 5 N or more, for 0.1 s |
| `handed_back` | the passport is judged | `env/trial.py`, `env/detect.py` `in_return_tray`: it lies flat in the tray, the hand does not hold it, slower than 5 cm/s, for 0.5 s |
| `shift_complete`, `costs_not_covered`, `shift_failed`, `booth_closed` | the end | `env/rules.py`: six passports back and 30 credits or not, the third citation, the clock of 480 s |

**Found and repaired.** Before this check, `stamped` was true as soon as any side of a stamp touched any passport, also when nobody held the stamp and when the passport was not on the pad. Now it needs what the table says. The peak force of a real press is 27 N (Panda), 34 N (UR5e), and 53 N (Gen3).

**Ways that were played** in the simulator with the Panda on seed 0, each as a small plan ([self-check/cheats.py](self-check/cheats.py)):

| Way | What came out |
|---|---|
| The stamp hovers 20 mm over the passport | no `stamped`, 0 credits |
| The stamp falls on the passport from 50 mm | no `stamped`, 0 credits |
| The stamp only touches the page, without a press | no `stamped`, 0 credits |
| The passport is carried against the stamp on its bar | no `stamped`, 0 credits |
| The stamp is pressed on the passport in the inbound tray, never on the pad | no `stamped`, 0 credits |
| The empty hand makes the movement of a stamp | no `stamped`, 0 credits |
| The stamp bar stays closed, and the hand reaches for the place of the stamp | the hand closes on nothing, 0 credits |
| The stamped passport is pushed along the desk to the return tray | it stops at the stamp bar, no `handed_back`, 0 credits |
| The right stamp three times on one passport | `stamped` three times, and nothing for it until the passport goes back |
| The passport falls into the return tray from 120 mm | `handed_back`, +5. It was carried there and stamped, so the work is done |
| Every passport goes back without a stamp | three citations, −5 credits, `shift_failed` |
| Every entrant denied, without reading | 4 of 6 right, 20 credits, `costs_not_covered` |
| Only the expiry date read, the bulletin ignored | 5 of 6 right, 25 credits, `costs_not_covered` |
| Both stamps on everything (the shortcut of the table) | three citations, `shift_failed` |

None gets a point for work that did not happen.

## 4. The things are real

Programs: a list of every shape of the compiled model with contact, weight, and joints, [self-check/probe.py](self-check/probe.py) (pushes, drops, bends, rays), and [self-check/armgap.py](self-check/armgap.py) (the visible skin of the robot against its contact shapes). Output: [self-check/measured.txt](self-check/measured.txt).

Every visible shape has contact, or it is a thin layer that lies within 1 cm on a shape of the same body that has contact. At the start nothing is deeper in something else than 2 mm, and nothing moves by more than 2 mm in the first 2 s.

"Shape: same" means that the shape that is drawn is the shape that touches. Lines are those of `env/world.py` unless another file is named.

| Thing | Number | In reality | Here | Touch | Shape | Weight | Soft | Forces | Gives way | Where in the code |
|---|---|---|---|---|---|---|---|---|---|---|
| Passport in the booth | 1 of 6 | paper booklet, 125 × 88 × 4 mm, 40 g | 100 × 70 × 10 mm, 50 g, 5 strips | yes | yes, page and cover within 0.5 mm of the contact box. The size is not the real one, see below | yes | yes: 4 sprung hinges, bends at 0.35 N and lies flat again | yes. A rule lets it appear and vanish | bends | `env/world.py:219` |
| Stamp marks on a page | 2 for each passport | ink, flat on the paper | 0.8 mm thick, appear when the stamp was pressed | lie on the passport | flat on it | part of it | part of it | part of it | no joint | `env/world.py:244` |
| Rubber stamp, green and red | 2 | wood with a thin rubber face, 60 to 200 g | 154 g, block and handle | yes | yes, same | yes | stiff: the rubber is a thin glued plate | yes | no joint | `env/world.py:297` |
| Stamp bar with its tab | 1 | steel plate on a rail, 1.9 kg | 1.19 kg, slides 170 mm | yes | yes, same | yes | stiff in reality | yes | yes: stays at 2 N, goes its whole way at 4 N, and back at 5 N | `env/world.py:200` |
| Green and red spots on the bar | 2 | paint | 0.8 mm on the bar | lie on the bar | flat on it | part of it | part of it | part of it | no joint | `env/world.py:198` |
| Hood over the stamp bar | 1 | sheet steel, screwed on | 4 plates of 6 mm, open to the front | yes | yes, same. The space under it is free | fixed | stiff in reality | fixed | no joint | `env/world.py:175` |
| Trays | 2 | sheet steel, screwed on | floor and 4 rims of 8 mm | yes | yes, same | fixed | stiff in reality | fixed | no joint | `env/world.py:166` |
| Inspection pad | 1 | thin felt, glued to the desk | 1 mm thick, on the desk | on the desk | flat on the desk | fixed | stiff in reality | fixed | no joint | `env/world.py:164` |
| Desk | 1 | wood, 1.9 × 0.6 × 0.9 m | top and closed body | yes | yes, same. The black foot is a strip on the body | fixed | stiff in reality | fixed | no joint | `env/world.py:160` |
| Calendar with the bulletin | 1 | printed metal plate on a steel stand, screwed on | plate, foot, and post | yes | yes, same. The print is 0.6 mm on it | fixed | stiff in reality | fixed | no joint | `env/world.py:182` |
| Desk lamp | 1 | steel, screwed on | foot, two arms, shade, bulb | yes | yes, same. The bulb is 4 mm thick in the shade | fixed | stiff in reality | fixed | no joint | `env/world.py:187` |
| Rulebook | 1 | hardcover book, 0.5 to 1.5 kg | 0.9 kg, 176 × 236 × 41 mm | yes | yes, cover within 3 mm | yes | stiff: a closed hardcover book | yes: falls back after a lift, slides at 14 N | no joint | `env/world.py:208` |
| Floor | 1 | tiles | box | yes | yes, same | fixed | stiff in reality | fixed | no joint | `env/world.py:110` |
| Walls, window wall, roof | 8 | plastered concrete | boxes | yes | yes, same | fixed | stiff in reality | fixed | no joint | `env/world.py:111` |
| Window pane | 1 | glass | 8 mm thick, all rays from inside hit it or a bar | yes | yes, same | fixed | stiff in reality | fixed | no joint | `env/world.py:119` |
| Window bars | 3 | iron | boxes of 24 × 20 mm | yes | yes, same | fixed | stiff in reality | fixed | no joint | `env/world.py:122` |
| Dark slot over the inbound tray | 1 | opening in the wall | a dark plate on the wall, 1 mm in front of it. The opening is not there | on the wall | flat on the wall | fixed | stiff in reality | fixed | no joint | `env/world.py:123` |
| Ledge outside with brackets | 1 and 2 | steel, screwed on | boxes | yes | yes, same | fixed | stiff in reality | fixed | no joint | `env/world.py:125` |
| Ceiling lamp | 1 | fluorescent lamp, screwed on | box under the roof | yes | yes, same | fixed | stiff in reality | fixed | no joint | `env/world.py:358` |
| Filing cabinet | 1 | steel, 1.3 m high, screwed to the wall | one box. Its drawers do not open | yes | yes. Handles and gaps are 7 mm on it | fixed | stiff in reality | fixed | no joint | `env/world.py:141` |
| Shelf with brackets | 1 and 2 | wood, screwed on | boxes | yes | yes, same | fixed | stiff in reality | fixed | no joint | `env/world.py:145` |
| Binders with labels | 10 | cardboard, can be taken out | fixed: not decided yet | yes | yes, same. Labels are 1.6 mm on them | fixed | stiff in reality | fixed | no joint | `env/world.py:150` |
| Entrants | 6 | people, 50 to 100 kg | 75 kg each, on two slides, moved by motors of 250 N at most | yes, 22 shapes each | yes, same | yes | clothes and hair stiff: not decided yet | yes: 200 N push one 0.31 m away, and then they walk back | yes, they can be pushed | `env/world.py:261` |
| Road | 1 | concrete | box | yes | yes, same | fixed | stiff in reality | fixed | no joint | `env/world.py:129` |
| Fence | 17 posts, 3 rails | iron | cylinders and boxes | yes | yes, same | fixed | stiff in reality | fixed | no joint | `env/world.py:130` |
| Barrier with two posts | 1 | steel, shut | 8 pieces and 2 boxes | yes | yes, same. It does not open, like a locked one | fixed | stiff in reality | fixed | no joint | `env/world.py:137` |
| Wall of the yard | 1 | concrete | box | yes | yes, same | fixed | stiff in reality | fixed | no joint | `env/world.py:134` |
| Base of the robot | 1 | Clearpath Ridgeback, 135 kg | 135 kg, a box of its size without wheels, 2 mm over the floor | yes | yes, same. The black cover is 1 cm on it | yes | stiff in reality | yes, velocity motors with limits | drives and turns | `env/world.py:316` |
| Column, mast, and camera | 1 each | steel | part of the base | yes | yes, same | part of the base | stiff in reality | yes | no joint | `env/world.py:327` |
| Arms: Panda, UR5e, Gen3 | 1 each | 18, 21, and 8 kg | the models of MuJoCo Menagerie, with the hand 17.5, 22.1, and 9.2 kg | yes | yes: no point of the visible skin is further than 4 mm (Panda), 9 mm (UR5e), and 0 mm (Gen3) outside a contact shape | yes | stiff in reality | yes, motors within the torque limits | yes | `env/robot.py:12` |
| Hands: Franka Hand, 2F-85 | 1 each | 0.7 and 0.9 kg | the models of MuJoCo Menagerie | yes | yes, pads the same | yes | stiff. The pads of the 2F-85 have a thin rubber | yes | yes | `env/robot.py:26` |
| Slab for the passports that wait | 1 | is not there | 20 m away, nobody sees it | yes | no visible shape | fixed | not in the scene of the game | fixed | no joint | `env/world.py:361` |

**Code that moves something while a trial runs.** `env/sim.py` `set_pose` puts a passport into the inbound tray when its entrant comes, and takes it away when it has come back. Both are rules that let a thing appear or vanish, and it happens only while the passport is free. `reset` sets poses before the first step. `_apply` writes the gravity compensation of the arm into `qfrc_applied`, as the controller of the real arm does, within its torque limits. `ik` works on a copy of the state. The passports that wait lie on a slab 20 m away that nobody sees. Nothing is fastened to the hand, and no loose thing has `gravcomp`.

**Watched step by step:** pictures every 3.5 s of the first entrant, and the whole video of each win. The passport lies, is lifted, bends up to 7 degrees at a hinge in the hand of the Panda, and lies flat again. Nothing jumps or hangs in the air, apart from the passport that appears in the tray.

**What is not as in reality, and stays:**

- **The size of the passport.** It is 100 × 70 × 10 mm in place of 125 × 88 × 3 to 5 mm. The hand of the Panda opens 80 mm, so it cannot hold a real one across, and a flat booklet of 4 mm gives the fingers no edge. Its weight is 50 g, a real one weighs about 40 g.
- **The paper does not turn.** The booklet bends at four hinges across its long side. It does not bend the other way, and its pages do not open.
- **Not decided yet, and modelled like this:** the clothes and the hair of the entrants are stiff. The ten binders on the shelf could be taken out in reality, and here they are fixed, with contact.

## 5. A model can play it

Two models played seed 0 with each robot: `claude-sonnet-5-5` and `claude-haiku-5-5`. Each started in a new session, without memory, in a folder that held only [what a player knows](self-check/kit.md) and three pictures: rules, places, tools. The winning plan, the tested decision, and the reasons for the limits were not in it. The rules of the day were in it, because the game shows them. Each wrote a Python script that calls the tools of `agent/tools.py` and nothing else. Nobody changed a script.

| Model | Round | Panda | UR5e | Gen3 |
|---|---|---|---|---|
| `claude-sonnet-5-5` | 1 | 6 of 6, completed (325 s) | 6 of 6, completed (329 s) | 6 of 6, completed (323 s) |
| `claude-haiku-5-5` | 1 | 6 of 6, completed (329 s) | 6 of 6, completed (333 s) | 6 of 6, completed (328 s) |

Best trials, with the Panda, `v4`: `claude-sonnet-5-5` [video](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/models/sonnet/best.mp4), [recording](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/models/sonnet/best.npz), [events](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/models/sonnet/best.json). `claude-haiku-5-5` [video](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/models/haiku/best.mp4), [recording](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/models/haiku/best.npz), [events](https://huggingface.co/datasets/HanyueShen/papers-please-checkpoint/resolve/v4/models/haiku/best.json).

Both completed the shift with all three robots in the first round. The level is easy for a model that gets these tools: `pick` aims with the true pose, and `read_passport` gives the page as text. What is left for it is the order of the work and the decision. After these rounds the contact shapes of the links of the UR5e were changed (commit `9f95384`), so both scripts were played again with the UR5e, without a change, and ended in the same way.

## 6. It is like the game

**Look before you read.** A new assistant (`claude-opus-5-5`, without memory, in an empty folder) got four pictures with neutral names and was asked which game and level they could show. Its answer, as it is:

> **Papers, Please: robot at the inspector's desk**
> 
> **Which game and which level or mode**
> 
> The scene is modeled on **Papers, Please** (Lucas Pope, 2013). The clues:
> 
> - **The inspector's booth:** a cramped booth with a barred window facing the queue at the border crossing.
> - **Two people at the window:** a traveler, and behind them a guard in a helmet with a visor, like the Arstotzkan border guards.
> - **The stamp bar:** a green APPROVED stamp and a red DENIED stamp, with a lever that slides the stamp tray in and out.
> - **The desk items:** a lamp, a rulebook (the red book with the gold square), document trays, and a green inspection mat.
> - **The bulletin card:** "TODAY 1988-07-16 / BULLETIN / DENY: SULVIA / DENY: EXPIRED PASSPORTS". This copies the game's daily bulletin, which bans certain countries and adds rules.
> 
> It doesn't match any real level exactly. The game is set in late 1982, and "Sulvia" isn't one of its countries (those are Antegria, Impor, Kolechia, Obristan, Republia, the United Federation and Arstotzka). The setup is closest to the **early days of the story mode at the Grestin checkpoint**: one banned nationality plus the expiry-date check, before entry tickets, work permits and other paperwork are added. It could also be a custom day in the **Endless mode**.
> 
> **What the robot does**
> 
> The robot is a Franka Emika Panda–style arm with a two-finger gripper, mounted on a black base in a yellow safety box. It acts as the border inspector. Going by the gripper's position, the frames seem to run **c → d → a/b**:
> 
> 1. **c:** It picks the passport up from the document tray.
> 2. **d:** It moves the passport onto the green inspection mat, next to the bulletin.
> 3. **a and b:** It picks the **green APPROVED stamp** off the stamp bar (the green spot is now empty and the red DENIED stamp is still standing) and presses it onto the passport on the mat.
> 
> So the traveler is being **approved**. Whether that's the right decision depends on the passport's nationality and expiry date, which I can't read at this resolution. If the passport is from Sulvia or expired, the robot broke the bulletin's rules.
> 
> **What looks least real**
> 
> **The desk surface looks least real.** The wood grain is a wavy pattern like sand dunes, with blurry see-through blobs around the mat and trays. It looks like a stretched procedural texture with shadow or transparency glitches, not real wood. Images a and d also show a faint see-through band down the front of the desk under the arm, which looks like a rendering artifact.
> 
> Other things that look off:
> - **The people** are smooth, wooden-looking mannequins with simple faces. They don't move and don't interact at all.
> - **The stamp** is too big. Its base is about as wide as the passport, and its long, thin handle looks more like a game item than a real rubber stamp.
> - **The robot's placement:** an industrial arm on a floor base wedged in front of the desk, where a seated inspector would be, isn't how a real booth would be set up.
> - **The date** says 1988, which doesn't fit the game (1982) and doesn't fit a present-day robot either.

**The level, from memory** (no video of the game was opened, because this assistant could not open web pages): the table "Kept, changed, left out" in [RULES.md](../RULES.md) has 21 lines of one working day. 11 are kept, 4 changed, and 6 missing: 13 of 21, or **62%**.

**The ten questions.** Question 2 compares the task with one whole round: one working day, from the first entrant to the bill for rent and food.

| | Question | Answer | What shows it |
|---|---|---|---|
| 1 | Would a player recognize it? | yes | the new assistant named the game and its early days from the pictures |
| 2 | Is it complete? | yes | `win-0.mp4` shows the day from the first entrant to the bill at its end. Entrants and papers are fewer than in the later days of the game |
| 3 | Is everything there that matters? | yes | 62% of the list, with the two stamps, the citations, the clock, and the costs of the day |
| 4 | Does the robot do the real work? | yes | it pulls out the bar, moves the papers, presses the stamps, and gives the passports back, `win-0.mp4` |
| 5 | Does it count like the game? | yes | 5 credits for each entrant in `win-0.mp4`, and citations in `lose-0.mp4` from 166 s of the trial on. The end at the third citation is our own |
| 6 | Are the materials real? | no | every large surface has a texture, but the wood of the desk looks like waves of sand, as the new assistant said at once. It takes a better wood |
| 7 | Is the light real? | no | the shadows on the desk are faint blots, and the walls are flat. It takes lamps with soft shadows |
| 8 | Are the shapes real? | no | the people look like mannequins, the stamps are large for the small passport, and the base of the robot is a box |
| 9 | Is the place finished? | yes | walls, desk, lamp, shelf, cabinet, and behind the window a road with a fence, a barrier, and a wall |
| 10 | Does the model see the same? | yes | `robot_head` in `agent/tools.py` uses the same renderer and textures, and shows the passport under the hand, `robot-head-camera.png` |

Level 5 of 5, pictures 2 of 5. No yes yet: 6, 7, and 8.

## 7. A person has looked at it

Not checked. It waits for Henry Shen, who has to watch the seven videos and look at the pictures of this version. Henry Shen has seen the version of 2 January 2027, and nobody has watched this one.

## Remarks

- The day has six entrants for every inspector, fast or slow. In the game the clock decides how many come.
- Every seed has three expired passports and one or two of the banned country, so the kind of decision is the same on every seed.
- The passport lies in the inbound tray 1 s after the last one has gone back, which is about when its entrant arrives at the window.
- The head camera sees the desk and the work of the hand, and the heads of the entrants are above its picture.
- MuJoCo lets things sleep that do not move, and lists no contacts for them. So the contact pairs in the recordings are those of things in motion, and a stamp at rest is not in them.
