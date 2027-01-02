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
        a.move(x,y,HOVER)
        # Grip the narrow body above the wide native nozzle flange. The
        # KUKA hand has little lateral clearance when the lower flange is
        # below a fingertip; high body grip leaves the flange free.
        a.move(x,y,max(.024,z+lift+(.012 if b==a.vacuum_body else 0.)))
        a.grip(True);a.wait(.08)
        a.move(x,y,HOVER)
        if a.pos(b)[2]>HOVER-.08 and math.dist(a.pos(b),a.tcp())<.075:
            if b in a.tools.values():
                import pybullet as p
                rotation=a.call("getBasePositionAndOrientation",b)[1]
                front=p.rotateVector(rotation,(0,1,0));up=p.rotateVector(rotation,(0,0,1))
                # A badly tipped real tool is not a usable grasp. Return it
                # physically and attempt another normal grasp (never reset).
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
    tx,ty,tz=target(z+(.018 if b==a.vacuum_body else .005));a.move(tx,ty,tz)
    a.wait(.16);a.grip(False);a.wait(.35 if b==a.vacuum_body else .25)
    if b==a.vacuum_body:
        # Leave the released nozzle on its real rack support before
        # raising the now empty hand across the workspace.
        def touching():
            return any(c[9]>.035 for c in a.call("getContactPoints",a.hand,b))
        def supported():
            vx,vy,vz=a.pos(b)
            return (abs(vx-x)<.054 and abs(vy-y)<.045 and vz<.105 and
                    any(c[2]!=a.hand and c[7][2]>.55 and c[9]>.05
                        for c in a.call("getContactPoints",bodyA=b)))
        if touching():a.wait(.5)
        # Open jaws may retain a lateral loaded contact on the nozzle rim.
        # Only when the nozzle is already physically supported, follow the
        # measured outward horizontal contact normal at fixed height. This
        # peels a caught finger without lifting the nozzle or altering joints.
        for _ in range(4):
            if not touching() or not supported():break
            contacts=[c for c in a.call("getContactPoints",a.hand,b)
                      if c[9]>.035 and abs(c[7][2])<.65]
            nx=sum(c[9]*c[7][0] for c in contacts)
            ny=sum(c[9]*c[7][1] for c in contacts)
            norm=math.hypot(nx,ny)
            if norm<.01:break
            cx,cy,cz=a.tcp()
            nx,ny=nx/norm,ny/norm
            a.move(max(-.49,min(-.37,cx+.012*nx)),
                   max(-.18,min(-.06,cy+.012*ny)),cz)
            a.wait(.25)
        if touching() or not supported():
            raise RuntimeError("vacuum nozzle did not settle on rack clear of open fingers")
        cx,cy,cz=a.tcp();a.move(cx,cy,min(HOVER,cz+.055));a.wait(.15)
        if touching() or not supported():
            raise RuntimeError("vacuum physical rack clearance not preserved by withdrawal")
    a.move(tx,ty,HOVER)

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
                for depth in (.263,.267,.269,.271,.273):
                    from env import softface
                    nodes=softface.node_positions(a,skin)
                    front=sorted(nodes,key=lambda point:point[1],reverse=True)[:5]
                    face=[sum(v[axis] for v in front)/len(front) for axis in range(3)]
                    current=a.tcp()
                    target=[current[0]+x+dx-face[0],current[1]+depth-face[1],current[2]+z-face[2]]
                    target=[max(-.505,min(.505,target[0])),max(.185,min(.2295,target[1])),max(.045,min(.49,target[2]))]
                    a.move(*target);a.wait(.12)
                    if any(key[0]==tag and cell in slots for key,slots in a.stroke.coverage.items()):break
                    # Measured native load centroid feedback corrects the
                    # contact location when the compliant skin is slightly
                    # off-centre; only real physical motion can credit bins.
                    hit=next((v for v in a.soft_loads if v["surface"]==tag and v["tool"]==a.parts[held[0]]),None)
                    if hit:
                        correction=max(-.020,min(.020,x+dx-hit["center_x_m"]))
                        current=a.tcp()
                        a.move(max(-.505,min(.505,current[0]+correction)),current[1],current[2]);a.wait(.12)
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
    align((x,y,.31));align((x,y,.043));a.vacuum(True);a.wait(.8)
    if not gripped(a,b):
        a.vacuum(False);return False
    align((x,y,.27))
    def deposit():
        # The intake axis is not necessarily the centroid of real grains under
        # an inclined, friction-held nozzle. Aim inside the cup using the
        # actually lifted grain footprint before traversing the rigid cup lip.
        inlet,_=vacuum.inlet(a)
        carried=[a.pos(p) for p in a.dust_bodies if math.dist(a.pos(p),inlet)<.07]
        cx,cy=vacuum.CUP_CENTER
        # Do not disturb a safe nominal transit: an already-centered
        # footprint has no corrective path or extra solver steps. A more
        # conservative margin reserves the remaining cup radius for drift.
        risk=not carried or any(abs(p[0]-inlet[0])>.025 or abs(p[1]-inlet[1])>.018 for p in carried)
        if carried and risk:
            offset=[sum(p[i]-inlet[i] for p in carried)/len(carried) for i in range(2)]
            # Reserve 10 mm of feed-forward clearance along the measured
            # horizontal carry direction while the physical load may creep.
            lead_x=.010*math.copysign(1,offset[0]) if abs(offset[0])>.006 else 0.
            lead_y=.010*math.copysign(1,offset[1]) if abs(offset[1])>.006 else 0.
            aim=(cx-max(-.045,min(.045,offset[0]+lead_x)),cy-max(-.035,min(.035,offset[1]+lead_y)),.23)
        else:
            aim=(cx,cy,.23)
        align(aim)
        # Small closed-loop centering while still under genuine suction.
        # Settled particles are not moved or pulled out of the cup.
        for _ in range(2):
            inlet,_=vacuum.inlet(a)
            carried=[a.pos(p) for p in a.dust_bodies if math.dist(a.pos(p),inlet)<.07 and a.pos(p)[2]>.09]
            if not carried:break
            if all(abs(p[0]-cx)<.032 and abs(p[1]-cy)<.022 for p in carried):break
            ex=cx-sum(p[0] for p in carried)/len(carried);ey=cy-sum(p[1] for p in carried)/len(carried)
            align((float(inlet[0])+max(-.022,min(.022,ex)),float(inlet[1])+max(-.022,min(.022,ey)),float(inlet[2])))
        a.vacuum(False);a.wait(1.4)
    deposit()
    # If a physically suction-lifted grain still rests on a lip or outside
    # the actual cup, use its measured position to reacquire it normally.
    # All eligibility, force, real bottom support and final retention rules
    # remain unchanged; no direct particle motion or score mutation.
    for _ in range(3):
        missing=[i for i in range(len(a.dust_bodies)) if i not in a.vacuum_valid]
        if not missing or a.game.ended or not gripped(a,b):break
        grain=a.dust_bodies[missing[0]]
        gx,gy,gz=a.pos(grain)
        if not(-.48<gx<.48 and -.18<gy<.24 and .0<gz<.20):break
        align((gx,gy,max(.17,gz+.09)))
        align((gx,gy,max(.042,gz+.032)))
        a.vacuum(True);a.wait(.9)
        if not gripped(a,b):
            a.vacuum(False);return False
        align((gx,gy,max(.23,gz+.14)))
        deposit()
    if gripped(a,b):return_tool(a,b,*a.layout["vacuum_rack"],.068)
    return a.game.dust_cleaned

def work(a,correct,air_stain0=False):
    vacuum_zone(a)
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
    submit(a);return "Completed physical rubbish, stain, suction-dust and paint work sequence; submitted color checked."
def win(a):return work(a,True)
def lose(a):return work(a,False)
def air_swipe(a):return work(a,True,air_stain0=True)
def shortcut(a):
    for tag in a.layout["patches"]:sweep(a,tag,False)
    submit(a);return "Moved near patches without collecting or applying tools."
def nothing(a):a.wait(SIM_LIMIT);return "Idle."
