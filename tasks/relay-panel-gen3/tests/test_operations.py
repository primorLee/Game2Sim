"""Game logic, mechanical interlocks and archived contact traces."""
import json
import unittest
from pathlib import Path

from env.rules import Game,N
from env.trial import Trial
from policies import plans


class PanelTest(unittest.TestCase):
    def test_paired_opening(self):
        for seed in range(0,16,2):
            a,b=Game(seed),Game(seed+1)
            self.assertEqual(a.clues,b.clues)
            self.assertNotEqual(a.mines,b.mines)
            self.assertEqual(len(plans.consistent(a.clues)),2)
            self.assertEqual(a.start,Game(seed,('press_limit',)).start)
            self.assertTrue(all(len(N[i]&a.mines)>0 for i in range(16) if i not in a.mines))

    def test_chord_needs_exact_flag_count_only(self):
        for seed in range(16):
            g=Game(seed)
            flag,key,_=plans.opening(g.clues)
            g.armed=True
            g.press(key,1)
            self.assertEqual(len(g.clues),7)
            g.armed=False
            g.flag=flag
            g.press(flag,2)
            self.assertEqual(g.presses,1)
            g.press(key,3)
            self.assertEqual(len(g.clues),9)
            self.assertEqual(plans.consistent(g.clues),[g.mines])

    def test_incorrect_flag_trips_mine(self):
        for seed in range(16):
            g=Game(seed)
            flag,key,_=plans.opening(g.clues)
            g.flag=min(N[key]-g.clues.keys()-{flag})
            g.press(key,1)
            self.assertEqual(g.terminal,'trip')
            self.assertEqual(g.events[-1]['cell'],flag)
            self.assertEqual(g.events[-1]['mines'],sorted(g.mines))
            self.assertTrue(all('mines' not in e for e in g.events[:-1]))

    def test_closed_gate_blocks_normal_transfer(self):
        tr=Trial(0)
        tr.tool('push',0)
        tr.tool('mark',14)
        self.assertIsNone(tr.g.flag)
        self.assertNotIn('grasp',[e['event'] for e in tr.g.events])

    def test_can_retract_and_reuse_flag(self):
        tr=Trial(0)
        tr.tool('push',0)
        tr.tool('turn',0)
        self.assertGreater(tr.d.joint('turn').qpos[0],1.12)
        tr.tool('mark',14)
        self.assertEqual(tr.g.flag,14)
        tr.tool('unmark',14)
        self.assertIsNone(tr.g.flag)
        self.assertIn('unmark',[e['event'] for e in tr.g.events])
        tr.tool('mark',14)
        self.assertEqual(tr.g.flag,14)
        tr.tool('press',11)
        self.assertEqual(len(tr.g.clues),9)

    def test_archived_trajectories(self):
        for path in Path('results/traces').glob('win-*-0.jsonl'):
            events=[json.loads(x) for x in path.read_text().splitlines()]
            kinds=[e['event'] for e in events]
            order=['push','turn','grasp','place','press','chord','clear']
            self.assertEqual([kinds.index(k) for k in order],sorted(kinds.index(k) for k in order))
            self.assertEqual(kinds.count('press'),4)
            self.assertEqual(kinds.count('reveal'),5)
            self.assertTrue(all(a['t']<=b['t'] for a,b in zip(events,events[1:])))
