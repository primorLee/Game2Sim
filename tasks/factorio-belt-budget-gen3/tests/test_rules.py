import unittest
from env.rules import Game,SMELT,GEAR,BELT,DEADLINE

class Rules(unittest.TestCase):
    def test_one_ore_one_plate_requires_fuel(self):
        g=Game()
        self.assertTrue(g.accept("ore","ore","ore1"))
        g.advance(15)
        self.assertEqual(g.produced["plate"],0)
        self.assertTrue(g.accept("fuel","coal","coal1"))
        g.advance(15+SMELT-.001)
        self.assertEqual(g.produced["plate"],0)
        g.advance(15+SMELT)
        self.assertEqual(g.produced["plate"],1)
        self.assertFalse(g.accept("ore","ore","ore1"))

    def test_two_plates_make_one_gear(self):
        g=Game()
        g.accept("gear_in","plate","plate1")
        g.advance(1)
        self.assertEqual(g.produced["gear"],0)
        g.accept("gear_in","plate","plate2")
        g.advance(1+GEAR)
        self.assertEqual(g.produced["gear"],1)
        self.assertEqual(g.store["gear_in"],0)

    def test_one_plate_one_gear_make_two_belts(self):
        g=Game()
        g.configure_belt()
        g.accept("belt_gear","gear","g1")
        g.advance(1)
        self.assertEqual(g.produced["belt"],0)
        g.accept("belt_plate","plate","p1")
        g.advance(1+BELT)
        self.assertEqual(g.produced["belt"],2)
        self.assertEqual(g.store["belt_gear"],0)
        self.assertEqual(g.store["belt_plate"],0)

    def test_only_direct_plate_rule_switches_off(self):
        g=Game(("belt_needs_plate",))
        g.configure_belt()
        self.assertFalse(g.accept("ship0","ore","ore0"))
        g.accept("belt_gear","gear","gear1")
        g.advance(BELT)
        self.assertEqual(g.produced["belt"],2)
        self.assertFalse(g.accept("gear_in","gear","gear2"))
        self.assertEqual(g.store["gear_in"],0)

    def test_recipe_requires_configuration(self):
        g=Game()
        g.accept("belt_gear","gear","g1")
        g.accept("belt_plate","plate","p1")
        g.advance(5)
        self.assertEqual(g.produced["belt"],0)
        g.configure_belt()
        g.advance(5+BELT)
        self.assertEqual(g.produced["belt"],2)
        g.configure_belt()
        self.assertEqual(sum(e["event"]=="belt_recipe_selected" for e in g.events),1)

    def test_ship_type_gate_and_non_duplicate_quota(self):
        g=Game()
        self.assertFalse(g.accept("ship0","ore","ore0"))
        self.assertEqual(g.events[-1]["event"],"unprocessed_delivery")
        for i in range(3):
            g.accept("ship0","belt",f"b{i}")
        self.assertFalse(g.completed)
        self.assertFalse(g.accept("ship1","belt","b0"))
        g.accept("ship0","belt","b3")
        self.assertTrue(g.completed)
        self.assertEqual(g.score,100)
        self.assertFalse(g.accept("ship0","belt","b4"))

    def test_idle_and_benchmark_timeout(self):
        g=Game()
        g.advance(60)
        self.assertEqual(g.events,[])
        g.advance(DEADLINE+.1)
        self.assertTrue(g.timed_out)
        self.assertFalse(g.completed)
        self.assertEqual(g.events[-1]["event"],"benchmark_timeout")
