"""Verify table, material conservation, and full recordings independently."""
import argparse
from collections import Counter,defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("recordings",type=Path)
    args=ap.parse_args()
    root=Path(__file__).resolve().parents[1]
    seeds=set(json.loads((root/"task.json").read_text())["seeds"])
    rows=list(csv.DictReader((root/"results"/"trials.csv").open()))
    by_cond=defaultdict(dict)
    proof={}
    for r in rows:
        seed=int(r["seed"])
        cond=r["condition"]
        assert seed not in by_cond[cond],(cond,seed)
        by_cond[cond][seed]=r
        ts=[json.loads(s) for s in (root/r["trace_ref"]).read_text().splitlines()]
        made=Counter()
        counts=Counter(e["event"] for e in ts)
        skills={e["tool"] for e in ts if e["event"]=="command"}
        for e in ts:
            if e["event"]=="recipe_finished":
                made[e["material"]]+=e["count"]
        assert len({e["item"] for e in ts if e["event"] in ("loaded","delivered")}) == counts["loaded"]+counts["delivered"]
        completed=(cond in ("win","lose_rule_off"))
        assert r["completed"]==str(int(completed)) and r["timed_out"]=="0"
        assert float(r["benchmark_score"])==100*completed and float(r["source_score"])==4*completed
        if cond!="shortcut":
            assert counts["selector_pressed"]==counts["belt_recipe_selected"]==1
            press=next(e for e in ts if e["event"]=="selector_pressed")
            assert press["deflection_m"]>.009 and press["contact_s"]>=.06
        else:
            assert not counts["selector_pressed"]
        if cond=="win":
            assert made=={"plate":6,"gear":2,"belt":4}
            assert counts["recipe_finished"]==10 and counts["delivered"]==4
            assert skills.issuperset({"move","grasp","release"})
            assert not counts["unprocessed_delivery"]
            f=args.recordings/f"win-{seed}.jsonl.gz"
            with gzip.open(f,"rt") as handle:
                snapshots=[json.loads(s) for s in handle]
            assert snapshots and snapshots[0]["t"]==0 and abs(snapshots[-1]["t"]-float(r["seconds"]))<=.001
            assert snapshots[-1]["benchmark_score"]==100 and snapshots[-1]["source_score"]==4
            assert all(snapshots[j]["t"]<=snapshots[j+1]["t"] for j in range(len(snapshots)-1))
            assert snapshots[-1]["events"][-1]["event"]=="trial_end"
            assert all(len(s["joint_rad_or_m"])==9 and len(s["joint_motor_Nm_or_N"])==9 for s in snapshots)
            assert any(s["held"] for s in snapshots) and any(s["contacts"] for s in snapshots)
            assert max(-s["selector_joint_m"] for s in snapshots)>.009
            assert all({"overview","wrist","shop"}==set(s["camera"]) for s in snapshots)
            proof[f.name]={"sha256":sha(f),"frames":len(snapshots),"seconds":float(r["seconds"])}
        elif cond=="lose":
            assert made=={"plate":6,"gear":3}
            assert ts[-2]["event"]=="budget_exhausted" and counts["delivered"]==0
        elif cond=="lose_rule_off":
            assert all(e["inputs"]["belt_plate"]==0 for e in ts
                       if e["event"]=="recipe_started" and e["machine"]=="belt")
            assert counts["delivered"]==4
        else:
            assert cond=="shortcut" and made=={} and counts["delivered"]==0
            # A rejected part remains physical; continued settling may re-arm
            # the detector and log another contact, but exactly four unique
            # typed delivery targets must each have been attempted.
            rejects=[e for e in ts if e["event"]=="unprocessed_delivery"]
            assert len({e["item"] for e in rejects})==4
            assert {e["port"] for e in rejects}=={f"ship{i}" for i in range(4)}
    assert len(rows)==64 and all(set(g)==seeds for g in by_cond.values())
    assert len({x["start"] for rs in by_cond.values() for x in rs.values()})==16
    for seed in seeds:
        assert len({by_cond[c][seed]["start"] for c in by_cond})==1
    print(json.dumps({"trial_count":64,"seeds":sorted(seeds),"code":rows[0]["code"],
                      "counts":{c:sum(int(r["completed"]) for r in g.values()) for c,g in by_cond.items()},
                      "win_range_s":[min(float(r["seconds"]) for r in by_cond["win"].values()),
                                     max(float(r["seconds"]) for r in by_cond["win"].values())],
                      "manifests":proof},indent=2))
if __name__=="__main__":
    main()
