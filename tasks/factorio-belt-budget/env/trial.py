"""Game2Sim entry point and operator tools (JSONL on stdin)."""
import argparse
import json
import os
import sys
from pathlib import Path

from env.layout import describe
from policies import plans

def run(plan, seed, rules_off=(), recording=None, frame_sink=None):
    from env.factory import Factory
    # Optional local capture of the winning evidence from the exact official
    # trial; this does not alter the simulator's clock or observations.
    capture_dir = os.environ.get("GAME2SIM_CAPTURE_DIR")
    if recording is None and capture_dir and plan == "reserve_plates" and not rules_off:
        recording = Path(capture_dir) / f"win-{seed}.jsonl.gz"
    sim = Factory(seed, rules_off, recording, frame_sink)
    try:
        notes = getattr(plans,plan)(sim)
        # Stable cause for terminal traces; never mark budget loss as timeout.
        sim.game.emit("trial_end", completed=sim.game.completed, notes=notes)
        sim._record_frame(final=True)
        return {"completed":sim.game.completed,"timed_out":sim.game.timed_out,
                "seconds":round(sim.game.t,4),"source_score":sim.game.produced["belt"],
                "benchmark_score":sim.game.score,"start":sim.start,"events":sim.game.events,
                "notes":notes}
    finally:
        sim.close()
        # Bullet URDF diagnostics can leave the console mid-line. Finish that
        # line before the calling CLI prints its independent trial summary.
        print(flush=True)

def serve(seed):
    from env.factory import Factory
    sim=Factory(seed)
    try:
        print(json.dumps(sim.observe()),flush=True)
        for line in sys.stdin:
            try:
                msg=json.loads(line)
                tool=msg["tool"]
                if tool=="quit":
                    break
                if tool=="move":
                    sim.move(msg["x_m"],msg["y_m"],msg["z_m"])
                elif tool=="grasp":
                    sim.grip(True)
                elif tool=="release":
                    sim.grip(False)
                elif tool=="wait":
                    sim.wait(msg.get("seconds",1))
                elif tool!="observe":
                    raise ValueError("unknown tool")
                print(json.dumps(sim.observe()),flush=True)
            except (ValueError,KeyError,TypeError,AttributeError) as exc:
                print(json.dumps({"error":str(exc)}),flush=True)
    finally:
        sim.close()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed",type=int,default=41)
    ap.add_argument("--plan",default="reserve_plates")
    ap.add_argument("--off",action="append",default=[])
    ap.add_argument("--record",type=Path)
    ap.add_argument("--serve",action="store_true")
    args=ap.parse_args()
    if args.serve:
        serve(args.seed)
    else:
        print(json.dumps(run(args.plan,args.seed,args.off,args.record)))

if __name__=="__main__":
    main()
