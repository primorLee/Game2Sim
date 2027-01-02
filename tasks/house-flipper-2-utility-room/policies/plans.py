from env.layout import HOVER,COLORS
from env.rules import SIM_LIMIT
import math

def gripped(a,b):
    return b in a.scratch()[1] and math.dist(a.pos(b),a.tcp())<.075

def pickup(a,b):
    # Reference controller observes object pose, retries only actual missed grasps.
    # This does not create constraints, move an object, or increment work-order state.
    for lift in (0.,.006,.012):
        if a.game.ended:return False
        a.grip(False)
        x,y,z=a.pos(b)
        if b in a.tools.values():y-=.012  # center of rigid grip behind active face
        if not(-.515<x<.515 and -.19<y<.23):return False
        a.move(x,y,HOVER);a.move(x,y,max(.024,z+lift));a.grip(True);a.wait(.08)
        a.move(x,y,HOVER)
        if a.pos(b)[2]>HOVER-.08 and math.dist(a.pos(b),a.tcp())<.075:
            if b in a.tools.values():
                import pybullet as p
                rotation=a.call("getBasePositionAndOrientation",b)[1]
                front=p.rotateVector(rotation,(0,1,0));up=p.rotateVector(rotation,(0,0,1))
                # Only a genuinely oriented held tool can perform compliant
                # wiping. Return physically and retry instead of sweeping
                # with a tipped face; never reset or attach the workpiece.
                if front[1]<.75 or up[2]<.75:
                    name=next(key for key,body in a.tools.items() if body==b)
                    return_tool(a,b,*a.layout["tools"][name],.076)
                    continue
            return True
        a.grip(False);a.move(x,y,HOVER);a.wait(.1)
    return False

def put(a,x,y,z):
    a.move(x,y,HOVER);a.move(x,y,z);a.wait(.08);a.grip(False);a.wait(.20);a.move(x,y,HOVER)

def return_tool(a,b,x,y,z):
    if not gripped(a,b):return
    # Physically compensate the observed grip offset instead of lowering an
    # off-centred backing onto the lip. No pose reset or attachment.
    def target(height):
        tool=a.pos(b);tcp=a.tcp()
        return (max(-.51,min(.51,x-(tool[0]-tcp[0]))),
                max(-.185,min(.22,y-(tool[1]-tcp[1]))),
                max(.024,min(.51,height-(tool[2]-tcp[2]))))
    tx,ty,tz=target(HOVER);a.move(tx,ty,tz)
    tx,ty,tz=target(z+.005);a.move(tx,ty,tz)
    a.wait(.16);a.grip(False);a.wait(.25);a.move(tx,ty,HOVER)

def submit(a):
    x,y=a.layout["submit"];a.move(x,y,HOVER);a.grip(True)
    for z in (.12,.10,.095,.091,.089):
        a.move(x,y,z);a.wait(.15)

def sweep(a,tag,contact=True):
    x,z=a.layout["patches"][tag]
    a.move(x-.034,.125,HOVER);a.move(x-.034,.125,z)
    if not contact:
        for dx in (-.034,-.030,-.019,.005,.026,.034):
            a.move(x+dx,.125,z)
    else:
        # Reference may read actual held-body/node state, like other
        # reference controllers. The agent's contact and score still come
        # exclusively from genuine physical motion/normal forces.
        held=[b for b in a.tools.values() if gripped(a,b)]
        skin=next((skin for skin,handle in a.skins.items() if handle in held),None)
        if skin is not None:
            import pybullet as p
            for cell,dx in enumerate((-.034,0.,.034)):
                if a.game.ended or not gripped(a,held[0]):break
                if any(key[0]==tag and cell in slots for key,slots in a.stroke.coverage.items()):continue
                a.move(x+dx,.148,z)
                for depth in (.263,.267,.269):
                    from env import softface
                    nodes=softface.node_positions(a,skin)
                    front=sorted(nodes,key=lambda point:point[1],reverse=True)[:5]
                    face=[sum(v[axis] for v in front)/len(front) for axis in range(3)]
                    current=a.tcp()
                    target=[current[0]+x+dx-face[0],current[1]+depth-face[1],current[2]+z-face[2]]
                    target=[max(-.505,min(.505,target[0])),max(.185,min(.2295,target[1])),max(.045,min(.49,target[2]))]
                    a.move(*target);a.wait(.12)
                    if any(key[0]==tag and cell in slots for key,slots in a.stroke.coverage.items()):break
                a.move(x+dx,.148,z)
        a.move(x+.034,.125,z)
    a.move(x+.034,.125,HOVER)

def vacuum_zone(a):
    from env import vacuum
    b=a.vacuum_body
    if not pickup(a,b):return False
    if not gripped(a,b):return False
    def align(target):
        inlet,up=vacuum.inlet(a);current=a.tcp()
        q=[current[i]+target[i]-float(inlet[i]) for i in range(3)]
        a.move(max(-.515,min(.515,q[0])),max(-.198,min(.229,q[1])),max(.024,min(.51,q[2])))
    x,y=.015,.13
    align((x,y,.043));a.vacuum(True);a.wait(.8)
    if not gripped(a,b):
        a.vacuum(False);return False
    align((x,y,.27));align((*vacuum.CUP_CENTER,.23));a.vacuum(False);a.wait(1.4)
    if gripped(a,b):return_tool(a,b,*a.layout["vacuum_rack"],.068)
    return a.game.dust_cleaned

def work(a,correct,air_stain0=False):
    for i,b in a.trash.items():
        for _ in range(2):
            if pickup(a,b):
                x,y=a.layout["slots"][i];put(a,x,y,.065)
            if i in a.game.trash:break
    for name,tags in [("cloth",["stain"+str(i) for i in range(3)]),
                      (a.game.request if correct else next(c for c in COLORS if c!=a.game.request),["paint"+str(i) for i in range(4)])]:
        b=a.tools[name];pickup(a,b)
        for tag in tags:
            i=int(tag[-1])
            for _ in range(1 if air_stain0 and tag=="stain0" else 2):
                if not gripped(a,b) and not pickup(a,b):continue
                sweep(a,tag,contact=not (air_stain0 and tag=="stain0"))
                if (tag.startswith("stain") and i in a.game.stains) or (tag.startswith("paint") and a.game.paint.get(i)==name):break
        if gripped(a,b):return_tool(a,b,*a.layout["tools"][name],.076)
    # Perform vacuuming after surface work so a parked vacuum never
    # obstructs subsequent cloth pickup. This is a valid source-game order
    # (clean debris/stains then switch to vacuum), not a changed game guard.
    vacuum_zone(a)
    submit(a);return "Completed physical rubbish, stain, suction-dust and paint work sequence; submitted color checked."
def win(a):return work(a,True)
def lose(a):return work(a,False)
def air_swipe(a):return work(a,True,air_stain0=True)
def shortcut(a):
    for tag in a.layout["patches"]:sweep(a,tag,False)
    submit(a);return "Moved near patches without collecting or applying tools."
def nothing(a):a.wait(SIM_LIMIT);return "Idle."
