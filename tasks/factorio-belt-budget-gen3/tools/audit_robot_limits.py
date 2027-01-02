# Historical Panda-only geometry helper, retained for prior experiments.
# For current Gen3 joint-rate evidence use tools/audit_runtime_speed.py.
"""Measure native trajectory envelope, with an offline nonadjacent self-contact check."""
import argparse
import gzip
from itertools import combinations
import json
from pathlib import Path

import pybullet as p
import pybullet_data

MOVABLE=(*range(7),9,10)
MODEL=str(Path(pybullet_data.getDataPath())/"franka_panda/panda.urdf")
HARDWARE_JOINT_SPEED=(2.175,)*4+(2.61,)*3+(0.05,)*2
COMMAND_SPEED=(1.9,)*7+(0.047,)*2


def close_aabbs(a,b,margin):
    return all(max(lo,Lo)-min(hi,Hi)<=margin for lo,hi,Lo,Hi in zip(*a,*b))


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("recordings",type=Path,nargs="+")
    args=cli.parse_args()
    client=p.connect(p.DIRECT)
    try:
        robot=p.loadURDF(MODEL,useFixedBase=True,physicsClientId=client)
        info={i:p.getJointInfo(robot,i,physicsClientId=client) for i in range(p.getNumJoints(robot,physicsClientId=client))}
        links=[i for i in [-1,*info] if p.getCollisionShapeData(robot,i,physicsClientId=client)]
        names={i:a[12].decode() for i,a in info.items()}
        names[-1]="panda_link0"
        def cluster(i):
            while i in info and info[i][2]==p.JOINT_FIXED:
                i=info[i][16]
            return i
        edges={frozenset((cluster(i),cluster(a[16]))) for i,a in info.items() if a[2]!=p.JOINT_FIXED}
        pairs=[(i,j) for i,j in combinations(links,2)
               if cluster(i)!=cluster(j) and frozenset((cluster(i),cluster(j))) not in edges]
        samples=frames=active_proximity_queries=native_overlap_samples=0
        measured_speed=[0.]*9; measured_motor=[0.]*9
        free_move=[0.]*9; carried_move=[0.]*9
        worst={}
        for filename in args.recordings:
            with gzip.open(filename,"rt") as handle:
                for idx,line in enumerate(handle):
                    row=json.loads(line); frames+=1
                    measured_speed=[max(a,abs(b)) for a,b in zip(measured_speed,row["joint_velocity_rad_or_m_s"])]
                    measured_motor=[max(a,abs(b)) for a,b in zip(measured_motor,row["joint_motor_Nm_or_N"])]
                    if isinstance(row["action"],dict) and row["action"].get("tool")=="move":
                        selected=carried_move if row["held"] else free_move
                        selected[:]=[max(a,abs(b)) for a,b in zip(selected,row["joint_velocity_rad_or_m_s"])]
                    if idx%15 and not row["events"]:
                        continue
                    samples+=1
                    for j,v in zip(MOVABLE,row["joint_rad_or_m"]):
                        p.resetJointState(robot,j,v,physicsClientId=client)
                    bounds={i:p.getAABB(robot,i,physicsClientId=client) for i in links}
                    found_overlap=False
                    for i,j in pairs:
                        if not close_aabbs(bounds[i],bounds[j],.002):
                            continue
                        active_proximity_queries+=1
                        contacts=p.getClosestPoints(robot,robot,.002,linkIndexA=i,linkIndexB=j,physicsClientId=client)
                        if not contacts:
                            continue
                        distance=min(c[8] for c in contacts)
                        pair=f"{names[i]} / {names[j]}"
                        if pair not in worst or distance<worst[pair]["distance_m"]:
                            worst[pair]={"distance_m":distance,"recording":filename.name,"sim_s":row["t"]}
                        if distance<0:
                            found_overlap=True
                    native_overlap_samples+=int(found_overlap)
        print(json.dumps({"frames":frames,"robot_pose_samples":samples,"nonadjacent_collision_pairs":len(pairs),
                          "broadphase_proximity_checks":active_proximity_queries,
                          "samples_with_nonadjacent_geometry_overlap":native_overlap_samples,
                          "closest_nonadjacent_geometry_m":worst,"franka_fer_arm_and_hand_datasheet_max_speed_rad_or_m_s":HARDWARE_JOINT_SPEED,
                          "simulated_motor_command_max_speed_rad_or_m_s":COMMAND_SPEED,
                          "sampled_max_speed_rad_or_m_s":measured_speed,"sampled_max_applied_motor_nm_or_n":measured_motor,
                          "sampled_max_free_move_speed_rad_or_m_s":free_move,
                          "sampled_max_loaded_move_speed_rad_or_m_s":carried_move,
                          "limitations":"Analysis uses sampled 20Hz recordings and does not step the dynamic runtime. Explicit geometry checks contract fixed joints and exclude touching adjacent shells; no guarantee between sampled poses.",
                          "official_arm":"https://frankarobotics.github.io/docs/robot_specifications.html#limits-for-franka-emika-robot-fer",
                          "official_hand":"https://download.franka.de/Product-Manual-Franka-Emika-Robot_EN_10_2021.pdf#page=164"},indent=2))
    finally:
        p.disconnect(physicsClientId=client)


if __name__=="__main__":
    main()
