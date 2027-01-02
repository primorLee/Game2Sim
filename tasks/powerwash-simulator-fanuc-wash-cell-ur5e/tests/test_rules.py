import unittest
from env.rules import Game,CELLS
class Rules(unittest.TestCase):
    def test_no_coverage_without_contact(self):
        g=Game();g.happen('cell_clean',cell=sorted(CELLS)[0],direct=True,held=False)
        self.assertEqual(g.score,0)
    def test_occlusion_rejected(self):
        g=Game();g.happen('cell_clean',cell=sorted(CELLS)[0],direct=False,held=True)
        self.assertEqual(g.score,0)
    def test_occlusion_ablation(self):
        g=Game(('line_of_sight',));g.happen('cell_clean',cell=sorted(CELLS)[0],direct=False,held=True)
        self.assertEqual(len(g.clean),1)
    def test_duplicate_ignored(self):
        g=Game()
        for _ in range(2):g.happen('cell_clean',cell=sorted(CELLS)[0],direct=True,held=True)
        self.assertEqual(len(g.clean),1)
    def test_six_regions_completion(self):
        g=Game()
        for name in sorted(CELLS)[:-1]:g.happen('cell_clean',cell=name,direct=True,held=True)
        self.assertFalse(g.completed)
        g.happen('cell_clean',cell=sorted(CELLS)[-1],direct=True,held=True);g.finish('done')
        self.assertTrue(g.completed);self.assertEqual(len(g.zones),6);self.assertEqual(g.score,100)
        self.assertEqual(g.events[-1]['event'],'completed')
    def test_loss_without_ablation(self):
        g=Game()
        for name in sorted(CELLS):g.happen('cell_clean',cell=name,direct=name.startswith('dirt_0_'),held=True)
        g.finish('end')
        self.assertFalse(g.completed);self.assertEqual(g.score,50);self.assertFalse(g.timed_out)
    def test_bad_cell(self):
        with self.assertRaises(ValueError):Game().happen('cell_clean',cell='bad',direct=True,held=True)
    def test_bad_rule(self):
        with self.assertRaises(ValueError):Game(('bad',))
