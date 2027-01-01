# Greenhouse inspection · seed 6

[Issue #60](https://github.com/primorLee/Game2Sim/issues/60) requested a scene check before any new trials. These are static MuJoCo renders. The middle station and approach poses are positioned with forward kinematics. They show framing and clearance only. No harvest, success rate or timing result is inferred from them.

![Panda over the third bed](media/preview/aisle.jpg)

## Inspect the changes

- [Vine close-up](media/preview/vine.jpg) and [open gripper](media/preview/gripper.jpg). A curved stem runs from the plant to the calyx. The fruit centre starts 114 mm above the soil. The five fruits have independent breakable point constraints. Branches and foliage are visual geometry. They do not simulate bending or cutting.
- [Bench](media/preview/bench.jpg) and [whole aisle](media/preview/greenhouse.jpg). Scanned soil, timber and concrete, textured leaves, clay pots, drip pipes, fasteners, tray supports, drainage and a distant panorama through the glazing. See [asset credits](ASSETS.md).
- [Start](media/preview/start.jpg) and [approach](media/preview/approach.jpg) use the camera mounted on the trolley. The larger stills use a 4096-pixel shadow map, 4× multisampling and 16 lighting samples at a fixed pose. The unmodified 640×360 RGB policy input below uses four light samples. The same geometry and renderer serve both views.

![Raw policy observation](media/preview/robot.png)

## Reproduce

From this task directory with Python 3.12, Git and OpenGL available, run

```bash
python -m pip install -r env/requirements.txt
python fetch_panda.py
python preview.py
python -m unittest tests.test_vine tests.test_camera tests.test_detect tests.test_rules
```

For a faster check, use `python preview.py --width 960 --samples 4`. The stem tests evaluate the constraint reaction at reset under known loads with forward dynamics. They never execute a policy or advance the simulation clock.

After the scene review, validate the full pick, release and storage dynamics, check visit timing again, rerun the matched trials and replace the old evidence. The preview renderer rejects recordings from the old fruit height.
