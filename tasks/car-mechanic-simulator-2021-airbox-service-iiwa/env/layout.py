import random
import math
from itertools import combinations
PAD_TOP=.052
HOVER=.35
START=(0.,-.16,HOVER)
X_LIMIT=.65
Y_LIMIT=.58
Z_LIMIT=.48

def coordinates(seed):
    r=random.Random(seed)
    x,y=r.uniform(-.025,.025),r.uniform(-.025,.025)
    slots={"box":(round(x,3),round(y-.18,3)),
           "park":(-.45,-.09),"scrap":(-.27,.10),
           "spare0":(.27,.10),"spare1":(.45,-.09),"submit":(.43,-.27)}
    for k in slots:
        if k!="box":
            a,b=slots[k];slots[k]=(round(a+r.uniform(-.017,.017),3),round(b+r.uniform(-.017,.017),3))
    a,b=slots["box"];slots.update(left=(a-.157,b),right=(a+.157,b),prop_release=(a+.285,b))
    condition=[92,48]
    if r.randrange(2):condition.reverse()
    # Only repair genuine pad-envelope overlaps. Preserve every accepted
    # original draw (and its stock conditions); retry spare1 inside its original
    # jitter range using the same seeded RNG after assigning conditions.
    for _ in range(100):
        if not (abs(slots["spare0"][0]-slots["spare1"][0]) < .170 and abs(slots["spare0"][1]-slots["spare1"][1]) < .162):break
        slots["spare1"]=(round(.45+r.uniform(-.017,.017),3),round(-.09+r.uniform(-.017,.017),3))
    else:raise ValueError("no nonoverlapping spare-pad layout after 100 seeded retries")
    return slots,condition

def describe(seed):
    p,c=coordinates(seed)
    problems=[]
    # Coarse deterministic geometry envelope; dynamic IK and contact are
    # evaluated by actual physical trials. Fixed base has no passages/doors.
    ext={k:(.085,.081) if k in ("box","park","scrap","spare0","spare1") else (.052,.047) if k=="submit" else (.035,.035) for k in p}
    for k,(x,y) in p.items():
        hx,hy=ext[k]
        if abs(x)+hx>.86 or abs(y)+hy>.64:problems.append(k+": outside work floor")
        if any(math.dist((x,y,z),(0,.28,0))>.855 for z in (.081,HOVER)):problems.append(k+": outside nominal radial reach")
    for a,b in combinations(p,2):
        if all(abs(p[a][i]-p[b][i]) < ext[a][i]+ext[b][i] for i in range(2)):problems.append(a+" overlaps "+b)
    return {"objects":4,"left_spare_condition":c[0],"problems":problems,"layout":{"pads":p,"conditions":c}}
