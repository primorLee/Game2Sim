import unittest
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path('skills/game2sim/scripts').resolve()))
import check_robot_matrix as matrix

folder = Path('examples/parcels-toy')
card = json.loads((folder/'task.json').read_text())
rows = matrix.trials.read_rows(folder/'results/trials.csv')

class TestMatrix(unittest.TestCase):
    def test_order(self):
        self.assertEqual(matrix.contract(card),matrix.contract(dict(card,seeds=card['seeds'][::-1])))
    def test_rule(self):
        self.assertNotEqual(matrix.contract(card),matrix.contract(dict(card,tested_rule='other')))
    def test_duplicate_seed(self):
        with self.assertRaises(ValueError):
            matrix.contract(dict(card,seeds=[0]*16))
    def test_table(self):
        self.assertEqual(len(matrix.coverage(card,rows)),64)
    def test_missing_or_duplicate(self):
        for bad in [rows[:-1],rows+[rows[0]],rows[:-1]+[rows[0]]]:
            with self.assertRaises(ValueError):
                matrix.coverage(card,bad)
    def test_wrong_plan(self):
        with self.assertRaises(ValueError):
            matrix.coverage(card,[dict(rows[0],plan='wrong')]+rows[1:])

    def test_cli_three_fixture_folders(self):
        import tempfile, subprocess, sys, csv
        with tempfile.TemporaryDirectory() as tmp:
            args = [sys.executable, str(Path(matrix.__file__))]
            for i in range(3):
                name = f'fixture-{i}'
                d = Path(tmp)/name
                (d/'results').mkdir(parents=True)
                (d/'task.json').write_text(json.dumps(dict(card,id=name)))
                with (d/'results/trials.csv').open('w') as f:
                    writer = csv.DictWriter(f,fieldnames=rows[0])
                    writer.writeheader()
                    writer.writerows(dict(r,task_id=name) for r in rows)
                args.append(f'{name}={d}')
            def run():
                return subprocess.run(args,capture_output=True,text=True)
            self.assertEqual(run().returncode,0)
            (d/'task.json').write_text(json.dumps(dict(card,id=name,seeds=list(range(1,17)))))
            self.assertIn('differs in',run().stderr)
