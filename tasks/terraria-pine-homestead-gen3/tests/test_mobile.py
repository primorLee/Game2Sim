import json
import unittest
from pathlib import Path

import mujoco as mj
import numpy as np

from env.parts import parts, frame, stock
from env.trial import Trial, play
from env.rules import Game
from policies.plans import sequence
from unittest.mock import patch

class MobileCabin(unittest.TestCase):
    def test_stock(self):
        self.assertEqual(len(frame),20)
        self.assertEqual(sum(p.cost for k,p in parts.items() if k!='table'),57)
        seeds = json.loads(Path('task.json').read_text())['seeds']
        self.assertEqual(seeds, list(range(16)))
        self.assertEqual(len({tuple(sorted(stock(i).items())) for i in seeds}), len(seeds))
        self.assertTrue(all(stock(0)[k][1]<-.60 for k in frame))
        g=Game(0)
        g.lift(0,'base0')
        g.lift(1,'base0')
        self.assertEqual(g.wood,55)

    def test_physics(self):
        tr=Trial()
        m=tr.m
        for name in [*parts,'husky']:
            self.assertEqual(m.jnt_type[m.body(name).jntadr[0]],mj.mjtJoint.mjJNT_FREE)
        self.assertNotIn(mj.mjtEq.mjEQ_WELD,m.eq_type)
        self.assertEqual(m.nu,12)
        self.assertEqual(m.nq,__import__('env.scene',fromlist=['model']).model(True).nq)
        tr.drive(-1.1,'base0',False)
        self.assertAlmostEqual(tr.d.qpos[1],-1.1,places=3)
        self.assertTrue(np.all(np.abs(tr.d.qpos[7:11])>6))
        pairs=tr.d.contact.geom.tolist()
        for i in range(4):
            self.assertIn({m.geom('lane').id,m.geom(f'tire{i}').id},[set(pair) for pair in pairs])

    def test_idle(self):
        self.assertEqual(list(sequence('nothing')), [])
        self.assertEqual(list(sequence('shortcut')), [('check',)])
        with self.assertRaises(ValueError):
            list(sequence('typo'))
        # Run real physics with a short horizon for the unit test. Replay
        # invokes the same path with the full episode limit.
        with patch('env.trial.LIMIT', .05):
            idle = play('nothing')
        self.assertTrue(idle['timed_out'])
        self.assertFalse(idle['completed'])
        self.assertEqual((idle['source_score'], idle['benchmark_score']), (0, 0))
        self.assertAlmostEqual(idle['seconds'], .05)
        self.assertEqual([e['event'] for e in idle['events']], ['timeout'])
        self.assertEqual(idle['events'][0]['wood'], 57)

    def test_inspect(self):
        self.assertEqual(play('shortcut')['notes'],'incomplete')

    def test_saved_transport(self):
        f=Path('recordings/win-0.npz')
        if not f.exists():self.skipTest('Regenerate seed zero with PINE_RECORDINGS=recordings')
        m=Trial().m
        with np.load(f) as z:
            events=json.loads(str(z['events']))
            q=z['qpos']
            time=z['time']
            self.assertTrue(np.isfinite(q).all())
            self.assertEqual(events[-1]['event'],'built')
            seen=set()
            for e in events:
                if e['event']=='drive' and e['loaded']:
                    k=e['item']
                    seen.add(k)
                    i=m.jnt_qposadr[m.body(k).jntadr[0]]
                    rows=q[(time>=e['t']+.01)&(time<=e['t']+3.7)]
                    self.assertGreater(rows[-1,1]-rows[0,1],1.09)
                    self.assertLess(np.ptp(rows[:,i+1]-rows[:,1]),.01)
                    self.assertGreater(rows[:,i+2].min(),.195)
            self.assertEqual(seen,set(frame))
            self.assertTrue({'ignite','push','inspect'} <= {e['event'] for e in events})
