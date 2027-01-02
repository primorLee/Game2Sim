# Greenhouse inspection · seed 6

[Issue #60](https://github.com/primorLee/Game2Sim/issues/60) requested an inspection of the suspended fruit, light and surfaces. The aisle, bench, hand and approach camera come from the same recorded two-sided lift on seed 6. The greenhouse overview, reset camera and vine detail show the start.

![Arm over the third bed](media/preview/aisle.jpg)

## Inspect the changes

- [Vine close-up](media/preview/vine.jpg) and [first grasp](media/preview/gripper.jpg). A curved stem runs from the plant to the calyx. The fruit centre starts 114 mm above the soil. The five fruits have independent breakable point constraints. The fruit-bearing truss and leafy shoot have separate spring hinges. Ellipsoids approximate leaf contact. A leaf moves with its shoot and keeps its shape. The four passive side pieces on each fruit move under pressure while the textured skin follows the centre. Cutting and bruising are outside the model.
- [Bench](media/preview/bench.jpg) and [whole aisle](media/preview/greenhouse.jpg). Scanned soil, timber and concrete, textured leaves, clay pots, drip pipes, fasteners, tray supports, drainage and a distant panorama through the glazing. See [asset credits](ASSETS.md).
- [Start](media/preview/start.jpg) and [approach](media/preview/approach.jpg) use the camera mounted on the trolley. The larger stills use a 4096-pixel shadow map, 4× multisampling and four lighting samples at a fixed pose. The unmodified 640×360 RGB policy input below uses four light samples. The same geometry and renderer serve both views.

![Raw policy observation](media/preview/robot.png)

The original [overview](media/greenhouse.jpg) and [starting camera](media/start.png) URLs now mirror the two reset images in media/preview. The separate [robot view](media/robot.png) shows the first lift. Running preview.py refreshes both copies.

## Reproduce

From this task directory with Python 3.12, Git and OpenGL available, run

```bash
python -m pip install -r env/requirements.txt
python fetch_panda.py
python preview.py --width 1280 --samples 4
python -m unittest tests.test_vine tests.test_camera tests.test_detect tests.test_rules
```

For a faster check, use `python preview.py --width 960 --samples 4`. The stem tests evaluate the constraint reaction at reset under known loads with forward dynamics. They never execute a policy or advance the simulation clock.

The stills read [the winning archive](dataset/win-6.npz). The film renderer checks the joint layout before applying recorded poses. The pull request remains a draft pending scene review.
