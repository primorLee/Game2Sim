"""The kitchen itself. The check on GitHub has no simulator, so these tests skip themselves there."""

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
        """Random rays. Of those that meet a touched shape, nearly all meet a drawn one close by, so nothing solid is invisible."""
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

        kinds = {"steak": (0.01, 0.8), "dish": (0.01, 0.9), "hob": (0.01, 0.9), "button": (0.01, 0.9), "counter": (0.04, 0.9), "table": (0.04, 0.9), "handle": (0.01, 0.9), "guest": (0.04, 0.95)}
        for kind, (near, share) in kinds.items():
            mine = [i for i in range(model.ngeom) if model.geom_group[i] == 3 and (model.geom(i).name.startswith(kind) or model.body(model.geom_bodyid[i]).name.startswith(kind))]
            gaps = []
            while len(gaps) < 500:
                i, way = draw.choice(mine), draw.normal(size=3)
                way /= np.linalg.norm(way)
                way[2] = -abs(way[2])  # from above, as the cameras and the hand come
                aim = data.geom_xpos[i] + data.geom_xmat[i].reshape(3, 3) @ (draw.uniform(-1, 1, 3) * model.geom_aabb[i, 3:])
                start = aim - 0.6 * way
                touched, hit = first(3, start, way)
                if hit in mine:
                    drawn, _ = first(2, start, way)
                    gaps.append(drawn - touched if drawn >= 0 else np.inf)
            self.assertGreater(np.mean(np.array(gaps) < near), share, kind)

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

    def test_a_steak_goes_from_its_dish_back_on_the_hob(self):
        world = self.world()
        world.plate(0)
        dish = world.plated[0]
        world.cook(0)
        self.assertEqual((world.on_hob, world.plated), ([0], {}))
        world.plate(1)
        self.assertEqual(world.plated, {1: dish})

    def test_a_dish_is_clean_only_once_its_steak_is_out(self):
        from env.world import Stuck

        world = self.world()
        world.plate(0)
        dish, world._grab = world.plated[0], lambda *_: None  # the hand takes nothing
        with self.assertRaises(Stuck):
            world.cook(0)
        self.assertEqual(world.plated, {0: dish})
        self.assertNotIn(dish, world._clean)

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
        self.assertEqual(tools.state()["on_hobs"], [0])
        self.assertEqual(tools.call("plate", steak=0), "done")
        self.assertEqual(tools.state()["in_dishes"], [0])
        self.assertEqual(tools.call("serve", steak=0, table=0), "done")
        self.assertEqual((tools.state()["eaten"], tools.state()["in_dishes"]), ([0], []))
        self.assertIn("a guest has", tools.call("cook", steak=0))

    def test_a_dish_that_nobody_wanted_comes_back(self):
        tools = self.tools()
        tools.call("wait", seconds=11)
        tools.call("take_order", table=0)
        tools.call("plate", steak=0)
        for table in (0, 1, 0):
            self.assertEqual(tools.call("serve", steak=0, table=table), "done")
            self.assertEqual([(e["event"], e["table"]) for e in tools.state()["happened"] if "steak" in e], [("not taken", table)])
        self.assertEqual(tools.call("cook", steak=0), "done")
        self.assertEqual(tools.state()["on_hobs"], [0])

    def test_no_answer_tells_what_a_player_cannot_know(self):
        """Neither an order that nobody has taken nor where a thing lies. Two kitchens that differ only in these give the same answers."""
        import json
        from dataclasses import replace

        tools, told = self.tools(), []
        level = self.world.level
        for orders in (("medium", "medium"), ("well done", "well done")):
            tools = self.tools()
            self.world.level = replace(level, orders=(orders, orders))
            self.world.game.orders = [list(orders), list(orders)]
            self.world.game.waiting = [list(orders), list(orders)]
            said = [tools.call("look"), tools.call("wait", seconds=11), tools.call("plate", steak=0)]
            told.append(json.dumps([said, tools.state()]))
        self.assertEqual(*told)
        self.assertEqual(set(tools.state()), {"seconds", "score", "over", "completed", "tables", "steaks", "on_hobs", "in_dishes", "eaten", "base", "hand", "happened"})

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

        calls = ["no json", "[]", '{"steak": 0}', '{"tool": ["cook"]}', '{"tool": "help"}', '{"tool": "wait", "seconds": 1e999}', '{"tool": "wait", "seconds": 0.2}']
        with tempfile.TemporaryDirectory() as folder, mock.patch("env.world.RECORDINGS", Path(folder)), mock.patch("env.tools.RECORDINGS", Path(folder)), \
                mock.patch.object(tools.Tools, "eye", lambda self: np.zeros((2, 2, 3), np.uint8)), redirect_stdout(io.StringIO()) as told:
            with mock.patch("sys.stdin", io.StringIO("\n".join(calls))):
                tools.main("0")
            self.assertEqual(len([json.loads(line) for line in told.getvalue().splitlines()]), len(calls) + 1)
            self.assertEqual(len(np.load(Path(folder) / "model-0.npz")["rows"]), 4)


if __name__ == "__main__":
    unittest.main()
