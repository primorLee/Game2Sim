# Assets

| File or folder | Description | Source | License |
|---|---|---|---|
| env/scene.py, env/finishes.py, env/variation.py | Original robot and book geometry, bench, markings and procedural textures | Generated here from MJCF primitives and arrays | Apache-2.0 |
| media | Four silent videos with simulated views and overlaid measurements | Recorded states and render.py, seeds 0, 200 and 302 | Apache-2.0 |
| corner.py and media/*.jpg | Window, lamp, shelving, plant and binding details for the scene review | Original procedural MJCF and Pillow default lettering. Three seed-0 MuJoCo renders | Apache-2.0 |
| evidence | Versioned archive of 16 full trials and checksums | Simulation in this task | Apache-2.0 |
| results | Trials, events, layouts and derived measurements | Official runner and audit scripts | Apache-2.0 |
| recordings | Local state logs ignored by Git | Regenerate with README commands | Apache-2.0 |

No assets of the game or third-party models, audio, fonts or textures are distributed. References in NOTES.md and RULES.md supply specifications and rule descriptions only. The encoder uses local fonts and FFmpeg. No extra downloads are required beyond the Python dependencies for the main runs. The fixed archive is included in evidence/.
