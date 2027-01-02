import random
HOVER=.41
START=(0.,.05,HOVER)
COLORS=("sage","ochre")
def layout(seed):
    r=random.Random(seed)
    dx=r.uniform(-.015,.015)
    def xy(x,y):return (round(x+r.uniform(-.012,.012),4),round(y+r.uniform(-.012,.012),4))
    trash=[xy(x,.055) for x in (-.33,-.10,.13)]
    tools={k:xy(x,-.10) for k,x in zip(("cloth","sage","ochre"),(-.31,-.07,.17))}
    patches={}
    for i,x in enumerate((-.34,-.09,.16)):
        patches["stain"+str(i)]=(round(x+dx,4),.15)
    for i,x in enumerate((-.36,-.13,.10,.33)):
        patches["paint"+str(i)]=(round(x+dx,4),.34)
    dust_rng=random.Random(0x564143+seed);dust=[(round(.015+dx+dust_rng.uniform(-.0018,.0018),4),round(.13+dy+dust_rng.uniform(-.0018,.0018),4)) for dx,dy in ((-.019,-.015),(.005,-.013),(-.015,.016),(.018,.011))]
    return {"vacuum_rack":(-.43,-.12),"dust_positions":dust,"trash":trash,"tools":tools,"patches":patches,"request":r.choice(COLORS),"slots":[(.41,-.14),(.41,-.02),(.41,.10)],"submit":(-.49,.01)}
def describe(seed):
    l=layout(seed)
    coords=l["trash"]+list(l["tools"].values())+l["slots"]+[l["submit"],l["vacuum_rack"]]
    problems=[] if all(abs(x)<.70 and abs(y)<.48 for x,y in coords) else ["reach"]
    if any(abs(a[0]-b[0])<.09 and abs(a[1]-b[1])<.09 for i,a in enumerate(coords) for b in coords[i+1:]):problems.append("overlap")
    if any(not(-.04<x<.07 and .09<y<.18) for x,y in l["dust_positions"]):problems.append("dust_zone")
    return {"objects":11,"problems":problems,"layout":l}
