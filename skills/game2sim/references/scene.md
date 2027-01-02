# Step 4: The scene

Build the scene twice. First from plain boxes, until the three checks pass. Then make it look real, without moving anything that can be touched.

## The layout

- **Follow the level of the game.** Take the list from step 1. Every area is there, connected as in the game, with the same obstacles on the way. Choose the sizes anew, so that the robot fits. If the level is always the same in the game, keep its structure for every seed, and let the seed change where things lie and which jobs come.
- **Build it from code.** Every random choice comes from the seed, so the same seed gives the same scene on every machine.
- **Give the generator a small place to work in**, such as a grid of rooms with doorways, a shelf with slots, or a street with lots. Let it fail with a clear message when a layout does not fit, and try the next random draw.
- **Place an object only where the robot can get it.** For each spot, look for a free place to stand from which the whole reach works, with the height of the object included.
- **Check many scenes by program**, at the smallest and at the largest setting: every object can be reached, every passage is wide enough, nothing overlaps, and there is a way back from every place. Write these checks into `describe(seed)` in `env/trial.py`, and run `scripts/scan_layouts.py`, see [scaling.md](scaling.md). Do this again whenever the generator changes, and compare a few old seeds with their old scenes.
- **Leave room for the arm.** A drawn-in arm still sticks out in front of the base. Doorways, aisles, and the space in front of a table have to fit the robot with its load.

If a level needs one fixed layout, plan many and choose by measurement. See [scaling.md](scaling.md).

## What is seen and what is touched

Everything that can be seen [is modelled](objects.md), and only the sky and the far view are left out. Give every object two shapes: one for the cameras and one for contact. You can then change the look as often as you like, and the trials give the same numbers. The checker cannot tell a new look from new physics, because it counts every file in `env/` as code. So finish the look first, and then play all trials once more with `--again`.

- Build the contact shape from the same parts that are drawn. A table that is one solid block is an invisible wall for a policy that sees only pictures.
- Keep the two close. Aim for 3 mm where fingers hold, and about 1 cm on other things that move. Furniture may differ by a few centimeters.
- Test it with rays: send about a thousand random rays at each object and count those that hit the contact shape well before the visible one. This finds gaps that look open and are not.
- Make the contact shape of the outer walls much thicker than the visible one, on the side nobody sees. Simulators push an object out of a thin wall by the shortest way, and that can be outside.
- Decide what happens to an object that leaves the scene.

## Objects made for the hand

- One part of each object fits the hand: narrower than the opening of the gripper, with two upright and parallel sides, near the center of mass.
- Leave room for the whole hand and wrist, not only for the fingers.
- Set the mass yourself. Take it from the real thing, and keep it within the payload.
- Let a script lift, carry, turn, and put back every object, and look at it after the release. Things that tip over or roll away need a flat foot.
- Put the objects down at the start with no gap and no overlap, let the scene stand for a few seconds, and check that nothing has moved.

## The renderer

The renderer is the program that draws the pictures. **Use one renderer for everything:** what the model sees, the pictures in your proposal, and the videos. Take one that draws live, while the trial runs, like the renderer of your simulator.

- **We recommend Isaac Sim.** Its light and materials look real. It needs an NVIDIA RTX graphics card.
- **The renderer of MuJoCo is fine too,** if the scene has real textures and light. Since version 4.0, MuJoCo also installs [Filament](https://mujoco.readthedocs.io/en/latest/python.html#filament-rendering), which draws more realistic light and materials. If the scene still looks artificial after one round of changes, move it to Isaac Sim.
- **Do not render the scene again in Blender.** Such a render can hardly serve as an environment for training embodied AI. Blender takes so long for each picture that a model cannot play the level, and the video would show something that the model never sees. You can still make 3D models in Blender.

## The look

Finish one spot first: one table, one corner, one machine. Look at it through the robot's own cameras, show it, and wait for a yes. Then do the rest in the same way.

If you have a video of the level, draw the spot from the same view as a picture of the video, and put both next to each other. Write down the three things that differ most, change them, and compare again.

When a picture looks artificial, look for the reason in this order.

1. **Light.** Turn the ambient light off. Keep only lights that have a visible source: lamps, windows, screens, fire.
2. **Material.** Use scanned surfaces with their own roughness. A single flat color looks like plastic.
3. **Shape.** Real things have thickness and soft edges. Sheet metal is 1 to 3 mm thick, boards 18 to 30 mm, and the edges are rounded.
4. **Wear and mess.** Dust, scratches, crooked books, and things left lying around.

A scene that must be dark still needs enough light for the cameras. Check with the picture that the policy gets.

## Assets

- Make them in code, or take them from sources that allow sharing. [Poly Haven](https://polyhaven.com/license) and [ambientCG](https://docs.ambientcg.com/license/) give their files away under CC0.
- Write each one into `ASSETS.md` on the day you add it, with source, author, and license.
- Take no files from the game: no models, textures, sounds, maps, or text. Follow the structure of the level, and make everything that is seen yourself. Leave out its characters, its logos, and its artwork. A kitchen with the same stations in the same order is fine, and a copy of the painted sign above its door is not.
- Keep single files below 10 MB in the repository. Larger ones go into a public dataset, as the [contribution guide](https://github.com/primorLee/Game2Sim/blob/main/CONTRIBUTING.md#large-files) shows. List them in `ASSETS.md` with a command that downloads a fixed version into `downloads/` in the task folder. The Game2Sim repository ignores this folder. In another project, name it in a `.gitignore`. The checker then counts neither the size nor the contents of these files.

## Done when

- [ ] The same seed gives the same start, and different seeds give different starts.
- [ ] A program has checked many layouts for reach, passages, overlap, and dead ends.
- [ ] Nothing moves in the first seconds.
- [ ] The robot can drive to every place it needs without touching a wall.
- [ ] `ASSETS.md` lists everything that the code in the folder does not build.
- [ ] For the finished look: one spot was shown and approved before the rest was made, `--replay` gave the old numbers on a few seeds, and then all trials were played once more with `--again`.
