import argparse,json,os,sys
from pathlib import Path
from env.layout import describe
from policies import plans
def run(plan,seed,rules_off=(),recording=None,frame_sink=None):
    from env.room import Room
    if recording is None and os.environ.get("GAME2SIM_CAPTURE_DIR") and (plan=="win" or plan=="lose" and os.environ.get("GAME2SIM_CAPTURE_LOSS")=="1") and not rules_off:recording=Path(os.environ["GAME2SIM_CAPTURE_DIR"])/f"{plan}-{seed}.jsonl.gz"
    requested=os.environ.get("GAME2SIM_VIDEO_CAPTURE_DIR")
    if requested and frame_sink is None and seed==101 and not rules_off and plan in ("win","lose"):
        from env.native_capture import Capture
        frame_sink=Capture(requested,plan,seed)
        if recording is None and os.environ.get("GAME2SIM_CAPTURE_DIR"):
            recording=Path(os.environ["GAME2SIM_CAPTURE_DIR"])/f"{plan}-{seed}.jsonl.gz"
    a=Room(seed,rules_off,recording,frame_sink)
    try:
        notes=getattr(plans,plan)(a)
        if not a.game.timed_out:a.game.emit("trial_end",completed=a.game.completed)
        a.frame(final=True)
        audit_dir=os.environ.get("GAME2SIM_SPEED_AUDIT_DIR")
        if audit_dir:
            condition="lose_rule_off" if plan=="lose" and tuple(rules_off)==("requested_finish",) else (plan+"_other_guard" if rules_off else plan)
            dst=Path(audit_dir)/f"{condition}-{seed}.json"
            proof=a.rate_audit()
            assert proof["solver_ticks_including_settle"]==a.steps+40
            dst.write_text(json.dumps({**proof,"plan":plan,"seed":seed,"condition":condition,"rules_off":list(rules_off),
                                      "simulated_seconds":round(a.game.t,4),"completed":a.game.completed,
                                      "score":a.game.score},indent=2)+"\n")

        return {"completed":a.game.completed,"timed_out":a.game.timed_out,"seconds":round(a.game.t,4),"source_score":int(a.game.completed),"benchmark_score":a.game.score,"start":a.start,"events":a.game.events,"notes":notes}
    finally:a.close()
def serve(seed):
    from env.room import Room
    a=Room(seed)
    try:
        print(json.dumps(a.observe()),flush=True)
        for l in sys.stdin:
            try:
                d=json.loads(l);t=d["tool"]
                if t=="quit":break
                if t=="move":a.move(d["x_m"],d["y_m"],d["z_m"])
                elif t=="grasp":a.grip(True)
                elif t=="release":a.grip(False)
                elif t=="wait":a.wait(d.get("seconds",1))
                elif t=="vacuum":a.vacuum(d["on"])
                elif t!="observe":raise ValueError("unknown tool")
                print(json.dumps(a.observe()),flush=True)
            except (ValueError,TypeError,KeyError) as e:print(json.dumps({"error":str(e)}),flush=True)
    finally:a.close()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--seed",type=int,default=101);p.add_argument("--plan",default="win");p.add_argument("--serve",action="store_true");p.add_argument("--off",action="append",default=[]);a=p.parse_args()
    if a.serve:serve(a.seed)
    else:print(json.dumps(run(a.plan,a.seed,a.off)))
