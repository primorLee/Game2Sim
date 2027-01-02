"""Positive and negative Bullet controls for Panda nonadjacent self-contact."""
import json
from pathlib import Path
import random
import sys

import pybullet as p
import pybullet_data

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.panda import SELF_LINKS_6_8, Panda, MOVABLE


def main():
    new=p.connect(p.DIRECT)
    def call(name,*args,**kw):
        return getattr(p,name)(*args,physicsClientId=new,**kw)
    panda=Panda(call)
    old=p.connect(p.DIRECT)
    model=Path(pybullet_data.getDataPath())/"franka_panda/panda.urdf"
    legacy=p.loadURDF(str(model),useFixedBase=True,flags=p.URDF_USE_INERTIA_FROM_FILE,physicsClientId=old)
    try:
        info={i:call("getJointInfo",panda.body,i) for i in range(call("getNumJoints",panda.body))}
        assert all(info[j][2]==p.JOINT_FIXED and info[j][16]==j-1 for j in (7,8))
        fixed_min=[]; selected=None
        rng=random.Random(6508)
        for k in range(128):
            q=[rng.uniform(info[j][8],info[j][9]) for j in MOVABLE] if k else [
                .17964079315415504,-1.0760562151430944,-1.5539583948652957,-2.8974820107842634,
                -1.4228545451499885,2.0473016997366753,-2.456232365231096,.039999897335659174,.04]
            for j,a in zip(MOVABLE,q):
                call("resetJointState",panda.body,j,a)
            call("performCollisionDetection")
            c=call("getClosestPoints",panda.body,panda.body,.001,linkIndexA=6,linkIndexB=8)
            assert c
            fixed_min.append(min(row[8] for row in c))
            active=[r for r in call("getContactPoints",panda.body,panda.body)
                    if r[8]<-.001 and frozenset(r[3:5])!=frozenset(SELF_LINKS_6_8)]
            assert not any(frozenset(r[3:5])==frozenset(SELF_LINKS_6_8)
                           for r in call("getContactPoints",panda.body,panda.body))
            for r in active:
                a,b=r[3:5]
                if (a in info and info[a][16]==b) or (b in info and info[b][16]==a):
                    continue
                if selected is None:
                    selected=(k,q,[a,b],r[8])
        assert selected is not None
        assert max(fixed_min)<0 and max(fixed_min)-min(fixed_min)<2e-6
        k,q,pair,penetration=selected
        for j,value in zip(MOVABLE,q):
            p.resetJointState(legacy,j,value,physicsClientId=old)
            call("resetJointState",panda.body,j,value)
        call("stepSimulation")
        force=max((r[9] for r in call("getContactPoints",panda.body,panda.body)
                   if frozenset(r[3:5])==frozenset(pair)),default=0.)
        assert force>0,force
        p.performCollisionDetection(physicsClientId=old)
        previous=p.getContactPoints(legacy,legacy,physicsClientId=old)
        assert len(previous)==0
        print(json.dumps({"fixed_wrist_links":list(SELF_LINKS_6_8),"fixed_link_geometric_penetration_m":fixed_min[0],
                          "fixed_articulation_poses_checked":len(fixed_min),"enabled_nonadjacent_positive_pair":pair,
                          "positive_penetration_m":penetration,"positive_normal_force_N":force,"pose_index":k,
                          "previous_default_active_self_contacts":len(previous)},indent=2))
    finally:
        p.disconnect(physicsClientId=old)
        panda.close()
        p.disconnect(physicsClientId=new)


if __name__=="__main__":
    main()
