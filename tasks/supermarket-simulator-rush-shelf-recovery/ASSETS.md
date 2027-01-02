# Asset provenance

| File or folder | Origin and changes | License | Retrieval |
|---|---|---|---|
| downloads/stretch3 | Manufacturer-provided Hello Robot Stretch 3 published model and meshes, camera transforms, native joint/collision geometry, transmissions and contact exclusions; planar base and force-limited controller integration in env/stretch.py. | Apache-2.0 | [Pinned Menagerie directory](https://github.com/google-deepmind/mujoco_menagerie/tree/75baad4273c9baa79bbafd158a96098831a96b3a/hello_robot_stretch_3); `python -m env.fetch_stretch` from task directory. |
| env/scene.py, env/graphics.py | Original procedural grocery scene: racks, 95 g carton labels, generated tile/paint/laminate/powder-coat/rubber textures, signs, checkout and bracketed lights. These are not scanned or sourced commercial materials. | Apache-2.0 | Included |
| env/requirements.txt | Pinned free simulator and dependencies. | Apache-2.0, BSD-3-Clause, HPND, respectively | Install using pip |
| Native evidence | Actual camera pictures, videos and solver-state recordings. | Apache-2.0 | Fixed final release linked below |
| env/render.py, render_review.py | Original HUD and native scene rendering, no commercial game assets. | Apache-2.0 | Included |


## Current exact media and provenance
Original procedural shop scene, all task-authored materials and actual native simulation outputs are Apache-2.0; robot models fetched separately under their original documented licenses. The [fixed current release](https://github.com/2018cx/Game2Sim/releases/tag/game2sim-market-three-robot-full-day-20270102) includes [16 full native winning recordings](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-full-day-20270102/market-day-stretch-53309586623-recordings.tar), [native full-level media](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-full-day-20270102/market-full-day-01-Stretch-reference-win.mp4), and the original native camera/frame SHA proof [for selected pictures](https://github.com/2018cx/Game2Sim/releases/download/game2sim-market-three-robot-full-day-20270102/market-full-day-stretch-selected-native-stills-proof.json). Previous historical checkout-only revisions remain available in their old release tags but do not qualify current results.
