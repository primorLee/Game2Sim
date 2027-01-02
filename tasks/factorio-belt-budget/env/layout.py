"""Metric workcell, all stations lie in Panda's 0.7 m working semicircle."""
import random, math
PAD_HALF=.055
PAD_TOP=.038
TOKEN_Z=.023
HOVER=.235
START=(.40,0.,HOVER)
SELECTOR=(.40,0.)
X_LIMIT=.72
Y_LIMIT=.72
Z_LIMIT=.40
INNER=("fuel","ore","plate_out","gear_in","gear_out","belt_plate","belt_gear","belt_out0")
OUTER=("coal","ore0","ore1","ore2","ore3","ore4","ore5","belt_out1","ship0","ship1","ship2","ship3")
NOMINAL={}
for r,names in ((.395,INNER),(.645,OUTER)):
    for i,name in enumerate(names):
        a=math.radians(-99+198*i/(len(names)-1))
        NOMINAL[name]=(r*math.cos(a),r*math.sin(a))
PORTS=("fuel","ore","gear_in","belt_plate","belt_gear",*(f"ship{i}" for i in range(4)))
OUTPUTS={"plate":("plate_out",),"gear":("gear_out",),"belt":("belt_out0","belt_out1")}
def coordinates(seed):
    rnd=random.Random(seed)
    return {port:[round(x+rnd.uniform(-.006,.006),3),round(y+rnd.uniform(-.006,.006),3)]
            for port,(x,y) in NOMINAL.items()}
def describe(seed):
    loc=coordinates(seed); problems=[]
    names=sorted(loc)
    for i,n in enumerate(names):
        for m in names[:i]:
            if math.dist(loc[n],loc[m])<.16: problems.append(f"{n}/{m} clearance")
    return {"objects":7,"way_m":1.2,"problems":problems,"layout":loc}
