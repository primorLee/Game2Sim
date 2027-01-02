"""The robot: what it is made of, how strong it is, and how its hand takes the handle of a dish."""

import math
import unittest
from importlib.util import find_spec

OFF = ("order patience", "food patience", "delivery patience")
PALM, PADS = "base", ("left_pad", "right_pad")
LIMITS = {**{name: 150 for name in ("shoulder_pan", "shoulder_lift", "elbow")}, **{f"wrist_{i}": 28 for i in (1, 2, 3)}, "fingers_actuator": 10}  # N m
CLOSING_M_S, PRESS_N = 0.15, (20, 235)  # of both fingers together, and the force of each, from the manual of the gripper


@unittest.skipUnless(find_spec("mujoco"), "needs mujoco")
class Robot(unittest.TestCase):
    def world(self, seed=0):
        from env.world import World

        return World(seed, OFF, record=False)

    def published(self):
        """The parts of the published models: the model, the number of the part, its name here, and whether we put it in another place."""
        import mujoco

        from env.arm import ARM, BASE

        arm, base = (mujoco.MjModel.from_xml_path(str(path)) for path in (ARM, BASE))
        parts = [(arm, i, "arm_base" if i == 1 else arm.body(i).name, i == 1) for i in range(1, arm.nbody)]
        return parts + [(base, i, base.body(i).name, i == base.body("base").id) for i in range(1, base.nbody) if i == 1 or i >= base.body("base").id]

    def test_it_is_made_of_the_published_models(self):
        """Every part is as published, but for the changes that this folder names."""
        import numpy as np

        world, parts = self.world(), self.published()
        ours = world.m
        self.assertEqual(len(parts), len(world._mine))
        for theirs, i, name, moved in parts:
            body = ours.body(name)
            for field in ("mass", "inertia", "ipos", *(() if moved else ("pos", "quat"))):
                np.testing.assert_allclose(getattr(body, field), getattr(theirs.body(i), field), atol=1e-9, err_msg=f"{name} {field}")
            shapes = [[g for g in range(m.ngeom) if m.geom_bodyid[g] == at and m.geom_contype[g]] for m, at in ((ours, body.id), (theirs, i))]
            self.assertEqual(*map(len, shapes), name)
            for field in ("type", "size", "friction", "priority", "solref", "solimp", "pos", "quat"):
                np.testing.assert_allclose(getattr(ours, f"geom_{field}")[shapes[0]], getattr(theirs, f"geom_{field}")[shapes[1]], atol=1e-9, err_msg=f"{name} {field}")
            for k in range(theirs.body_jntnum[i]):
                joint = theirs.joint(theirs.body_jntadr[i] + k)
                for field in ("range", "limited", "axis", "stiffness", "damping", "armature", "frictionloss"):
                    np.testing.assert_array_equal(getattr(ours.joint(joint.name), field), getattr(joint, field), f"{joint.name} {field}")

    def test_its_motors_are_as_strong_as_we_say(self):
        from env.robot import FORCE

        world, pushed = self.world(), []
        most = {world.m.actuator(i).name: world.m.actuator_forcerange[i].tolist() for i in range(3, world.m.nu)}
        self.assertEqual(most, {name: [-limit, limit] for name, limit in LIMITS.items()})
        world.robot.after_tick = lambda: pushed.append(math.hypot(*world.d.ctrl[:2]))
        self.assertTrue(world.robot.drive(0.3, 0.5))
        self.assertLess(max(pushed), FORCE + 1e-6)

    def test_the_hand_goes_where_it_is_sent(self):
        import numpy as np

        from env.robot import downward

        for yaw in (0.0, math.pi / 2, math.pi):
            world = self.world()
            self.assertTrue(world.robot.drive(0, 0, yaw))
            self.assertTrue(world.robot.move_hand([world.robot.local(0.5, 1.0)], downward(yaw, 30), 1.5))
            world.wait(1.0)
            site, want = world.d.site("pinch_site"), (0.5 * math.cos(yaw), 0.5 * math.sin(yaw))
            np.testing.assert_allclose(site.xpos, (*want, 1.0), atol=0.012)
            np.testing.assert_allclose(site.xmat.reshape(3, 3)[:, 2], (*want, -math.cos(math.radians(30))), atol=0.03)  # where the fingers point

    def test_it_does_not_move_when_a_point_is_out_of_reach(self):
        from env.robot import downward

        world = self.world()
        self.assertFalse(world.robot.move_hand([world.robot.local(3.0, 0.9)], downward(0, 30), 1.0))
        self.assertEqual(world.d.time, 0)

    def plated(self):
        """A kitchen with a steak in a dish, and the name of this dish."""
        world = self.world()
        world.plate(0)
        return world, world.plated[0], f"dish{world.plated[0]}"

    def pressing(self, world, name):
        """The force of each part of the robot on a thing."""
        import mujoco
        import numpy as np

        found, thing = {}, world.m.body(name).id
        for i, contact in enumerate(world.d.contact):
            bodies = world.m.geom_bodyid[contact.geom].tolist()
            if thing in bodies:
                other = bodies[1 - bodies.index(thing)]
                if other in world._mine:
                    force = np.zeros(6)
                    mujoco.mj_contactForce(world.m, world.d, i, force)
                    part = world.m.body(other).name
                    found[part] = found.get(part, 0) + force[0]
        return found

    def threw(self, world):
        return [event for event in world.game.events if event["event"] == "thrown"]

    def test_the_hand_takes_a_dish_at_the_first_try_and_holds_it_level(self):
        world, dish, name = self.plated()
        after, grab, rest = world.robot.after_tick, world._grab, world.place(name)[2]
        touched, tries, leaning = set(), [], []

        def tick():
            after()
            touched.update(self.pressing(world, name))
            if world.place(name)[2] > rest + 0.05:
                leaning.append(math.degrees(math.acos(min(1.0, world.d.xmat[world._body[name]][8]))))

        world.robot.after_tick = tick
        world._grab = lambda *given: (tries.append(given), grab(*given))
        world._lift(dish)
        self.assertEqual(len(tries), 1)
        self.assertTrue(set(PADS) <= touched, touched)
        self.assertNotIn(PALM, touched)  # it would push the dish away while the fingers close
        self.assertLess(max(leaning), 8)
        self.assertEqual(self.threw(world), [])

    def test_the_fingers_hold_a_dish_as_hard_as_the_real_ones_can(self):
        world, dish, name = self.plated()
        world._lift(dish)
        world.wait(0.5)
        force = self.pressing(world, name)
        for pad in PADS:
            self.assertTrue(PRESS_N[0] <= force.get(pad, 0) <= PRESS_N[1], force)

    def test_the_fingers_close_no_faster_than_the_real_ones(self):
        world, wide = self.world(), []
        world.robot.after_tick = lambda: wide.append(math.dist(*(world.d.body(pad).xpos for pad in PADS)))
        world.robot.grip = 255.0
        world.wait(2.0)
        self.assertGreater(wide[0] - wide[-1], 0.06)  # they did close
        self.assertLess(max((a - b) / 0.1 for a, b in zip(wide, wide[10:])), 1.15 * CLOSING_M_S)

    def test_a_dish_that_hangs_too_low_is_set_down_before_the_hand_opens(self):
        world, dish, name = self.plated()
        place, grab, rest, lies = world.place, world._grab, world.place(name)[2], []

        def tries(*given):
            grab(*given)
            if not lies:
                lies.append(True)  # the next look, right after the first lift, says that the dish hangs too low

        def low(asked):
            at = place(asked)
            if asked == name and lies == [True]:
                lies[0], at[2] = False, 0.0
            return at

        world.place, world._grab = low, tries
        world._lift(dish)
        self.assertEqual(lies, [False])  # the failed try did happen
        self.assertEqual(self.threw(world), [])
        self.assertGreater(place(name)[2], rest + 0.05)


if __name__ == "__main__":
    unittest.main()
