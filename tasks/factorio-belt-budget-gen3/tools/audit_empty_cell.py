"""Physical load, reach and release checks without recipe machinery."""
import json
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.factory import Factory
from env.layout import HOVER,PAD_TOP,TOKEN_Z
from env.panda import FINGERS


def quat_angle(a,b):
    return 2*math.acos(min(1.,abs(sum(x*y for x,y in zip(a,b)))))


def measure(kind):
    sim=Factory(41)
    try:
        source,dest="ore3","ore1"
        pads={k:sim.pads[k] for k in (source,dest)}
        keep={0,sim.tool,*pads.values()}
        bodies=[sim.call("getBodyUniqueId",i) for i in range(sim.call("getNumBodies"))]
        for body in reversed(bodies):
            if body not in keep:
                sim.call("removeBody",body)
        sim.pads=pads
        sim.items={}
        sim.game.belt_configured=True
        sim._spawn(kind,source)
        body,=sim.items
        sim.wait(.40)
        x,y,z=sim.pos(body)
        first=sim.pos(body)
        sim.wait(.40)
        rest_drift=math.dist(first,sim.pos(body))
        sim.move(x,y,HOVER)
        sim.move(x,y,max(.035,z))
        t0=sim.game.t
        sim.grip(True)
        t1=sim.game.t
        raw,held,_=sim._contacts()
        assert body in held,kind
        normal=[0.,0.]
        for contact in raw:
            a,b,ja,jb=contact[1:5]
            link=ja if a==sim.tool and b==body else jb if b==sim.tool and a==body else None
            if link in FINGERS:
                normal[FINGERS.index(link)]+=contact[9]
        assert min(normal)>0,(kind,normal)
        sim.move(x,y,HOVER)
        lifted=sim.pos(body)
        assert body in sim._contacts()[1] and lifted[2]>z+.1
        before=sim.call("getBasePositionAndOrientation",body)[1]
        tx,ty=sim.xy[dest]
        t2=sim.game.t
        sim.move(tx,ty,HOVER)
        t3=sim.game.t
        transported=sim.pos(body)
        after=sim.call("getBasePositionAndOrientation",body)[1]
        assert quat_angle(before,after)>.2,(kind,before,after)
        assert body in sim._contacts()[1] and math.hypot(transported[0]-tx,transported[1]-ty)<.035
        sim.move(tx,ty,PAD_TOP+TOKEN_Z+.015)
        t4=sim.game.t
        sim.grip(False)
        sim.wait(.35)
        t5=sim.game.t
        dropped=sim.pos(body)
        speed=math.sqrt(sum(v*v for v in sim.call("getBaseVelocity",body)[0]))
        assert body not in sim._contacts()[1] and abs(dropped[2]-z)<.008 and speed<.03,(kind,dropped,speed)
        assert math.hypot(dropped[0]-tx,dropped[1]-ty)<.035
        return {"carrier_mass_kg":sim.call("getDynamicsInfo",body,-1)[0],
                "grasp_width_m":2*.023,"free_opening_m":2*.039,
                "fingers_normal_n_at_settled_grasp":normal,"pregrasp_rest_drift_m":rest_drift,
                "travel_m":math.hypot(tx-x,ty-y),"lifted_m":lifted[2]-z,
                "physical_turn_rad":quat_angle(before,after),"grasp_s":round(t1-t0,4),
                "loaded_transport_s":round(t3-t2,4),"placement_settle_s":round(t5-t4,4),
                "released_linear_speed_m_s":speed,"final_center_xyz_m":dropped}
    finally:
        sim.close()


if __name__=="__main__":
    print(json.dumps({"motion":"fixed base: wheel push, doors, and shelves not applicable; plain tray-height source and destination",
                      "status":"separate physical workcell check; not a scored benchmark trial",
                      "results":{kind:measure(kind) for kind in ("coal","ore","plate","gear","belt")}},indent=2))
