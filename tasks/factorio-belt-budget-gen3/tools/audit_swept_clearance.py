# Historical Panda-only geometry helper, retained for prior experiments.
# For current Gen3 joint-rate evidence use tools/audit_runtime_speed.py.
"""Check captured grasp points and sampled Panda AABBs against the scenic set."""
import argparse
import gzip
import json
from math import sqrt
from pathlib import Path

import pybullet as p
import pybullet_data

FIXTURES={
    **{f"machine-{y:+.1f}":((-.766,y-.260,-.010),(-.370,y+.260,.365)) for y in (-.7,0,.7)},
    **{f"pendant-{x:+.2f}":((x-.310,-.769,1.446),(x+.310,-.611,1.681)) for x in (-.22,.42)}
}
MOVABLE=(*range(7),9,10)


def clearance(a,b):
    lower,upper=a
    lo,up=b
    return sqrt(sum(max(l-r,L-R,0)**2 for l,r,L,R in zip(lo,upper,lower,up)))


def local_z(point,xyz,quat):
    dx,dy,dz=(a-b for a,b in zip(point,xyz))
    x,y,z,w=quat
    return 2*(x*z-y*w)*dx+2*(y*z+x*w)*dy+(1-2*(x*x+y*y))*dz


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("recordings",type=Path,nargs="+")
    args=cli.parse_args()
    client=p.connect(p.DIRECT)
    try:
        panda=p.loadURDF(pybullet_data.getDataPath()+"/franka_panda/panda.urdf",
                         useFixedBase=True,physicsClientId=client)
        links=[link for link in range(-1,p.getNumJoints(panda,physicsClientId=client))
               if p.getCollisionShapeData(panda,link,physicsClientId=client)]
        nearest={name:[float("inf"),None] for name in FIXTURES}
        highest={}; point_origin_counts={}; total_frames=arm_samples=0
        for filename in args.recordings:
            with gzip.open(filename,"rt") as handle:
                for index,line in enumerate(handle):
                    row=json.loads(line); total_frames+=1
                    # Every 10th recorded sample, and every real selector/recipe/delivery state change.
                    notable=bool(row["events"])
                    if index%10==0 or notable:
                        arm_samples+=1
                        for joint,pos in zip(MOVABLE,row["joint_rad_or_m"]):
                            p.resetJointState(panda,joint,pos,physicsClientId=client)
                        bounds=[(link,p.getAABB(panda,link,physicsClientId=client)) for link in links]
                        # A 44 mm bounding sphere conservatively covers any rotated
                        # 46 mm carrier, including its decorative visible top.
                        for obj,value in row["pieces"].items():
                            xyz=value["pose"][0]
                            bounds.append((obj,(tuple(v-.044 for v in xyz),tuple(v+.044 for v in xyz))))
                        for name,box in FIXTURES.items():
                            for body,aabb in bounds:
                                d=clearance(aabb,box)
                                if d<nearest[name][0]: nearest[name]=[d,[filename.name,row["t"],body]]
                    for a,b,ja,jb,point,_,normal in row["contacts"]:
                        if normal<=.03:
                            continue
                        item=b if a=="franka_panda" and ja in (9,10) else a if b=="franka_panda" and jb in (9,10) else None
                        if item is None or item not in row["held"] or item not in row["pieces"]:
                            continue
                        physical=row["pieces"][item]
                        z=local_z(point,*physical["pose"])
                        low,high,n=highest.get(physical["kind"],[1.,-1.,0])
                        highest[physical["kind"]]=[min(low,z),max(high,z),n+1]
                        source="material_position_on_a" if a==item else "robot_position_on_a"
                        counts=point_origin_counts.setdefault(source,[0,0])
                        counts[0]+=1
                        counts[1]+=not (-.023<=z<=.016)
        print(json.dumps({"recordings":len(args.recordings),"recorded_frames":total_frames,"workspace_samples":arm_samples,
                          "fixture_aabb_min_clearances_m":nearest,"held_local_contact_z_m_min_max_n":highest,
                          "first_body_point_origin_counts_total_and_outside_side_band":point_origin_counts,
                          "method":"Recordings are 20 Hz with event extras. Collision AABBs are reconstructed at 2 Hz or more, with no claims between sampled poses or outside these trajectories. Recorded positionOnA may lie on the robot and extend slightly past the carrier cap under contact; the independently ray-tested carrier geometry is not inferred from positionOnA."},
                         indent=2))
        assert all(d>0 for d,_ in nearest.values()),nearest
        assert len(highest)==5 and all(n>0 for low,high,n in highest.values()),highest
    finally:
        p.disconnect(physicsClientId=client)


if __name__=="__main__":
    main()
