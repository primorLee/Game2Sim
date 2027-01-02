# 4. The things are real — no

The changing parts of the controller and the six ore bodies have physical contact. The room, machine shells, two visible leads and the fronts of the drawers lack colliders. The inventory markers have no independent mass. A revision that makes the surroundings physical would need new trials to check for collisions along the same approaches.

## Reproduce the measurements

Use the standalone USD environment described in the README. Extract the recordings and fetch the assets for each arm. From each task directory run

```sh
python ../satisfactory-iron-plates/results/self-check/inspect_shapes.py recordings/standard-win-normal-0.json.gz > shapes.csv
```

Each CSV row describes one geometry primitive at reset, including hidden shapes and instances. Visibility means eligible for rendering, regardless of occlusion. Joint limits are in metres or degrees. Blank fields mean inapplicable or unavailable. The USD default mass of zero means automatic computation. This inspection reads the authored masses and materials before PhysX cooks the collision shapes. It cannot certify the solver's final mass or joint friction.

| Arm | Geometry primitives | Visible at reset | Collision shapes | Fixed collision shapes | Feed / power travel (mm) |
|---|---:|---:|---:|---:|---:|
| Panda | 143 | 79 | 36 | 14 | 51.94 / 50.33 |
| UR5e | 142 | 79 | 36 | 14 | 51.94 / 50.39 |
| UR10e | 142 | 79 | 36 | 14 | 51.92 / 50.37 |

Each row uses one loaded stage and all 1,780 saved states of that arm's seed 0 win. Both buttons compressed 12 mm on each arm. Every raised ore sample more than 60 mm horizontally from the hole and above 50 mm had both finger contacts. Every ore displacement greater than 50 mm between consecutive samples was downward at the chute, within 75 mm of its axis. All six pieces finished inside the bin by height, with centres between 359 and 401 mm below the bench. The 20 Hz samples cannot exclude short penetrations between frames.

## Inventory and six checks

The whole, detail, work and wrist pictures identify the equipment. The loaded stage adds hidden shapes and indicators. Each row groups parts with a common function. “Touch” means the contact geometry covers the part. “Shape” compares that geometry with the visible form. “Weight” gives the authored mass per moving body. No reference hardware was weighed. “Soft” compares the response to compression. “Forces” asks whether physical motion follows forces. “Travel” checks joint motion. Paths and line numbers refer to the Panda `env/` unless marked UR.

| Part | Touch | Shape | Weight | Soft | Forces | Travel | Source |
|---|---|---|---|---|---|---|---|
| Arm and base, one per scene | Yes | Link meshes, fit unverified | Asset, unverified | Rigid | Bounded drives with gravity compensation | Driven joints | stage.py 73–101, 217–232 and UR 77–129, 246–261 |
| One hand and two fingers | Yes | Convex finger hulls, fit unverified | Automatic | Pads treated as rigid | Drives limited to 32 N per finger | 40 mm per finger | stage.py 80–99 |
| UR wrist adapter | Yes | Same cylinder | Part of wrist | Rigid | Fixed to wrist | Fixed | UR stage.py 100–111 |
| Six rocks | Yes | Grip planes agree | 94 g, unverified | Rigid | Yes | Free | stage.py 167–184 |
| Two guide bases | Yes | Boxes, 12 mm thick | Fixed | Rigid liners | Fixed | Fixed | gates.py 64–86 |
| Feed grip and lip | Partial | Two boxes omit lower stem | 140 g, unverified | Rigid grip | Passive damper | Yes | gates.py 88–114 |
| Power paddle | Partial | Box omits lower stem | 140 g, unverified | Rigid | Passive damper | Yes | gates.py 88–114 |
| Two start caps | Yes | Cylinder matches top, fills underside | 45 g, unverified | Rigid seals | Springs | Yes | switches.py 42–76, stage.py 147–166 |
| Two button guides | No separate contact | Covered in part by cap | Fixed | Rigid seals | Fixed | Fixed | switches.py 28–40 |
| Steel worktop | Yes | Four slabs leave 130 mm square hole | Fixed | Rigid | Fixed | Fixed | workshop.py 116–131, stage.py 126–139 |
| Chute, rim and bin | Yes | Four walls and hidden bottom | Fixed | Rigid | Fixed | Fixed | workshop.py 147–172, stage.py 140–143 |
| Console and indicator lights | Partial | 24 mm box omits raised trim | Fixed | Rigid | Fixed | Fixed | panel.py 193–242, stage.py 144 |
| Two leads and sleeves | No | Visual only | Fixed | No flex | Fixed | No flex | panel.py 206–215 |
| Two trays | Partial | Boxes fill recesses and omit rear labels | Fixed | Rigid liners | Fixed | Fixed | panel.py 163–181, stage.py 145–146 |
| Six ingot and four plate indicators | No | Display only | None | Rigid displays | Visibility changes | No joint | panel.py 182–191, 245–259 |
| Four legs and frame | No | Visual only | Fixed | Rigid | Fixed | Fixed | workshop.py 173–184 |
| Cabinet, three drawers and pulls | No | Visual only | Fixed | Rigid | Fixed | No slide | workshop.py 185–195 |
| Floor tiles and markings | No | Visual only | Fixed | Rigid | Fixed | Fixed | workshop.py 196–215 |
| Walls and six window panels | No | Visual only | Fixed | Rigid | Fixed | Fixed | workshop.py 216–226 |
| Seven pipe runs, clamps and sign | No | Visual only | Fixed | Rigid | Fixed | Fixed | workshop.py 227–242 |
| Two machine bases | No | Visual only | Fixed | Rigid | Fixed | Fixed | workshop.py 244–255 |
| Furnace and two flues | No | Visual only | Fixed | Rigid | Fixed | Fixed | workshop.py 256–277 |
| Press frame, rods and platen | No | Visual only | Fixed | Rigid | Fixed | No stroke | workshop.py 278–296 |
| Overhead and window lights | No | Visual only | Fixed | Rigid | Fixed | Fixed | workshop.py 225, 313–338 |

The script compares the extreme vertices of each visual rock and its contact hull along 518 directions. The largest sampled difference was 0.294 mm or less. Both local gripping planes agreed along the closing axis for every piece. This tests outer dimensions and cannot detect filled concavities. Hull volumes of 64.0–69.2 cm³ imply about 1.36–1.47 g/cm³ at 94 g. The task uses a lightweight specimen. Its density has no measured reference.

## Motion writes

The stage sets poses at reset and mounts the UR hand with a fixed joint. During a step, `robot.py:109–159` writes drive targets and reads PhysX contacts. `skills.py:10–70` requests motion through that controller. The two sliders have zero stiffness and 16 N·s/m damping. The start springs use 520 N/m and 8 N·s/m. No policy attaches an ore body. `capture.py:55–60` and `movie.py:172–195` restore measured poses on a separate stage with dynamics disabled. `panel.py:245–259` changes indicator visibility to reflect counts. The displayed ingots and plates are generated from inventory state. No belt, heat transfer or press motion connects the machines physically.
