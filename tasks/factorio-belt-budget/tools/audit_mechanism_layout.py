import math,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.layout import coordinates,PAD_HALF
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def project_radius(half,axes,axis):return sum(h*abs(dot(a,axis)) for h,a in zip(half,axes))
def separation(c1,half,axes,c2,half2,axes2):
 delta=[y-x for x,y in zip(c1,c2)]
 return max(abs(dot(delta,axis))-project_radius(half,axes,axis)-project_radius(half2,axes2,axis) for axis in (*axes,*axes2))
minsep=1;closest=None;collisions=[]
for seed in range(160):
 xy=coordinates(seed);p=xy['plate_out'];r=math.hypot(*p);u=(p[0]/r,p[1]/r);v=(-u[1],u[0])
 for j in range(25):
  q=j*.12/24;center=(p[0]+(.12-q)*u[0],p[1]+(.12-q)*u[1])
  for label,other in xy.items():
   if label=='plate_out':continue
   # tray sits below .038, and nearby fixture pads are fixed .11m cubes.
   sep=separation(center,(.038,.038),(u,v),other,(PAD_HALF,PAD_HALF),((1,0),(0,1)))
   if sep<minsep:minsep=sep;closest=(seed,label,q)
   if sep<-.0005:collisions.append((seed,label,q,sep))
   # Stem mounted inward below z=.05, its low segment should not overlap a pad.
   stem=(center[0]-.064*u[0],center[1]-.064*u[1]);sep2=separation(stem,(.013,.020),(u,v),other,(PAD_HALF,PAD_HALF),((1,0),(0,1)))
   if sep2<minsep:minsep=sep2;closest=(seed,label,q,'stem')
   if sep2<-.0005:collisions.append((seed,label,q,sep2,'stem'))
print(json.dumps({'seed_count':160,'samples_per_seed':25,'minimum_separating_axis_margin_m':minsep,'closest':closest,'penetrations_over_0p5mm':len(collisions),'example':collisions[:5], 'scope':'drawer plate/tray stem swept OBB against all other physical pads; hatch slab height .092 above maximum pad .038 and original ore token nominal top .084, vertical separation .008. This is not a full robot swept volume audit.'},indent=2))
