"""The kitchen itself. The check on GitHub has no simulator, so these tests skip themselves there."""

import math
import unittest
from importlib.util import find_spec

SIMULATOR = "mujoco"
OFF = ("order patience", "food patience", "delivery patience")


@unittest.skipUnless(find_spec(SIMULATOR), f"needs {SIMULATOR}")
class Kitchen(unittest.TestCase):
    def world(self, seed=0, off=OFF):
        from env.world import World  # imported here, so that this file loads without the simulator

        return World(seed, off, record=False)

    def names(self, world, *events):
        return [event["event"] for event in world.game.events if event["event"] in events]

    def test_the_same_seed_gives_the_same_start(self):
        self.assertEqual(str(self.world().start()), str(self.world().start()))
        self.assertNotEqual(str(self.world().start()), str(self.world(1).start()))

    def test_the_look_touches_nothing_and_weighs_nothing(self):
        import numpy as np
        from env.level import make
        from env.scene import build

        seen, plain = build(make(3)), build(make(3), plain=True)
        self.assertGreater(seen.ngeom, plain.ngeom)
        for name in ("body_mass", "body_inertia", "body_ipos", "body_iquat", "qpos0", "dof_damping"):
            np.testing.assert_array_equal(getattr(seen, name), getattr(plain, name), name)

        def touching(model):
            able = np.flatnonzero(model.geom_contype | model.geom_conaffinity)
            return [(model.geom(i).name, model.geom_bodyid[i], *model.geom_size[i], *model.geom_pos[i], *model.geom_friction[i]) for i in able]

        self.assertEqual(touching(seen), touching(plain))

    def test_no_plain_shape_is_left_in_the_picture(self):
        from env.level import make
        from env.scene import build

        model = build(make(3))
        robot = model.body("base_link").id
        left = [model.geom(i).name for i in range(model.ngeom) if model.body_rootid[model.geom_bodyid[i]] != robot
                and (model.geom_contype[i] or model.geom_conaffinity[i]) and model.geom_group[i] < 3]
        self.assertEqual(left, ["floor"])

    def test_what_is_touched_is_drawn_at_the_same_place(self):
        """Random rays. Behind nearly every touched point a drawn one is close, so nothing solid is invisible, and behind nearly every drawn
        point a touched one is, so the robot does not pass through what it sees."""
        import mujoco
        import numpy as np
        from env.level import make
        from env.scene import build

        model = build(make(3))
        data, draw = mujoco.MjData(model), np.random.default_rng(0)
        data.qpos[0] = -50  # the robot is out of the way
        mujoco.mj_forward(model, data)

        def first(group, start, way):
            hit, groups = np.array([-1], np.int32), np.zeros(6, np.uint8)
            groups[group] = 1
            return mujoco.mj_ray(model, data, start, way, groups, 1, -1, hit, None), hit[0]

        def called(group, prefixes):
            for i in range(model.ngeom):
                mesh = model.mesh(model.geom_dataid[i]).name if model.geom_type[i] == mujoco.mjtGeom.mjGEOM_MESH else ""
                if model.geom_group[i] == group and (model.geom(i).name or mesh).startswith(prefixes):
                    yield i

        TOUCHED, DRAWN = 3, 2
        kinds = {  # the touched shapes, the drawn ones, how near in m, and for which share of the rays, each way
            "steak": ("steak", ("look_steak",), 0.01, 0.8, 0.95), "dish": (("dish", "rim"), ("look_dish",), 0.01, 0.9, 0.95), "handle": ("handle", ("look_handle",), 0.01, 0.9, 0.95),
            "hob": ("hob", ("look_griddles",), 0.01, 0.9, 0.95), "button": ("button", ("look_button",), 0.01, 0.9, 0.95), "counter": ("counter", ("look_worktop", "look_cabinets"), 0.04, 0.9, 0.95),
            "sink": ("sink", ("look_sink",), 0.012, 0.9, 0.9), "tap": ("tap", ("look_tap",), 0.015, 0.9, 0.8), "brush": ("brush", ("look_brush",), 0.01, 0.9, 0.95), "bristles": ("bristles", ("look_bristles",), 0.012, 0.8, 0.95),
            "table": ("table", ("look_cloth",), 0.04, 0.9, 0.95), "guest": ("guest", ("look_wool", "look_skin", "look_legs", "look_chair"), 0.04, 0.95, 0.95),
        }
        for kind, (touched, drawn, near, *shares) in kinds.items():
            aims = list(called(TOUCHED, touched))
            for front, back, mine, share in ((TOUCHED, DRAWN, aims, shares[0]), (DRAWN, TOUCHED, list(called(DRAWN, drawn)), shares[1])):
                gaps = []
                while len(gaps) < 400:
                    i, way = draw.choice(aims), draw.normal(size=3)
                    way /= np.linalg.norm(way)
                    way[2] = -abs(way[2])  # from above, as the cameras and the hand come
                    turn, half = data.geom_xmat[i].reshape(3, 3), model.geom_aabb[i, 3:]
                    start = data.geom_xpos[i] + turn @ (draw.uniform(-1, 1, 3) * half) - 0.6 * way
                    if (abs(turn.T @ (start - data.geom_xpos[i])) < half).all():
                        continue  # it would start inside
                    far, hit = first(front, start, way)
                    if hit in mine:
                        other, _ = first(back, start, way)
                        gaps.append(other - far if other >= 0 else np.inf)
                self.assertGreater(np.mean(np.array(gaps) < near), share, f"{kind}, {'touched' if front == TOUCHED else 'drawn'} first")

    def test_the_room_has_walls_on_all_sides(self):
        """Without one of them the camera of the robot looks past the end of the kitchen into the dark."""
        import mujoco
        import numpy as np
        from env.level import make
        from env.scene import build

        model = build(make(3))
        data, drawn = mujoco.MjData(model), np.array([0, 0, 1, 0, 0, 0], np.uint8)
        data.qpos[0] = -50  # the robot is out of the way
        mujoco.mj_forward(model, data)
        for k in range(72):
            turn, hit = math.pi * k / 36, np.array([-1], np.int32)
            far = mujoco.mj_ray(model, data, np.array([0.0, 0.0, 2.0]), np.array([math.cos(turn), math.sin(turn), 0.0]), drawn, 1, -1, hit, None)
            self.assertTrue(0 < far < 4, f"nothing is drawn at {5 * k} degrees")

    def test_nothing_happens_by_itself(self):
        for seed in (0, 1):
            world = self.world(seed)
            before = {name: world.place(name) for name in world.things}
            world.wait(60)
            for name, place in before.items():
                self.assertLess(abs(world.place(name) - place).max(), 0.002, name)
            self.assertEqual({event["event"] for event in world.game.events}, {"ready to order"})

    def test_an_order_is_taken_by_pressing_the_button(self):
        world = self.world()
        world.wait(11)
        world.take_order(1)
        self.assertEqual([world.seen(table)["phase"] for table in (0, 1)], ["order", "food"])
        self.assertEqual(self.names(world, "order taken"), ["order taken"])

    def test_a_steak_goes_on_the_hob_and_into_a_dish_and_to_a_table(self):
        world = self.world(off=(*OFF, "right dish"))
        world.wait(11)
        world.take_order(0)
        world.cook(0)
        self.assertEqual(world.on_hob, [0])
        world.plate(0)
        self.assertEqual(world.on_hob, [])
        world.serve(0, 0)
        world.wait(1)
        self.assertEqual(self.names(world, "on hob", "off hob", "served", "thrown", "not taken"), ["on hob", "off hob", "served"])

    def test_the_dirty_dishes_are_washed_with_the_brush(self):
        world = self.world()
        before = world.place("dish2")
        self.assertEqual((world.dirty, world.clean_dish() in world.dirty), ([2, 3], False))
        for dish in (2, 3):
            world.wash(dish)
            self.assertNotIn(dish, world.dirty)
        self.assertEqual(self.names(world, "washed", "thrown"), ["washed"] * 2)
        self.assertLess(abs(world.place("dish2") - before).max(), 0.01)
        self.assertLess(math.dist(world.place("brush")[:2], world.level.brush), 0.02)
        began, ended = (next(event["t"] for event in world.game.events if event["event"] == name) for name in ("scrubbing", "washed"))
        self.assertAlmostEqual(ended - began, world.game.number["washing"], delta=0.1)

    def test_a_brush_that_rests_in_a_dish_cleans_nothing(self):
        import types

        from env.world import Stuck

        world = self.world()
        world._circles = types.MethodType(lambda self, at, *_: self.robot.wait(20), world)
        with self.assertRaises(Stuck):
            world.wash(2)
        self.assertEqual((world.dirty, self.names(world, "washed", "thrown")), ([2, 3], []))
        self.assertLess(math.dist(world.place("brush")[:2], world.level.brush), 0.02)  # it is back in its place, although the skill failed

    def test_a_dish_from_which_a_guest_has_eaten_takes_nothing_more(self):
        world = self.world(off=(*OFF, "right dish"))
        world.wait(11)
        world.take_order(0)
        world.plate(0)
        used = world.plated[0]
        world.serve(0, 0)
        world.wait(1)
        world.cook(0)  # takes the dish back to the counter, and the steak out of it
        self.assertTrue(world.empty(used) and world.place(f"dish{used}")[0] > 0)
        self.assertNotIn(world.clean_dish(), (used, None))

    def test_a_fist_that_pushes_the_brush_does_not_wash(self):
        import mujoco
        from env.scene import BRUSH_GRIP, FLOOR, TOP

        world, touched, held = self.world(), [], []
        at, brush = world.place("dish2"), world.m.joint(int(world.m.body("brush").jntadr[0])).qposadr[0]
        world.d.qpos[brush:brush + 3] = at[0], at[1], TOP + FLOOR
        mujoco.mj_forward(world.m, world.d)
        watch = world._watch_brush

        def look(holds):
            touched.append(bool(world._on_brush))
            held.append(holds)
            watch(holds)

        world._watch_brush = look
        world.robot.grip = 255.0
        world._face(at[:2])
        world._hand((at[0] - 0.09, at[1]), TOP + FLOOR + BRUSH_GRIP)
        world._lead([(at[0] + 0.04, at[1], TOP + FLOOR + BRUSH_GRIP)], 3.0)
        self.assertGreater(sum(touched), 30)
        self.assertEqual((sum(held), self.names(world, "scrubbing")), (0, []))

    def test_a_steak_goes_from_its_dish_back_on_the_hob(self):
        world = self.world()
        world.plate(0)
        dish = world.plated[0]
        world.cook(0)
        self.assertEqual((world.on_hob, world.plated), ([0], {}))
        world.plate(1)
        self.assertEqual(world.plated, {1: dish})  # the dish that became empty is the next one

    def test_a_dish_is_clean_only_once_its_steak_is_out(self):
        from env.world import Stuck

        world = self.world()
        world.plate(0)
        dish, world._grab = world.plated[0], lambda *_: None  # the hand takes nothing
        with self.assertRaises(Stuck):
            world.cook(0)
        self.assertEqual(world.plated, {0: dish})
        self.assertNotEqual(world.clean_dish(), dish)

    def test_a_plate_that_fails_uses_up_no_dish(self):
        from env.world import Stuck

        world = self.world()
        dish, world._grab = world.clean_dish(), lambda *_: None
        with self.assertRaises(Stuck):
            world.plate(0)
        self.assertEqual((world.plated, world.clean_dish()), ({}, dish))

    def test_a_dish_goes_only_to_a_guest_without_one(self):
        world = self.world(off=(*OFF, "right dish"))
        world.wait(11)
        world.take_order(0)
        world.plate(0)
        world.serve(0, 0)
        world.plate(1)
        for table in (0, 1, 0):  # the first guest of table 0 has a dish all the time
            world.serve(1, table)
        self.assertEqual(sorted(event["steak"] for event in world.game.events if event["event"] == "served"), [0, 1])
        for name in ("dish0", "dish1", "dish2", "dish3"):
            self.assertLess(abs(world.place(name)[2] - 0.75), 0.01, name)
        world.wash(world.dirty[0])
        world.plate(2)
        self.assertIsNone(world.free_seat(0, world.plated[2]))
        self.assertIsNotNone(world.free_seat(1, world.plated[2]))

    def test_the_recording_says_what_was_touched_and_what_the_motors_got(self):
        import tempfile
        from pathlib import Path
        from unittest import mock

        import numpy as np
        from env.world import World

        world = World(0)
        world.wait(1)
        world.cook(0)
        with tempfile.TemporaryDirectory() as folder, mock.patch("env.world.RECORDINGS", Path(folder)):
            world.save("cook")
            with np.load(Path(folder) / "cook.npz") as saved:
                kept = {name: saved[name] for name in saved}
        things, count = kept["things"].tolist(), len(kept["rows"])
        self.assertEqual(kept["rows"].shape, (count, len(kept["names"])))
        self.assertEqual(kept["control"].shape, (count, len(kept["motors"])))
        self.assertEqual(kept["touching"].shape, (count, len(things)))
        steak, height = things.index("steak0"), kept["rows"][:, kept["names"].tolist().index("steak0.2")]
        lifted = height > height[0] + 0.1
        self.assertTrue(lifted.any())
        self.assertTrue(kept["touching"][lifted, steak].all())
        self.assertFalse(kept["resting"][lifted, steak].any())
        self.assertFalse(kept["touching"][0].any())
        self.assertTrue(kept["resting"][0].all())
        self.assertFalse(np.delete(kept["touching"], steak, axis=1).any())

    def test_dropping_a_dish_from_a_height_is_a_throw(self):
        world = self.world(off=(*OFF, "right dish"))
        world.wait(11)
        world.take_order(0)
        world.plate(0)
        world._release = lambda: None  # the hand stays shut over the table
        world.serve(0, 0)
        self.assertEqual(self.names(world, "served", "thrown"), [])
        world.robot.grip = 0.0
        world.wait(2)
        self.assertIn("thrown", self.names(world, "served", "thrown"))
        self.assertNotIn("served", self.names(world, "served", "thrown"))


@unittest.skipUnless(find_spec(SIMULATOR), f"needs {SIMULATOR}")
class Watching(unittest.TestCase):
    """What the kitchen reports, with things put somewhere by the test. Only a test may do that."""

    TABLE, SEAT = -1.16, 0.25

    def setUp(self):
        from env.world import World

        self.world = World(0, (*OFF, "right dish"), record=False)
        self.world.wait(10.5)
        for table in (0, 1):
            self.world.game.happen("order taken", table=table)
        self.y = self.world.level.tables[0]

    def put(self, name, x, y, z, turned=(1, 0, 0, 0), speed=(0, 0, 0)):
        d, joint = self.world.d, self.world.m.joint(int(self.world.m.body(name).jntadr[0]))
        d.qpos[joint.qposadr[0]:joint.qposadr[0] + 7] = (x, y, z, *turned)
        d.qvel[joint.dofadr[0]:joint.dofadr[0] + 6] = (*speed, 0, 0, 0)

    def dish(self, *steaks, x=TABLE, z=0.75, **more):
        """Dish 0 on table 0, with steaks in a pile."""
        self.put("dish0", x, self.y + self.SEAT, z, **more)
        for k, steak in enumerate(steaks):
            self.put(f"steak{steak}", x, self.y + self.SEAT, z + 0.0255 + 0.0305 * k, **more)

    def told(self, *events, wait=1.5):
        if wait:
            self.world.wait(wait)
        return [event["event"] for event in self.world.game.events if event["event"] in events]

    def test_a_dish_with_one_steak_is_served(self):
        self.dish(0)
        self.assertEqual(self.told("served", "thrown"), ["served"])

    def test_a_pile_of_steaks_is_not(self):
        self.dish(0, 1)
        self.assertEqual(self.told("served"), [])

    def test_a_dish_beside_the_table_is_not(self):
        self.dish(0, x=-0.6, z=0.002)
        self.assertEqual(self.told("served"), [])

    def test_a_dish_on_something_is_not(self):
        self.put("dish1", self.TABLE, self.y + self.SEAT, 0.75)
        self.dish(0, z=0.785)
        self.assertEqual(self.told("served"), [])

    def test_a_dish_that_stands_on_a_steak_is_not_thrown(self):
        self.put("steak1", self.TABLE, self.y + self.SEAT, 0.7655)
        self.put("dish0", self.TABLE, self.y + self.SEAT, 0.781)
        self.assertEqual(self.told("served", "thrown"), [])

    def test_things_that_fall_together_do_not_hold_each_other_up(self):
        import mujoco

        for below, above, high in (("steak0", "steak1", 0.0299), ("dish1", "dish0", 0.0299)):
            self.put(below, self.TABLE, self.y + self.SEAT, 2.0)
            self.put(above, self.TABLE, self.y + self.SEAT, 2.0 + high)
            mujoco.mj_forward(self.world.m, self.world.d)
            pairs = {frozenset(self.world.m.geom_bodyid[list(pair)].tolist()) for pair in self.world.d.contact.geom}
            self.assertIn(frozenset(self.world.m.body(name).id for name in (below, above)), pairs)
            self.assertFalse({below, above} & self.world._touching()[1])

    def test_a_dish_that_still_moves_is_not(self):
        self.dish(0)
        for _ in range(80):
            self.world.wait(0.01)
            self.put("dish0", *self.world.place("dish0"), speed=(0, 0.2, 0))
        self.assertEqual(self.told("served", wait=0), [])

    def test_a_dish_that_falls_is_thrown_and_not_served(self):
        self.dish(0, z=0.80)
        self.assertIn("thrown", self.told("served", "thrown"))
        self.assertEqual(self.told("served"), [])

    def test_a_steak_that_is_thrown_into_a_dish_is_not_served(self):
        self.dish()
        self.put("steak0", self.TABLE, self.y + self.SEAT, 0.86)
        self.assertEqual(self.told("served", "thrown"), ["thrown"])

    def test_a_dish_that_the_robot_touches_is_not_served(self):
        for name in ("dish0", "steak0"):
            self.setUp()
            touching = self.world._touching

            def held():
                robot, support, hot, pressed = touching()
                return robot | {name}, support, hot, pressed

            self.world._touching = held
            self.dish(0)
            self.assertEqual(self.told("served"), [], name)

    def test_a_steak_cooks_only_with_its_middle_on_the_hob(self):
        hob = self.world.level.hobs[0]
        self.put("steak0", 1.12, hob + 0.055, 0.7855)
        self.assertEqual(self.told("on hob"), [])
        self.put("steak0", 1.12, hob + 0.02, 0.7855)
        self.assertEqual(self.told("on hob"), ["on hob"])

    def test_a_steak_that_falls_onto_the_hob_does_not_cook(self):
        self.put("steak0", 1.12, self.world.level.hobs[0], 0.9)
        self.assertEqual(self.told("on hob", "thrown"), ["thrown"])

    def test_only_the_robot_presses_the_button_and_all_the_way(self):
        from env.scene import TRAVEL

        world, touching = self.world, self.world._touching
        world.game.phase[0] = "order"
        for robot, depth, taken in ((False, TRAVEL, 2), (True, 0.3 * TRAVEL, 2), (True, TRAVEL, 3)):
            world._touching = lambda robot=robot: (*touching()[:3], {0} if robot else set())
            for _ in range(30):
                world.d.joint("button0").qpos[0], world.d.joint("button0").qvel[0] = depth, 0.0
                world._watch()
            self.assertEqual(len(self.told("order taken", wait=0)), taken)

    def test_a_thing_on_the_button_takes_no_order(self):
        from env.scene import BUTTON_X

        world = self.world
        world.game.phase[0] = "order"
        for _ in range(50):
            self.put("steak0", BUTTON_X, self.y, 0.780)
            world.d.joint("button0").qpos[0] = 0.015
            world.wait(0.01)
        self.assertEqual(len(self.told("order taken", wait=0)), 2)

    def test_a_button_that_is_held_takes_the_order_when_the_table_is_ready(self):
        world, touching = self.world, self.world._touching
        world.game.phase[0] = "thinking"
        world._touching = lambda: (*touching()[:3], {0})
        for phase, taken in (("thinking", 2), ("order", 3)):
            world.game.phase[0] = phase
            for _ in range(30):
                world.d.joint("button0").qpos[0] = 0.015
                world._watch()
            self.assertEqual(len(self.told("order taken", wait=0)), taken)


@unittest.skipUnless(find_spec(SIMULATOR), f"needs {SIMULATOR}")
class Model(unittest.TestCase):
    """The way in for a model, env/tools.py."""

    def tools(self, off=OFF, seed=0):
        from env.tools import Tools
        from env.world import World

        self.world = World(seed, off, record=False)
        return Tools(self.world)

    def test_a_model_plays_with_the_tools(self):
        tools = self.tools(off=(*OFF, "right dish"))
        self.assertIn("not possible", tools.call("take_order", table=0))
        self.assertEqual(tools.call("wait", seconds=11), "done")
        self.assertEqual([e["event"] for e in tools.state()["happened"]], ["ready to order"] * 2)
        self.assertEqual(tools.state()["happened"], [])
        self.assertEqual(tools.call("take_order", table=0), "done")
        self.assertEqual(tools.state()["tables"][0]["waiting_for"], list(self.world.level.orders[0]))
        self.assertEqual(tools.call("cook", steak=0), "done")
        self.assertEqual((tools.state()["on_hobs"], tools.state()["free_hobs"]), ([0], 1))
        self.assertEqual(tools.call("plate", steak=0), "done")
        self.assertEqual(tools.state()["in_dishes"], [0])
        self.assertEqual(tools.call("serve", steak=0, table=0), "done")
        self.assertEqual((tools.state()["eaten"], tools.state()["in_dishes"]), ([0], []))
        self.assertIsNotNone(tools.state()["tables"][0]["patience"])
        self.world.game.phase[0] = "done"
        self.assertIsNone(tools.state()["tables"][0]["patience"])
        self.world.game.phase[0] = "delivery"
        before = tools.state()["base"]
        self.world.robot.base()[2] += 4 * math.pi
        self.assertEqual(tools.state()["base"], before)
        self.world.robot.base()[2] -= 4 * math.pi
        self.assertIn("a guest has", tools.call("cook", steak=0))

    def test_a_dish_that_nobody_wanted_comes_back(self):
        tools = self.tools()
        tools.call("wait", seconds=11)
        tools.call("take_order", table=0)
        tools.call("plate", steak=0)
        for table in (0, 1, 0):
            self.assertEqual(tools.call("serve", steak=0, table=table), "done")
            self.assertEqual([(e["event"], e["table"]) for e in tools.state()["happened"] if "steak" in e], [("not taken", table)])
        self.assertEqual(tools.call("take_back", steak=0), "done")
        self.assertGreater(self.world.place(f"dish{self.world.plated[0]}")[0], 1)
        tools.call("serve", steak=0, table=0)
        self.assertEqual(tools.call("cook", steak=0), "done")
        self.assertEqual(tools.state()["on_hobs"], [0])
        for name in ("dish0", "dish1", "dish2", "dish3"):
            self.assertGreater(self.world.place(name)[0], 1, name)

    def test_a_steak_that_was_moved_by_hand_is_where_it_lies(self):
        tools = self.tools()
        tools.call("plate", steak=0)
        world, joint = self.world, self.world.m.joint(int(self.world.m.body("steak0").jntadr[0]))
        world.d.qpos[joint.qposadr[0]:joint.qposadr[0] + 7] = (1.12, world.level.hobs[0], 0.7855, 1, 0, 0, 0)
        world.wait(1)
        state = tools.state()
        self.assertEqual((state["on_hobs"], state["in_dishes"]), ([0], []))
        self.assertIn("in no dish", tools.call("serve", steak=0, table=0))
        self.assertEqual(tools.call("plate", steak=0), "done")

    def test_a_steak_that_leaves_its_dish_on_the_way_is_a_failure_and_no_crash(self):
        for tool, more in (("serve", {"table": 0}), ("take_back", {})):
            tools = self.tools()
            tools.call("plate", steak=0)
            world, joint = self.world, self.world.m.joint(int(self.world.m.body("steak0").jntadr[0])).qposadr[0]

            def drop():
                world.d.qpos[joint:joint + 7] = (1.12, world.level.hobs[0], 0.7855, 1, 0, 0, 0)
                world.wait(0.1)

            world.draw_in, tools._astray = drop, True
            self.assertEqual(tools.call(tool, steak=0, **more), "it did not work, look at the picture")

    def test_a_steak_on_the_rim_can_be_plated_again(self):
        tools = self.tools()
        world, dish = self.world, self.world.clean_dish()
        x, y, _ = world.place(f"dish{dish}")
        at = world.m.joint(int(world.m.body("steak0").jntadr[0])).qposadr[0]
        world.d.qpos[at:at + 7] = (x, y + 0.075, 0.80, 1, 0, 0, 0)
        world.wait(1)
        self.assertGreater(world.place("steak0")[2], 0.775)
        self.assertEqual(tools.state()["in_dishes"], [])
        self.assertEqual(tools.call("plate", steak=0), "done")
        self.assertEqual(tools.state()["in_dishes"], [0])

    def test_no_answer_tells_what_a_player_cannot_know(self):
        """Neither an order that nobody has taken nor where a thing lies. Two kitchens that differ only in these give the same answers."""
        import json
        from dataclasses import replace

        tools, told = self.tools(), []
        level = self.world.level
        for orders, shift in ((("medium", "medium"), 0.0), (("well done", "well done"), 0.006)):
            tools = self.tools()
            used = {"steak0", f"dish{self.world.clean_dish()}"}  # the robot goes there, so its own pose shows where they are
            for name in set(self.world.things) - used:
                self.world.d.qpos[self.world.m.joint(int(self.world.m.body(name).jntadr[0])).qposadr[0]] += shift
            self.world.level = replace(level, orders=(orders, orders))
            self.world.game.orders = [list(orders), list(orders)]
            self.world.game.waiting = [list(orders), list(orders)]
            said = [tools.call("look"), tools.call("wait", seconds=11), tools.call("plate", steak=0)]
            told.append(json.dumps([said, tools.state()]))
        self.assertEqual(*told)
        self.assertEqual(set(tools.state()), {"seconds", "score", "over", "completed", "tables", "steaks", "on_hobs", "free_hobs", "in_dishes", "eaten", "clean_dishes", "dirty_dishes", "base", "hand", "happened"})

    def test_a_skill_that_fails_does_not_say_why(self):
        tools = self.tools()
        self.world._grab = lambda *_: None  # the hand takes nothing
        self.assertEqual(tools.call("cook", steak=0), "it did not work, look at the picture")
        del self.world._grab
        self.assertEqual(tools.call("cook", steak=0), "done")

    def test_a_skill_works_after_the_robot_was_moved_by_hand(self):
        tools = self.tools()
        for tool, given in (("drive", {"x": 0.4, "y": 0, "yaw": 0}), ("hand", {"forward": 0.7, "height": 0.8}), ("grip", {"open": False}), ("cook", {"steak": 0})):
            self.assertEqual(tools.call(tool, **given), "done", tool)
        self.assertEqual(tools.call("hand", forward=3, height=1), "out of reach")
        self.assertIn("outside", tools.call("drive", x=5, y=0, yaw=0))

    def test_what_the_hand_still_holds_goes_back_before_the_next_skill(self):
        from env import scene, world as skills

        def lift(world, name):
            if name.startswith("dish"):
                world._lift(int(name[4:]))
            else:
                world._grab(world.place(name)[:2], scene.TOP + (scene.BRUSH_GRIP if name == "brush" else skills.STEAK_Z))
            self.assertGreater(world.place(name)[2], scene.TOP + 0.05)

        tools = self.tools()
        world = tools.world
        for name, lean in (("brush", None), ("brush", 60), ("steak0", None), ("steak0", 60), ("dish0", None)):
            before = world.place(name)
            lift(world, name)
            if lean:
                self.assertEqual(tools.call("hand", forward=0.6, height=0.95, lean=lean), "done")
            tools._astray = True
            tools._skill("wait", 1)
            self.assertLess(abs(world.place(name) - before).max(), 0.03, (name, lean))
        # away from the counter and the tables too
        lift(world, "steak0")
        self.assertEqual(tools.call("drive", x=0, y=0, yaw=1.57), "done")
        tools._skill("wait", 1)
        self.assertLess(world.place("steak0")[2], scene.TOP + 0.05)
        self.assertNotIn("thrown", [event["event"] for event in world.game.events])

    def test_a_dish_on_a_blocked_way_is_not_dropped(self):
        tools = self.tools()
        world = tools.world
        world.plate(0)
        dish, drive = world.plated[0], world.robot.drive
        before = world.place(f"dish{dish}")
        world.robot.drive = lambda x, y, yaw: abs(yaw) < 1 and drive(x, y, yaw)  # no way to the tables
        self.assertIn("did not work", tools.call("serve", steak=0, table=0))
        self.assertGreater(world.place(f"dish{dish}")[2], before[2] + 0.05)
        world.robot.drive = lambda *_: False  # and none back to the counter: the hand keeps the dish
        self.assertIn("did not work", tools.call("wash", dish=2))
        self.assertGreater(world.place(f"dish{dish}")[2], before[2] + 0.05)
        world.robot.drive = drive
        self.assertEqual(tools.call("wash", dish=2), "done")
        self.assertLess(abs(world.place(f"dish{dish}") - before).max(), 0.03)
        self.assertEqual(world.plated, {0: dish})
        self.assertNotIn("thrown", [event["event"] for event in world.game.events])

    def test_a_used_dish_is_not_called_clean(self):
        tools = self.tools()
        tools.world.game.used.add(0)
        self.assertEqual(tools.state()["clean_dishes"], [1])
        self.assertIn("a guest has eaten from dish 0", tools.call("wash", dish=0))

    def test_a_dish_upside_down_is_not_washed(self):
        import mujoco
        from env.scene import FLOOR, TOP

        world = self.tools().world
        seen = []
        world._scrub.step = lambda seconds, dish, off: seen.append(dish) or []
        dish, brush = (world.m.joint(int(world.m.body(name).jntadr[0])).qposadr[0] for name in ("dish2", "brush"))
        bristles = world.d.geom("bristles").xpos[2] - world.place("brush")[2]
        for turned, height in (((1, 0, 0, 0), TOP), ((0, 1, 0, 0), TOP + 0.1)):
            world.d.qpos[dish + 2], world.d.qpos[dish + 3:dish + 7] = height, turned
            mujoco.mj_forward(world.m, world.d)
            x, y, _ = world.place("dish2")
            for lower in range(80):  # the brush comes down until the bristles touch the floor of the dish
                world.d.qpos[brush:brush + 3] = x, y, height + FLOOR - bristles + 0.04 - 0.001 * lower
                mujoco.mj_forward(world.m, world.d)
                pairs = [{world.m.geom(g).name for g in pair} for pair in world.d.contact.geom.tolist()]
                if {"bristles", "dish2"} in pairs:
                    break
            else:
                self.fail("the bristles never touched the dish")
            world._watch_brush(True)
        self.assertEqual(seen, [2, None])

    def test_a_model_washes_a_dish(self):
        tools = self.tools()
        self.assertEqual(tools.state()["dirty_dishes"], [2, 3])
        self.assertEqual(tools.state()["clean_dishes"], [0, 1])
        self.assertIn("not possible", tools.call("wash", dish=0))
        self.assertIn("do not fit", tools.call("wash", dish=4))
        self.assertEqual(tools.call("wash", dish=3), "done")
        self.assertEqual(tools.state()["dirty_dishes"], [2])
        self.assertEqual(tools.state()["clean_dishes"], [0, 1, 3])

    def test_bad_calls_move_nothing(self):
        tools, nan, far = self.tools(), float("nan"), float("inf")
        for tool, given in (("drive", {"x": nan, "y": 0, "yaw": 0}), ("drive", {"x": 0, "y": 0, "yaw": far}), ("hand", {"forward": nan, "height": 1}), ("hand", {"forward": 0.5, "height": 1, "lean": nan}),
                            ("wait", {"seconds": nan}), ("wait", {"seconds": 10 ** 400}), ("wait", {"seconds": True}), ("grip", {"open": 1}), ("cook", {}), ("cook", {"steak": 4}), ("cook", {"steak": -1}),
                            ("cook", {"steak": "0"}), ("cook", {"steak": True}), ("serve", {"steak": 0, "table": 2}), ("look", {"self": 1})):
            self.assertIn("do not fit", tools.call(tool, **given), (tool, given))
        for tool in ("fly", "_cook", ["cook"], None):
            self.assertIn("no such tool", tools.call(tool))
        self.assertEqual(self.world.game.seconds, 0)

    def test_every_line_gets_an_answer_and_the_recording_stays(self):
        import io
        import json
        import tempfile
        from contextlib import redirect_stdout
        from pathlib import Path
        from unittest import mock

        import numpy as np
        from env import tools

        calls = [b"no json", b"[]", b"[" * 200_000, b"\xff\xfe\xfa", b'{"steak": 0}', b'{"tool": ["cook"]}', b'{"tool": "help"}', b'{"tool": "wait", "seconds": 1e999}', b'{"tool": "wait", "seconds": 0.2}']
        with tempfile.TemporaryDirectory() as folder, mock.patch("env.world.RECORDINGS", Path(folder)), mock.patch("env.tools.RECORDINGS", Path(folder)), \
                mock.patch.object(tools.Tools, "eye", lambda self: np.zeros((2, 2, 3), np.uint8)), redirect_stdout(io.StringIO()) as told:
            with mock.patch("sys.stdin", io.TextIOWrapper(io.BytesIO(b"\n".join(calls)))):
                tools.main("0")
            self.assertEqual(len([json.loads(line) for line in told.getvalue().splitlines()]), len(calls) + 1)
            self.assertEqual(len(np.load(Path(folder) / "model-0.npz")["rows"]), 4)


if __name__ == "__main__":
    unittest.main()
