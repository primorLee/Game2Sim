"""Read native joint speeds at every solver tick, without changing physics."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from env.factory import Factory
from env.trial import run

HARDWARE=(2.175,)*4+(2.61,)*3+(.05,)*2


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--seed",type=int,default=41)
    cli.add_argument("--plan",default="reserve_plates")
    args=cli.parse_args()
    original=Factory.call
    peak=[0.]*9
    when=[0]*9
    bad=[0]*9
    ticks=0
    def measured(sim,function,*values,**keys):
        nonlocal ticks
        result=original(sim,function,*values,**keys)
        if function=="stepSimulation" and hasattr(sim,"robot"):
            ticks+=1
            for i,entry in enumerate(sim.robot.joints()):
                amount=abs(entry[1])
                if amount>peak[i]:
                    peak[i],when[i]=amount,ticks
                bad[i]+=amount>HARDWARE[i]+1e-4
        return result
    with patch.object(Factory,"call",measured):
        result=run(args.plan,args.seed)
    print(json.dumps({"seed":args.seed,"plan":args.plan,"completed":result["completed"],
                      "score":result["benchmark_score"],"sim_seconds":result["seconds"],
                      "measured_physics_ticks_including_settle":ticks,
                      "actual_joint_speed_peak_rad_or_m_s":peak,
                      "peak_tick_each_joint":when,"beyond_datasheet_0p0001_tolerance_counts":bad,
                      "manufacturer_limit_rad_or_m_s":HARDWARE},indent=2))
    assert not any(bad),bad
    if args.plan=="reserve_plates":
        assert result["completed"] and result["benchmark_score"]==100


if __name__=="__main__":
    main()
