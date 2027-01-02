"""Extra panels, the omitted-item control and the time-step comparison."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
SEEDS=json.loads((ROOT/'task.json').read_text())['seeds']


def schedule():
    for i in range(13000,13120):
        yield "unseen",i,"win",[],False,.002
    for i in SEEDS:
        yield "new_percentages",i,"win",[],True,.002
        yield "omit_allowed",i,"shortcut",["full_load"],False,.002
        for p in ("win","lose"):
            yield "fine_"+p,i,p,[],False,.001


def inventory(events):
    """Track occupied cells after every loss or recovery of stable support."""
    active = {}
    revoked = 0
    for e in events:
        if e["event"] == "stored":
            if e["item"] in active:
                raise ValueError("duplicate live item")
            active[e["item"]] = e["slot"]
        elif e["event"] == "displaced":
            if active.pop(e["item"], None) != e["slot"]:
                raise ValueError("wrong cell at displacement")
            revoked += 1
        elif e["event"] == "day_four":
            final = {k: v for k, v in e["slots"].items() if v is not None}
            if final != active or len(set(active.values())) != len(active):
                raise ValueError("day-four inventory mismatch")
    return active, revoked


def score(group,i,plan,off,twin,dt,data):
    from audit import load
    d,r=load(data)
    events=r["events"]
    ev=events[0]
    if (ev["seed"]!=i or ev["twin"]!=twin or ev["dt_s"]!=dt or
            json.loads(str(d["disabled"]))!=off):
        raise ValueError("settings differ in "+str(data))
    placed,revoked=inventory(events)
    press=[e["peak_mm"] for e in events if e["event"]=="release"]
    return dict(group=group,seed=i,plan=plan,dt_s=dt,off="+".join(off),
                ok=int(r["completed"]),end=r["notes"],score=r["benchmark_score"],
                seconds=r["seconds"],packed=len(placed),
                revocations=revoked, salt="+".join(sorted(k for k,v in placed.items() if v<2)),
                peak_mm=max(press,default=0.),
                sha256=hashlib.sha256(data.read_bytes()).hexdigest())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("--part",default="1/1")
    p.add_argument("--collect",type=Path)
    a=p.parse_args()
    i,n=map(int,a.part.split("/"))
    if not 1<=i<=n: p.error("bad share")
    tasks=list(schedule())
    def path(job):
        return a.root/(job[0]+"-"+str(job[1])+".npz")
    if a.collect:
        rows=[score(*job,path(job)) for job in tasks]
        with a.collect.open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        for k in sorted(set(r["group"] for r in rows)):
            block=[v for v in rows if v["group"]==k]
            print(k,sum(v["ok"] for v in block),"/",len(block))
        return
    from env.kit import boot,stop
    from env.trial import Episode
    from policies import plans
    try:
        boot()
        for job in tasks[i-1::n]:
            group,seed,plan,off,twin,dt=job
            f=path(job)
            if f.exists():
                score(*job,f)
                continue
            ep=Episode(seed,off,twin,record=f,dt=dt)
            r=ep.play(getattr(plans,plan))
            print(group,seed,r["notes"],r["seconds"],flush=True)
    finally:
        stop()


if __name__=="__main__":
    main()
