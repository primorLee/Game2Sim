"""Replay controls use exact positions internally, never in the public API."""
from env.layout import HOVER, PAD_TOP, TOKEN_Z, SELECTOR

def transfer(sim, body, port):
    # Same closed-loop contact transfer for each material and condition.
    # A narrow diagonal-safe carrier can be released without wedging.
    a,b=sim.xy[port]
    name=sim.items[body]["name"]
    def still_same():
        # Bullet may recycle a consumed body ID for the next output.
        return body in sim.items and sim.items[body]["name"]==name
    for attempt in range(3):
        if not still_same() or sim.game.completed:
            return
        x,y,z = sim.pos(body)
        sim.move(x,y,HOVER)
        sim.move(x,y,max(.035,z))
        sim.grip(True)
        sim.move(x,y,HOVER)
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

def open_furnace(sim):
    import math
    x,y,z=sim.mechanism_handle("hatch")
    fx,fy=sim.xy["fuel"];n=math.hypot(fx,fy);ux,uy=fx/n,fy/n
    # Closed empty jaws push the physical sliding hatch handle radially out.
    sim.move(x-.055*ux,y-.055*uy,HOVER);sim.grip(True)
    sim.move(x-.055*ux,y-.055*uy,z)
    sim.move(x+.137*ux,y+.137*uy,z)
    sim.move(x+.137*ux,y+.137*uy,HOVER);sim.grip(False)
    if not sim.hatch_open:raise RuntimeError("fuel hatch did not physically open")

def pull_output_drawer(sim):
    import math
    px,py=sim.xy["plate_out"];n=math.hypot(px,py);ux,uy=px/n,py/n
    # The slider event latches after genuine bilateral contact at 105 mm,
    # but the physical tray can settle inward during jaw release. A stable
    # post-release position (not the event latch) is the recovery criterion.
    for attempt in range(4):
        q=sim.call("getJointState",sim.drawer,0)[0]
        if sim.tray_pulled and q>=.109:return
        x,y,z=sim.mechanism_handle("drawer")
        # Native friction pull to the mechanical stop, with a small extra
        # Cartesian reach to absorb compliance; the actual joint limit,
        # controller rate/force and detector thresholds are unchanged.
        distance=max(.026,.148-q)
        sim.move(x,y,HOVER);sim.move(x,y,z);sim.grip(True)
        for j in range(1,6):
            sim.move(x-distance*j/5*ux,y-distance*j/5*uy,z)
        sim.wait(.20)
        sim.grip(False)
        sim.move(x-distance*ux,y-distance*uy,HOVER)
        sim.wait(.15)
    if not sim.tray_pulled or sim.call("getJointState",sim.drawer,0)[0]<.109:
        raise RuntimeError("output drawer did not remain physically open after release")

def factory(sim, budget):
    open_furnace(sim)
    pull_output_drawer(sim)
    configure(sim)
    transfer(sim,find(sim,"coal","coal",False),"fuel")
    for i in range(6):
        # The previous plate has been removed; a native re-pull is safe
        # here if incidental contact has moved the tray inward. The
        # furnace still produces/spawns only through its unchanged gate.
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
