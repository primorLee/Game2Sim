"""A four-station picking grid and the two recipe keys of a powered workshop."""
import random
from math import dist
from itertools import combinations

SIZE=(.046,.042,.055)


def layout(seed):
    r=random.Random(seed)
    def vary(x,y,radius=.009):
        return [round(v+r.uniform(-radius,radius),4) for v in (x,y)]
    ore=[vary(x,y) for x in (.378,.542) for y in (-.242,-.081)]
    r.shuffle(ore)
    keys=[vary(.342,.211,.005),vary(.601,.205,.005)]
    r.shuffle(keys)
    return {"ore":ore,"feed":vary(.478,.123,.007),"gear":keys[0],"belt":keys[1]}


def describe(seed):
    scene=layout(seed)
    positions=scene["ore"]+[scene[k] for k in ("feed","gear","belt")]
    radius=max(dist(p,(0,0)) for p in positions)
    near=min(dist(a,b) for a,b in combinations(positions,2))
    problems=[]
    if radius>.673 or min(p[0] for p in positions)<.327:
        problems.append("Outside measured approach range")
    if near<.120:
        problems.append("Insufficient inter-fixture clearance")
    return {"layout":scene,"maximum_radius_m":round(radius,4),"closest_pair_m":round(near,4),
            "problems":problems}
