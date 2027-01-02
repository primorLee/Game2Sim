"""Independently remeasure true Gen3 arm and mounted-hand limits at every native solver tick."""
import argparse
import json
import math
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from env.factory import Factory
from env.trial import run
from env.panda import TORQUE, MAX_FINGER_SPEED

ARM_EFFORT=(39.,)*4+(9.,)*3
ARM_SPEED=(1.3963,)*4+(1.2218,)*3
FINGER_SPEED=(.050, .050)
assert tuple(TORQUE)==ARM_EFFORT and MAX_FINGER_SPEED==.044

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--seed",type=int,default=41)
    cli.add_argument("--condition",choices=("win","lose","lose_rule_off","shortcut"),default="win")
    a=cli.parse_args()
    selected={"win":("reserve_plates",()),"lose":("all_gears",()),
              "lose_rule_off":("all_gears",("belt_needs_plate",)),"shortcut":("raw_delivery",())}
    original=Factory.call
    peak_speed=[0.]*9; peak_arm_effort=[0.]*7; speed_over=[0]*9; effort_over=[0]*7
    ticks=0
    def observed(world,method,*args,**kw):
        nonlocal ticks
        out=original(world,method,*args,**kw)
        if method!="stepSimulation":
            return out
        data=world.robot.joints()
        assert len(data)==9
        ticks+=1
        for i,(entry,cap) in enumerate(zip(data,ARM_SPEED+FINGER_SPEED)):
            actual=abs(float(entry[1])); assert math.isfinite(actual)
            peak_speed[i]=max(peak_speed[i],actual)
            speed_over[i]+=int(actual>cap+1e-8)
        for i,(entry,cap) in enumerate(zip(data,ARM_EFFORT)):
            actual=abs(float(entry[3])); assert math.isfinite(actual)
            peak_arm_effort[i]=max(peak_arm_effort[i],actual)
            effort_over[i]+=int(actual>cap+1e-8)
        return out
    plan,off=selected[a.condition]
    with patch.object(Factory,"call",observed):
        r=run(plan,a.seed,off)
    print(json.dumps({"seed":a.seed,"condition":a.condition,"actual_solver_ticks":ticks,
                      "result":{k:r[k] for k in ("completed","timed_out","seconds","source_score","benchmark_score")},
                      "arm_peak_applied_motor_Nm":peak_arm_effort,
                      "arm_peak_speed_rad_s":peak_speed[:7],"finger_peak_speed_m_s":peak_speed[7:],
                      "arm_effort_cap_Nm":ARM_EFFORT,"arm_speed_cap_rad_s":ARM_SPEED,"finger_speed_cap_m_s":FINGER_SPEED,
                      "arm_effort_overruns":effort_over,"arm_speed_overruns":speed_over[:7],"finger_speed_overruns":speed_over[7:]},indent=2))
    assert not any(speed_over) and not any(effort_over), "one or more actual native rates exceed the declared limits"

if __name__=="__main__":
    main()
