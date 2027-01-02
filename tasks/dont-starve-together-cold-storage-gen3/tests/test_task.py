"""Pure-Python checks. The oracle uses absolute age and enumerates 10 pairs."""
import itertools
import json
import math
import unittest
from pathlib import Path
from env import rules as r
from env.skills import Skills,blend
from env.trial import describe
from policies.plans import allocate,pack

ROOT=Path(__file__).resolve().parents[1]


def viable(panel,seconds):
    result=[]
    for pair in itertools.combinations(range(5),2):
        # Independently invert the deadline inequality in seconds.
        lasts=[]
        for i,(food,pct) in enumerate(panel):
            lifetime=(10 if food in ('carrot','pumpkin') else 6)*480
            lasts.append((pct*lifetime/100-seconds)*(4 if i in pair else 2)+seconds)
        if min(lasts)>1920:
            result.append(frozenset(pair))
    return result


class Layout(unittest.TestCase):
    def test_unique_solution_is_not_percent_sort(self):
        for seed in range(512):
            for twin in (False,True):
                panel=tuple(r.layout(seed,twin)['percent'].items())
                for seconds in (0,75):
                    pairs=viable(panel,seconds)
                    self.assertEqual(pairs,[allocate(panel)])
                    self.assertNotIn(allocate(panel,True),pairs)
            self.assertFalse(describe(seed)['problems'])

    def test_exchange_changes_both_answers_without_changing_readings(self):
        card=json.loads((ROOT/"task.json").read_text())
        for seed in list(range(0,1024,2))+card["seeds"][::2]:
            a,b=r.layout(seed),r.layout(seed+1)
            for field in ("positions","percent"):
                self.assertEqual(list(a[field].values()),list(b[field].values()))
            self.assertEqual(sum(x!=y for x,y in zip(a["percent"],b["percent"])),4)
            choices=[]
            for item in (a,b):
                panel=tuple(item["percent"].items())
                solution=viable(panel,r.WATCHDOG)
                self.assertEqual(solution,[allocate(panel)])
                self.assertNotEqual(allocate(panel,True),solution[0])
                self.assertFalse(r.faults(item))
                choices.append(solution[0])
            self.assertTrue(choices[0].isdisjoint(choices[1]))

    def test_faults_include_unsafe_resets(self):
        scene=r.layout(12000)
        name,other,*_=scene["positions"]
        for modification,reason in (
            ({name:(math.nan,0,0)},"invalid pose"),
            ({name:(.312,-.238,.06)},"unsupported case"),
            ({name:(.33,-.238,.034)},"outside grasp window"),
            ({name:scene["positions"][other]},"overlapping reset"),
        ):
            changed=dict(scene,positions={**scene["positions"],**modification})
            self.assertIn(reason,r.faults(changed))
        self.assertIn("inventory mismatch",r.faults(dict(scene,percent={})))
        for values,reason in (
            ({name:101},"invalid percentage"),
            (dict.fromkeys(r.FOOD,90),"expected one robust allocation"),
            (dict(berries=22,meat=23,monster=80,carrot=30,pumpkin=32),"no decision conflict"),
        ):
            changed=dict(scene,percent={**scene["percent"],**values})
            self.assertIn(reason,r.faults(changed))

    def test_twin_keeps_geometry_and_changes_answer(self):
        for seed in range(128):
            a,b=r.layout(seed),r.layout(seed,True)
            self.assertEqual(a['positions'],b['positions'])
            self.assertEqual(list(a['percent']),list(b['percent']))
            self.assertNotEqual(allocate(tuple(a['percent'].items())),allocate(tuple(b['percent'].items())))

    def test_same_reset_and_distinct_starts(self):
        starts=[r.layout(i) for i in range(16)]
        self.assertEqual(starts,[r.layout(i) for i in range(16)])
        self.assertEqual(len({str(x) for x in starts}),16)
        for item in starts:
            for p,c in zip(item['positions'].values(),r.BOARD):
                self.assertLessEqual(abs(p[0]-c[0]),.004001)
                self.assertLessEqual(abs(p[1]-c[1]),.008001)

    def test_unique_near_deadline(self):
        p={n:90 for n in r.FOOD}
        p['carrot']=20
        slots=dict(zip(r.FOOD,range(5)))
        self.assertEqual(r.conclude(p,slots,0)[0],'rotted')
        self.assertEqual(r.conclude(p,slots,32,['ice_penalty'])[0],'preserved')
        self.assertAlmostEqual(r.conclude(p,slots,48)[1]['carrot'],-.05)

    def test_capacity_missing_and_unknown(self):
        p={n:90 for n in r.FOOD}
        slots=dict(zip(r.FOOD,range(5)))
        for bad in (3,5,-1):
            self.assertEqual(r.conclude(p,dict(slots,pumpkin=bad),25)[0],'invalid_storage')
        self.assertEqual(r.conclude(p,dict(slots,pumpkin=None),25)[0],'incomplete_storage')
        self.assertEqual(r.conclude(p,dict(slots,pumpkin=None),25,['full_load'])[0],'preserved')
        for sec in (-1,75,float('nan')):
            with self.assertRaises(ValueError):
                r.conclude(p,slots,sec)
        with self.assertRaises(ValueError):
            r.conclude(p,slots,25,['other'])
        with self.assertRaises(ValueError):
            r.conclude(p,{},25)

    def test_no_credit_for_held_tipping_or_fast_cases(self):
        zero=[0.]*6
        self.assertTrue(r.stable(zero,1,True,False))
        for args in [(zero,1,True,True),(zero,1,False,False),(zero,.98,True,False),
                     ([.012,0,0,0,0,0],1,True,False),([0,0,0,.18,0,0],1,True,False)]:
            self.assertFalse(r.stable(*args))
        for i,(x,y) in enumerate(r.SLOTS):
            self.assertEqual(r.zone((x,y,.062)),i)
            for p in ((x,y,.072),(x+.023,y,.062),(x,y,float('nan')),(x,y)):
                self.assertIsNone(r.zone(p))


class Recorder:
    def __init__(self):
        self.calls=[]
        self.width=.08

    def read(self):
        return dict(width=self.width)

    def move_to(self,p,**kwargs):
        self.calls.append(('move_to',p,kwargs))

    def wait(self,t):
        self.calls.append(('wait',t))

    def drive_to(self, y):
        self.calls.append(("drive_to",y))

    def grip(self,width,*args):
        self.width=width
        self.calls.append(('grip',width,*args))


class SkillsTest(unittest.TestCase):
    def test_macros_only_use_public_motion(self):
        mock=Recorder()
        skills=Skills(mock)
        skills.pick((.3,-.2,.034))
        self.assertEqual([k[0] for k in mock.calls],['move_to','move_to','grip','move_to'])
        mock.calls.clear()
        skills.place((.4,.1,.062))
        self.assertEqual([k[0] for k in mock.calls],['move_to','move_to','grip','move_to','wait'])
        self.assertEqual(mock.calls[2][1],.08)
        mock.calls.clear()
        skills.press(r.PRESS,r.TOP)
        guards=[k[2]['stop_n'] for k in mock.calls if k[0]=='move_to' and 'stop_n' in k[2]]
        self.assertEqual(guards,[3.4])

    def test_only_destinations_differ(self):
        panel=tuple(r.layout(0)['percent'].items())
        a,b=Recorder(),Recorder()
        pack(a,panel)
        pack(b,panel,by_percent=True)
        self.assertEqual(a.calls[0], ("drive_to", 0.0))
        self.assertEqual(len(a.calls),len(b.calls))
        changes=[(x,y) for x,y in zip(a.calls,b.calls) if x!=y]
        self.assertTrue(changes)
        for x,y in changes:
            for call in (x,y):
                self.assertEqual(call[0],'move_to')
                self.assertIn(call[1][:2],r.SLOTS)

    def test_blend_is_bounded_and_monotone(self):
        values=[blend(i/1000) for i in range(1001)]
        self.assertEqual((values[0],values[-1]),(0,1))
        self.assertEqual(values,sorted(values))


class DataTest(unittest.TestCase):
    def test_calibration(self):
        for solver in ('newton','physx'):
            rows=json.loads((ROOT/'results'/(solver+'.json')).read_text())['rows']
            self.assertEqual(len(rows),6)
            for p in rows:
                self.assertLess(abs(p['z_mm']-24),.02)
                self.assertLess(p['repeat_max_mm'],1e-4)
                if p['case']=='drop':
                    self.assertLess(abs(p['fall_100ms_mm']-49.05),1.1)
                if p['case']=='slide':
                    self.assertLess(abs(p['x_mm']-p['ideal_x_mm']),1.)
                if p['case']=='grip':
                    self.assertLess(abs(p['x_mm']),2.)

    def test_failure_controls(self):
        rows=json.loads((ROOT/'results/stress.json').read_text())
        self.assertEqual({p['case'] for p in rows},{'carry','weak','slip','center','offset','timeout','unsealed'})
        for r0 in rows:
            case=r0['case']
            self.assertEqual('lift' in r0['events'],case in ('carry','slip'))
            self.assertEqual('press' in r0['events'],case in ('center','unsealed'))
            self.assertEqual(r0['terminal_height_mm']>120,case=='carry')
            if case=='slip':
                self.assertGreater(r0['max_height_mm']-r0['terminal_height_mm'],110.)
            if case=='unsealed':
                self.assertIn('opened',r0['events'])
                self.assertNotIn('sealed',r0['events'])
                self.assertGreater(r0['final_lid_mm'],255.)
                self.assertEqual(r0['end'],'open_box')
            if case=='center':
                self.assertEqual(r0['end'],'open_box')
                self.assertLess(r0['peak_normal_N'],5.)
                self.assertGreater(r0['peak_button_mm'],7.)
            if case=='timeout':
                self.assertEqual(r0['end'],'safety_timeout')
