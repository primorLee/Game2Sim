"""JSONL robotics tool server. No snapshot, trial oracle, or policy endpoints."""
import argparse
import json
import math
import sys

from env.physics import FieldRobot

CAMERAS={"base","wrist"}


def number(x):
    if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x):
        raise ValueError("tool coordinates must be finite numbers")
    return float(x)


def fields(args, required, optional=()):
    if not set(required)<=args.keys() or not args.keys()<=set(required).union(optional):
        raise ValueError("unexpected or missing tool arguments")


def call(sim,message):
    if not isinstance(message,dict):
        raise ValueError("tool call must be an object")
    fields(message,("tool","args"))
    op,args=message["tool"],message["args"]
    if not isinstance(args,dict):
        raise ValueError("tool arguments must be an object")
    if op=="observe":
        fields(args,(),("camera",))
        cam=args.get("camera","base")
    else:
        if sim.rule.over:
            raise ValueError("episode already ended")
        cam=args.get("camera","base")
        if cam not in CAMERAS:
            raise ValueError("choose one of the documented on-robot cameras")
        if op=="drive":
            fields(args,("x_m","y_m"),("camera",))
            sim.drive(number(args["x_m"]),number(args["y_m"]))
        elif op=="mast":
            fields(args,("x_m","y_m","z_m","mode"),("camera",))
            sim.arm_to(number(args["x_m"]),number(args["y_m"]),number(args["z_m"]),args["mode"])
        elif op=="gripper":
            fields(args,("closed",),("camera",))
            if type(args["closed"]) is not bool:
                raise ValueError("closed must be boolean")
            sim.grip(args["closed"])
        elif op=="submit":
            fields(args,("ghost",),("camera",))
            from env.rules import KINDS
            if args["ghost"] not in KINDS: raise ValueError("ghost is not in shortlist")
            sim.rule.submit(args["ghost"])
        elif op=="wait":
            fields(args,("seconds",),("camera",))
            sim.wait(number(args["seconds"]))
        else:
            raise ValueError("unknown tool")
    if cam not in CAMERAS:
        raise ValueError("choose one of the documented on-robot cameras")
    return sim.observe(cam)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",type=int,required=True)
    sim=FieldRobot(p.parse_args().seed)
    try:
        for line in sys.stdin:
            try:
                result=call(sim,json.loads(line))
            except (TypeError,ValueError) as e:
                result={"error":str(e)}
            print(json.dumps(result,separators=(",",":")),flush=True)
    finally:
        sim.close()


if __name__=="__main__":
    main()
