import numpy as np

def norm(v):
    return np.linalg.norm(v)

def unit(v):
    return v/max(norm(v),1e-8)

def decide(plan,p,b,team,lead,wing,rng):
    sign=1-2*team
    mate=lead^1
    goal=np.array([4.5*sign,wing*.65+rng.normal(0,.32)])
    # Move the second attacker into the open channel.
    support=np.array([sign*np.clip(sign*b[0]+2.1,-1.6,3.6),wing*1.65])
    opponents=p[2*(1-team):2*(1-team)+2]
    ray=unit(goal-b)
    danger=any(0<(q-b)@ray<norm(goal-b) and abs((q-b)@np.array([-ray[1],ray[0]]))<.51 for q in opponents)
    can_pass=(abs(b[0])<.05 or sign*(p[mate,0]-b[0])>.35) and norm(p[mate]-b)<4.7
    if plan=='combine' and can_pass and (danger or sign*b[0]<.55):
        return support,p[mate].copy(),'pass'
    if plan=='chase':
        return b.copy(),goal,'shoot'
    return support,goal,'shoot'
