"""Replay controls use exact positions internally, never in the public API."""
from env.layout import HOVER, PAD_TOP, TOKEN_Z, SELECTOR
import math

def choose_grasp_route(sim,body,port,rejected=()):
    """Native legal-FK preflight; round parts permit alternate yaw.
    Prefer one yaw for both ends. If none, reorient only at a high,
    clear measured physical transfer waypoint while maintaining grip.
    """
    x,y,z=sim.pos(body);a,b=sim.xy[port]
    robot=sim.robot
    actual=[q[0] for q in robot.joints()[:7]]
    prior=robot.fixed_yaw
    first=math.pi/2 if prior is None else prior
    radial=math.atan2(y,x);dest_radial=math.atan2(b,a)
    candidates=list(dict.fromkeys([first,math.pi/2,-math.pi/2,radial,radial+math.pi/2,radial-math.pi/2,radial+math.pi,
                                  dest_radial,dest_radial+math.pi/2,dest_radial-math.pi/2,dest_radial+math.pi,
                                  0.,math.pi,math.pi/4,-math.pi/4,3*math.pi/4,-3*math.pi/4,
                                  first+math.pi/9,first-math.pi/9,first+2*math.pi/9,first-2*math.pi/9]))
    def legal(yaw,points):
        robot.fixed_yaw=yaw;robot.last_q=list(actual)
        try:
            for target in points:robot.solve(target)
            return True
        except ValueError:return False
    def chosen(py,dy,offset,transit=None):
        robot.fixed_yaw=py;robot.last_q=list(actual)
        sim.game.emit("grasp_route_selected",pickup_yaw_rad=round(py,6),delivery_yaw_rad=round(dy,6),
                      pick_offset_m=offset,reorient_xyz=transit)
        return offset,dy,transit
    if x>.55:
        candidates=list(dict.fromkeys([radial,radial+math.pi,radial+math.pi/2,radial-math.pi/2,*candidates]))
    if rejected:
        candidates=[a for a in candidates if all(abs(math.atan2(math.sin(a-b),math.cos(a-b)))>.20 for b in rejected)]
    pickup=[];delivery=[]
    dest_points=((a,b,HOVER),(a,b,PAD_TOP+TOKEN_Z+.015))
    offsets=(.025,.020,.030,.015,.010,.005) if x>.55 else (.010,.015,.020,.025,.005)
    for offset in offsets:
        end=max(.045,z+offset)
        pick_points=((x,y,HOVER),(x,y,(HOVER+end)/2),(x,y,end))
        for yaw in candidates:
            if legal(yaw,pick_points):
                pickup.append((yaw,offset))
                if legal(yaw,dest_points):return chosen(yaw,yaw,offset)
    for yaw in candidates:
        if legal(yaw,dest_points):delivery.append(yaw)
    def angular_gap(v,w):return abs(math.atan2(math.sin(v-w),math.cos(v-w)))
    pairs=sorted(((py,dy,offset) for py,offset in pickup for dy in delivery),key=lambda q:angular_gap(q[0],q[1]))
    for py,dy,offset in pairs:
        for transit in ((.45,0,.27),(.50,0,.27),(.42,-.12,.28),(.42,.12,.28),(.46,0,.31)):
            if legal(py,(transit,)) and legal(dy,(transit,)):
                return chosen(py,dy,offset,transit)
    robot.fixed_yaw=prior;robot.last_q=list(actual)
    raise RuntimeError(f"No legal orientation for circular carrier {sim.items[body]['name']} to {port}; pickup candidates {len(pickup)}, delivery {len(delivery)}")

def transfer(sim, body, port):
    # Same closed-loop contact transfer for each material and condition.
    # A narrow diagonal-safe carrier can be released without wedging.
    a,b=sim.xy[port]
    name=sim.items[body]["name"]
    def still_same():
        # Bullet may recycle a consumed body ID for the next output.
        return body in sim.items and sim.items[body]["name"]==name
    rejected=[]
    for attempt in range(5):
        if not still_same() or sim.game.completed:
            return
        offset,delivery_yaw,transit=choose_grasp_route(sim,body,port,rejected)
        x,y,z = sim.pos(body)
        sim.move(x,y,HOVER)
        sim.move(x,y,max(.045,z+offset))
        px,py,pz=sim.pos(body)
        tcp=sim.robot.position()
        if math.dist((px,py),(x,y))>.003 or abs(tcp[2]-max(.045,z+offset))>.006:
            rejected.append(sim.robot.fixed_yaw)
            sim.game.emit("grasp_approach_retarget",item=name,displacement_m=round(math.dist((px,py),(x,y)),6),
                          native_tcp_m=[round(v,5) for v in tcp])
            sim.move(tcp[0],tcp[1],HOVER)
            continue
        if math.dist((tcp[0],tcp[1]),(px,py))>.006:
            rejected.append(sim.robot.fixed_yaw)
            sim.game.emit("grasp_approach_retarget",item=name,displacement_m=round(math.dist((px,py),(x,y)),6),
                          native_tcp_m=[round(v,5) for v in tcp])
            sim.move(tcp[0],tcp[1],HOVER)
            continue
        sim.grip(True)
        if body not in sim._contacts()[1]:
            sim.grip(False)
            sim.move(x,y,HOVER)
            continue
        sim.move(x,y,HOVER)
        if transit is not None:
            sim.move(*transit)
            if body not in sim._contacts()[1]:
                sim.grip(False);continue
            sim.robot.fixed_yaw=delivery_yaw
            sim.move(*transit)
            if body not in sim._contacts()[1]:
                sim.grip(False);continue
        sim.move(a,b,HOVER)
        sim.move(a,b,PAD_TOP+TOKEN_Z+.015)
        sim.grip(False)
        sim.wait(.20)
        sim.move(a,b,HOVER)
        sim.wait(.10)
        if not still_same() or sim.game.completed:
            return
        # Rejected raw deliveries remain physical and do not get consumed;
        # a measured unique attempt suffices, not repeated wrong contacts.
        if any(e["event"]=="unprocessed_delivery" and e["item"]==name and e["port"]==port
               for e in sim.game.events):
            return
    if still_same() and not sim.game.timed_out:
        raise RuntimeError(f"physical transport could not settle item at {port}")


def find(sim, material, origin, wait=True):
    for attempt in range(12 if wait else 1):
        for b,a in sim.items.items():
            if a["kind"]==material and a["origin"]==origin:
                return b
        if wait:
            sim.wait(.5)
    raise RuntimeError(f"missing {material} at {origin}")

def configure(sim):
    # Close empty jaw and depress the physical selector with the left jaw.
    x,y=SELECTOR
    sim.move(x,y,HOVER)
    sim.grip(True)
    sim.move(x,y,.10)
    sim.move(x,y,.080)
    sim.wait(.2)
    sim.move(x,y,HOVER)
    sim.grip(False)
    if not sim.game.belt_configured:
        raise RuntimeError("physical recipe selector did not engage")
    if sim.tray_pulled and sim.call("getJointState",sim.drawer,0)[0]<.109:
        pull_output_drawer(sim)

MECHANISM_HOVER=.16

def open_furnace(sim):
    import math
    x,y,z=sim.mechanism_handle("hatch")
    fx,fy=sim.xy["fuel"];n=math.hypot(fx,fy);ux,uy=fx/n,fy/n
    # Closed empty jaws push the physical sliding hatch handle radially out.
    sim.move(x-.055*ux,y-.055*uy,MECHANISM_HOVER);sim.grip(True)
    sim.move(x-.055*ux,y-.055*uy,z)
    sim.move(x+.137*ux,y+.137*uy,z)
    sim.move(x+.137*ux,y+.137*uy,MECHANISM_HOVER);sim.grip(False)
    if not sim.hatch_open:raise RuntimeError("fuel hatch did not physically open")

def pull_output_drawer(sim):
    px,py=sim.xy["plate_out"];n=math.hypot(px,py);ux,uy=px/n,py/n
    # Stable measured physical travel after release; a latched historical
    # event is insufficient for actual product release.
    for attempt in range(4):
        q=sim.call("getJointState",sim.drawer,0)[0]
        if sim.tray_pulled and q>=.109:return
        x,y,z=sim.mechanism_handle("drawer")
        distance=max(.026,.148-q)
        sim.move(x,y,MECHANISM_HOVER);sim.move(x,y,z);sim.grip(True)
        for j in range(1,6):
            sim.move(x-distance*j/5*ux,y-distance*j/5*uy,z)
        sim.wait(.20);sim.grip(False)
        sim.move(x-distance*ux,y-distance*uy,MECHANISM_HOVER);sim.wait(.15)
    if not sim.tray_pulled or sim.call("getJointState",sim.drawer,0)[0]<.109:
        raise RuntimeError("output drawer did not remain physically open after release")

def factory(sim, budget):
    open_furnace(sim)
    pull_output_drawer(sim)
    configure(sim)
    transfer(sim,find(sim,"coal","coal",False),"fuel")
    for i in range(6):
        pull_output_drawer(sim)
        transfer(sim,find(sim,"ore",f"ore{i}",False),"ore")
        dst="gear_in" if i<budget else "belt_plate"
        transfer(sim,find(sim,"plate","plate_out"),dst)
        # Remove the first two gears promptly to keep the shared output free.
        if i in (1,3):
            transfer(sim,find(sim,"gear","gear_out"),"belt_gear")
    # With the preserved recipe, crafting all six plates into gears leaves
    # no direct plate inputs. Same controller and outcome predicate.
    for i in range(4):
        try:
            body=find(sim,"belt",f"belt_out{i%2}")
        except RuntimeError:
            sim.game.emit("budget_exhausted", direct_plates=sim.game.store["belt_plate"],
                          gears=sim.game.store["belt_gear"],
                          produced=sim.game.produced["belt"])
            return "No legal way to obtain a direct iron plate in this finite batch."
        transfer(sim,body,f"ship{i}")
    return "Released four belts into the delivery sockets."

def reserve_plates(sim):
    return factory(sim,4)

def all_gears(sim):
    return factory(sim,6)

def raw_delivery(sim):
    for i in range(4):
        transfer(sim,find(sim,"ore",f"ore{i}",False),f"ship{i}")
    return "Tried bypassing the production line by delivering unsmelted ore."

def nothing(sim):
    sim.wait(60)
    return "No commanded motion; world left idle for 60 seconds."
