"""Official Game2Sim run() entry point. Physics state is recorded at 20 Hz."""
import json,gzip,os,pathlib
from env.rules import Game

def describe(seed):
    from env.workcell import layout
    L=layout(seed);p=[]
    if L['ys'][0]+.012>=L['flange_y']-.025:p.append('left sample intersects flange')
    if L['ys'][1]-.012<=L['flange_y']+.025:p.append('right sample intersects flange')
    if L['zs'][0]-.012<=.26 or L['zs'][-1]+.012>=.76:p.append('sample outside panel')
    return {'objects':1,'regions':6,'sample_span_m':float(L['ys'][1]-L['ys'][0]),
            'problems':p,'layout':{k:v.tolist() if hasattr(v,'tolist') else v for k,v in L.items()}}

def run(plan,seed,rules_off=()):
    import numpy as np
    from env import workcell as w
    from env.detect import grip_contact,spray
    from policies import plans
    game=Game(rules_off);m,d=w.build(seed);L=w.layout(seed)
    frames=[];raw=[];coverage=np.zeros(m.ngeom);violations=set();action=['settle']; selected=[False]
    output=pathlib.Path(__file__).resolve().parents[1]/'recordings'
    # Record physical state, with the rendering disabled during trials.
    def record(m,d):
        if not selected[0] and w.switch_pressed(m,d):
            selected[0]=True;game.seconds=float(d.time)
            game.happen('washer_enabled',travel_m=round(float(d.joint('washer_switch_travel').qpos[0]),5),physical_contact=True)
        for c in d.contact:
            a,b=int(c.geom1),int(c.geom2)
            for g,h in [(a,b),(b,a)]:
                gb=m.geom_bodyid[g];hb=m.geom_bodyid[h]
                if gb==0 and hb not in (0,m.body('nozzle').id) and m.geom(g).name in ('back_panel','flange','worktop','splash_guard'):
                    violations.add(m.geom(g).name)
        if round(d.time/m.opt.timestep)%25==0:
            frames.append({'time':round(d.time,4),'qpos':d.qpos.tolist(),'qvel':d.qvel.tolist(),'ctrl':d.ctrl.tolist(),
                'body_pos':d.xpos.tolist(),'body_quat':d.xquat.tolist(),'camera_pos':d.cam_xpos.tolist(),'camera_mat':d.cam_xmat.tolist(),
                'contacts':[[int(c.geom1),int(c.geom2),float(c.dist)] for c in d.contact],
                'cleaned':[m.geom(i).name for i in np.flatnonzero(coverage>=.14)],'held':bool(grip_contact(m,d)),'action':action[0],'washer_enabled':selected[0]})
    name=getattr(plan,'__name__','custom') if callable(plan) else plan
    w.RECORD=record
    try:
        w.settle(m,d,1.)
        start={'layout':describe(seed)['layout'],'qpos':d.qpos.round(8).tolist(),'nozzle':d.body('nozzle').xpos.round(8).tolist()}
        initial=float(d.body('nozzle').xpos[2])
        fn=plan if callable(plan) else getattr(plans,plan)
        for act,target,R,t in fn(L):
            action[0]=act
            if act=='grasp':
                d.ctrl[6]=target;w.settle(m,d,t)
            elif act in ('spray','spray_unheld'):
                spray(m,d,coverage,'line_of_sight' not in game.off,raw,t,enabled=selected[0])
                for e in raw:
                    game.seconds=e['time']
                    game.happen('cell_clean',cell=e['cell'],direct=e['direct'],held=e['held'])
                raw.clear()
            elif act=='wait':
                w.settle(m,d,t)
            else:
                w.move(m,d,target,R,t)
            game.seconds=float(d.time)
            if act=='lift':
                height=float(d.body('nozzle').xpos[2])-initial
                game.happen('nozzle_lifted',height_m=round(height,6),held=bool(grip_contact(m,d)))
                if height<.1 or not grip_contact(m,d):
                    break
        if violations:
            game.happen('fixture_contact',surfaces=sorted(violations))
        game.finish('all regions clean' if game.completed else 'plan ended with remaining contamination')
        return {'completed':game.completed,'timed_out':False,'seconds':game.seconds,'source_score':game.score,
                'benchmark_score':len(game.clean),'start':start,'events':game.events,
                'notes':f'{len(game.zones)}/6 regions; {len(violations)} monitored fixture contacts'}
    finally:
        w.RECORD=None
        output.mkdir(exist_ok=True)
        with gzip.open(output/f'{seed:02d}-{name}-{int("line_of_sight" not in game.off)}.json.gz','wt') as fp:
            json.dump({'seed':seed,'plan':name,'occlusion':'line_of_sight' not in game.off,'frames':frames,'events':game.events},fp,separators=(',',':'))
