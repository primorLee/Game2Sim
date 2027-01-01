"""Order labels are crossed so the greatest frequency and greatest capacity differ."""
from math import dist
import random

SIZE=(.132,.024,.070)
KEYS=("unlatch","power")


def layout(seed):
    r=random.Random(seed)
    def vary(x,y,delta=.006):
        return [round(z+r.uniform(-delta,delta),4) for z in (x,y)]
    order=r.choice((16,32))
    socket=vary(.473,.004)
    slots=[vary(.376,-.217,.012),vary(.572,-.217,.012)]
    r.shuffle(slots)
    return {"socket":socket,"return":vary(.367,.199),
            "unlatch":[round(socket[0]+.143,4),socket[1]],"power":vary(.564,.194),
            "order_gb":order,
            "spares":[{"at":slots[0],"gb":order,"mhz":r.choice((2400,2666))},
                      {"at":slots[1],"gb":order//2,"mhz":r.choice((3200,3600))}]}


def describe(seed):
    scene=layout(seed)
    positions=[scene[k] for k in ("socket","return",*KEYS)]+[x["at"] for x in scene["spares"]]
    radius=max(dist(p,(0,0)) for p in positions)
    problems=[]
    if radius>.68 or min(p[0] for p in positions)<.33:
        problems.append("Outside measured approach range")
    if dist(*[x["at"] for x in scene["spares"]])<SIZE[0]+.035:
        problems.append("Spare sleeves overlap")
    return {"layout":scene,"maximum_radius_m":round(radius,4),"problems":problems}
