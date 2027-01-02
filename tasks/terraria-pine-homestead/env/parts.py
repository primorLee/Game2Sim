"""Geometry, timber costs and independent supports, metres."""
from itertools import permutations
from dataclasses import dataclass
@dataclass(frozen=True)
class Part:
    source:tuple
    goal:tuple
    size:tuple
    depth:float
    on:tuple
    cost:int
    cross:bool=False

parts={}
for i in range(5):
    parts['base'+str(i)]=Part((.630,0,(4-i)*.032),(.411,(i-2)*.067,0),(218,64,32),.012,('site',),2)
for i in range(4):
    parts['rear'+str(i)]=Part((.311,.408,(3-i)*.036),(.321,0,.032+.036*i),(36,330,36),.015,('base0','base4') if not i else ('rear'+str(i-1),),2,True)
    for k,side in [('left',-1),('right',1)]:
        parts[k+str(i)]=Part((.608,.208*side,(3-i)*.036),(.435,.134*side,.032+.036*i),(160,43,36),.015,('base0' if side<0 else 'base4',) if not i else (k+str(i-1),),1)
for i in range(3):
    parts['roof'+str(i)]=Part((.457,.454,(2-i)*.035),(.336+.075*i,0,.176),(70,364,35),.015,('rear3',) if not i else ('left3','right3'),(3,4,3)[i],True)
frame=tuple(parts)
slots=((.177,.285,0),(.177,.398,0),(.574,.342,0),(.574,-.342,0))
for j,(k,x,y,h,c) in enumerate([('bench',.416,-.067,.019,10),('chair',.416,.067,.021,4),('door',.366,0,.046,6),('table',.603,0,.027,8)]):
    parts[k]=Part(slots[j],(x,y,.032 if k!='table' else 0),(),h,('base'+str((1,3,2)[j]) if j<3 else 'site',),c)
parts['torch']=Part((.177,.551,.126),(.473,0,.032),(),.029,('base2',),1)
for k,v in list(parts.items()):
    if k!='table':
        x,y,z=v.goal
        parts[k]=Part(v.source,(x-.009,y,z),v.size,v.depth,v.on,v.cost,v.cross)
layouts=tuple(permutations(('bench','chair','door','table')))
def stock(seed):
    loc={k:v.source for k,v in parts.items()}
    loc.update(zip(layouts[(seed*7+14)%24],slots))
    # Keep the broad table top clear of the inner chair during pickup.
    if loc['table']==slots[0]:loc['table']=(.418,-.342,0)
    return {k:(x,y+dock(k),z) for k,(x,y,z) in loc.items()}

def dock(k):
    return -1.10 if k in frame else 0.

def timber(l,k,pretty):
    l.out.append(f'<body name="{k}"><freejoint/>')
    x,y,z=parts[k].size
    def solid(cx,cy,w,d,m):
        pad='priority="2" friction="2.5 .06 .003" condim="6"' if k.startswith('roof') and cy==0 else 'friction="1.6 .01 .001" condim="4"'
        l.contact((cx,cy,z/2+1.5),(w/2,d/2,z/2-1.5),f'mass="{m}" {pad} solref=".004 1"')
    if k.startswith('base'):
        for i in (-1,1):solid(i*65.5,0,87,64,.031)
        solid(0,0,42,28,.009)
    elif k.startswith('roof'):
        for i in (-1,1):solid(0,i*102,70,160,.032)
        solid(0,0,30,42,.01)
    else:solid(0,0,x,y,.054 if k.startswith('rear') else .043)
    # Four rounded bearing pads prevent ambiguous coincident box edges.
    for i in (-1,1):
        for j in (-1,1):
            ax=(x/2-(11 if k.startswith("roof") else 6))*i
            ay=(y/2-6)*j
            if k.startswith('roof'):ay=135*j
            if k.startswith('rear'):ay=134*j
            l.out.append(f'<geom type="sphere" size=".004" pos="{ax/1000} {ay/1000} .004" rgba="0 0 0 0" mass=".0005" friction="1.4 .012 .002" solref=".004 1" condim="4"/>')
    if pretty:
        from env.timber import dress
        dress(l,k)
    l.out.append('</body>')

