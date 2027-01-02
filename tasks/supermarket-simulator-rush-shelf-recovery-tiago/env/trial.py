"""Entrypoint for the upstream trial runner and optional full-state capture."""
import argparse
import json
import os
from pathlib import Path

from env.scene import describe


def run(plan, seed, rules_off=(), recording=None):
    if recording is None and os.environ.get("MARKET_FULL_RECORDINGS"):
        root=Path(os.environ["MARKET_FULL_RECORDINGS"])
        if plan=="urgent_first" or (plan=="bulk_first" and seed==0 and not rules_off):
            fname=f"{'win' if plan=='urgent_first' else 'lose'}-{seed:02d}.jsonl.gz"
            recording=root/fname
    from env.market import Market, output
    from policies import plans
    with output(recording) as writer:
        game=Market(seed,tuple(rules_off),recording=writer)
        try:
            getattr(plans,plan)(game)
            game.rule.stop()
        finally:
            game.write_frame()
            game.close()
        state=game.rule
        return {"completed":state.completed,"timed_out":state.timed_out,"seconds":round(state.seconds,3),
                "source_score":state.receipts_cents/100.0,"benchmark_score":None,
                "start":game.start,"events":state.events,
                "notes":f"{len(state.stocked)} stock placements, {len(state.paid)} paid tickets; native per-tick motor audit="+json.dumps(game.motor_audit(),separators=(",",":"))}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan",default="urgent_first")
    p.add_argument("--seed",type=int,default=0)
    p.add_argument("--off",action="append",default=[])
    p.add_argument("--record")
    p.add_argument("--events",action="store_true")
    args=p.parse_args()
    r=run(args.plan,args.seed,tuple(args.off),recording=args.record)
    events=r.pop("events")
    r.pop("start")
    if args.events:
        r["events"]=events
    else:
        r["terminal"]=events[-1]
    print(json.dumps(r,indent=2))


if __name__=="__main__":
    main()
