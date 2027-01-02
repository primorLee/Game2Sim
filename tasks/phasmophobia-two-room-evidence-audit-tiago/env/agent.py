"""Model-facing native robot tools; no layout/ghost truth or reference planner."""
import argparse,json,math,sys
from env.physics import FieldRobot
from env.rules import KINDS
CAMERAS=("head","nav","wrist")
def number(x):
 if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x):raise ValueError("tool coordinates must be finite")
 return float(x)
def keys(args,required,optional=()):
 if not set(required)<=set(args)<=set(required)|set(optional):raise ValueError("unexpected or missing tool fields")
def call(m,msg):
 keys(msg,("tool","args"));op,args=msg["tool"],msg["args"]
 if not isinstance(args,dict):raise ValueError("args must be an object")
 camera=args.get("camera","head")
 if camera not in CAMERAS:raise ValueError("choose native head, nav or wrist camera")
 if op=="observe":keys(args,(),("camera",));return m.observe(camera)
 if m.rule.over:raise ValueError("episode ended")
 if op=="drive":
  keys(args,("x_m","y_m"),("camera","yaw_rad"))
  m.drive(number(args["x_m"]),number(args["y_m"]),number(args["yaw_rad"]) if "yaw_rad" in args else None)
 elif op=="mast":
  keys(args,("extension_m","z_m","mode"),("camera",));m.arm_to(number(args["extension_m"]),number(args["z_m"]),args["mode"])
 elif op=="gripper":
  keys(args,("closed",),("camera",))
  if type(args["closed"]) is not bool:raise ValueError("closed must be a boolean")
  m.grip(args["closed"])
 elif op=="home":
  keys(args,(),("camera",));m.home()
 elif op=="wait":
  keys(args,("seconds",),("camera",));m.wait(number(args["seconds"]))
 elif op=="submit":
  keys(args,("ghost",),("camera",))
  if args["ghost"] not in KINDS:raise ValueError("ghost must be in shortlist")
  m.rule.submit(args["ghost"])
 else:raise ValueError("unknown tool")
 return m.observe(camera)
def main():
 a=argparse.ArgumentParser();a.add_argument("--seed",type=int,required=True);args=a.parse_args();m=FieldRobot(args.seed)
 try:
  for line in sys.stdin:
   try:r=call(m,json.loads(line))
   except (TypeError,ValueError,KeyError) as e:r={"error":str(e)}
   print(json.dumps(r,separators=(",",":")),flush=True)
 finally:m.close()
if __name__=="__main__":main()
