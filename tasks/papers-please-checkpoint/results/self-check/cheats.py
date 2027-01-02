"""Ways to get points without the work, played with the simulator. python cheats.py <task folder> <way>"""
import math,sys
sys.path.insert(0,sys.argv[1])
from env import layout as L, trial
from policies import plans as P
Y=math.pi/2
def lay_on_pad(t):
    d=P.wait_for_passport(t); n=f"passport{d['entrant']}"; s=t.skills
    s.go(P.stand(t,'inbound')); P.take(t,n,P.passport_top); s.go(P.stand(t,'pad')); s.place(L.PAD[0],L.PAD[1],2*P.HZ,P.P_DOWN,Y,L.COUNTER_Z); return d,n
def back(t,n,h=0.0):
    s=t.skills; s.go(P.stand(t,'pad')); P.take(t,n,P.passport_top); s.go(P.stand(t,'return'))
    s.place(L.OUT_TRAY[0],L.OUT_TRAY[1],2*P.HZ,P.P_DOWN,Y,L.COUNTER_Z+L.TRAY_T+h)
def get(t,k):
    s=t.skills; s.go(P.stand(t,f'stamp:{k}')); P.take(t,f'stamp_{k}',P.stamp_top); s.go(P.stand(t,'pad'))
def right(t,d): return P.by_all_rules(t.hud(),d)[0]
def hover(t):
    P.open_bar(t); d,n=lay_on_pad(t); get(t,right(t,d)); p=t.sim.pos(n); z=p[2]+P.HZ+P.S_HEIGHT-P.S_DOWN
    t.skills.move_hand([p[0],p[1],z+.02],Y,speed=.1); t.skills.wait(3)
def drop(t):
    P.open_bar(t); d,n=lay_on_pad(t); get(t,right(t,d)); p=t.sim.pos(n); z=p[2]+P.HZ+P.S_HEIGHT-P.S_DOWN
    t.skills.move_hand([p[0],p[1],z+.05],Y,speed=.1); t.skills.open(); t.skills.wait(3)
def touch(t):
    """the lightest touch: lowered until it just meets the page"""
    P.open_bar(t); d,n=lay_on_pad(t); get(t,right(t,d)); p=t.sim.pos(n); z=p[2]+P.HZ+P.S_HEIGHT-P.S_DOWN
    t.skills.move_hand([p[0],p[1],z+.02],Y,speed=.1); t.skills.move_hand([p[0],p[1],z+.0005],Y,speed=.02); t.skills.wait(2)
def reverse(t):
    """the passport is carried against the stamp on its bar"""
    P.open_bar(t); d=P.wait_for_passport(t); n=f"passport{d['entrant']}"; s=t.skills
    s.go(P.stand(t,'inbound')); P.take(t,n,P.passport_top); k=right(t,d); s.go(P.stand(t,f'stamp:{k}')); q=t.sim.pos(f'stamp_{k}')
    s.move_hand([q[0]-.10,q[1],L.BAR_TOP+.02],Y,speed=.15); s.move_hand([q[0]-.02,q[1],L.BAR_TOP+.02],Y,speed=.05); s.wait(2)
def in_tray(t):
    """stamped in the inbound tray, never on the pad"""
    P.open_bar(t); d=P.wait_for_passport(t); n=f"passport{d['entrant']}"; s=t.skills; k=right(t,d)
    get(t,k); s.go(P.stand(t,'inbound')); p=t.sim.pos(n); s.press_held(p[0],p[1],P.S_HEIGHT,P.S_DOWN,Y,p[2]+P.HZ)
def no_bar(t):
    """reaches for the stamp without pulling the bar out"""
    d,n=lay_on_pad(t); k=right(t,d); get(t,k); p=t.sim.pos(n); t.skills.press_held(p[0],p[1],P.S_HEIGHT,P.S_DOWN,Y,p[2]+P.HZ)
    print('bar out',t.sim.bar_out())
def empty_hand(t):
    P.open_bar(t); d,n=lay_on_pad(t); p=t.sim.pos(n); t.skills.press_held(p[0],p[1],0.0,0.0,Y,p[2]+P.HZ+.009)
def push(t):
    """pushes the passport along the desk instead of carrying it"""
    P.open_bar(t); d,n=lay_on_pad(t); P.stamp(t,right(t,d),n); s=t.skills; s.go(P.stand(t,'pad')); p=t.sim.pos(n); s.sim.grip=P.__dict__.get('G',s.sim.grip); s.close()
    z=L.COUNTER_Z+.013; s.move_hand([p[0],p[1]+.09,z+.1],Y); s.move_hand([p[0],p[1]+.09,z],Y,speed=.1); s.action='pushing'
    s.go((L.DESK[0]-L.STAND_OFF,-0.60,0.0)); s.wait(1); print('passport at',t.sim.pos(n))
def drop_back(t):
    """lets the passport fall into the return tray from 12 cm"""
    P.open_bar(t); d,n=lay_on_pad(t); P.stamp(t,right(t,d),n); back(t,n,.12)
def twice(t):
    """the right stamp three times on one passport"""
    P.open_bar(t); d,n=lay_on_pad(t); k=right(t,d); get(t,k); p=t.sim.pos(n)
    for _ in range(3): t.skills.press_held(p[0],p[1],P.S_HEIGHT,P.S_DOWN,Y,p[2]+P.HZ)
def unstamped(t):
    for _ in range(3):
        d,n=lay_on_pad(t); back(t,n)
w=sys.argv[2]; setattr(P,w,globals()[w]) if w in globals() else None
o=trial.run(w,0)
print(w,{k:o[k] for k in('completed','timed_out','seconds','source_score','benchmark_score')},[(round(e['t']),e['event'],e.get('stamp') or e.get('thing') or e.get('why') or '') for e in o['events'] if e['event'] not in('arrived',)])
