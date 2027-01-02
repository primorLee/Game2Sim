"""Small-sided match. Team 0 attacks +x."""
X,Y,R,POST,BAR=4.5,3.0,.11,1.15,1.15

def crossing(a,b,last):
    hits=[]
    for axis,limit in enumerate((X+R,Y+R)):
        if abs(b[axis])>limit and abs(a[axis])<=limit:
            sign=1 if b[axis]>0 else -1
            hits.append(((sign*limit-a[axis])/(b[axis]-a[axis]),axis,sign))
    if not hits:
        return None
    f,axis,side=min(hits)
    y,z=[a[i]+f*(b[i]-a[i]) for i in (1,2)]
    if axis:
        return "kick_in",1-last
    attacker=int(side<0)
    if abs(y)+R < POST and z+R < BAR:
        return "goal",attacker
    return ("corner",attacker) if last!=attacker else ("goal_kick",1-attacker)
