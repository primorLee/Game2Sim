import argparse,json,os,sys
from pathlib import Path
from env.layout import describe
from policies import plans

def run(plan,seed,rules_off=(),recording=None,frame_sink=None):
    from env.workshop import Workshop
    if recording is None and os.environ.get("GAME2SIM_CAPTURE_DIR"):
        tag=({"qualifying_spare":"win","under_condition_spare":"lose","submit_untouched":"shortcut"}.get(plan,plan))
        if rules_off:tag+="_rule_off" if set(rules_off)=={"job_minimum"} else "_off_"+"_".join(sorted(rules_off))
        recording=Path(os.environ["GAME2SIM_CAPTURE_DIR"])/f"{tag}-{seed}.jsonl.gz"
    a=Workshop(seed,rules_off,recording,frame_sink)
    try:
        notes=getattr(plans,plan)(a)
        if not a.game.timed_out:a.game.emit("trial_end",completed=a.game.completed)
        a.frame(final=True)
        audit=a.speed_audit();audit.update(seed=seed,plan=plan,rules_off=list(rules_off),completed=a.game.completed,benchmark_score=a.game.score)
        if os.environ.get("GAME2SIM_RATE_AUDIT_DIR"):
            key=plan+("_off_"+"_".join(sorted(rules_off)) if rules_off else "")
            Path(os.environ["GAME2SIM_RATE_AUDIT_DIR"],f"{key}-{seed}.json").write_text(json.dumps(audit,indent=2)+"\n")
        return {"completed":a.game.completed,"timed_out":a.game.timed_out,"seconds":round(a.game.t,4),"source_score":int(a.game.completed),"benchmark_score":a.game.score,"start":a.start,"events":a.game.events,"notes":notes,"rate_audit":audit}
    finally:a.close()

def serve(seed):
    from env.workshop import Workshop
    a=Workshop(seed)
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
                elif t!="observe":raise ValueError("unknown tool")
                print(json.dumps(a.observe()),flush=True)
            except (ValueError,TypeError,KeyError) as e:print(json.dumps({"error":str(e)}),flush=True)
    finally:a.close()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--seed",type=int,default=81);p.add_argument("--plan",default="qualifying_spare");p.add_argument("--serve",action="store_true");p.add_argument("--off",action="append",default=[]);a=p.parse_args()
    if a.serve:serve(a.seed)
    else:print(json.dumps(run(a.plan,a.seed,a.off)))
